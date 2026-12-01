#!/usr/bin/env python3
"""Discover the complete Baoxin catalog and extract a bounded, auditable selection."""
from __future__ import annotations
import argparse
import fcntl
import io
import random
import re
import sys
from collections import deque
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, build_opener, HTTPRedirectHandler
from uuid import uuid4
from PIL import Image, UnidentifiedImageError
from common import *

VOID = set('area base br col embed hr img input link meta param source track wbr'.split())


class Node:
    def __init__(self, tag='root', attrs=()):
        self.tag, self.attrs, self.children = tag, dict(attrs), []

    def nodes(self, tag=None, cls=None):
        result = []
        for child in self.children:
            if isinstance(child, Node):
                if (tag is None or child.tag == tag) and (cls is None or cls in child.attrs.get('class', '').split()):
                    result.append(child)
                result.extend(child.nodes(tag, cls))
        return result

    def field_lines(self):
        if self.tag == 'br':
            return '\n'
        text = ''.join(child.field_lines() if isinstance(child, Node) else child for child in self.children)
        return text + '\n' if self.tag in ('p', 'li', 'div') else text

    def text(self):
        if self.tag in ('style', 'script', 'noscript'):
            return ''
        return clean(' '.join(c.text() if isinstance(c, Node) else c for c in self.children))


class Document(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.root = Node()
        self.stack = [self.root]
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        self.stack[-1].children.append(data)


class SameSiteRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        site_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url, limit=15 * 1024 * 1024):
    url = site_url(url)
    req = Request(url, headers={'User-Agent': 'Mozilla/5.0 (compatible; BaoxinSocialPublisher/1.0)'})
    with build_opener(SameSiteRedirect()).open(req, timeout=35) as response:
        final = site_url(response.url)
        data = response.read(limit + 1)
        if len(data) > limit:
            raise RuntimeError('Source response exceeds size limit')
        return data, final


def listing(html, url):
    root = Document(html).root
    products, pages = set(), set()
    for group in root.nodes(cls='product_list_item'):
        for title in group.nodes(cls='title'):
            for link in title.nodes('a'):
                target = site_url(link.attrs['href'], url)
                if is_product(target):
                    products.add(target)
    for pager in root.nodes(cls='inside-pagination'):
        for link in pager.nodes('a'):
            target = site_url(link.attrs['href'], url)
            if is_listing(target):
                pages.add(target)
    if not products:
        raise RuntimeError('No product cards found in Regular Products; check the listing template')
    counts = root.nodes(cls='count_product')
    count = re.search(r'\d+', counts[0].text()) if counts else None
    return sorted(products), sorted(pages), int(count[0]) if count else None


def catalog(path):
    queue, visited, pool = deque([CATALOG]), set(), {}
    audit = {'source': CATALOG, 'created_at': now(), 'status': 'incomplete', 'pages': []}
    try:
        while queue:
            url = queue.popleft()
            if url in visited:
                continue
            visited.add(url)
            data, final = fetch(url)
            if not is_listing(final):
                raise RuntimeError('Listing redirected outside Regular Products')
            products, pages, total = listing(data.decode('utf-8'), final)
            audit['pages'].append({'url': url, 'final_url': final, 'products': products,
                                   'pagination': pages, 'advertised_total': total})
            for product in products:
                pool.setdefault(product, []).append(url)
            queue.extend(page for page in pages if page not in visited)
            write(path, audit)
        counts = {page['advertised_total'] for page in audit['pages'] if page['advertised_total'] is not None}
        if counts and counts != {len(pool)}:
            raise RuntimeError(f'Catalog count mismatch: site shows {sorted(counts)}, found {len(pool)}')
        audit.update(status='complete', product_count=len(pool), listing_count=len(visited),
                     products=[{'url': url, 'listing_pages': pool[url]} for url in sorted(pool)])
    except Exception as exc:
        audit.update(status='blocked', error=str(exc))
        raise
    finally:
        write(path, audit)
    return sorted(pool)


def end_styles(text):
    text = text.lower().replace('-', ' ')
    result = set()
    if re.search(r'\b(?:clos(?:e|ed)\s+end(?:ed)?|non\s+separating)\b', text):
        result.add('closed')
    text = re.sub(r'\bnon\s+separating\b', '', text)
    if re.search(r'\b(?:open\s+end(?:ed)?|double\s+open|separating)\b', text):
        result.add('open')
    return result


def extract(html, url):
    root = Document(html).root
    heads = root.nodes(cls='pro_show_head')
    if len(heads) != 1:
        raise RuntimeError('Cannot locate the unique product detail header; inspect source/page.html')
    head = heads[0]
    titles = head.nodes('h1', 'head_title')
    title = titles[0].text() if len(titles) == 1 else ''
    categories = head.nodes(cls='head_catname')
    category = categories[0].text() if categories else ''
    canonical_links = [n.attrs.get('href') for n in root.nodes('link') if 'canonical' in n.attrs.get('rel', '').split()]
    canonical = site_url(canonical_links[0], url) if canonical_links else url
    records = {}
    for group in head.nodes(cls='pro_features_remark'):
        for line in group.field_lines().splitlines():
            key, sep, value = clean(line).replace('：', ':', 1).partition(':')
            if sep and key and value.strip():
                key = norm(key).replace(' ', '_')
                records.setdefault(key, []).append(value.strip())
    declared, conflicts = {}, {}
    for key, values in records.items():
        if len({v.casefold() for v in values}) == 1:
            declared[key] = values[0]
        else:
            conflicts[key] = values
    gallery = []
    groups = head.nodes(cls='gallery_top')
    if len(groups) == 1:
        for image in groups[0].nodes('img', 'cloudzoom'):
            if image.attrs.get('src'):
                link = site_url(image.attrs['src'], url)
                if link not in gallery:
                    gallery.append(link)
    reasons = []
    if not title or not gallery or len(declared) < 3:
        reasons.append('Insufficient current product title, gallery or specifications')
    if conflicts:
        reasons.append('Conflicting values for ' + ', '.join(conflicts))
    stated, listed = end_styles(title), end_styles(declared.get('zipper_type', ''))
    if stated and listed and stated.isdisjoint(listed):
        reasons.append('Opening type conflicts between title and Zipper Type: ' + declared['zipper_type'])
    return {'source_url': url, 'canonical_url': canonical, 'fetched_at': now(), 'title': title,
            'category': category, 'evidence_scope': EVIDENCE_SCOPE.copy(), 'gallery': gallery,
            'facts': {'declared': declared, 'conflicts': conflicts, 'records': records},
            'screening': {'status': 'rejected' if reasons else 'requires_editorial_review', 'reasons': reasons}}


class CandidateRejected(Exception):
    pass


def source_file(url):
    try:
        return fetch(url)
    except HTTPError as exc:
        if exc.code in (404, 410):
            raise CandidateRejected(f'HTTP {exc.code} for {url}') from exc
        raise


def collect(directory, attempt, ledger_path, ledger):
    directory.mkdir(exist_ok=True)
    (directory / 'source').mkdir(exist_ok=True)
    (directory / 'evidence').mkdir(exist_ok=True)
    data, final = source_file(attempt['url'])
    (directory / 'source/page.html').write_bytes(data)
    product = extract(data.decode('utf-8'), final)
    write(directory / 'product.json', product)
    if product['canonical_url'] != attempt['url'] or final != attempt['url']:
        raise CandidateRejected('Detail URL redirects or canonicalizes to a different item; review catalog identity')
    if product['screening']['reasons']:
        raise CandidateRejected('; '.join(product['screening']['reasons']))
    hero, _ = source_file(product['gallery'][0])
    try:
        with Image.open(io.BytesIO(hero)) as im:
            im.verify()
        with Image.open(io.BytesIO(hero)) as im:
            if min(im.size) < 300:
                raise CandidateRejected('Hero is smaller than 300 pixels')
            ext = {'JPEG': '.jpg', 'PNG': '.png', 'WEBP': '.webp'}.get(im.format)
            if not ext:
                raise CandidateRejected('Unsupported hero format')
    except (UnidentifiedImageError, OSError) as exc:
        raise CandidateRejected('Hero does not decode') from exc
    hero_path = 'source/hero' + ext
    (directory / hero_path).write_bytes(hero)
    manifest = {'schema_version': 1, 'skill': SKILL, 'created_at': now(), 'mode': ledger['mode'],
                'target': {'page_id': PAGE_ID, 'url': FACEBOOK}, 'product_url': product['canonical_url'],
                'selection_ledger': str(ledger_path), 'artifacts': {'product': 'product.json', 'hero': hero_path,
                'copy': 'facebook.txt', 'social': 'social.webp', 'upload': 'social-upload.jpg'},
                'channels': {'facebook': {'status': 'not_started'}}, 'reporting': {'google_sheet': {'status': 'not_started'}},
                'submission_history': [], 'history': []}
    write(directory / 'manifest.json', manifest)


def select(ledger_path):
    ledger = read(ledger_path)
    for index, url in enumerate(ledger['pool'][:10]):
        directory = ledger_path.parent / f'candidate-{index + 1:02}'
        path = directory / 'manifest.json'
        if index == len(ledger['attempts']):
            ledger['attempts'].append({'url': url, 'directory': str(directory), 'at': now(), 'status': 'reviewing'})
            write(ledger_path, ledger)
        attempt = ledger['attempts'][index]
        if attempt['status'] == 'rejected':
            continue
        try:
            if not path.exists():
                collect(directory, attempt, ledger_path, ledger)
            current = load_manifest(path)
            if current.get('candidate_status') == 'rejected':
                raise CandidateRejected(current['channels']['facebook']['error'])
            attempt.update(status='selected', manifest=str(path))
            attempt.pop('error', None)
            ledger.update(status='selected', current_manifest=str(path))
            write(ledger_path, ledger)
            return {'status': 'selected', 'manifest': str(path), 'selection_ledger': str(ledger_path),
                    'candidates_tried': len(ledger['attempts'])}
        except CandidateRejected as exc:
            attempt.update(status='rejected', reason=str(exc))
            write(ledger_path, ledger)
        except Exception as exc:
            attempt.update(status='blocked', error=str(exc))
            ledger.update(status='blocked', current_manifest=None)
            write(ledger_path, ledger)
            raise
    ledger.update(status='exhausted', current_manifest=None)
    write(ledger_path, ledger)
    return {'status': 'exhausted', 'selection_ledger': str(ledger_path), 'candidates_tried': len(ledger['attempts'])}


def prepare(root, retry_from=None, reason=None):
    with (root / 'selection.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        request = read(root / 'request.json')
        if request.get('skill') != SKILL:
            raise ValueError('Run does not belong to Baoxin')
        ledger_path = root / 'selection.json'
        if not ledger_path.exists():
            catalog_path = root / 'catalog.json'
            pool = catalog(catalog_path)
            if request['catalog_only']:
                return {'status': 'catalog_complete', 'catalog': str(catalog_path), 'products': len(pool)}
            if request['product_url']:
                if request['product_url'] not in pool:
                    raise ValueError('Specified product URL is absent from Regular Products')
                pool = [request['product_url']]
            else:
                random.SystemRandom().shuffle(pool)
            write(ledger_path, {'mode': request['mode'], 'catalog': str(catalog_path), 'pool': pool,
                                'attempts': [], 'current_manifest': None, 'status': 'selecting'})
        if retry_from:
            with retry_from.with_suffix('.lock').open('a') as candidate_lock:
                fcntl.flock(candidate_lock, fcntl.LOCK_EX)
                m = load_manifest(retry_from)
                if read(ledger_path)['current_manifest'] != str(retry_from):
                    raise ValueError('Only the active candidate can be replaced')
                if m['submission_history'] or m['channels']['facebook']['status'] in ('published', 'pending', 'uncertain'):
                    raise ValueError('Cannot replace product after submission started')
                m['candidate_status'] = 'rejected'
                m['channels']['facebook'] = {'status': 'blocked', 'error': reason}
                write(retry_from, m)
        return select(ledger_path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, default=Path.cwd() / 'campaign-runs')
    parser.add_argument('--mode', choices=('live', 'dry-run'))
    parser.add_argument('--product-url')
    parser.add_argument('--catalog-only', action='store_true')
    parser.add_argument('--init-only', action='store_true', help='Reserve a run for browser preflight before collecting products')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--retry-from', type=Path)
    group.add_argument('--resume', type=Path, metavar='RUN_DIR')
    parser.add_argument('--reason')
    args = parser.parse_args()
    manifest = args.retry_from.resolve() if args.retry_from else None
    if bool(args.reason and args.reason.strip()) != bool(manifest):
        parser.error('--retry-from requires a specific --reason')
    if args.resume or manifest:
        if args.product_url or args.mode or args.catalog_only or args.init_only:
            parser.error('Resume uses the original mode and product scope')
        root = Path(load_manifest(manifest)['selection_ledger']).parent if manifest else args.resume.resolve()
    else:
        if args.catalog_only and args.product_url:
            parser.error('Choose --product-url or --catalog-only')
        parent = args.output_root.resolve()
        if parent.is_relative_to(Path(__file__).resolve().parents[1]):
            parser.error('Choose a campaign output directory outside the installed skill')
        url = site_url(args.product_url) if args.product_url else None
        if url and not is_product(url):
            parser.error('Expected a Baoxin product detail URL')
        root = parent / (now()[:19].replace(':', '').replace('-', '') + '-' + uuid4().hex[:8])
        root.mkdir(parents=True)
        write(root / 'request.json', {'skill': SKILL, 'created_at': now(), 'mode': args.mode or 'dry-run',
                                      'product_url': url, 'catalog_only': args.catalog_only})
    print('Run: ' + str(root), file=sys.stderr)
    if args.init_only:
        print(json.dumps({'status': 'initialized', 'run_dir': str(root)}, indent=2))
        return 0
    result = prepare(root, manifest, args.reason)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 2 if result['status'] == 'exhausted' else 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as exc:
        print('error: ' + str(exc), file=sys.stderr)
        raise SystemExit(1)

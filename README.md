# Baoxin Zipper Facebook Publisher

A Codex skill for turning a Baoxin Zipper catalog listing into an English Facebook post for garment and bag buyers. Each run pairs a caption with a four-panel image of the same zipper. A live run publishes to the brand's Facebook Page, opens the published post to verify it, and records its permalink in Google Sheets.

| Product catalog | Facebook Page | Page ID |
| --- | --- | --- |
| [Baoxin Regular Products](https://www.bslzipper.com/regular-products/) | [BSL Zipper Manufacturer](https://www.facebook.com/zippermanufacturers/) | `61590636694953` |

## Installation

Use Python 3.9 or later on macOS or Linux. Clone the repository into your Codex skills directory and install Pillow in the Python environment Codex uses to run the scripts.

```sh
skill_dir="${CODEX_HOME:-$HOME/.codex}/skills/baoxin-social-publisher"
git clone https://github.com/xiaodong-wu/baoxin-social-publisher.git "$skill_dir"
python3 -m pip install -r "$skill_dir/requirements.txt"
```

For a preview, Codex needs access to the public catalog and its built-in image generation tool. For live publishing, it also needs a Chrome browser connection signed in with permission to post as the target Page, and a Google Sheets connection with write access to the configured `social-auto-upload` spreadsheet.

## Run it in Codex

Open a working directory outside the skill repository. Choose a prompt for the outcome you want.

**Preview a specific product.** This creates the caption and images locally.

> Use $baoxin-social-publisher in dry-run mode for https://www.bslzipper.com/color-teeth-plastic-zipper.html. Show me the Facebook draft and four-panel image.

**Publish one post.** This authorizes a public Facebook post and its reporting row.

> Use $baoxin-social-publisher to pick one product from the Baoxin catalog, publish it to the BSL Zipper Manufacturer Facebook Page, and log the verified post in Google Sheets.

For recurring publication, use the live prompt in a Codex automation. An example schedule is Monday, Wednesday, and Friday at 10:30 a.m. in `Asia/Shanghai`.

## How a product becomes a post

1. **Select a listing.** The skill follows the catalog pagination and checks the number of unique listings against the site's total when available. A random run reviews up to ten candidates. A request with a product URL reviews only that listing.
2. **Check the zipper.** Codex compares the title, specifications, and product photo. For example, if the title says *open-end* and the specification says *closed-end*, it rejects the candidate. It preserves zipper size designations such as `#5` and keeps order quantities in their original units.
3. **Prepare the artwork and copy.** The source photo guides four views of the same product, preserving the teeth, tape, and any visible slider or end hardware. The caption contains 80–150 English words, including 8–12 hashtags, and invites a buyer inquiry. The product URL stays in the local source record.
4. **Verify and log a live post.** Codex checks the publishing identity, previews the caption and JPEG in Chrome, and submits the post. It opens the permalink to verify the author, text, and image. It then checks the reporting sheet for the same post and reads back the matching row.

## Files and recovery

Runs are saved under `campaign-runs/` in the working directory. The run's `selection.json` lists candidates and reasons for skipping them. The selected candidate directory contains `facebook.txt` (caption), `social.webp` (archive image), `social-upload.jpg` (upload copy), and `manifest.json` (publication and reporting state). Its `evidence/` directory holds reviews and verification records.

To resume an interrupted run, give Codex its original manifest path. If a submission timed out, Codex checks the Page for the post before retrying. If the post is already verified and only the spreadsheet update failed, ask it to complete the reporting step using that manifest.

The detailed operating instructions are in Chinese. [Skill entry point](SKILL.md) · [Copy and image guidelines](references/content.md) · [Publishing and recovery](references/publishing.md) · [Google Sheets reporting](references/reporting.md)

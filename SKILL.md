---
name: baoxin-social-publisher
description: 为宝信拉链 Baoxin / BSL Zipper 从 bslzipper.com 的 Regular Products 随机或指定选品，制作英文 Facebook 文案与四宫格图片，在 zippermanufacturers 主页发布并登记。适用于宝信产品推广、素材预演、指定批次续跑或已发布帖子的表格补录。
---

# 宝信拉链 Facebook 自动发布

固定产品库为 [Regular Products](https://www.bslzipper.com/regular-products/)，唯一发帖目标为 [BSL Zipper Manufacturer](https://www.facebook.com/zippermanufacturers/)，主页数字 ID 为 `61590636694953`。2026-12-01 已核对公开主页的 `userID` 与 `userVanity` 对应关系。live 执行时另外确认当前登录身份及创建帖子权限。

用户要求发布或直接要求执行本技能时，完成预检后发布一条 Facebook 帖子并登记。创建、修改、评审技能只处理技能本身。预演、草稿或 dry-run 只交付本地素材。定时调度另按用户指定周期设置。新发布请求创建新批次；明确续跑或补录时使用原批次。

## 从选品到交付

命令示例中的 `scripts/` 相对于技能目录。用绝对路径调用脚本，或在技能目录运行并显式传入项目的 `--output-root`。默认运行位置为调用方工作目录的 `campaign-runs/`。运行环境为 Python 3.9+ 和 Pillow，时区 Asia/Shanghai。

1. **确定模式。** live 先运行 `python3 scripts/scrape_product.py --init-only --mode live --output-root RUNS_ROOT` 保留原批次。指定产品时在这一步加 `--product-url URL`。按[发布与续跑](references/publishing.md)用已登录的 Chrome 核对主页、发布身份和权限，通过后运行 `python3 scripts/scrape_product.py --resume RUN_DIR`。若为 dry-run，直接运行 `python3 scripts/scrape_product.py --mode dry-run --output-root RUNS_ROOT`，可加同一指定产品参数。
2. **选品。** 脚本从官网产品卡片遍历完整分页，与页面标示总数核对，保存 `catalog.json` 和 `selection.json`。随机任务打乱去重后的产品池，最多检查十款。指定选品只审核目录中的该款。以后独立批次允许再次推广同款。使用返回的 `manifest` 定位当前候选目录。
3. **制作图文。** 按[拉链文案与图片](references/content.md)审核产品页、参数和主图，制作 `facebook.txt` 与同款拉链的四宫格图。执行图片优化和审核，随后运行 `python3 scripts/validate_campaign.py MANIFEST`。dry-run 再运行 `python3 scripts/validate_completion.py MANIFEST`，返回草稿和图片路径即完成。
4. **发布。** 按[发布与续跑](references/publishing.md)在固定主页预览，记录提交标记后点击发布一次，打开帖子核对作者、图文和永久链接。提交结果不明时先查原帖。
5. **登记。** 帖子核验成功后按[登记与补录](references/reporting.md)在原 social-auto-upload 表写入并回读一行。已发帖但登记中断时仅补表。以 `python3 scripts/validate_completion.py MANIFEST` 的结果区分完整成功、预演和未完成。
6. **中文交付。** 给出产品名称及来源、选品数量及跳过原因、Facebook 状态与真实帖链、登记状态与行号、运行目录和素材路径。遇到阻塞时列出已完成环节和继续所需的条件。

## 选品中断

- 标题与参数或主图确有矛盾、产品链接或主图已失效时，可在提交前更换随机候选。手工发现冲突后执行 `python3 scripts/scrape_product.py --retry-from MANIFEST --reason "具体字段与原文"`，沿用同一候选预算。指定产品被拒后如实报告原因。
- 网络、模板解析、身份、权限、图片生成等故障保留本批次。明确恢复选品时用 `--resume RUN_DIR`，已选候选会返回原 manifest。素材问题在原产品上修正。已标记提交的批次按发布记录恢复。若用户要求把预演改为正式发布，为同一款新建 live 批次并核对账号、复验素材。

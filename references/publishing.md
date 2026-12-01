# 在宝信 Facebook 主页发布与恢复

## 浏览器与账号

使用当前可用的 Chrome 浏览器插件，按工具实际文档初始化。检查直接的 `cua_repl` Chrome 入口或带 Chrome 浏览器客户端的 `node_repl` 入口。若使用后者，读取当前安装包的启动文档，连接 Chrome 扩展，再用其标签页 API 复用或打开固定主页。受控标签页列表为空时，可按该版本文档查看可认领标签或创建 Chrome 标签。一个入口不可用时检查其他已暴露的官方 Chrome 插件能力。通过已登录的 Chrome 页面完成身份核对、上传、提交与核验。

固定 URL 为 `https://www.facebook.com/zippermanufacturers/`，Page ID 为 `61590636694953`。核对地址、品牌显示名、可见的实际发布身份和创建帖子权限。在指定主页出现“切换到该主页”的操作时，可点一次并确认一次明确写有同一主页的提示，再核实身份。登录、验证码、MFA、权限不足或目标身份不清时，保存原批次与实况，根据当前工具文档处理用户接管。live 先将通过或阻塞的预检观察保存到批次的 `evidence/browser-check.json`，再开始选品。恢复先读已有请求、选品与提交历史。

## 提交与核验

1. 通过候选校验后，从目标主页打开编辑器。已有未明草稿时先核对归属，避免覆盖。粘贴完整 `facebook.txt` 并上传 `social-upload.jpg`。核对发布者、受众、文案、图片和最终预览。按当前 Meta 规则与实际界面如实处理 AI 披露，记录选项、选择和依据。清理图片元数据不能作为平台披露的依据。
2. 在候选目录保存预览截图和 `evidence/preflight.json`。填 `checked_at`（带时区 ISO 时间）、`page_id`（固定 ID 字符串）、`page_url`（上述固定 URL）、`observed_page_name`、`active_identity_verified`、`can_create_post`、`preview_verified`（实际布尔结论）、`copy_sha256`、`upload_sha256`、`screenshot`（本候选目录内的相对路径）。可附 AI 披露观察。提交前核对时间和文件哈希。
3. **紧邻最终点击前**运行 `python3 scripts/update_manifest.py MANIFEST --status pending --submission-started`。仅当命令成功才点击一次“发布”。该标记永久保留，截图与审核信息随提交记录归档。
4. 在目标主页时间线或已发布列表找到实际帖子，再打开帖子并核对发布者、文本和图片。记录真实永久链接，接受该主页账号名或数字 ID 下的 `/posts/…` 链接、带正确主页 ID 的 `permalink.php` 或 `story.php` 链接。分享跳转先在浏览器打开到原帖。只看见提交提示时，保留待核验状态。
5. 将实际核验截图及 `evidence/facebook-verification.json` 保存到候选目录。字段为 `checked_at`、`url`、`page_id`、`author_page_id`（均为真实匹配的字符串 ID）、`text_matches`、`image_matches`、`no_website_links`、`published_visible`（实际布尔结论）、`copy_sha256`、`social_sha256`（WebP 哈希）、`screenshot`（相对路径）、`verification_context`（核验位置、作者等观察）。首次成功时的核验时间也是补表采用的稳定时间。
6. 运行 `python3 scripts/update_manifest.py MANIFEST --status published --url '真实帖子链接'`，随后按登记规范补齐记录。保留 WebP、源文件和审核记录；帖子已核验后上传 JPEG 可清理。

## 中断后的处理

- 提交标记存在即视为有可能已发布。断线、超时可记录 `--status uncertain --error '实际原因'`。使用同一 manifest 核对该主页的已发布、排期和草稿，匹配时间、完整文案及图片。找到原帖就核验登记。
- 只有查清首轮未发布才可在原产品、原素材上重试一次。写入真实的 `evidence/reconciliation.json`，含 `page_id`、`verdict: not_published`、`checked_at`、`published_checked`、`scheduled_checked`、`drafts_checked`、`notes` 和 `screenshot`。保留每次检查各自的截图，重新预览并生成提交标记。证据不足则报告结果不明。
- 明确要求续跑时，已发布的批次直接进入登记。素材或校验中断继续使用其所在候选目录；选品或预检中断使用原 RUN_DIR 恢复。每次恢复都从已保存的状态继续。

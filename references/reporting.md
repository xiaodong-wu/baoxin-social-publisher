# 登记与补录

使用已授权的 Google Sheets 连接器并加载 `google-drive:google-sheets`。固定目标是 [social-auto-upload](https://docs.google.com/spreadsheets/d/18iLpJ7bpDbJzxYtg0vsSOQxOR2e0KBuMI9C7LK0MhAw/edit#gid=0) 的「工作表1」，sheetId 为 0。表头 A:E 依次为「域名」「发布时间」「发布的站内链接」「Facebook链接」「LinkedIn链接」。

1. 执行 `python3 scripts/report_sheet.py MANIFEST`。仅当该 live 批次的 Facebook 原帖已核验，脚本才生成 `evidence/google-sheet-plan.json`。五列依次填 `bslzipper.com`、首次原帖核验时间（北京时间 YYYY-MM-DD HH:mm:ss）、`不适用（仅社媒）`、已核验的 Facebook 永久链接、空单元格。补录沿用原时间。
2. 用 `get_spreadsheet_metadata` 核实表名、sheetId、页签名和当前网格行数；用 `get_spreadsheet_range` 按行分段读取 A:E，从第 1 行覆盖到当前网格末行，每次至多 10,000 行，使用按行、格式化值。核对表头并按 D 列的 Facebook 帖子去重。可用 `report_sheet.decision(plan, rows)` 比较，保持行序和空行，忽略跟踪参数及同一主页同一帖子 ID 的链接形式。若短链接或另一形式可能指向同帖，先打开核对。
3. 唯一已有记录的五个值匹配时直接回读。重复或内容冲突则记录阻塞。确认缺失后，按第 4、5 步的证据结构保存写前查询，包括元数据、所有分页回读和查询时间。写前清单命名为 `evidence/google-sheet-search.json`，省略 `row_number`，查询原始结果使用独立文件名。运行 `python3 scripts/report_sheet.py MANIFEST --begin-append`，只有成功取得本次写入标记的执行者可追加。按原表格式写入一行，优先用 `appendCells` 避免并发时覆盖他人的行。表头或目标不符时保留证据。
4. 追加或重用已有行后再次读取最新元数据和所有有界 A:E 段，确认该帖唯一及五个值一致。保存连接器实际返回、包含 `structuredContent` 的结果到 `evidence/google-sheet-metadata.json` 及 `evidence/google-sheet-readback-01.json` 等文件。网格发生变化时重新读取。
5. 保存 `evidence/google-sheet-verification.json`。从计划复制目标字段 `spreadsheet_id`、`spreadsheet_title`、`sheet_id`、`sheet_name`、`dedupe_key`；实际回读后填 `checked_at`（带时区）、`row_number`（真实行号）、`metadata_file`（相对路径）、`readback_files`（按起始行排序的回读相对路径数组）。
6. 运行 `python3 scripts/report_sheet.py MANIFEST --record reported` 并通过 `python3 scripts/validate_completion.py MANIFEST`，最终给出帖链和登记行号。

如果权限不足或写入结果不明，执行 `python3 scripts/report_sheet.py MANIFEST --record blocked --error '实际原因'` 或将状态设为 `uncertain`。保留已发帖状态和原始链接，再次获授权续跑时先搜索该帖再决定是否追加。成功补录仅改变登记状态。

若原执行停在 `writing`，先确认原写入操作已结束并查表。已存在即记录成功。确实缺失且原执行已结束时，先记录原写入结果，再重新查表申请写入标记。

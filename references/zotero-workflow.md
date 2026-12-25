# Zotero 直接导入与兼容路径

## 选择真实可用的写入通道

1. 已连接 Zotero 插件/MCP：先核对实际能力。仅支持检索/读取的工具不能代替创建条目与上传文件；调用真实存在的接口并逐项检查结果。
2. 本机 Python + 可写本地 Zotero API：使用本包 `zotero_import.py --mode local`。当前官方文档把本地写入和文件上传列为 Zotero 10+ 能力；脚本检查 `Zotero-Server-ID`，无该能力就报出兼容路径，不假定所有 Zotero 版本可写。
3. 云端/远程执行器：使用用户授权的 Web API；无法通过远程 127.0.0.1 触达用户桌面。不得公开转发 Zotero 本地端口。
4. 没有可写接口或用户偏好离线：运行 `lit_pipeline.py export`，产生 RIS+PDF 包，经用户本机 Zotero 文件导入。此路径是“可导入包已生成”，不是“已入库”。

## 本地 API

在 Zotero 设置→高级中允许此计算机上的其他应用通信。本包连接 `http://127.0.0.1:23119/api/`，本地个人文库 ID 默认 0。读取实例 ID，写请求携带该 ID，避免把其他数据库的版本/条目键混用。

```bash
python scripts/zotero_import.py --project /absolute/review-project --mode local --collection "Scoping review — 主题 — 日期"
```

首次写入由 Zotero 弹窗请求允许 “NWPU Literature Workflow”。这是客户端必需的本地授权，助手不能替用户绕过。批量任务若用户希望减少弹窗，可自行选择 Always Allow；若选择一次允许，后续请求可能再次弹窗。密钥只存在进程内存；用户已配置的 `ZOTERO_LOCAL_API_KEY` 也可读取，不回显、不保存到项目。

没有 Server-ID、本地接口只读、关闭或不可达时，保留已下载文献。不要编辑 Zotero SQLite 绕开接口。

## Web API

由用户在自己的环境设置 `ZOTERO_API_KEY` 和 `ZOTERO_USER_ID`；密钥须对目标库有文献写入和文件访问权限。不要让用户把密钥贴入聊天或提交到包。

```bash
python scripts/zotero_import.py --project /absolute/review-project --mode web --collection "Scoping review — 主题 — 日期"
python scripts/zotero_import.py --project /absolute/review-project --mode web --library-type groups --library-id 123456 --collection "Project review"
```

第二行 ID 为示例，必须替换成用户确认的群组 ID；没有群组目标就用个人库，不猜其他库。

Web 模式会把论文元数据与 PDF 上传到目标 Zotero 文库。该操作须属于用户请求“导入 Zotero”的授权范围；如果用户明确只允许离线、本地保存，则不能自动改用云端。

脚本创建父条目，再创建 `imported_file` 子附件，取得上传授权→发送 PDF 字节→注册上传→读取条目 MD5 校验。标题、作者等书目信息不会被错误作为顶级附件取代。遇 413 存储额度不足，报告“条目可能已创建、附件未完成”，解决空间后续跑。Web API 上传使用 Zotero 文件存储，不替代用户的 WebDAV 上传流程。

## 集合、去重与幂等

- 首次创建一个独立项目集合；续跑使用 `zotero-state.json` 的集合键，不按显示名盲目另建。
- 按 DOI 精确匹配既有条目；无 DOI 时保守比较规范化题名、年份和第一作者。匹配不唯一则列为待人工处理，不随意合并。
- 复用旧条目时只追加新项目集合，保留原集合、标签与元数据；不要自动删旧条目或覆盖旧笔记。
- 对新条目添加 `nwpu:record_id`、`s:inbox` 等阶段标签及 `a:institutional/open/preprint/abstract-only` 获取标签。
- 上传前比较既有 PDF 的 MD5，相同附件复用；不同文件不会覆盖现有附件。状态记录在网络写入前保存计划键，进程中断后可定位已成功的父条目/附件。
- 同项目续跑须保持 mode、文库和 collection 一致；不把 Web API 状态与本地 API 状态混用。
- 多次手动导入相同 RIS 不具备脚本幂等性，可能制造重复。人工导入前核对是否已导入。

需要细分阶段时在项目集合下创建 `00_Inbox / 01_Screening / 02_Fulltext / 03_Included / 04_Excluded / 05_Background`，由助手通过真实工具按筛选台账维护；当前导入脚本只创建一个项目集合，不自动同步筛选 CSV。集合表达阶段，标签表达属性。Zotero 允许多集合归属，不能把集合数量当互斥筛选人数。

## 离线兼容包

```bash
python scripts/lit_pipeline.py export --project /absolute/review-project
```

得到 `zotero-import/references.ris` 和 `zotero-import/files/*.pdf`。在同一台电脑上保留相对结构，使用 Zotero 的文件导入选中 RIS，按界面选项复制附件到存储并放入新集合。RIS 的 L1 关联每个本地 PDF；普通 RIS 不一定自带附件，必须连同 files/ 交付。

不要把 PDF 一股脑拖进集合并期待自动与已有条目正确配对。不能匹配时先人工核对 DOI/题名/作者，再作为指定父条目的存储附件添加。

## 成功判据

检查项目记录数、Zotero 父条目键、附件 parentItem、文件哈希、失败记录；抽查 PDF 实际打开且确属该论文。直接导入脚本报告 `complete` 可能包含只有元数据的条目，因此必须同时报告 `verified_pdfs` 和缺全文数量。

`--dry-run` 只显示本地计划，不连接 Zotero，不核验登录/版本，也不写入。不能用 dry-run 成功宣称真实入库测试通过。

不要求所有期刊文献都有 DOI，不凭缺 DOI 判成坏数据。完整备份按 Zotero 官方备份流程处理；“导出文库”不是数据库完整备份，不自动声称可整体回滚。

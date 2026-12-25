# 批处理操作与数据约定

## 快速执行

从 skill 安装目录运行命令；路径有空格就加引号。`--project` 使用项目的绝对路径，Windows 可用 `D:/Research/review-topic`。不在脚本里写死 WorkBuddy、Claude、Codex 安装目录。

默认校园模式的新检索必须先按主文件完成 WebVPN → 学校图书馆 → Scopus/WoS 的登录和就绪闸门；用户明确指定的单库、校园直连或纯开放模式遵从主文件例外。下面从已取得的导出开始，不会登录或替代数据库检索；已有 RIS/PDF 可直接处理。全文先经学校路线在出版商页面下载，再用 `attach` 绑定。

```bash
python scripts/lit_pipeline.py prepare /absolute/exports/scopus.ris /absolute/exports/wos.ris --project /absolute/review-project
python scripts/lit_pipeline.py download --project /absolute/review-project --delay 3
python scripts/zotero_import.py --project /absolute/review-project --mode local --collection "Review — topic — date"
python scripts/lit_pipeline.py corpus --project /absolute/review-project
python scripts/lit_pipeline.py audit --project /absolute/review-project
```

这些步骤由执行 skill 的助手按用户目标连续调用，用户无需逐条复制。`download` 默认仅处理允许直链下载的 institutional 候选；其余留在浏览器队列。`resolve` 是学校全文核验后的按篇 OA 补取工具，不是启动步骤。没有可写 Zotero 接口时执行 `export` 并说明仍待客户端导入。只请求检索时不要强行运行后续步骤。

Python 标准库覆盖导入、下载和 Zotero API；全文抽取需要 `python -m pip install pypdf`。在宿主允许的环境安装依赖。没有安装权限时保留 PDF 和其他已完成结果，说明全文抽取未运行。

## 检索结果格式

RIS 必须是 UTF-8，每条以 `TY  -` 开始、`ER  -` 结束。保留原文件。支持题名 TI/T1、DOI DO、作者 AU/A1、年份 PY/Y1、期刊 JF/JO/T2、卷 VL、期 IS、页 SP/EP、摘要 AB/N2、URL UR、关键词 KW、附件 L1 等字段。

脚本是常用字段规范化器，不是所有 RIS 方言的完整转换器；遇 BibTeX、非 UTF-8 或特殊字段需求，先用 Zotero/源库正规导出转换，不能丢字段后声称完整保留。

JSON 是记录数组，或带 `records` 数组的对象。参见 `assets/records.example.json`。字段：

| 字段 | 说明 |
|---|---|
| `title` | 必须是真实题名 |
| `doi` / `pmid` | 如有则记录；缺失可以为空，不凭空补齐 |
| `authors` | 作者数组，推荐 `{"firstName":"…","lastName":"…"}`，机构作者用 `{"name":"…"}`；字符串可为“姓, 名” |
| `year` / `date` | 年份或已核实的日期 |
| `item_type` | Zotero 类型，默认 journalArticle；支持 conferencePaper/book/bookSection/thesis/report 等 |
| `journal,volume,issue,pages,abstract,url,tags` | 已取得的书目信息；复杂元数据仍保留原始导出供定稿核对 |
| `source,source_id` | 检索数据库/导出标识与来源记录号 |
| `pdf_candidates` | PDF 候选数组，见下表 |

| 候选字段 | 说明 |
|---|---|
| `url` | 真实获取的 PDF URL；不能填示例域、猜测链接或 DOI 落地页 |
| `route` | institutional/open/preprint/unknown |
| `method` | direct 或 browser；缺省 direct，但仍需 allowed |
| `allowed` | 只有访问权和该来源允许的获取方式已明确时设 true；未知 false |
| `source,license,version` | 链接来源、许可和文献版本，如能核实则填写 |

`prepare` 不执行任何 URL，不读取输入中的本地 PDF 路径，避免导入外部状态；下载文件以稳定 record_id 命名。处理重复 RIS 时以文件 SHA-256 跳过同一导出，保留跨库来源。

## 下载与续跑

先从校园入口在出版商取得全文；登录失效先补登录，不能把它记成无订阅。`resolve` 只按选定既有记录的 DOI 查询 Unpaywall，不进行新主题检索。仅在校园全文已核验但无订阅/无可取版本，或用户明确指定 OA 路线时执行；`--records` 必须逐一列出符合条件的真实记录 ID，`--oa-reason` 写实际依据，脚本不能代替该判断。

用环境变量 `UNPAYWALL_EMAIL` 提供联系邮箱，不写进包。保留作者稿/预印本/出版稿版本差异，不把 OA 作者稿冒充正式版全文。以下 ID 和说明只是语法示例，不可当成真实核验记录：

```bash
python scripts/lit_pipeline.py resolve --project /absolute/review-project --records R0123456789abcdef --oa-reason "已在学校授权出版商页面确认该篇无订阅，补查合法 OA"
python scripts/lit_pipeline.py download --project /absolute/review-project --oa-records R0123456789abcdef --oa-reason "该篇学校全文路线已核验无订阅，补取 OA" --delay 3
```

默认下载不访问 open/preprint 候选；只有 `--oa-records` 明确选中的记录且提供非空 `--oa-reason` 才允许补取，仍优先尝试可用 institutional 直链。不会因网页错误、校园登录未完成或元数据里带 OA 链接就自动切换。旧版无参数的 `resolve` 用法需改为上述按篇选择；普通 `download` 命令仍可续跑机构候选。

`download` 每次请求后默认等 3 秒，可增加但最低 1 秒，逐篇串行，无线程轰炸。遵守站点更严格的限额。单文件上限默认 100 MiB，可用 `--max-mb` 调整。脚本只访问公开 http/https 地址，不绕代理登录、不访问私有网段；校园内网下载改用获授权浏览器。

- 401/403/429：本次运行暂停该域名的后续请求，输出失败项。429 后由助手按 Retry-After 或站点要求等候，不立即自动重跑。
- HTML/登录页/截断文件：不记下载成功；检查 PDF 头、结尾、长度及 SHA-256。结构检查不等于正文身份验证。
- 重跑：保留同一项目的 manifest；完整且哈希相同的 PDF 跳过，失败文件重新下载。半成品 `.part` 不作为成功结果；不支持字节级 Range 续传。
- 不确定归属：检查 PDF 标题、作者、DOI、版本再匹配；无法确认的保持未核验。

浏览器下载后绑定：

```bash
python scripts/lit_pipeline.py attach --project /absolute/review-project --record R0123456789abcdef --pdf /absolute/downloads/paper.pdf --access institutional --identity-verified
```

`R0123456789abcdef` 只是语法示例，必须使用 manifest 真实 ID。批量处理官方 ZIP 时先安全解压，再逐篇完成 DOI/题名/作者匹配；不可把 ZIP 顺序当文献顺序。无权下载记 `no-entitlement`，候选处保留原因，不设 allowed。

## 项目文件

| 路径 | 用途 |
|---|---|
| `manifest.json` | 文献主表、来源、下载状态、哈希；不要手工更改 id |
| `state/access.json` | 当前项目/浏览器会话的校园入口、库能力和观察记录；不是自动登录结果 |
| `search_log.csv` | 逐数据库检索日志，助手补填真实值 |
| `screening.csv` | 逐记录纳排，助手填写，不能由下载状态推断纳入 |
| `browser_queue.csv` | 待浏览器处理项；下载命令刷新 |
| `pdfs/` | 本项目实际下载的文件 |
| `corpus/index.json` 与 `corpus/R….json` | 提取状态与每页文本；抽取失败/OCR 需求显式保留 |
| `evidence_matrix.csv` | 助手根据全文填写；不是自动猜出的结果 |
| `claim_citation_map.csv` / `citation_audit.json` | 逐论断核验与记录完整性检查 |
| `zotero-state.json` / `zotero-report.json` | 父条目与附件键、入库进度、核对数量 |
| `zotero-import/` | 兼容导入包，包含 RIS 和 files/ 相对附件 |
| `protocol.md,review.md,resume.md` | 助手按任务生成的协议、草稿与续跑说明 |

核心脚本会创建 CSV 表头，内容由助手按证据填写。未填写的模板不算完成分析。数据目录可能含论文版权内容、临时签名链接及个人元数据，不随 skill 更新包发布。

同一项目只运行一个修改脚本。`.pipeline.lock` 防止并发；若异常留下锁，先确认原进程已结束再移除。不得边下载边修改同一 manifest。出现部分失败时脚本返回 2；这是待处理结果，不代表零成果。`audit` 返回 2 代表存在未核验项。

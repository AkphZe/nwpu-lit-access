---
name: nwpu-lit-access
description: 西北工业大学校园订阅优先的文献检索、全文下载、Zotero 入库和综述技能。新检索默认先打开学校 WebVPN，由用户登录，再从学校图书馆进入 Scopus 与 Web of Science，逐库确认机构检索和导出就绪后才开始检索；未就绪不得自动改用开放数据库。适用于文献检索与下载、scoping/systematic review、Meta 分析规划、related work、全文分析及引用核验；已有 RIS/PDF 可直接接续处理，无需重新登录。
---

# NPU 校园订阅优先文献工作流

把检索、获取、整理、分析、写作和核验作为同一任务连续执行。使用本包脚本和参考文件，不把工作转交给另一项 skill，不要求用户自行拼接多个技能。默认中文；论文语言、主题和目标期刊遵从用户要求。

## 首要流程：先校园登录，后正式检索

凡涉及**新主题检索或新增文献**，默认顺序固定为：**学校 WebVPN → 用户完成登录 → 学校图书馆数据库导航 → Scopus 与 Web of Science → 必要的机构登录 → 逐库确认就绪 → 正式检索/导出 → 学校订阅全文下载**。用户无需每次重申学校优先；未点名数据库也默认先准备 Scopus 和 WoS。

- **先行动**：发现能交接给用户的浏览器，实际打开 `https://webvpn.nwpu.edu.cn`；遇登录页才交给用户。仅贴链接不等于已打开。浏览器不可用就说明能力缺口，不能以此改搜开放库。
- **等待真实登录**：按宿主认证/接管规则让用户本人完成密码、验证码和二次认证；用户说“登录好了”后仍检查当前页面。已登录则直接验收，不强制退出重登。
- **从学校入口进入**：在同一浏览器/profile 中，从当前 WebVPN 导航进入学校图书馆，再点击当次页面提供的 Scopus/WoS 链接；保留入口标签页。库内若有必需认证，再交给用户。不要把可选个人账户登录当成必需机构认证。
- **就绪是前置条件**：WebVPN、图书馆导航和本次必需数据库均有当前浏览器证据后才能放行。为验收可执行最小功能试查/导出；正式主题检索、系统收集和计数必须等闸门通过。
- **默认库受阻就处理入口**：不能仅因慢、登录、Preview、超时、没有浏览器工具或脚本报错，就改用 OpenAlex、Semantic Scholar、Crossref、PubMed 等代替。只有用户明确同意本次替代范围才改；既有明确授权可复用，不重复询问。
- **例外按任务适用**：用户明确只用某库时仅准备该库；用户明确选择校园网/EasyConnect 或纯开放检索时遵从并记明。仅处理已有 RIS/PDF、固定语料分析或文字润色时不强行登录；需要新增检索时恢复本流程。EasyConnect 是按需替代通道，不是 WebVPN 之前的必做步骤。

先读 [校园访问与就绪判定](references/access-map.md) 再执行登录；其他参考文件不得降低上述入口优先级。

## 执行原则

1. 按用户请求的终点工作。仅检索就交付检索结果；请求“检索并写综述/导入 Zotero”时，连续执行对应流程。已有 RIS/PDF 时直接接续，不重做检索。
2. 从当前材料确定主题、年份、纳排标准和输出类型；新检索未指定库时采用 Scopus + WoS，不因范围尚未细化推迟打开 WebVPN。把合理假设写入 `protocol.md`；只有缺失会改变范围时才提问，不逐阶段重复求确认。
3. 按需读取参考文件，不默认启动多代理、生成图片、全文精读全部命中或安装多个工具。用户额度紧张时优先完成可复用的交付和检查点。
4. 登录密码、验证码、API 密钥不写入 skill、日志或交付包。校园登录交给用户本人或宿主明确允许的认证流程；只在实际缺登录、权限或接口授权时暂停相关动作。
5. 浏览器必须能访问用户实际登录的 profile。云端浏览器、远程执行器与本机 Edge/Zotero 不是同一环境。发现工具后按真实能力调用，不假定存在 `browsers_list` 等固定工具名。
6. HTTP 200、PDF 图标、文章 URL、检索框或校名都不是逐篇全文权限证明。搜索访问与 PDF 获取分开记录；最终以实际检索/导出可用及 PDF 正文可读为准。
7. 可以批量处理授权范围内的文献：先从学校入口进入出版商，使用实际可用的官方批量下载或 Zotero Connector；直链脚本串行限速。登录失效时恢复校园会话。遇 401/403/429、验证码或登录 HTML 就记录并暂停对应来源，不绕过付费墙、不复制浏览器 cookie、不伪造签名。
8. 默认校园数据库与用户点名的库都受禁止静默替代规则保护。开放元数据补全、既有 DOI 的合法 OA 全文补取是辅助步骤，不能抢在校园入口之前，也不能替换主题检索。先尝试学校订阅全文，再按文献记录补取原因；登录受阻不等于无订阅。保留检索来源与全文来源，改变检索范围必须有明确用户授权。
9. 一篇文献一个稳定 `record_id`；记录全文路径、校验和、版本、获取路线。下载成功、PDF 身份确认、元数据核验、论断支持核验是四件独立的事。
10. 不臆造文献、DOI、页码、统计数、全文内容或工具执行结果。扫描件未 OCR、仅有摘要、下载失败、入库失败都如实标识。
11. 系统综述先建立研究问题—纳排—数据字段—综合—稿件章节的对应，再写正文。将范文中的实际做法、写作归纳和本技能新增改进分开，不把范文的数据库、评分工具、统计模型或结论强度当成通用要求。
12. 按阶段如实记录独立筛选、提取、数值复核与仲裁的实际人员/模型角色。注册、作者联系、模型运行和数据公开均须有真实记录；准备联系作者的草稿不授权发送消息。

## 内置资源

| 任务 | 读取或运行 |
|---|---|
| 校园访问、登录与故障 | [access-map.md](references/access-map.md)，`scripts/access_state.py`，`scripts/probe_access.py` |
| RIS/JSON、批量下载、续跑、全文入库 | [operations.md](references/operations.md)，`scripts/lit_pipeline.py` |
| 直接导入 Zotero、关联 PDF、旧版兼容 | [zotero-workflow.md](references/zotero-workflow.md)，`scripts/zotero_import.py` |
| 筛选、证据综合、综述、引用核验 | [review-workflow.md](references/review-workflow.md)，[paper-note.md](assets/paper-note.md) |
| 系统/范围综述的操作流程与阶段检查 | [systematic-review-sop.md](references/systematic-review-sop.md) |
| 研究问题到引言、结果、讨论的写作组织 | [manuscript-blueprint.md](references/manuscript-blueprint.md) |
| 是否做 Meta 分析、数值转换、依赖与模拟数据边界 | [quantitative-synthesis.md](references/quantitative-synthesis.md) |
| 协议、代码本和审计台账的按需模板 | [review-plan.md](assets/review-plan.md)，[review-ledgers.md](assets/review-ledgers.md) |
| 稿件主线、段落和图表规划模板 | [manuscript-plan.md](assets/manuscript-plan.md) |
| 范文学习的具体出处、迁移判断与未复现项 | [exemplar-method-map.md](references/exemplar-method-map.md) |
| 上游来源、改编范围、许可证 | [sources.md](references/sources.md)，[upstream-license.txt](references/upstream-license.txt) |

## 1. 完成校园预热与访问闸门

把项目数据放入独立目录，使用绝对 `--project` 路径；不要写进安装的 skill。脚本需要 Python 3.10+；只有全文提取需要 `pypdf`。没有 Python 时可用浏览器执行检索与官方导出，但不得声称脚本或直接入库已完成。

按首要流程先验证 WebVPN，再验证图书馆导航，最后逐库验证。默认必需库为 Scopus + WebOfScience；用户明确只要 Scopus 时可缩为一个库，不要求把所有出版商预先登录。全文下载阶段再验证具体出版商及具体文章。不能因为某库失败而自行缩小 `--require`。

每次新浏览器会话使用新的非敏感 `--session` 标签，包含环境、profile 和本次序号（如 `edge-local-run1`）；不要记录 cookie、SID 或签名 URL。换 profile/执行器/网络通道、观察到登录失效时立即更新或作废状态。恢复同一项目时先检查当前页面，不能仅凭十二小时内的旧记录宣称已就绪。`ok` 只是对真实观察的记账，不会登录，也不自动检测页面。

以下命令从本 skill 目录执行，把 `/absolute/review-project` 替换为真实项目路径：

```bash
python scripts/access_state.py --project /absolute/review-project --session edge-local-run1 set WebVPN ok --capability connection --route webvpn --note "当前浏览器显示登录后的学校资源导航"
python scripts/access_state.py --project /absolute/review-project --session edge-local-run1 set Library ok --capability navigation --route webvpn --note "从 WebVPN 打开的学校图书馆导航可见 Scopus 与 WoS 当前入口"
python scripts/access_state.py --project /absolute/review-project --session edge-local-run1 set Scopus ok --capability search export --route library-redirect --note "经图书馆进入完整检索界面，最小试查与导出成功，无 Preview 限制"
python scripts/access_state.py --project /absolute/review-project --session edge-local-run1 set WebOfScience ok --capability search export --route webvpn --note "经图书馆入口进入所需合集，最小试查与导出成功"
python scripts/probe_access.py --project /absolute/review-project --session edge-local-run1
```

以上 `ok` 命令是验收后的写法示例，必须逐项实际观察后才运行，不可整段盲跑。探针默认检查 WebVPN → Library → Scopus/WoS 的同会话、时序和能力记录。退出码 0=已记录就绪，3=需核验，2=已观察受阻；2/3 均不得进入正式检索。`--http` 仅诊断裸请求可达性，不能改变闸门结果。旧版缺少通道或导出证据的记录需重新核验。

就绪后仅列出本次实际验收的入口和库，再宣布开始检索；默认双库模式可简报“WebVPN、学校图书馆、Scopus、WoS 已确认就绪，开始检索”。单库或公开例外不得照搬此句。未就绪时指出具体停在哪页、需要的登录动作及恢复点；不要声称浏览器验证已经做过。通道例外和命令详见 [access-map.md](references/access-map.md)。

## 2. 检索、导出与去重

新检索先通过第 1 步。默认先在 Scopus、WoS 执行；按学科需要增加经学校入口进入的 Ei、IEEE、CNKI 等，记录所需能力。补充公开库应服务于明确的补充目标，不得拿其结果冒充已搜过 Scopus/WoS。

按研究问题先做概念/同义词表，再转换为各平台字段与语法；检查小样本相关性及已知相关文献的召回。逐库记录数据库、平台、日期、完整检索式、过滤、命中数、实际导出条数、通道和覆盖限制。保留原始 RIS、查询版本及最终计数归属；试查和更新查询不重复相加。未完成导出的命中不能冒充已筛选记录。

```bash
python scripts/lit_pipeline.py prepare exports/scopus.ris exports/wos.ris --project /absolute/review-project
```

支持 UTF-8 RIS 和规范 JSON（见 [示例](assets/records.example.json)）。按 DOI、PMID 或严格标题+年份+第一作者去重，保留每个来源。不同 DOI 的会议版、预印本、期刊版不自动合并，人工标明版本关系。疑似重复人工核查。

## 3. 批量获取 PDF

对本次请求范围内的候选文献建立 `manifest.json`。从数据库、出版商、机构仓储或已授权的服务获取 PDF 链接；不得把 DOI 落地页当成 PDF，也不凭 URL 模板猜签名。

1. **学校订阅全文优先**：从 Scopus/WoS 的全文链接、学校链接解析服务或图书馆当前出版商入口进入 ScienceDirect、IEEE、Springer 等。登录失效就恢复会话；逐篇确认实际返回 PDF。使用真实存在的批量下载功能或 Connector，映射到 `record_id`，不凭下载顺序配对。索引检索权限不等于每篇出版商全文权限。
2. **授权直链**：仅当候选 `allowed=true` 且 `method=direct` 才自动下载；浏览器 cookie 链接标记 `method=browser`。默认 `download` 只尝试 institutional 候选，将其他条目留在浏览器队列。`allowed` 表示来源允许此方式，不是“看见 PDF 按钮”。
3. **开放全文补取**：对已从主库取得且校园全文路线已核验的文献，若确无订阅/没有可取版本，可按既有 DOI 查合法 OA；用户明确要求的 OA 路线也可执行。先在清单记录具体原因，只对符合条件的记录使用 `resolve --records ... --oa-reason ...`。没有 Unpaywall 邮箱不索取账号密码，保留待取项。开放补取不能解决未完成的校园登录，也不能成为新的默认检索库。

```bash
python scripts/lit_pipeline.py download --project /absolute/review-project --delay 3
```

自动产生 `pdfs/`、文件哈希和 `browser_queue.csv`，HTML 登录页不会被当成 PDF。默认跳过已验证的完整文件，失败后可运行同一命令续跑；不支持按字节断点续传。官方浏览器已下载的文件用 `attach` 加入清单，确认标题、作者/DOI 后才加 `--identity-verified`。

## 4. 导入 Zotero

用户要求“导入”即授权在指定文库新增项目集合、文献和附件，不再为每篇重复确认。先发现已连接的 Zotero 工具；只有其确实支持创建父条目和上传本地附件时才采用。否则使用本包脚本。

在用户本机且 Zotero 提供可写本地 API 时：

```bash
python scripts/zotero_import.py --project /absolute/review-project --mode local --collection "Scoping review — 主题 — 日期"
```

远程环境使用用户已授权的 Web API（密钥仅从环境变量读），或生成带附件相对路径的导入包；详见 Zotero 参考文件。不可把远程 `localhost` 当成用户电脑。不可悄悄切换文库或把只读 API 当写接口。

```bash
python scripts/zotero_import.py --project /absolute/review-project --mode web --collection "Scoping review — 主题 — 日期"
python scripts/lit_pipeline.py export --project /absolute/review-project
```

以父条目键明确关联 PDF，上传后比对哈希，保留 `zotero-state.json` 以续跑。导入文件生成不等于入库成功；只有逐项 API 结果或实际客户端核对通过才能报告“已导入”。

## 5. 全文分析与综述写作

```bash
python scripts/lit_pipeline.py corpus --project /absolute/review-project
```

读取 `corpus/index.json`，再按需读取带物理页码的全文。对一般相关工作按重要性分层阅读；对正式系统综述，所有进入全文资格评估和正式纳入的报告都须按协议完成相应阅读、提取与评价，不能只精读“核心”文献后把其余条目标为完成。全文未取回或无法判读单列。

始终使用 [review-workflow.md](references/review-workflow.md) 进行证据综合和引用核验，按任务增读：

1. **系统/范围综述**：读取 [操作流程](references/systematic-review-sop.md)，按需使用 [协议模板](assets/review-plan.md) 和 [台账规范](assets/review-ledgers.md)。把检索记录、报告与独立研究分开；保留初始筛选、共识、全文未取回、定量排除及原因，核对 PRISMA 数量。
2. **数据提取与评价**：先制定代码本，区分研究层信息与结局长表，记录原统计量、单位、样本、来源和转换。质量/偏倚工具随设计与目的选择；不以通用总分代替偏倚或证据确定性。
3. **效果综合/Meta 分析**：读取 [定量综合条件](references/quantitative-synthesis.md)。先核对比较问题、结局可比性和依赖结构；现有脚本只支持文献工作流，不自动执行 Meta 分析。模拟数据不冒充真实个体数据，前后变化不直接证明组间优效。
4. **成稿或方法/讨论改写**：读取 [写作框架](references/manuscript-blueprint.md)，按 [稿件规划模板](assets/manuscript-plan.md) 先做 RQ—章节—图表—论断映射，再写连贯段落。正文解释发现，附录保留可复核细节；结论强度由当前证据决定。
5. **学习/核对范文**：读取 [来源映射](references/exemplar-method-map.md)，区分正文报告、附件观察、写作归纳与新增改进。它记录来源但不替代新课题的研究证据。

原 `screening.csv` 保留最终决策摘要，`evidence_matrix.csv` 保留综合摘要；新增明细按稳定 ID 关联，不覆盖旧状态。按主题、机制、证据冲突和边界综合，区分真实空白与场景变化。仅润色时不要把未执行的规范流程写成已完成。

不强制英式英语、AJG 数据库、插图、多代理或统计模型；按用户学科、目标期刊、证据和预算取舍。

## 6. 引用核验与交付

先冻结稿件版本、提取所有需证据支撑的论断，再独立核验文献身份、出版状态、证据页码与结论强度；数值、单位、分母、符号及表图单独核查。固定语料模式不得引入外部材料替它补证。

把人工/模型逐源核验写入 `claim_citation_map.csv`，使用 `audit` 检查记录是否齐全；这个脚本不替代阅读，也不自动证明论断正确。

```bash
python scripts/lit_pipeline.py audit --project /absolute/review-project
```

交付用户要求的结果，并报告实际检索/导出/去重数量、下载成功及未获取数量、Zotero 父条目与可读 PDF 数、引用尚待修正项。正式综述另核对摘要、正文、流程图和附录的报告数/研究数/参与者数/观察值数，提供协议修订、数值来源和分析运行状态。`audit` 不会自动审计全部 PRISMA 或统计方法，应按操作流程完成人工复核。没有读过或执行过的步骤不得标成完成。

若中断，将下一步、已完成文件、失败原因写入 `resume.md`；继续时先读项目清单和状态，不重复检索或重复导入。

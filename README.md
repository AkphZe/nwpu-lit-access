# nwpu-lit-access — 西北工业大学校园订阅优先文献工作流 Skill

> 一套面向 AI Agent（WorkBuddy / Antigravity / Codex / Claude Code 等）的端到端学术文献检索、全文获取、Zotero 入库、系统综述写作与引用核验技能包。

![Version](https://img.shields.io/badge/version-3.0-blue)
![Python](https://img.shields.io/badge/python-3.10%2B-green)
![Dependencies](https://img.shields.io/badge/core%20deps-stdlib%20only-brightgreen)
![License](https://img.shields.io/badge/license-MIT-orange)

> **开源整合与署名声明（Upstream Attribution）**：本仓库是面向西北工业大学校园订阅文献场景的端到端工作流整合技能包。其中**文献分层阅读、跨论文综合、Related Work 写作与两阶段引用/数值核验规则**选择性整合与中文改编自开源项目 [**Ryan (Yue) Guan / literature-review-master**](https://github.com/ryanyguan/literature-review-master)（MIT License，基准提交 `2805a512384fd7895ed4911d73464a9ff3a97020`），并非原创替代，亦不包含上游仓库的完整镜像、AJG 期刊数据库或多代理配置。完整原创/改编边界与上游许可证见文末[「开源来源、改编范围与版权声明」](#开源来源改编范围与版权声明)、[references/sources.md](references/sources.md) 与 [references/upstream-license.txt](references/upstream-license.txt)。

---

## 为什么做这个 Skill？（场景痛点对比）

让通用 AI Agent 帮研究生/科研人员查学校订阅数据库、下 PDF、写综述时，最常踩 5 个坑：

| 痛点场景 | 不用 Skill（直接对话） | 使用 `nwpu-lit-access` v3.0 |
|---|---|---|
| **订阅库遇阻偷懒降级** | Scopus / WoS 要登录或报错时，AI 悄悄改搜 OpenAlex / PubMed 顶替，把开放库命中数写成领域总量 | **因果链访问闸门**：固定走 `WebVPN → 图书馆 → Scopus/WoS`，脚本退出码拦截未就绪状态；禁止静默降级，例外须记录明确授权 |
| **登录安全与环境隔离** | 容易把密码、Cookie、学号或本机路径混进记录；误把无登录态的云端浏览器当本机浏览器 | **人机接管边界**：绝不代填凭据，撞登录页交还用户本人；`--project` 与 `--session` 双重隔离，项目数据永不写进 Skill 目录 |
| **批量下载与去重易翻车** | 几十篇文献手动对账，断网重头来；把登录页 HTML 误当 PDF；ZIP 批量下载错位配对 | **标准库状态机脚本**：全局稳定 `record_id` 贯穿全链路；校验 `%PDF-` / `%%EOF` + SHA-256；支持断点续跑与 `browser_queue.csv` |
| **Zotero 导入污染旧库** | 直接导入易混进已有收藏夹、制造重复条目，或误用 Zotero 集合数代替 PRISMA 筛选计数 | **三通道幂等入库**：优先本机 Zotero Local API（校验 `Zotero-Server-ID`），支持 Web API 与离线 `RIS + files/` 包，绝不直接改 `zotero.sqlite` |
| **综述写作散乱与引用幻觉** | 堆砌单篇摘要、混淆报告数与研究数、统计量混填、凭摘要编造正文细节或页码 | **SOP + 蓝图 + 模板 + 两阶段审计**：内置系统综述 SOP、写作蓝图、定量综合红线、4 套结构化填空模板及 `claim_citation_map.csv` 核验门 |

---

## 使用结果实例库（Showcase）

想直接看这套 Skill 真实跑出来的最终交付长什么样？请进入 [**`examples/` 使用结果实例库**](examples/README.md)：

| 实例名称 | 检索与筛选规模 | 核心产物特性 | 预览入口 |
|---|---|---|---|
| **EEG 控制机械手｜PRISMA-ScR 范围综述交互式看板与文献库** | 跨 Scopus / WoS / IEEE / PubMed / CNKI 五库检出 **17,406** 条 → 二次精确去重 **7,730** 篇 → **241 篇** Tier 1 核心纳入（含 77 篇实体人因实证）+ **460 篇**次级/待核实；缺失题名自动补全 **124/125**，基准文献 **3/3** 召回 | 纯离线单文件交互看板：含 PRISMA-ScR 流程图与统计、操作全链路 5 环节痛点地图、7 大候选课题、81 篇核心精读提取与 705 篇全量检索库 | [🌐 在线交互预览](https://akphze.github.io/nwpu-lit-access/examples/eeg-hand-prisma-review/) · [📄 样例说明](examples/README.md) · [💾 单文件下载](examples/eeg-hand-prisma-review/index.html) |

> **提示**：由于 GitHub 默认将 `.html` 渲染为源码视图，建议直接点击上方**「在线交互预览」**体验完整交互界面，或下载 `index.html` 后双击浏览器离线打开。

**真实项目运行目录产出示例（外部 `--project` 目录按阶段自动归档，`00`→`07` 全流程可追溯）：**

<p align="left">
  <img src="examples/eeg-hand-prisma-review/project-structure.png" alt="EEG机械手项目5大数据库检索与PRISMA综述产出目录结构" width="300" />
</p>

---

## 端到端工作流

```mermaid
flowchart LR
    A["1. 校园登录与访问闸门\nWebVPN → 图书馆 → Scopus/WoS\naccess_state.py + probe_access.py"] --> B["2. 检索、导出与去重\n概念表 → 平台检索式 → RIS/JSON\nlit_pipeline.py prepare"]
    B --> C["3. 学校订阅全文优先获取\n机构下载 / 授权直链 / 按篇有理补 OA\nlit_pipeline.py download & attach"]
    C --> D["4. Zotero 幂等入库\nLocal API / Web API / 离线 RIS 包\nzotero_import.py"]
    D --> E["5. 分层阅读与证据综合\n全文抽页码 + SOP + 写作蓝图 + 模板\nlit_pipeline.py corpus"]
    E --> F["6. 两阶段引用核验与交付\n论断提取 → 逐源核验 → 完整性审计\nlit_pipeline.py audit"]
```

---

## 快速安装与上手

### 1. 环境准备
- **Python 3.10+**：检索去重、访问闸门、下载续跑、Zotero 导入与引用审计全部基于 **Python 标准库**（零第三方依赖）。
- **可选依赖 `pypdf`**：仅在需要执行 `lit_pipeline.py corpus` 抽取 PDF 逐页正文时安装：
  ```bash
  python -m pip install pypdf
  ```

### 2. 安装到你的 Agent 客户端

将本仓库克隆或下载解压为名为 `nwpu-lit-access` 的文件夹，放到对应客户端的技能目录即可：

| Agent 宿主 | 推荐安装路径 |
|---|---|
| **WorkBuddy** | `~/.workbuddy/skills/nwpu-lit-access` |
| **通用 Agent / Antigravity / Codex** | `~/.agents/skills/nwpu-lit-access` |
| **项目级共享** | `<你的工作区>/.agents/skills/nwpu-lit-access` |

```bash
git clone https://github.com/AkphZe/nwpu-lit-access.git ~/.agents/skills/nwpu-lit-access
```

### 3. 一句话唤起示例

- **新课题全流程检索与综述**：
  > 用 `nwpu-lit-access` 先打开学校 WebVPN 让我登录，再从图书馆进入 Scopus 和 WoS，确认就绪后检索“可穿戴脑电工效学（2015–2026）”文献、优先下载学校订阅全文，导入 Zotero 并按系统综述流程整理证据矩阵。
- **已有 RIS / PDF 接续处理（不强行登录）**：
  > 我已经导出了 `scopus.ris` 和 `wos.ris`，用 `nwpu-lit-access` 帮我建项目去重、生成筛选与证据模板，然后整理成 Related Work 并做两阶段引用核验。

### 4. 5 分钟离线体验（无需校园登录，立刻验证脚本跑通）

在技能目录下运行以下 3 条命令，用内置的示例数据体验核心状态机（把 `/tmp/demo-review` 换为你本机任意测试目录）：

```bash
# 1) 从示例 JSON 初始化项目、生成稳定 record_id 与 4 张台账表头
python scripts/lit_pipeline.py prepare assets/records.example.json --project /tmp/demo-review

# 2) 演练 Zotero 导入计划（--dry-run 仅打印计划，不连接也不写入）
python scripts/zotero_import.py --project /tmp/demo-review --mode local --collection "Demo Review" --dry-run

# 3) 检查未就绪时的访问闸门行为（预期返回退出码 3 = verify，拦截盲搜）
python scripts/probe_access.py --project /tmp/demo-review --session demo-run1
```

---

## 仓库架构：四层渐进式披露设计

本技能包虽然覆盖校园访问、批处理脚本、Zotero 写入、系统综述 SOP、Meta 分析边界与学术写作全链路，但主入口 `SKILL.md` 刻意控制在 **153 行**，通过“**按需读取路由表**”把细分规范拆到子目录，避免撑爆 Agent 上下文并稀释核心铁律：

```text
nwpu-lit-access/
├── SKILL.md                             # 第 1 层：主入口（触发规则、12条执行原则、6步主干、资源路由表）
├── agents/
│   └── openai.yaml                      # 宿主展示元信息（名称、简述、默认提示词、图标）
├── references/                          # 第 2 层：按需加载的领域参考书（10 份）
│   ├── access-map.md                    # 校园入口顺序、分层验收证据、例外模式与故障恢复
│   ├── operations.md                    # RIS/JSON 格式约定、下载限速、按篇 OA 补取与项目目录说明
│   ├── zotero-workflow.md               # Local API / Web API / 离线 RIS+files 兼容包与幂等规则
│   ├── review-workflow.md               # 任务路由、三层阅读、跨论文综合、写作与两阶段引用核验
│   ├── systematic-review-sop.md         # 系统/范围综述端到端 SOP（record/report/study 与 PRISMA 守恒）
│   ├── manuscript-blueprint.md          # 从 RQ 到摘要/引言/方法/结果/讨论/局限/结论的篇章组织与语气校准
│   ├── quantitative-synthesis.md        # 定量综合与 Meta 分析门槛、统计量转换、依赖结构与边界
│   ├── exemplar-method-map.md           # 顶刊范文拆解溯源表（区分正文/附件/归纳/改进 + 9 条主动纠偏）
│   ├── sources.md                       # 版本演化记录、上游整合范围与官方 API 参考链接
│   └── upstream-license.txt             # 上游 MIT 许可证留档
├── scripts/                             # 第 3 层：确定性 Python 工具（纯标准库为主）
│   ├── lit_common.py                    # 原子 JSON 写、文件锁、稳定 record_id、PDF 真伪校验、防 SSRF
│   ├── access_state.py                  # 按项目与会话隔离记录真实浏览器观察到的访问状态
│   ├── probe_access.py                  # WebVPN → Library → DB 因果链时序与能力闸门（退出码 0/2/3）
│   ├── lit_pipeline.py                  # prepare / resolve / download / attach / export / corpus / audit
│   └── zotero_import.py                 # Zotero v3 API（本地/Web）父子条目与 PDF 附件幂等上传器
├── assets/                              # 第 4 层：结构化交付模板（倒逼按证据填空，减少幻觉）
│   ├── review-plan.md                   # 综述协议、RQ—比较—输出映射与变更日志模板
│   ├── review-ledgers.md                # 检索/筛选/关系映射/代码本/结局长表/转换链/质量评价字段规范
│   ├── paper-note.md                    # 单篇文献结构化笔记模板（区分物理 PDF 页与印刷页）
│   ├── manuscript-plan.md               # 文章主线、RQ 章节映射、段落论断、图表分母与定稿核对表
│   ├── records.example.json             # 规范 JSON 输入样例
│   └── icon.svg                         # 技能图标
└── examples/                            # 使用结果实例库（真实任务端到端交付样例）
    ├── README.md                        # 实例库索引与指标说明
    └── eeg-hand-prisma-review/
        ├── index.html                   # EEG 控制机械手 PRISMA-ScR 交互式看板与文献库（离线单文件）
        └── project-structure.png        # 真实项目 00→07 分阶段产出目录结构截图
```

---

## 安全底线与数据边界

1. **绝不触碰凭据与付费墙**：不保存、不代填账号密码、验证码、Cookie 或 SID；所有密钥（如 `ZOTERO_API_KEY`、`UNPAYWALL_EMAIL`）仅通过运行环境读取；不绕过付费墙、不伪造图书馆 `mcode` 签名。
2. **项目数据与 Skill 严格隔离**：所有检索导出、PDF、日志、台账和 `state/access.json` 均保存在外部 `--project` 目录，不写入 Skill 安装目录，防止隐私泄露与多项目串库。
3. **诚实声明工具边界**：`probe_access.py` 只核查真实观察记录，不会自动登录；`audit` 只检查人工/模型核验台账字段是否齐全，不自动证明论断正确；现有脚本不自动执行 Meta 分析统计建模。

---

## 版本演进记录

- **v1.0（最小可行版）**：围绕西工大校园检索痛点，建立 8 条核心铁律、校园通道排障表、Zotero 集合/标签规范，以及初版访问记账与探针脚本。
- **v2.0（工程化全链路闭环）**：彻底脱敏并解耦个人路径与外部技能依赖；升级因果链访问闸门；补齐纯标准库 `lit_pipeline.py` 与 `zotero_import.py` 状态机脚本；选择性吸收并中文改编 MIT 开源项目 `literature-review-master` 的核心综述与引用核验协议。
- **v3.0（顶刊方法论与模板化升级）**：逆向拆解高质量系统综述与补充材料并划清迁移边界，新增 `systematic-review-sop.md`、`manuscript-blueprint.md`、`quantitative-synthesis.md`、`exemplar-method-map.md` 与 4 套结构化项目模板；同时将主入口 `SKILL.md` 精简为 153 行路由调度层。

---

## 开源来源、改编范围与版权声明

本仓库严格区分**自建工作流与代码**、**基于上游 MIT 开源项目的选择性改编**以及**公开方法学文献归纳**，不将任何上游或外部贡献声称为个人原创：

| 来源归属 | 具体内容与范围 | 许可与溯源文件 |
|---|---|---|
| **本项目自建与整合部分** | ① 西工大校园订阅优先访问流程（WebVPN → 图书馆导航 → Scopus / WoS）、分层验收与例外授权规范（`SKILL.md`、`references/access-map.md`、`references/operations.md`、`references/zotero-workflow.md`）；<br>② 全部 5 个 Python 工程脚本（`scripts/lit_common.py`、`access_state.py`、`probe_access.py`、`lit_pipeline.py`、`zotero_import.py`）；<br>③ 4 套中文结构化项目模板（`assets/review-plan.md`、`review-ledgers.md`、`paper-note.md`、`manuscript-plan.md`）与宿主配置（`agents/openai.yaml`）。 | [LICENSE](LICENSE)（MIT License） |
| **选择性整合与中文改编自上游开源 Skill：`literature-review-master`** | 原作者：**Ryan (Yue) Guan**，原仓库：[ryanyguan/literature-review-master](https://github.com/ryanyguan/literature-review-master)（MIT License，获取提交 `2805a512384fd7895ed4911d73464a9ff3a97020`）。<br>**改编落点**：主要整合与中文改写至 `references/review-workflow.md`（以及对应流程衔接），具体参考上游 9 份文件：`07-three-pass-reading.md`、`10-cross-paper-synthesis.md`、`11-related-work-writing.md`、`12-citation-verification.md`、`17-systematic-review-mode.md`、`23-claim-extraction-protocol.md`、`24-claim-citation-evidence-gate.md`、`25-numerical-and-table-verification.md`、`26-source-only-verification.md`。<br>**未包含部分**：本包不是原仓库镜像，**不包含**上游的 ABS AJG 2024 期刊数据库、多代理配置（`agents/`）及其他未列明模块；如需完整原版体验，请直接访问并使用原作者仓库。 | [references/upstream-license.txt](references/upstream-license.txt)（保留原 MIT 全文）<br>[references/sources.md](references/sources.md) |
| **公开学术方法学与范文拆解参考** | `references/systematic-review-sop.md`、`manuscript-blueprint.md`、`quantitative-synthesis.md` 在通用系统综述框架（PRISMA 2020、PRISMA-S、Cochrane Handbook）之外，新增参考了 Olsen 等（*Applied Ergonomics*, 139, 104869, DOI: `10.1016/j.apergo.2026.104869`）的公开结构与补充材料做法并做了主动纠偏边界划定。**未复制或打包原论文全文、原研究数据或原作者 R 代码。** | [references/exemplar-method-map.md](references/exemplar-method-map.md) |

- 本仓库整体以 **MIT License** 开源，详见根目录 [LICENSE](LICENSE)。
- 特别感谢 **Ryan (Yue) Guan** 开源高质量的 [literature-review-master](https://github.com/ryanyguan/literature-review-master)，为本工作流的阅读综合与引文核验环节提供了核心方法学基础。

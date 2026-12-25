# 来源与整合范围

版本：3.0，整理日期 2026-10-29。

本次以用户上传的 `nwpu-lit-access-integrated-v2.zip` 为基础扩展。以下第1–4项及接口依据沿用 v2 包内的来源记录，本次未重新取得其上游文件或复验这些接口。

1. 用户上传的 `nwpu-lit-access.zip` 与 `SKILL(2).md`：保留 NPU 通道选择、会话记录、检索日志和 Zotero 分类思路。移除个人邮箱、历史集合数量和固定本机路径；历史访问结论标为需复验。
2. [Ryan (Yue) Guan / literature-review-master](https://github.com/ryanyguan/literature-review-master)，获取时上游提交 `2805a512384fd7895ed4911d73464a9ff3a97020`，MIT 许可。选择性内置并中文改编：三层阅读、跨论文综合、related work 写作、系统综述协议、论断提取、引文证据门、数值核验和固定语料核验。许可证见 `upstream-license.txt`。
3. 上游具体参考：`references/07-three-pass-reading.md`、`10-cross-paper-synthesis.md`、`11-related-work-writing.md`、`12-citation-verification.md`、`17-systematic-review-mode.md`、`23-claim-extraction-protocol.md`、`24-claim-citation-evidence-gate.md`、`25-numerical-and-table-verification.md`、`26-source-only-verification.md`。本包将核心规则合并进 `review-workflow.md`，运行时不依赖外部技能。
4. 原 skill 所引用的另一个 `literature-review` 未提供独立源码；本包自行实现 `corpus` 全文提取替代原硬编码 `corpus_ingest.py` 路径，不声称复制了未取得的代码。

本包不是上游仓库全量镜像。不附带 AJG 排名数据库，不承诺所有上游专科模块或代理配置。中文风格和单执行者按需流程替代上游默认语言与多代理设置；用户仍可另行要求专门研究模式。

接口依据（2026-10-29 查阅）：

- [Zotero Local API](https://www.zotero.org/support/dev/web_api/v3/local_api)：本机地址、能力检测、实例 ID、写入授权。
- [Zotero Write Requests](https://www.zotero.org/support/dev/web_api/v3/write_requests)：父子条目、集合、逐项结果和版本条件。
- [Zotero File Uploads](https://www.zotero.org/support/dev/web_api/v3/file_upload)：创建附件、授权、上传、注册与 MD5。
- [Zotero RIS translator](https://github.com/zotero/translators/blob/master/RIS.js)：L1 本地附件路径。
- [Unpaywall API](https://unpaywall.org/products/api)：按已有 DOI 查询 OA 位置；需联系邮箱并遵守配额。

原有脚本以 Python 标准库为主；pypdf 是可选全文提取依赖。v2 包内记录曾进行本地结构与离线样例检查。本次未修改检索/下载/Zotero脚本，未使用用户校园登录、批量下载或真实 Zotero 文库测试，也未复现论文的 R/Stan 分析。API/出版商界面变化时应按当前官方说明复验。

## 本次范文方法与写作扩展

系统综述操作、代码本/来源链、章节组织和附录分工新增参考 Olsen 等的 *Biofeedback in musicians: A systematic review and meta-analysis of its effects on muscle activity, musculoskeletal health, and performance*（DOI: 10.1016/j.apergo.2026.104869），以及用户提供的补充文件快照。具体出处、正文与工作文件的区别、未直接继承的做法，见 `exemplar-method-map.md`。

新增 `systematic-review-sop.md`、`manuscript-blueprint.md`、`quantitative-synthesis.md` 及项目模板均为本次归纳编写；未复制或打包整篇论文、原研究数据及 R 分析代码。PRISMA/PRISMA-S 和统计处理的补充方法学链接在 `quantitative-synthesis.md`。原有上游来源和许可证继续保留。

# 按需生成的综述台账

## 目录
- 兼容现有项目
- 检索和筛选
- 提取和转换
- 评价与综合
- 计数与重现

本文件是字段规范；根据本次任务生成所需表格，不在仅检索任务中创建全部空表。表格可用 CSV/XLSX 或等价数据库；保留类型、关联键和来源。全部数值、评审者与状态必须依据实际工作填写。

## 1. 兼容现有项目

原 `prepare` 创建 `search_log.csv`、`screening.csv`、`evidence_matrix.csv`、`claim_citation_map.csv`，继续保留。通过新增明细表或兼容的额外列补充信息，不重命名既有必需列、不改写清单 ID、不把额外列误称为脚本自动生成。

- `record_id` 对应 `manifest.json.records[].id`，可关联原始来源、PDF、Zotero 和引文。
- `report_id` 指一份报告，`study_id` 指一项研究；在关系表中明确一对多/多对一。
- 正式采用一份最终决策表；原 `screening.csv` 保留最终摘要，详细评审记录另表保存。两者同步时记录版本，冲突未解决不能冻结计数。
- 原 `evidence_matrix.csv` 用于综合摘要；它不是可直接估计方差的 Meta 分析输入。

## 2. 检索和筛选

### 2.1 检索补充字段

`search_id, platform, query_version, run_kind, final_counting_run, export_sha256, coverage_start, coverage_end, screened_range, stopping_rule, seed_report_id, reviewer, notes`

关联原 `search_log.csv`。`run_kind` 区分 pilot/final/update/manual；`final_counting_run` 明确是否计入当前冻结流程。`hits` 不能覆盖 `exported_count`，二者不同要解释。多个查询共用导出时记录来源对应，避免重复计数。

### 2.2 来源与报告关系

`source_record_id, search_id, raw_export_locator, record_id, report_id, duplicate_of, duplicate_reason, retained_for_screening, notes`

一行一个原始来源记录。`source_record_id` 在整个项目唯一；多个来源可指向同一 `record_id`/`report_id`，同时保留去重解释。

### 2.3 报告与研究关系

`report_id, record_id, study_id, report_role, sample_overlap_group, linkage_basis, source_locator, reviewer, date`

一行一项关系。多报告共同描述一项研究时共享 `study_id`；同一报告内独立研究分别列行。`linkage_basis` 记录根据样本、时间、注册号或作者说明等做出的判断；不只凭作者相同判定。

### 2.4 筛选评审与最终状态

评审事件表：

`decision_id, record_id, report_id, stage, reviewer_id, reviewer_role, decision, primary_reason, rationale, source_locator, date, protocol_version, supersedes_decision_id`

阶段包含 title_abstract/fulltext/meta_eligibility。保留每位评审者原判断；复核与共识另增行。role 区分 human/model/consensus，不能用两个模型名伪装人类评审者。

最终报告表：

`report_id, retrieval_status, fulltext_decision, primary_exclusion_reason, meta_eligibility, meta_exclusion_reason, resolved_by, resolution_basis, decision_version`

`retrieval_status` 可为 not_sought/pending/retrieved/not_retrieved；全文决定为 pending/include/exclude；定量资格可为 pending/include/exclude/not_applicable。未取回不能写已阅读全文后排除。

## 3. 提取和转换

### 3.1 代码本

`field_name, definition, entity_level, data_type, unit, allowed_values, missing_codes, coding_rule, category_basis, source_locator_rule, codebook_version`

定义缺失状态 `not_reported / not_applicable / not_obtained / not_derivable / pending`。数值缺失用空值并配缺失字段，不用0代替。非负计数允许真实0；样本量为正整数，是否允许单例取决于纳排。

### 3.2 研究与设计

`study_id, report_id, study_design, publication_type, setting, sample_unique_n, population, intervention, comparator, intervention_dose, followup, quality_reference, source_locator`

按课题扩展设备、情境、人群层级等字段。真实独立样本数不随结局行数重复累计。

### 3.3 结局数据长表

建议必需字段：

`data_id, study_id, report_id, record_id, sample_id, group_id, outcome_id, outcome_domain, outcome_definition, timepoint, task, data_level, n_analyzed, raw_value_text, reported_value, reported_statistic_type, reported_variability_value, reported_variability_type, unit, benefit_direction, source_type, source_locator, missing_status, extractor, verifier, extraction_version`

按数据适用性补充 CI上下界与水平、效应估计及SE、组间/配对设计、随访日期和真正存在的参与者标识。`data_level` 区分 group_summary/observed_individual/simulated_individual，不能以空缺 n 推定单例。

原值与分析值分开；代码本明示每行究竟代表研究、组、参与者还是某次测量。每个 `data_id` 唯一，结局/时间点相同但任务不同不能意外覆盖。

### 3.4 转换与来源链

`transformation_id, input_data_id, output_data_id, method, formula_or_code_locator, method_reference, input_n, assumptions, output_statistic_type, output_unit, source_figure_panel, axis_calibration, error_bar_type, tool_version, operator, verifier, date, uncertainty_note`

多步转换逐行相连；保留原始图读数及转换结果。作者提供数据记录获得日期和材料位置。模拟或插补行明确标记，不覆盖原始数值。

### 3.5 提取复核事件

`review_event_id, data_id, field_name, reviewer_id, reviewer_role, original_value, proposed_value, resolution, reason, source_locator, date`

保留结构性信息与数值数据各自的复核证据；不用最后一列 verifier 的名字代替实际核查过程。

## 4. 评价与综合

### 4.1 质量或偏倚评价

`assessment_id, tool, tool_version, assessment_unit, report_id, study_id, outcome_id, domain_or_item, reviewer_id, reviewer_role, judgement, rationale, source_locator, consensus_judgement, consensus_reason, date`

总分仅在所选工具允许且对问题有意义时另算。评价单位可以是报告、研究或具体结局；不要默认可互换。

### 4.2 综合计划与分析记录

`analysis_id, rq_id, analysis_role, estimand, outcome_definition, comparator_scope, time_window, eligible_study_ids_file, effect_measure, dependency_handling, missing_data_rule, method, sensitivity_plan, protocol_version, input_version, script_path, execution_status, output_path, limitations`

role 区分 primary/exploratory/sensitivity。`execution_status` 为 planned/prepared/running/completed/failed/not_applicable；completed 要有实际输出和日志，不以文件存在推定成功。

## 5. 计数与重现

### 5.1 流程计数核对

`count_id, frozen_version, source_channel, stage, unit, included_states, excluded_states, count, ledger_path, calculation_rule, reconciled_with, unresolved_issue`

unit 只选 records/reports/studies/participants/observations 之一。计数须可追溯到台账与筛选条件；待判定和跨渠道重复单列。核对摘要、结果、PRISMA、表和图的同名计数一致。

### 5.2 运行记录

`run_id, analysis_id, date, input_files_and_hashes, code_version, software_versions, random_seed, command, execution_status, output_files, diagnostic_summary, unresolved_issue`

相对项目路径优先；不可写入密钥、cookie或账号秘密。公开数据/代码只在授权范围内，保存本地结果不意味着对外发布。

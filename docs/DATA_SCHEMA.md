# 统一数据契约 v0.1
`Sample`：record_id（来源复合键）、sample_id、origin、matrix、basis、components、composition_complete、composition_evidence、properties、raw（原字段）。缺失保留 None，0是明确报告的值。wt%完整配方质量和100±0.5；未知配方基准不能认定完整。组分名称保持原义，不自动映射匿名特征。

`Evidence`：source_id（DOI或实验/导出来源）、locator、review_status、PDF物理页码（1起）、PDF SHA256（如已有）。现有证据为旧包转录记录，并非本轮独立查证。

`Measurement`：name、value、unit、origin、evidence、conditions。测试条件包括标准、厚度、燃烧方向及热流密度（有则填）。保留NR/NC/Fail/HB/V-0/V-1/V-2原文。当前燃烧训练预审仅允许明确垂直 V-0/V-1/V-2；NR不擅自重编码。

origin：literature_reported、experimental_measured、synthetic、mixed_unknown、model_prediction、untested_proposal。文献、实测非空值要求证据；未测实验方案不允许填性能；预测与混合未知数据不可进入严格训练预审。

`ResearchTask`：task_id、material_system、target、constraints；`ToolResult`：tool、status、data、warnings。状态 OK / INSUFFICIENT_EVIDENCE / INVALID_INPUT / ERROR。S0只定义契约，尚未实现完整任务路由。

导入范围：Copilot v1.0.0 `case_formulations_16.csv` 与 `cone_table2.csv` 按 DOI、PDF SHA256、sample_id 连接；`eva_project_next_experiments_public_5.csv` 单独标为预测。POL配方基础不明，保留报告值，不把LDPE/EVA共混物写成纯EVA。源数据完整保存在raw。其他字段如TTI、THR仍保留raw，未全部结构化。

预审规则是保守的项目政策，并非普适行业标准。后续还须做单位规范、重复组/批次验证、跨研究可比性、训练划分和数据许可审查。本版不实现数据库、不自动训练。

## v0.2.0 SQLite 持久化
- `PRAGMA user_version=1`；`records` 以 `record_id` 唯一标识，索引字段 `sample_id/origin/matrix` 与完整JSON快照一起保存。`sha256` 为规范化JSON内容摘要，读出时检查摘要及索引一致性。
- `import_runs` 记录每次成功批量导入的UTC时间、来源描述、稳定批次摘要、插入/未变条数。整个批次事务化；相同ID同内容幂等；同ID不同内容、批内重复ID或空批次拒绝。不存在自动合并、修改证据或训练功能。
- 数据查询保留 `None`、原等级字符串、来源分类和条件，精确筛选不代表跨论文可比。历史导入摘要不替代原始文件的真实性核验。
- `ToolRegistry` 提供 `dataset_summary`、`query_samples`、`training_pre_screen` 三种确定性只读工具，统一 `ToolResult` 输出。预审仅支持LOI、燃烧等级、透光率、雾度；无匹配记录或零条通过返回 `INSUFFICIENT_EVIDENCE`；通过预审仍需人工决定是否可训练。

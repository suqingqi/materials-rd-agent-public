# 阶段路线（修订版）
| 阶段 | 目标 | 验收门槛 | 状态 |
|---|---|---|---|
| S0 | 资产审查与最小工程基础 | 旧项目运行基线、统一数据契约、实际数据导入、测试 | 部分完成：EVA重训待验证 |
| S1 | 可信数据底座与工具接口 | 来源分类、字段证据、单位条件校验、明确任务和工具输出、导入导出及独立人工评测 | S1-01完成；人工评测与其他验收待完成 |
| S2 | 科学计算与表征 | DMA分析、tmm光学；参考数据/解析结果验证、适用边界 | 待开始 |
| S3 | 实验设计 | 硬约束100%满足；历史回放与随机/传统基线对照；不可靠时停止 | 待开始 |
| S4 | Agent工作流 | 至少20个预定义任务、正常成功率目标90%、异常正确拦截 | v0.7受限工作流已实现；独立任务评测与真实LLM待验 |
| S5 | 工程化 | 统一界面、API、自动测试、依赖及安装说明 | v0.8本地工作台实现，浏览器验收待完成 |
| S6 | 交付 | 两个场景、对照评测、实验反馈（如无真实实验则明确历史回放）、交付记录 | 待开始 |

S1抽取关键字段准确率/完整率目标95%，来源记录100%；这些是验收目标而非已有成绩。独立盲测不与修复后回归混同。S6目标相对人工耗时降低30%，由对照验证决定是否成立。

## Frozen version sequence (2026-12-01 revision)
| Version | Gate | Status |
|---|---|---|
| 0.3.0 | Optical forward model, independent formula verification, external tmm cross-check | local calculations/independent formulas passed; external tmm pending |
| 0.4.0 | Optical inverse design with constraints and independent recalculation | local grid, constraints and independent matrix tests passed; external tmm still pending |
| 0.5.0 | Hydrogel data provenance, methods, license and predictive benchmark | connector benchmark completed; Python reproduction and method details pending |
| 0.6.0 | Fixed-budget historical experiment replay vs random/greedy | connector replay completed; Python original-data reproduction pending |
| 0.7.0 | Agent routing, tool calls, rejection and trace | local bounded routing/CLI passed; live LLM and full hydrogel workflow pending |
| 0.8.0 | Three case workflows | local workbench and backend integration complete; browser and full real hydrogel run pending |
| 0.9.0 | Comparative system evaluation | pending |
| 1.0.0 | Reproducible release and case report | pending |
S0 EVA retraining and S1 manual verification remain open. Optical case is independent and may be implemented in parallel; this is not a waiver of pending gates. DMA deferred.

## Release closure — 2026-12-02
v0.9 developer acceptance executed (28/28, not independent blind); v1.0.0 RC1 candidate packaged with 171 tests (170 pass/1 skip), 88 source-table field matches and consolidated setup. Development frozen. Full V1.0 gate remains pending: see `docs/FINAL_ACCEPTANCE.md`; no unsupported superiority, time saving, or industrial experimental claim. Earlier DMA and new material extensions remain out of scope. Existing EVA case provides evidence/readiness, not full Copilot PDF extraction/planning. No silent gate waiver.

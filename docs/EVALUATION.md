# S0-03 验收
环境 Python 3.13.5。旧Copilot 193项测试通过，5.43s；新项目14项单元+6项集成全部通过。详见 release_evidence/。
真实发布包导入 16 文献 + 5 模型预测 = 21 条。严格LOI预审通过 0 条：文献仍待人工独立复核且缺厚度，模型预测不属于测量证据。不是导入失败，也不是所有数据毫无价值。
验证：来源分离、质量平衡、缺失值保留、PDF物理页码、等级原样、未知基准、预测不可作为训练标签、水平/垂直分类隔离。
未完成：原始PDF独立验证、未知论文泛化、EVA完整重训、真实实验前瞻验证、网页和Agent运行。不能把本轮测试通过当作科学准确率或节省时间的证据。

## v0.2.0 实测（Python 3.13.5）
- 实际原包集成环境：用户上传的 Copilot v1.0.0 ZIP 独立解压。
- 原20项测试保留并通过；新增20项测试通过，总计40项（7项需要旧包集成环境）。
- 首次导入21条，再次导入新增0、未变21；批次摘要一致；重新打开数据库后完整对象与导入前一致。实际查询EVA5返回LOI 37.8（来自旧包导出，并未独立核验论文原页）。LOI预审0条通过、状态证据不足。
- 自动化测试覆盖事务回滚、重复ID、来源隔离、缺失值、索引/摘要损坏、非法工具参数等；日志见 release_evidence/。
- 这些是功能与回归测试，不是95%文献盲测成绩，不证明预测准确性或真实研发提效。EVA重训仍未执行。

## v0.3.0
Actual logs: release_evidence/v0_3_0/tests.txt. 61 collected, 60 passed, 1 skipped (external tmm). 40 old tests passed with actual Copilot package. Internal independent analytic and characteristic-matrix checks passed. JSON results for 100 nm MgF2/BK7 and bare BK7 provided. At 550 nm single-front-interface R=0.0124692583 and 0.0423880456 respectively. No actual experiment, no full glass transmittance, no external tmm run; independent validation is numerical only.

## v0.4.0
78 tests collected with actual Copilot source, 77 passed, 1 skipped (external tmm). 17 additional tests, covering quarter-wave analytic optimum, grid completeness, ranking, constraints, no-feasible branch, fixed-layer integrity, max transmission objective, source metadata, invalid domains/arguments, tool registry, and separate characteristic-matrix check of recommended spectra. Actual 101-point thickness search and impossible target run; logs and raw results in release_evidence/v0_4_0/. These are numerical/model and software checks only, not experimental performance. External tmm installation retry returned no matching distribution. S2 gate remains partial.

## v0.6.0 experiment replay
112 collected, 111 passed, 1 optional external tmm skipped (actual Copilot directory supplied). Actual published-data connector reference separate from Python fixture tests. Python end-to-end original CSV reproduction pending due DNS, so S3 partial. `docs/HYDROGEL_REPLAY.md` defines metrics and limits; reference JSON enables exact candidate-index and numeric cross-check. No prospective lab validation or blind external evaluation.

## v0.7.0 agent routing
Actual full suite: 145 collected, 144 passed, one external tmm skipped. 33 new agent tests, including approval, tampering, tool allowlist, no invented parameters, missing evidence, failure/invalid inputs, mock API, and optical outputs. Six CLI cases with actual Copilot export and optical examples: 6 expected outcomes, including three completed and three intentional stops. Not an independent benchmark or an LLM accuracy result. Live LLM and actual hydrogel CSV end-to-end not verified. See docs/AGENT.md and release_evidence/v0_7_0/.

## v1.0.0 RC1
171 automated tests collected (170 passed, 1 optional external tmm skipped) using actual Copilot directory and ZIP. 28/28 additional developer-defined task checks on HTTP and routing (12 completed, 16 expected stops), and 88/88 known publisher HTML values/ratings match across 16 source records. See release evidence; not a blind human study. Full gates and status: FINAL_ACCEPTANCE.md.

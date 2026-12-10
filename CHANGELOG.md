# v0.1.0
首次最小工程：数据契约、Copilot两类只读适配、CLI审查、测试与阶段文档。没有Agent/科学计算/数据库功能，不将导入通过当作数据通过训练预审。

## v0.2.0 — S1-01
- SQLite 持久化、批量事务、幂等导入、冲突阻断、来源查询及导入历史。
- 统一只读工具注册表和独立数据库CLI，保留v0.1审查接口。
- 40项测试通过（使用实际Copilot包），不修改旧项目；S0 EVA重训依旧阻塞。

## v0.3.0
- Added deterministic normal-incidence planar optical calculation, two visible-band Sellmeier materials, tool registry and independent CLI, examples, 21 additional tests (one optional external tmm test skipped).
- Re-ran existing 40 tests with Copilot source; 61 collected, 60 passed, 1 skipped. External tmm unavailable; no claim of complete S2 acceptance.
- Scope revised to three frozen validation cases. Original projects untouched.

## v0.4.0
- Bounded discrete optical inverse design; objective, hard optical constraints, ranked candidate structures, explicit no-feasible outcome, full scan and spectrum, provenance and read-only tool/CLI.
- 17 new tests; 78 collected, 77 passed, 1 external tmm skipped. Repeated tmm install failed. Two actual examples executed; independent matrix check passed. No physical testing.
- Frozen optical feature scope; next independent hydrogel feasibility/modeling gate. Original projects unchanged.

## 0.5.0
- Pinned hydrogel CSV source, blob checks, snapshot matching, four predictive baselines, five-fold initial CV and historical holdout diagnostics.
- Actual connector numerical evaluation recorded; Python actual-data reproduction pending. New unit tests. No raw third-party data redistributed, no optimization or Agent additions.

## v0.6.0
- Fixed-budget 40/5 historical replay: random (30 seeds), greedy RBF, UCB with fixed kernel uncertainty heuristic. Outcome masking within selection API, batch traces, reproducible reference comparison CLI.
- Actual connector reference computation completed; local Python source-data execution pending DNS. 18 new tests, 112 collected, 111 passed, 1 skipped external tmm. No new laboratory experiments or raw data redistribution.

## 0.7.0
- Bounded research task routing, fixed tool workflow, plan approval, result trace and explicit scientific stop conditions.
- Optional external LLM intent classifier (mock-tested only), offline default. No parameter invention or automatic downloads.
- 33 new tests; 145 collected, 144 passed, 1 external tmm skipped. Six actual CLI cases recorded.
- Live LLM and hydrogel original-data end-to-end workflows pending. No new scientific models or old repository writes.

## v0.8.0 — 2026-12-02
- Add local browser workbench (stdlib HTTPServer), seven explicit task presets, common inputs and advanced JSON, plan review, results/limits display and export, transient history.
- Preserve original tool implementations and source datasets. No new material model; no automatic external API or download.
- 20 new automated tests including HTTP requests, actual old Copilot import and modified-plan approval mismatch; 165 total, 164 pass / 1 tmm skip. Fix test-only SQLite connection cleanup.
- Chromium UI attempt blocked by environment policy; include optional local browser acceptance script; no successful rendering or download claims. Raw hydrogel download still DNS-blocked. All older scientific gates remain open.

## v1.0.0 RC1 — 2026-12-02
- 功能冻结，合并 v0.9 验收与 v1.0 发布候选交付。统一启动器支持直接导入旧Copilot ZIP；更新软件版本/README，新增统一验收及外部对照脚本、源表核查、案例报告和待执行对照协议。
- 实际 171 collected / 170 passed / 1 skipped；另有28/28开发者任务场景符合预期、88/88出版社HTML数值/等级字段一致。未改变旧数据复核标记。
- 网络、浏览器、真实LLM、EVA重训、人审及独立对照门槛未全部关闭；保持RC1而非正式验收通过。无旧项目修改、无原始第三方数据再分发、无GitHub写入。

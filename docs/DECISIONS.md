# 技术决策
D001 原项目只读：新仓库独立，避免破坏已验收能力；本版不拷贝第三方源代码或旧数据包。
D002 标准库优先：S0无需LangGraph/FastAPI或复杂依赖，先验证数据契约，后续根据实际调用需要选型。
D003 证据与来源：预测候选和文献结果分开，旧混合数据未能逐行分类前不得充当真实泛化评测。
D004 按目标预审：不要求所有性能都有值；针对目标审查，缺少关键条件时停止训练。
D005 数据库延后：JSON审查输出验证数据结构，S1再建立持久化接口。未宣称数据库或Agent已完成。
D006 阶段顺序：资产盘点发现已有Copilot决策能力，因此科学计算提前至S2，避免重复优化/RAG开发。

## v0.2.0
- 选择 SQLite + 标准库 JSON 而非引入 ORM/向量数据库，便于个人本地使用、独立测试和复现。
- 不改旧项目，不让Agent直接执行SQL；先提供精确字段查询和受限工具名/参数契约。
- 暂不支持原地编辑或删除，冲突明确失败。未来复核修订应实现版本化证据，而非覆盖历史。
- S0 EVA重训基线阻塞（本运行环境GitHub DNS失败），继续可独立验收的S1-01，不宣布阶段验收完成。完整S0验收需补齐本地实际运行记录。

- v0.3.0: tmm could not be installed in execution environment. Implemented a bounded normal-incidence Fresnel recursion using standard library; independent formula/matrix tests pass; optional external tmm test remains mandatory for planned reference check. Deliberately no angle/polarization or incoherent glass support. Source n only, k=0 for library materials explicitly assumed. Deferred inverse optimization. No edits to upstream repos.
- Scope freeze: EVA evidence, planar optics, public hydrogel replay. No transparent EVA model requirement. Independent optical branch can progress without claiming completion of S0/S1.

## v0.4.0
Use exhaustive bounded discrete thickness search instead of Bayesian optimization for the small deterministic optical problem; this gives transparent, exact ranking on the declared grid, and avoids an unnecessary ML dependency. Restrict to one varied layer in fixed known stack. Target constraints and limits are illustrative defaults, not user product specifications. No feasible result is a successful calculation with empty recommendations, and CLI signals exit 3. Freeze optical functionality; external tmm comparison remains an open gate and next independent hydrogel research can proceed without claiming complete S2 acceptance.

## v0.6.0 — fixed-budget retrospective replay
Reuse v0.5.0 kernel ridge mean; UCB adds a fixed kernel latent uncertainty heuristic, not calibrated probability. Use 40 candidates/5 per batch, 30 reproducible random seed runs, threshold250 kPa, no parameter optimization on pool. No LLM or BayBE dependency added: explicit numerical reference and leakage isolation are more useful at this gate. Do not claim prospective benefit. See HYDROGEL_REPLAY.md.

## v0.7.0 bounded orchestration
Use a small fixed Python workflow rather than adding LangGraph before its complexity is justified. The optional LLM chooses an intent only; all numerical inputs remain explicit and human-reviewed. No arbitrary execution, automatic downloads or write tools. Track unsupported/ambiguous requests rather than silently expanding scope. Actual task-run logs and independent evaluation are distinct; live LLM testing remains open.

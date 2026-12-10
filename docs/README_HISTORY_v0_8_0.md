# Materials R&D Agent v0.7.0 — bounded scientific workflow and tool router

材料智能研发与实验决策助手。已实现受限科研工作流、材料证据、光学计算及历史实验评测。默认离线路由；可选LLM分类接口尚未真实联网验收。下方旧版说明保留作为历史记录。

## Mac 快速运行
需要 Python 3.10+。离线证据和光学工作流仅用标准库；水凝胶建模、回放和完整测试需要 requirements-hydrogel.txt 中的 NumPy。
解压本项目与 `materials_rd_copilot_v1_0_0(1).zip`。在终端 `cd` 到本项目根目录（可将文件夹拖入终端）。

```bash
python3 -m unittest discover -s tests -v
```

上面的命令运行14项独立测试，6项需要旧项目数据的集成测试会跳过。设置旧项目解压后的实际根目录：

```bash
export COPILOT_ROOT="$HOME/Downloads/materials_rd_copilot_v1_0_0"
python3 -m unittest discover -s tests -v
python3 -m rd_agent --copilot "$COPILOT_ROOT" --output audit.json
```

若文件夹不在 Downloads，请替换为实际路径；目录内应直接包含 `app.py`、`data/`、`examples/`。已存在的 audit.json 不会被覆盖，改用其他输出名即可。预期 20 项测试通过，导入 21 条记录（16 文献、5 模型预测），LOI 严格训练预审通过数为 0。输出 JSON 包含原字段、标准化字段、证据及拦截原因，不修改源项目。

## v0.1.0 历史状态
- Copilot v1.0.0 原项目测试：193项通过（本轮复测，5.43s）。
- 新项目：20项测试通过（14单元+6真实发布包集成测试）。
- EVA 源码静态审查已有记录；完整重训仍待验证，未宣称通过。
- 未进行原始论文复核、模型推理、真实实验、科学计算或 Agent 调度。
- 没有自动训练授权；通过预审也不等于数据可跨研究合并。公开前需审查数据许可和商业保密要求。

见 PROJECT_CHARTER.md、ROADMAP.md、HANDOVER.md、docs/DATA_SCHEMA.md、docs/DECISIONS.md、docs/EVALUATION.md。

## v0.2.0：S1-01 可信数据持久化及工具接口
前面的 v0.1 审查命令继续有效。新版依然仅依赖 Python 标准库（Python 3.10+）。

```bash
export COPILOT_ROOT="$HOME/Downloads/materials_rd_copilot_v1_0_0"
python3 -m unittest discover -s tests -v
python3 -m rd_agent.db_cli --db materials.sqlite3 import-copilot --copilot "$COPILOT_ROOT"
python3 -m rd_agent.db_cli --db materials.sqlite3 call dataset_summary
python3 -m rd_agent.db_cli --db materials.sqlite3 call query_samples --args '{"sample_id":"EVA5"}'
python3 -m rd_agent.db_cli --db materials.sqlite3 call training_pre_screen --args '{"target":"loi"}'
python3 -m rd_agent.db_cli --db materials.sqlite3 history
```

`COPILOT_ROOT` 指向实际解压目录。全部40项测试（33项独立、7项需旧包集成）应通过；未设置环境变量时集成测试会跳过，不等于完整验收。首次对空数据库导入21条（16文献、5预测）；再次导入同一批，新增0、未变21。预审返回 `INSUFFICIENT_EVIDENCE`、`pre_screen_pass: 0`、退出码3属于预期拦截，不是程序崩溃。退出码0=OK、1=工具执行错误、2=参数/CLI错误、3=证据不足。

数据库文件位于指定路径；旧项目保持只读。相同ID不同内容拒绝整批写入；当前不提供覆盖、删除或复核编辑功能。查询是精确字段匹配，可按 origin/matrix/sample_id/record_id 筛选。`tools` 列出工具契约。持久化记录含原始字段、证据、条件、来源和内容哈希；哈希用于意外损坏检查，不是签名或防恶意篡改机制。导入历史记录时间、来源、批次摘要及数量。

本轮未进行逐字段人工独立盲测、跨研究可比性验证、EVA全流程重训、科学计算或LLM Agent调度。S0运行基线未通过验收（容器不能解析GitHub域名），S1-01可独立开发但S1整体验收仍未完成。参见 docs/BASELINE_PENDING.md。

## v0.3.0：光学正向计算
Python 3.10+，无需第三方依赖运行主程序。

```bash
python3 -m rd_agent.optics_cli --input examples/mgf2_bk7.json --output optical_result.json
python3 -m rd_agent.optics_cli --input examples/bare_bk7.json
python3 -m unittest discover -s tests -p 'test_optics.py' -v
```

结果 R/T/A 为0–1比例，非百分数。550 nm 镀膜 R≈0.0124693，未镀膜 R≈0.0423880；只表示空气入射至半无限玻璃的前表面光学模型。详细边界与可选 tmm 外部核查见 docs/OPTICS.md。21项光学测试中20项通过，1项外部 tmm 跳过；全套61项中60项通过（设置实际 COPILOT_ROOT）。历史版本说明中的测试数量仅适用于当时版本。尚未完成外部 tmm 校验，未进入逆向设计。

## v0.4.0：光学逆向设计（当前版本）
在固定材料体系中搜索一个膜层的离散厚度，输出满足目标的候选及完整光谱。无第三方依赖或 API Key。

```bash
python3 -m rd_agent.design_cli --input examples/mgf2_inverse.json --output inverse_result.json
python3 -m rd_agent.design_cli --input examples/mgf2_infeasible.json --output infeasible_result.json
python3 -m unittest discover -s tests -p 'test_optical_design.py' -v
```

第一个例子扫描101个厚度，32个可行，首选94 nm（平均反射率1.4456%，最大1.9142%，仅指定波段的前表面模型）。第二个例子不可达，正常退出码3，推荐为空。输出文件已存在时请改名。完整测试78项，设置正确 COPILOT_ROOT 后77通过、1跳过（tmm 未安装）；未设置时另有7项旧包集成测试跳过。`docs/OPTICAL_DESIGN.md` 有完整输入输出契约。下一步转向水凝胶实验数据来源、计量基准、实验条件及许可复核，光学不扩展新功能；外部 tmm 对照、EVA 重训、独立人工数据复核保持待验收。

## v0.5.0: real hydrogel data benchmark
See `docs/HYDROGEL.md` for source, scope and protocol. Run:
```
python3 -m pip install -r requirements-hydrogel.txt
python3 -m rd_agent.hydrogel_cli --download --data-dir hydrogel_data --output hydrogel_benchmark.json
```
The connector-based reference computation is included; local Python run on original data is pending because container networking is blocked. No raw data redistributed. For all tests set COPILOT_ROOT to original Copilot v1.0.0 directory. Optional tmm comparison remains pending.

## v0.6.0：固定预算智能实验回放

详见 `docs/HYDROGEL_REPLAY.md`。新增基于同一初始数据与候选池的随机、贪心、UCB 回放，使用 NumPy，无需 API Key。运行：

```bash
python3 -m pip install -r requirements-hydrogel.txt
python3 -m rd_agent.replay_cli --download --data-dir hydrogel_data --output hydrogel_replay.json --compare release_evidence/v0_6_0/connector_reference_replay.json
```

已下载上一版数据时可省略 `--download`。真实数据 connector 参考回放已完成，Python 本地真实数据复现仍因 DNS 阻塞未完成；合成数据仅用于测试。全套测试112项，设置旧 Copilot 目录后111通过、1项外部 tmm 跳过。输出每轮选定配方索引、揭示的实验标签、累计最佳值及随机基线统计。未进行新实验或证明普适优势。

## v0.7.0：受限科研 Agent / 工作流调度

默认不联网，不需要 API Key。通过结构化任务 JSON 提供明确参数；离线规则仅识别任务类别，不从自然语言猜测膜厚、单位或其他科研数值。先生成计划，人工检查，再用计划的完整 `plan_id` 执行。示例（在项目根目录）：

```bash
python3 -m rd_agent.agent_cli plan --task examples/agent_mgf2_inverse.json --output plan.json
# 阅读 plan.json，检查材料、单位、波段、目标、约束、工具等全部内容
# 将下面的 REVIEWED_PLAN_ID 替换为 plan.json 中实际的完整 plan_id
python3 -m rd_agent.agent_cli run --plan plan.json --approve REVIEWED_PLAN_ID --output agent_result.json
```

结果包含原始计划、每步工具参数、完整结果、状态、限制及结果 SHA256。无可行方案/证据不足退出码3属于正常拦截。已有输出文件不会被覆盖。其他示例：`agent_evidence.json`、`agent_readiness.json` 需要先用 db_cli 导入旧 Copilot 数据并在 run 时传 `--db materials.sqlite3`；`agent_hydrogel.json` 需要原始数据已下载、安装 NumPy 并在 run 时指定 `--hydrogel-dir hydrogel_data`。没有数据时不会自动下载或生成假结果。

可选真实 LLM 路由：任务 JSON 不填写 intent；显式设置 `OPENAI_API_KEY`、`RD_AGENT_OPENAI_MODEL`（自行选择有权限的模型），然后在 plan 命令附加 `--planner openai`。这会向 OpenAI API 发送请求文字和参数名，可能产生费用；不要在请求文字中输入公司保密信息。API 不会收到数据库、参数值或科研结果。密钥不要写入项目文件。此接口已通过模拟响应测试，但未使用真实 API 验证。ChatGPT 订阅不等于 API 配额。本版未使用 LangGraph，不宣称已经实现全自动科研或多轮对话。

145项测试（使用旧Copilot实际目录，安装NumPy）中144项通过、1项外部tmm跳过。六项实际CLI案例结果见 release_evidence/v0_7_0/cli_summary.json；新33项测试是功能/回归测试，不是独立盲测。完整限制见 docs/AGENT.md。

## v0.8.0：本地研发工作台（最新版本）

不需要 Streamlit 或 API Key，Python 3.10+ 即可运行光学案例。在项目根目录执行：

```bash
python3 -m rd_agent.workbench
```

浏览器打开 http://127.0.0.1:8765，选择科研任务 → 输入参数 → 生成计划 → 审核 → 执行 → 导出。文献查询需使用 `--db materials.sqlite3` 指定已导入的数据库；水凝胶评测及回放需要 `--hydrogel-dir hydrogel_data` 及 NumPy 和完整原始文件。具体步骤见 [docs/WORKBENCH.md](docs/WORKBENCH.md)。

本地服务仅监听 127.0.0.1；当前为显式选择的七类离线任务，不是自由对话式 Agent，不开放公网。历史记录仅保存在本次进程，需导出保存。165 项测试中164通过、1项tmm跳过（设置实际 Copilot 路径，安装 NumPy），实际7种任务后端结果3个完成、4个正确拦截。前端 JS 语法已检查，浏览器真实点击测试因容器策略阻塞，未通过验收；请按文档进行本地验收。此前真实水凝胶 Python 复现、tmm、真实LLM、EVA重训与人工复核仍待完成。旧版本章节保留为历史说明。

# 最终验收与未关闭门槛（v1.0.0 RC1）

## 已执行

| 检查 | 实际结果 | 范围 |
|---|---|---|
| 原功能回归及新启动器测试 | 171 collected / 170 pass / 1 skipped | Python 3.13.5，实际Copilot ZIP和目录；tmm跳过 |
| 额外任务验收 | 28/28符合预设 | 9证据、15光学、2缺水凝胶数据、1审批、1路由；12项正常完成，16项正确停止/拒绝 |
| 文献字段核对 | 88/88一致 | 16样品；两篇出版社HTML表格；开发者核对，非独立人审 |
| 启动器 | 实际ZIP导入21条成功 | 仅读取3份所需CSV，不解压任意路径，不执行旧工程 |
| 网页后端 | 实际HTTP请求通过 | 前端JS语法检查通过，未做真实浏览器交互 |

证据：`release_evidence/v1_0_0_rc1/tests.txt`、`acceptance.json`、`source_review.json`。场景预设与检查代码为 `rd_agent/acceptance.py`；出版社网页核查代码为 `scripts/review_source_tables.py`。这些核查不可替代独立新任务盲测；预期结果源于公开表格、解析公式和已知案例，不计算独立总体准确率。

## 未关闭（不以测试数量替代）

| 门槛 | 状态/原因 | 补验方式 |
|---|---|---|
| 完整真实水凝胶Python运行 | BLOCKED：当前环境无法解析GitHub原始文件域名，下载替代路径亦失败 | 下载固定CSV并运行 `rd_agent.acceptance --hydrogel-dir ...`，两项结果需与历史连接器参考逐字段匹配（1e-6绝对容差、索引精确一致） |
| tmm外部验证 | BLOCKED：安装包下载失败 | 安装`tmm==0.2.0`；验收脚本比较3个结构、每个61个波长，共183个点，R/T绝对误差≤1e-10 |
| 真实LLM API | NOT_RUN：无显式配置与凭据 | `--live-llm`执行三个固定路由测试，不能代表任意自然语言科研任务 |
| 真实浏览器交互 | BLOCKED：上一版Chromium管理员策略拒绝本地页面 | 正常本地浏览器手工验收或运行已有Playwright脚本 |
| 原PDF独立人工复核 | PARTIAL：已与出版社HTML表格核对88字段，非人审 | 独立复核原始PDF、物理页、试样厚度、测试标准、光学缺失值；禁止自动提升为HUMAN_VERIFIED |
| EVA旧仓库重训 | BLOCKED：完整仓库下载仍无法在当前环境执行 | `docs/BASELINE_PENDING.md`，独立副本，不是新项目核心运行依赖 |
| 水凝胶计量基准、逐样品方法和独立数据许可 | PARTIAL：已查论文方法和仓库MIT许可；未确认独立数据再分发与全部样品定义 | 保留原始分数，不转换成质量分数；直接下载作者CSV，不公开重新分发 |
| 同任务通用LLM/Copilot及人工时间对照 | NOT_RUN | `docs/COMPARATIVE_PROTOCOL.md`；不能宣称优于通用模型或节省30%时间 |
| 新实验、工业产品认证 | OUT_OF_SCOPE（软件首版） | 独立实验室验证，不可用历史回放替代 |

## 本地验收顺序

1. 按README启动默认离线光学案例，确认94 nm；切换不可行目标确认无推荐；测试编辑参数后重新审批、导出JSON/Markdown、历史查询。
2. 指定原Copilot ZIP并启动，查询EVA5；确认37.8、V-0、透光率缺失；运行训练预审并确认0条通过。实际文献表格仅作数据证据。
3. 获取四份固定CSV、安装NumPy与可选tmm，运行README的统一验收命令。报告会区分PASS/FAIL/BLOCKED/NOT_RUN。可选择配置真实API后重跑；不需要为离线使用配置API。
4. 如需浏览器自动化验收，原脚本需要解压Copilot目录：`python3 -m pip install playwright`，`python3 -m playwright install chromium`，`COPILOT_ROOT=/actual/copilot PYTHONPATH=. python3 scripts/verify_workbench_browser.py`。可用本机的 `CHROMIUM_PATH` 指定浏览器。此脚本不验证真实水凝胶UI成功分支，还需在已配置CSV的工作台手工执行两项水凝胶任务并导出结果。
5. 完成独立盲评及必要人审。若原门槛不能满足，必须保留RC标签或明确降低对外声明，不能将其默默标为通过。

**停止功能扩张。** 本包为可交接的软件冻结候选版，尚不满足正式全验收的V1.0目标。未完成项不靠模拟数值、自动更改复核状态或历史截图关闭。

# Case 03 — v0.6.0 智能实验回放

目标：用真实历史测量结果评估固定候选池内的实验选择效率，不再以 R² 作为实验优化唯一指标。不增加新材料体系，不开发 Agent 调度。

## 数据与实验边界

沿用 docs/HYDROGEL.md 的论文、固定 commit、四份 CSV 及 Git blob 校验。初始180组；后续161组，以六单体组成匹配而非行号划分；保持最终 CSV 中后续样品顺序。原始比例不转换为质量分数。目标是源字段 Glass (kPa)_max，不等于平均粘接强度。原始数据为作者报告的真实实验结果。候选池已经由原研究的实验选择形成，不能代表完整配方空间；后续标签曾用于 v0.5.0 诊断，因此本次不是预注册盲试。实验室实际复现、外推和独立数据验证仍未完成。

## 固定协议

- 每个策略共享初始180组、161候选、40组预算，8轮，每轮5组，不在批内更新。选定整批后才向策略提供真实标签。模型函数仅接受已观测的 X/Y 与未标记候选 X；离线评估器保管 oracle，非安全沙箱。
- Random：不放回抽样，32-bit LCG（a=1664525,c=1013904223,m=2^32），种子1–30；种子及重复数仅为可复现描述性基准，不代表充分的统计检验。
- Greedy：复用 v0.5.0 RBF 核岭均值（length scale=0.2, lambda=0.1, 每轮训练目标中心化），选择预测均值最高的5组。
- UCB：同一均值模型，加上 2 倍核后验式潜在不确定性指标；sigma = 初始目标总体标准差 × sqrt(max(0,1-k^T(K+0.1I)^(-1)k))，初始标准差36.080279 kPa。不是已校准的置信区间，不是经过拟合的 GP 噪声模型。beta=2 固定，不依据本轮结果再调参。批内只排序，不做多样性优化。
- 按分数降序、候选原序号升序处理并列；结果记录0-based候选位置。累计最佳值包含初始样品，阈值250 kPa按整批结束时统计。指标包括各轮累计最佳值、阈值预算、最终最佳值；随机策略记录均值、分位数、各次结果。

## 实际参考结果

GitHub connector 读取固定 commit 的四份 CSV，使用 JavaScript Cholesky 计算实际历史数据回放。详细参考记录仅保留于私有/本地版本（release_evidence/v0_6_0/connector_reference_replay.json），公开快照不分发。初始最佳146.638358 kPa；候选池最佳353.290870 kPa。40组预算：greedy 321.188960，UCB 353.290870，随机30次均值318.305261 kPa。250 kPa：greedy 10组，UCB 5组，随机中位10组（11/30次首轮达标，30/30在40组内达标）；随机8/30达到池中最大，UCB在30组时达到，greedy未达到。固定协议下的描述性结果，非统计显著性、非实测新配方、非节省真实实验成本的证明。

## 实现与验证

`rd_agent/hydrogel_replay.py` 为 Python/NumPy 镜像实现，`rd_agent/replay_cli.py` 提供原始数据下载、回放和参考对照。完整测试112项，111通过，1跳过（外部tmm）。新增18项测试，包含未来标签变更不影响当前批次、未选标签不影响后续选择、预算与唯一性、全池上界、固定随机数、完整规模合成测试数据（只验证执行，不是实测评估）。Python 下载真实 CSV 仍遇到 DNS 失败；未将 connector 结果冒充 Python 实际运行。无第三方 CSV 打包。

## 本地复现（使用 v0.6.0 根目录）

```bash
python3 -m pip install -r requirements-hydrogel.txt
python3 -m rd_agent.hydrogel_cli --download --data-dir hydrogel_data --output hydrogel_benchmark.json
python3 -m rd_agent.replay_cli --data-dir hydrogel_data --output hydrogel_replay.json
```

先复现 v0.5.0 基线，再执行回放；也可在 replay_cli 使用 --download。若已合法取得本地详细参考，可额外传入 `--compare release_evidence/v0_6_0/connector_reference_replay.json`；未提供时仅复现计算，不代表参考比较通过。参考比较覆盖完整结果（数值绝对容差1e-6、候选顺序精确一致），额外 trace 不参与参考比较。如果不一致，需调查，不能关闭验收。若无法下载，使用上一版文档中的固定 commit 链接获取四个原始文件，保持字节原样。不要公开再分发原始 CSV，许可范围仍待确认。

下一阶段 v0.7.0：只做工具调用、状态和拒绝机制；不能让 LLM 编造计算或调用历史 oracle 伪装未来实验。先补验本地真实数据，其他既有待验收项继续保留。

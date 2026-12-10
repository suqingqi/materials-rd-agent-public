# Materials R&D Agent · v1.0.0 RC1

**材料智能研发工作台——功能冻结版 / 发布候选版（2026-12-02）。**

面向高分子和功能膜的受限科研工作流：有证据就检索，有确定物理模型就计算，有合适公开实测数据就进行回顾性模型评价与实验选择；证据不足时停止。不是通用聊天机器人，也不是透明阻燃 EVA 产品预测器。

## 最快启动（Python 3.10+）

解压本包，打开终端，进入解压后的根目录（包含 `rd_agent`、`README.md`）。

```bash
python3 -m rd_agent.launch
```

在浏览器打开 **http://127.0.0.1:8765**。默认无需安装第三方依赖或 API Key。选“光学逆向设计”→生成执行计划→核对参数→勾选审批→执行→导出。默认计算预期为搜索101种、可行32种、推荐94 nm。Ctrl+C 关闭服务。Windows 用 `python` 或 `py -3` 替代 `python3`。如果端口占用，加 `--port 8766`。

## 启用文献案例

在命令中指定原来的 Copilot ZIP（或解压根目录），不需要再次解压，不覆盖原包。Mac 示例（Windows 请改为实际路径）：

```bash
python3 -m rd_agent.launch --copilot "$HOME/Downloads/materials_rd_copilot_v1_0_0(1).zip"
```

初次导入应新增21条（16文献/5预测），再次导入应新增0条、未变21条。数据库保存在 `workspace/materials.sqlite3`；以后直接 `python3 -m rd_agent.launch` 即可复用。文献工作流只负责查询、来源和训练资格审查；完整PDF抽取和EVA文献实验方案仍由旧 Copilot 承担，本项目未复制该功能。不得把预测记录当作测量结果。

## 启用真实水凝胶案例（需网络取得原数据）

先安装 NumPy（建议虚拟环境），再明确授权下载公开的四份固定版本 CSV：

```bash
python3 -m pip install -r requirements-hydrogel.txt
python3 -m rd_agent.launch --download-hydrogel
```

下载时逐一校验 Git blob 哈希。若网络不可用，可从 <https://github.com/sheng-hu/hydrogels/tree/999f3b2b8445243c81d21d6c822ff7d547303360/data> 手动下载未修改的 `df_180.csv`、`df_289.csv`、`df_316.csv`、`df_341.csv` 至 `workspace/hydrogel_data/`，再启动。不要使用网页另存为的 HTML 或改写 CSV。数据不随本包再分发。无需联网执行模型；可使用 `--hydrogel-dir` 指定其他已下载目录。

## 本地补验（一条命令生成机器可读报告）

```bash
python3 -m pip install -r requirements-hydrogel.txt tmm==0.2.0
python3 -m rd_agent.acceptance --copilot "$HOME/Downloads/materials_rd_copilot_v1_0_0(1).zip" --hydrogel-dir workspace/hydrogel_data --output acceptance_report.json
```

默认不联网调用大模型。若明确希望测试真实API，先在自己的终端配置 `OPENAI_API_KEY`、`RD_AGENT_OPENAI_MODEL`，并加 `--live-llm`；仅发送三个固定非敏感路由请求。可能产生API费用。不要把密钥发到聊天或上传仓库。`--require-external` 可要求三个外部检查全部 PASS 才返回退出码0；不加时退出码0仅表示已执行的检查无失败，不表示所有门槛通过。实际浏览器、人审、旧EVA重训和通用模型对照仍需单独验收。详见 `docs/FINAL_ACCEPTANCE.md`。

## 交付内容与验证状态

- 171项自动测试：170通过、1跳过（tmm未安装）；包含实际原 Copilot 的 ZIP 和目录集成。
- 28项额外开发者场景验收全部通过（12项完成、16项按预期停止/拒绝）；实际本地HTTP和路由执行，非盲测。
- 16组文献记录的88个数值/等级字段与出版社HTML表格一致；不是独立人工复核，原PDF页码及条件未复核，保留原数据质量状态。
- 光学：94 nm为当前固定材料、指定波长采样和搜索网格下的最优候选；无实测、无外部tmm对照。
- 水凝胶：公开数据的独立连接器侧数值评测/历史回放已完成；Python原始CSV端到端复现仍待补验。UCB找到353.29 kPa为候选池回放结果，不是新实验。
- 本地工作台接口和JS语法已验；真实浏览器交互被当前环境管理员策略阻塞，未验证。
- 默认显式选任务、确定性工具执行，非成熟自主Agent。真实LLM路由尚未运行。

最终状态：**代码开发阶段收口；完整V1.0验收尚未通过，当前为RC1。** 详细报告 `docs/FINAL_ACCEPTANCE.md`，工程证据 `release_evidence/v1_0_0_rc1/`，研究案例 `docs/CASE_REPORT.md`，历史文件在 `docs/README_HISTORY_v0_8_0.md`。不需要继续增加材料体系或算法。未修改旧工程，也未提交GitHub。

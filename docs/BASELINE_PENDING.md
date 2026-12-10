# S0 EVA运行基线补验
2026-12-01 本轮尝试 `git ls-remote https://github.com/suqingqi/evaproject.git HEAD` 返回 `Could not resolve host: github.com`，无法在此运行环境取得完整仓库及原始Excel文件。此前的静态审查不能替代运行验收。旧仓库与数据均未修改。

用户可在有GitHub访问权限的Mac终端执行以下命令（在独立新目录，切勿覆盖原项目）：

```bash
cd ~/Downloads
git clone https://github.com/suqingqi/evaproject.git eva_baseline_check
cd eva_baseline_check
# 记录当前实际提交，不假定等于此前静态审查的树快照
git rev-parse HEAD
cd 'EVA project'
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip freeze > baseline_dependencies.txt
python src/run_closed_loop.py > baseline_run.log 2>&1
echo "exit_code=$?"
tail -n 25 baseline_run.log
```

`run_closed_loop.py` 原用于实测反馈后的重训。此处仅在独立副本使用现有混合来源数据复现流程，不添加或提交实验标签，不将模型输出视为实测。如果安装失败或脚本中断，保留日志，不以预期成绩替代。成功后核对模型指标、候选输出以及实际依赖版本；将 `baseline_run.log`、`baseline_dependencies.txt`、提交SHA及退出码记录交回，必要时补查输出CSV。即使成功也只证明混合数据流程可运行，不证明工业泛化或V-0预测能力。

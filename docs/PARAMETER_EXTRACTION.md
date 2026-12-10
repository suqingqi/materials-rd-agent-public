# S3.2: quote-grounded optical parameter extraction pilot

Run the new module with an explicit DeepSeek API key in the environment. It sends only the supplied request and a fixed extraction prompt to DeepSeek. Use public or synthetic inputs only. The model returns exact clauses, not executable numerical arguments. The deterministic validator rejects absent, conflicting, unrecognized or ungrounded clauses and converts percent to fraction. It generates an ordinary agent task only when all fields pass. Scientific calculation requires the existing plan and explicit approval workflow. This pilot does not alter the existing UI, router, or science modules.

Example:

```bash
python3 -m rd_agent.parameter_extractor --request '逆向设计单层减反射膜；膜层为MgF2普通光；基底为N-BK7；空气正入射；膜厚50–150 nm；膜厚步长1 nm；波长400–700 nm；波长步长5 nm；最小化平均反射率；平均反射率不超过1.5%' --output workspace_s32_task.json
```

Expected `READY_FOR_REVIEW`, `max_mean_R=0.015`. The output task is not a plan or an executed result. To plan, run `python3 -m rd_agent.agent_cli plan --task workspace_s32_task.json --output workspace_s32_plan.json`. Review the exact plan and all assumptions before deciding whether to approve it. Use fresh filenames; the tools intentionally reject overwrites. The pilot only supports the two existing optical materials, air normal incidence, integer nm grids, minimum mean reflectance and a non-strict upper bound. Natural-language paraphrases outside the conservative grammar are refused. This is not a general parameter parser. Real API testing is separate from mocked API tests.

```bash
python3 -m unittest discover -s tests -p test_parameter_extractor.py -v
```

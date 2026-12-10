# Materials R&D Agent

![Materials R&D Agent — AI4S scientific research workbench](docs/demo/banner.svg)

**AI4S research workbench for traceable scientific workflows** | Public RC · S5

[![Regression tests](https://github.com/suqingqi/materials-rd-agent-public/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/suqingqi/materials-rd-agent-public/actions/workflows/tests.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

材料智能研发工作台：将研发需求转化为可审核、可执行、可追溯的科学计算任务。以规则优先、LLM辅助审核、人工审批和确定性科学计算为核心，避免模型直接生成未经验证的科研结论。

A local research workbench for evidence retrieval, bounded optical inverse design and retrospective experiment selection. This is a personal, bounded proof of concept (POC), not an experimentally validated general-purpose materials discovery platform.

## Capabilities / 核心功能

| Workflow | Capability | Validation boundary |
|---|---|---|
| Optical inverse design | Parse a supported research request, validate scientific parameters, review, search and report feasible film thicknesses | Numerical POC; no experimental confirmation |
| EVA literature evidence | Retrieve evidence and check training-data eligibility | Requires separate Copilot exports; not an EVA performance predictor |
| Hydrogel modeling and replay | Retrospective regression and experiment selection | Original CSVs not bundled; pinned local rerun remains open |

## Demo / 光学逆向设计

**Task:** design a single MgF2 ordinary-index anti-reflective layer on N-BK7 glass at normal incidence. Search thicknesses from 50 to 150 nm (1 nm step) over 400–700 nm (5 nm step), minimize the mean calculated front-surface reflectance, and require it to be no greater than 1.5%.

| Search candidates | Feasible candidates | Selected thickness | Mean calculated reflectance |
|---:|---:|---:|---:|
| 101 | 18 | 94 nm | 1.446% |

![Optical inverse design case study: verified metrics and original workbench reflectance curve](docs/demo/optical-case.png)

*Presentation graphic assembled from actual local workbench results (2026-12-10); the original chart is retained without redrawing the curve. Reflectance is calculated, not measured. The selected thickness minimizes the sampled mean reflectance on the specified discrete grid.*

<details>
<summary>Original execution screenshot / 原始运行结果</summary>

![Actual workbench output: 101 candidates, 18 feasible designs and 94 nm selected thickness](docs/demo/01-optical-results.png)

</details>

<details>
<summary>Reflectance curves, model limitations and report export / 反射率曲线与报告导出</summary>

![Thickness-dependent mean and maximum reflectance, warnings and export controls](docs/demo/02-reflectance-curve.png)

</details>

<details>
<summary>Missing-parameter rejection / 缺参拦截</summary>

![Parameter extraction after removing the substrate; no executable plan generated](docs/demo/03-missing-parameter.png)

Removing the substrate from the public example leaves the request incomplete. The UI shows that no executable plan has been generated and no scientific calculation was performed for the incomplete request.

</details>

## Architecture / 工作流架构

![Rule-first scientific agent architecture, approval and optional review branch](docs/demo/architecture.svg)

An incomplete or unsupported request must not silently become an executable task. Optional LLM review suggestions do not authorize unverified tasks.

## Quick start / 快速启动

Python 3.10+; clone and launch:

```bash
git clone https://github.com/suqingqi/materials-rd-agent-public.git
cd materials-rd-agent-public
python3 -m rd_agent.launch
```

Open http://127.0.0.1:8765. The original structured optical workflows work offline. The natural-language web entry currently requires `DEEPSEEK_API_KEY` configured in the launching terminal and explicit consent, even when parsing is local. Never commit API keys or submit confidential data.

Natural-language example:

> 逆向设计单层减反射膜；膜层为MgF2普通光；基底为N-BK7；空气正入射；膜厚50–150 nm；膜厚步长1 nm；波长400–700 nm；波长步长5 nm；最小化平均反射率；平均反射率不超过1.5%。

Click the public example, give consent, generate and review the plan, approve, run and inspect the result. The original structured example below has different constraints (mean R ≤ 1.8%, max R ≤ 2.5%) and 32 feasible candidates; do not mix the two cases.

Offline CLI (no API key required):

```bash
mkdir -p workspace
python3 -m rd_agent.design_cli --input examples/mgf2_inverse.json --output workspace/optical_demo.json
```

Use an unused output filename. See the [three-minute demo guide](docs/S5_DEMO.md).

## Evaluation / 对照评测

| Method | Original 20-case exact match | Valid requests | Invalid requests blocked | False accepts |
|---|---:|---:|---:|---:|
| Original strict rules | 19/20 | 9/10 | 10/10 | 0 |
| Direct DeepSeek | 14/20 | 10/10 | 4/10 | 6 |
| Original Agent | 18/20 | 8/10 | 10/10 | 0 |
| Revised rule-first | 20/20 | 10/10 | 10/10 | 0 |

User-local pilot (2026-12-09): the revised architecture also passed 12/12 additional developer cases, with 12/12 optical formula checks on valid tasks across both sets and no external API attempts. Improvement came from deterministic parsing, not a demonstrated gain from LLM fallback. The original pilot informed fixes; neither set is an independent blind test. Physics checks share the same optical constants.

### Release verification

On 2026-12-10 a reconstructed RC1+S3/S4 copy passed 195 tests, skipped 10 (optional tmm and unavailable Copilot inputs), failed 0; 32/32 offline pilot cases reproduced. The maintainer subsequently confirmed offline acceptance on the clean public snapshot. [Public repository CI](https://github.com/suqingqi/materials-rd-agent-public/actions/runs/48463716926) passed regression tests and the optical inverse-design CLI on Python 3.10 and 3.13. The hosted workflow does not establish live-API, independent blind-test or experimental validation.

```bash
mkdir -p workspace
python3 -m unittest discover -s tests -v
python3 scripts/evaluate_s4_rule_first.py --output workspace/s5_eval.json
python3 scripts/verify_s5.py
```

Use a fresh output filename. See [delivery report](docs/S5_DELIVERY.md), [release checklist](docs/S5_RELEASE_CHECKLIST.md) and [rule-first architecture](docs/S4_RULE_FIRST.md).

## Repository map / 项目结构

- `rd_agent/`: planner, parameter extraction, scientific tools, storage, CLI and local UI.
- `examples/`: structured task inputs.
- `tests/`: regression suite.
- `scripts/`: evaluation and verification.
- `docs/`: scientific assumptions, design decisions, evaluation, delivery records and demo screenshots.

## Scientific scope and limitations / 科学边界

- EVA evidence retrieval and training eligibility require separate Copilot exports. This is not a transparent-EVA performance predictor; full PDF extraction is a separate project.
- Optical natural-language POC: single uniform MgF2 ordinary-index layer, N-BK7, normal incidence, 400–700 nm, supported grammar and constraints. No back surface, scattering or real process validation. The optimum is discrete; the wavelength mean is unweighted.
- Hydrogel modeling/replay is retrospective; actual pinned CSV rerun and broader data validation remain open.
- General natural-language understanding, independent blind evaluation, full real-data validation and experimental confirmation are not established.
- Historical RC1 documentation and `RELEASE_MANIFEST.json` describe the original snapshot, not the hashes or acceptance status of this incremental version. See [historical RC1 instructions](docs/README_RC1_ORIGINAL.md).

## License and data / 许可与数据

Project-owned software is provided under the [MIT License](LICENSE). Third-party materials are excluded from that grant; see [third-party notices](THIRD_PARTY_NOTICES.md). Detailed hydrogel replay reference data are excluded from this public snapshot. The original development history is kept separately. Third-party experimental-data redistribution rights are not fully confirmed; obtain source data separately under applicable terms. Do not publish employer data, secret keys or restricted third-party materials.

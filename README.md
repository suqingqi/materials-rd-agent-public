# Materials R&D Agent

**Evidence-grounded scientific workflows for materials research** | RC1 · S5 delivery candidate

A local research workbench for traceable evidence retrieval, bounded optical inverse design and retrospective experiment selection. Rule-first parsing, optional LLM review suggestions, human approval and deterministic scientific tools are separated deliberately.

材料智能研发工作台：将研发需求转化为可审核的计算任务，记录原文证据、参数、科学假设及结果。项目为个人开发的受限场景 POC，不是经过工业实验验证的通用材料设计平台。

## Demo: optical inverse design

```mermaid
flowchart TD
    A[Research request] --> B[Strict / expanded rules]
    B --> C{Validated inputs?}
    C -->|Yes| D[Human review and approval]
    C -->|No| E[Stop or optional LLM review suggestions]
    E --> F[Human edits request]
    F --> A
    D --> G[Deterministic optical calculation and grid search]
    G --> H[Traceable report / no feasible design]
```

Python 3.10+; from repository root:

```bash
python3 -m rd_agent.launch
```

Open http://127.0.0.1:8765. The original structured optical workflows work offline. The natural-language web entry currently requires `DEEPSEEK_API_KEY` configured in the launching terminal and explicit consent, even when parsing is local. Do not submit confidential data. A key is never stored in the repository.

Natural-language example: 逆向设计单层减反射膜；膜层为MgF2普通光；基底为N-BK7；空气正入射；膜厚50–150 nm；膜厚步长1 nm；波长400–700 nm；波长步长5 nm；最小化平均反射率；平均反射率不超过1.5%。

Review the plan, approve, run, and inspect the report. Expected: 101 candidates, 18 feasible, 94 nm, mean calculated front-surface reflectance ~1.446%. The original structured example has different constraints (mean R ≤ 1.8%, max R ≤ 2.5%) and 32 feasible candidates; do not mix the two cases. These are numerical results, not measurements.

Offline CLI:

```bash
python3 -m rd_agent.design_cli --input examples/mgf2_inverse.json --output workspace/optical_demo.json
```

Create `workspace/` first; use an unused output name. See [demo guide](docs/S5_DEMO.md).

## Evidence and evaluation

| Method | Original 20-case exact match | Valid requests | Invalid requests blocked | False accepts |
|---|---:|---:|---:|---:|
| Original strict rules | 19/20 | 9/10 | 10/10 | 0 |
| Direct DeepSeek | 14/20 | 10/10 | 4/10 | 6 |
| Original Agent | 18/20 | 8/10 | 10/10 | 0 |
| Revised rule-first | 20/20 | 10/10 | 10/10 | 0 |

User-local pilot (2026-12-09): revised architecture also passed 12/12 additional developer cases, with 12/12 optical formula checks on valid tasks across both sets and no external API attempts. Improvement came from deterministic parsing, not a demonstrated gain from LLM fallback. The original pilot informed fixes; neither set is an independent blind test. Physics checks share the same optical constants.

```bash
python3 -m unittest discover -s tests -v
python3 scripts/evaluate_s4_rule_first.py --output workspace/s5_eval.json
```

Use a fresh output filename. For repeatable acceptance without live API use `python3 scripts/verify_s5.py`. On 2026-12-10 a reconstructed RC1+S3/S4 copy passed 195 tests, skipped 10 (optional tmm and unavailable Copilot inputs), failed 0; 32/32 offline pilot cases reproduced. The current user's final checkout and hosted CI must still be verified. See [delivery report](docs/S5_DELIVERY.md) and [release checklist](docs/S5_RELEASE_CHECKLIST.md).

## Scope and repository map

- `rd_agent/`: planner, parameter extraction, scientific tools, storage, CLI and local UI.
- `examples/`: structured task inputs. `tests/`: regression suite. `scripts/`: evaluation/verification.
- EVA evidence retrieval and training eligibility require separate Copilot exports. Not a transparent-EVA performance predictor; full PDF extraction is a separate project.
- Optical NL POC: single uniform MgF2 ordinary-index layer, N-BK7, normal incidence, 400–700 nm, supported grammar and constraints; no back surface, scattering or real process validation.
- Hydrogel: retrospective modeling/replay; actual pinned CSV rerun and broader data validation remain open.
- Optional LLM review suggestions never authorize unverified tasks. General natural-language understanding, independent blind evaluation, full real-data validation and experimental confirmation are not established.

Historical RC1 documentation and `RELEASE_MANIFEST.json` describe the original snapshot, not the hashes or acceptance status of this incremental version. Historical instructions: [RC1](docs/README_RC1_ORIGINAL.md), [S4 architecture](docs/S4_RULE_FIRST.md). Keep RC status. Do not publish employer data, secret keys or restricted third-party materials. The project-owned software is provided under the [MIT License](LICENSE). Third-party materials are excluded from that grant; see [third-party notices](THIRD_PARTY_NOTICES.md). Detailed hydrogel replay reference data are excluded from the intended public snapshot. Publication remains subject to rights and history review.

# v0.7.0 bounded scientific agent

## Purpose and boundary
This release converts validated deterministic tools into a controlled, auditable workflow. It does not add new scientific models. A task is a JSON object containing task_id, request, parameters and optional explicit intent. Parameters must be supplied by the user; the offline rule classifier or optional external LLM may choose only a predefined intent. They cannot invent material values, select arbitrary tools, issue shell commands, read arbitrary paths, or edit source records. Natural language with ambiguous/multiple matching intents is rejected by the rule router. Explicit intent is a user override; the system does not guarantee semantic equivalence between free text and structured parameters. Users must review the complete plan, including parameters. The system intentionally avoids unrestricted autonomy.

| Intent | Tool sequence |
|---|---|
| evidence_search | query_samples |
| data_summary | dataset_summary |
| training_readiness | query_samples -> training_pre_screen |
| optical_forward | optical_spectrum |
| optical_inverse | optical_inverse_design |
| hydrogel_benchmark | hydrogel_benchmark (local pinned CSVs only) |
| hydrogel_replay | hydrogel_replay (local pinned CSVs only) |

Each plan has a SHA256 digest over canonical JSON; execution checks both the plan digest and the allowed workflow structure. Approval means the caller supplies the exact reviewed plan digest. It is an accidental-change guard, not a signature, authentication or adversarial tamper protection mechanism. It does not pin the mutable DB content or local runtime configuration; use the same reviewed input environment. Data directory/file selection is provided explicitly by the CLI operator, never the planner. The four hydrogel data files retain their pinned blob checks. Result digests support comparison, not security attestation. All underlying tool scientific boundaries continue to apply. No training authorization from pre-screen.

## Status and traces
`COMPLETED` means tools completed, not a product achieved performance. `INSUFFICIENT_EVIDENCE`, `INVALID_INPUT`, `ERROR` stop the pipeline. `NO_FEASIBLE_DESIGN` reports a successfully executed grid with no feasible point. The trace contains complete tool outputs with input arguments, step number and SHA256. No LLM generates or rewrites numbers. JSON may contain research data; keep it local if confidential. Outputs do not overwrite existing files. CLI status codes: 0 complete, 3 expected no-feasible/insufficient evidence, 2 invalid, 1 tool error.

## External LLM adapter
Optional OpenAI Chat Completions request sends only task text, parameter names and allowed intent labels. Requires explicit --planner openai and user-provided model name/API key. It is a narrow classifier, not a general parameter extractor; user-provided explicit intent bypasses it. Responses with unsupported intents or extra fields are rejected. Real network/API performance, provider compatibility and model routing accuracy are untested; mock tests only. Do not submit proprietary request text. Default offline route and deterministic execution do not require external services. No LangGraph dependency in v0.7. A state machine is not by itself an LLM agent; this is a controlled agent foundation.

## Actual validation
Run with original Copilot v1.0.0 directory and NumPy: 145 tests collected, 144 passed, one optional tmm skipped. 33 new tests. Six CLI executions using actual imported evidence records and existing optical examples matched expected outcomes (three completions and three expected stops). Real hydrogel replay through this workflow remains blocked by missing locally downloaded original CSVs; mock/fixture tests do not replace source-data reproduction. Evidence and optical examples are reused development cases, not independent benchmark. Full system comparison, ≥20 independent task evaluation, live LLM test and all previous scientific verification gaps remain pending. See release_evidence/v0_7_0/.

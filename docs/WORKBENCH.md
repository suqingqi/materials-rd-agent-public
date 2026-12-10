# v0.8.0 local workbench

## Purpose
Expose the existing bounded scientific workflow through one browser interface. No new materials, scientific models, or optimization algorithms. Seven pre-defined tasks: evidence query, LOI pre-screen, optical forward, optical inverse, deliberately infeasible optical design, hydrogel benchmark, hydrogel replay. The evidence workflow is retrieval and readiness, not the full Copilot PDF ingestion or arbitrary formulation screening. The published hydrogel protocol is fixed, not yet a general-purpose experiment scheduler.

## Start
Python 3.10+; from the extracted project directory:

```bash
python3 -m rd_agent.workbench
```

Visit http://127.0.0.1:8765 in a browser; choose optical forward/inverse; generate a plan, review, check the approval box, execute. No API key or third-party Python package is required for these tasks. Ctrl+C stops the local server. If the port is occupied use `--port 8766` and the printed URL. Use the exact `127.0.0.1` URL, not `localhost` (Host validation).

### Evidence data (optional)
Import the previously extracted Copilot v1.0.0 package using a separate local database, then restart workbench with it:

```bash
python3 -m rd_agent.db_cli --db materials.sqlite3 import-copilot --copilot "/actual/path/to/materials_rd_copilot_v1_0_0"
python3 -m rd_agent.workbench --db materials.sqlite3
```

The UI cannot import PDFs or update the DB. It preserves original evidence, review flags, missing values and measurement units. A passed pre-screen is not permission to train.

### Hydrogel data (optional)

```bash
python3 -m pip install -r requirements-hydrogel.txt
python3 -m rd_agent.hydrogel_cli --download --data-dir hydrogel_data --output hydrogel_benchmark.json
python3 -m rd_agent.workbench --db materials.sqlite3 --hydrogel-dir hydrogel_data
```

Omit `--db` if not configured. The download and benchmark must be initiated by the user, and the four source files are pinned by Git blob hashes. If files are missing, the workflow stops; it never fills results using a stored reference trace. The published source data are not included. Data reuse permission and detailed composition basis are still pending; inspect source license before redistribution. The historical evaluation is not a new experiment.

## Interface
Select one supported task, use common input controls or expand structured JSON, generate the exact plan, review and explicitly approve it. The browser binds approval to the returned plan ID. Editing inputs invalidates the UI approval; server rejects mismatched IDs. The server stores up to 12 plans and 12 completed records in memory (not a durable project manager), and includes run timestamp, elapsed time, raw execution trace, and warnings. Export JSON or Markdown to save a record; exports may contain sensitive research data. No automatic uploads, downloads, network model calls or experiment writes occur. Current UI selects an explicit intent; it is not conversational LLM routing. JSON advanced parameters are scientific inputs, not executable code.

## Architecture / security boundary
`rd_agent/workbench.py`: Python standard library HTTPServer, loopback only, single-user sequential service. Static assets under `rd_agent/web_ui`. The seven workflows reuse `make_plan`, `execute`, and `ScientificTools`. API: `GET /api/settings`, `GET /api/history`, `GET /api/history/<run_id>`, `POST /api/plan`, `POST /api/run`. POST requires session token; exact host and same-origin checks, body size bound, no file-path inputs via API, restrictive CSP; data directories chosen at process launch only. No claim of production security: do not expose remotely, do not run with sensitive data on a shared untrusted machine, and do not use as a multi-user service. Plan IDs bind arguments but do not lock database snapshots or authenticate humans. UI state is temporary; exported results preserve full trace, no persistent project history yet.

## Validation
Actual Copilot v1.0.0 21-row import; seven Workspace task outcomes in `release_evidence/v0_8_0/workspace_cases.json`, full task runs alongside. Evidence search, optical forward and inverse complete. Readiness, impossible optical target and both hydrogel tasks correctly stop (hydrogel data not present). 165 automated tests with actual Copilot root: 164 passed, one external tmm skipped. 20 new workbench tests including actual HTTP calls. Node syntax check passed. Browser attempt blocked by container Chromium administrator policy; front-end rendering, clicks and browser downloads NOT verified. No screenshot claimed. Optional local acceptance:

```bash
python3 -m pip install playwright
python3 -m playwright install chromium
export COPILOT_ROOT="/actual/path/to/materials_rd_copilot_v1_0_0"
PYTHONPATH=. python3 scripts/verify_workbench_browser.py
```

This script creates a temporary test database and exercises all seven examples (without hydrogel files), approval, two exports, history, and edited parameters. `CHROMIUM_PATH` can select an existing browser. It must be run on a normal local machine; it is not part of the dependency-free runtime. Manual equivalent: run the optical inverse case, verify 101 designs / 32 feasible / 94 nm, edit a parameter and verify approval is cleared, export a JSON and MD and reopen them; then run remaining cases with applicable source data.

## Pending gates
Browser UI acceptance; live LLM API; Python reproduction of real hydrogel benchmark and replay; tmm external comparison; EVA full retrain; source human verification; dataset details/permissions; independent >=20 task evaluation and comparison with general LLM and RAG. No actual experiment or quantified time savings claim. Next v0.9.0 is comparative evaluation and closure of reproducible blockers, not additional features.

# Bank of Dan Support Assistant — Synthetic Arize Demo

Single-agent (OpenAI-shaped) banking support assistant. Synthetic OpenInference traces for Arize AX.

- **200 traces**, all HTTP 200 / span status OK (`http.status_code=200` on the root CHAIN span).
- **20% (40) are non-answers**: deflection, off-topic answer, generic filler, pointless clarification, false security refusal.
- **No evaluations** are attached. Ground truth is in `trace_ground_truth.csv` (local only, never uploaded).
- **Dataset** `acme_bank_eval_set`: `user_input`, `account_context`, `expected_output` (24 rows).
- **Prompt Hub** `acme_bank_support_assistant`: v1.0 (baseline, defers to support) and v2.0 (grounded, answer-first).

## Run
From the repo root, `make setup` does all of this for every demo (see the root README). Standalone:
```bash
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements.txt
cp .env.example .env   # set ARIZE_SPACE_ID and ARIZE_API_KEY
.venv/bin/python generator.py traces --test            # 1 trace
.venv/bin/python generator.py traces --count 200       # 200 traces (seed 7 = reproducible)
.venv/bin/python generator.py dataset --upload
.venv/bin/python generator.py prompts --upload
```

## In Arize
Project `acme_bank_support_synthetic`: every trace looks healthy; read the Output column to spot non-answers.
Prompt Playground: open `acme_bank_support_assistant`, attach `acme_bank_eval_set`, compare v1.0 vs v2.0
(`user_input` and `account_context` auto-bind to the dataset columns).

## Web app (UI-driven traffic)
```bash
.venv/bin/python app.py          # http://localhost:8000, traces -> project Bank of Dan
```
All traffic is generated from the UI: the **Traffic simulator** panel sends N requests (default 200; all HTTP 200,
exactly 20% non-answers, no evals), and the **Bank of Dan Assistant** chat sends one real request per question.
Each load run writes its ground truth to `runs/run_<id>_ground_truth.csv` (local only).

# Fernhill Market: shopping assistant demo

Fictional retailer with an AI shopping assistant ("Fern"). Every request is HTTP 200 with OK spans and no evals on the
traces. About 20% of answers (prompt v1.0) fail the shopper. Switch to v2.0 for about 5%.

## Run
```bash
cd retail_fernhill
../acme_bank_support/.venv/bin/python app.py --dry-run     # no Arize export, http://localhost:8001
../acme_bank_support/.venv/bin/python app.py               # traces -> Arize project "Fernhill Market"
```
Keys come from `retail_fernhill/.env`, then the project root `.env`, then `acme_bank_support/.env`.
Open `http://localhost:8001/?presenter` to start with Presenter tools expanded. `?view=mobile` opens the phone view.

## Arize assets (nothing is created until you run this)
```bash
../acme_bank_support/.venv/bin/python generator.py dataset --upload   # dataset fernhill_shopping_eval_set
../acme_bank_support/.venv/bin/python generator.py prompts --upload   # Prompt Hub fernhill_shopping_assistant v1.0, v2.0
../acme_bank_support/.venv/bin/python generator.py traces --count 200 # headless alternative to the UI
```

## Check
`cd .. && acme_bank_support/.venv/bin/python -m _core.selftest retail_fernhill` verifies exact failure counts, span nesting and 200/OK on every span.

## Failure modes (answer key in `runs/run_<id>_ground_truth.csv`, local only)
deflect, off_topic, generic, clarify, false_refusal, plus two retail-specific confident-wrong modes:
`stock_overclaim` (says an item is in stock in every size) and `wrong_policy` (quotes a 14-day return window with a fee).

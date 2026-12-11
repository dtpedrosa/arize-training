# Brightgrid Energy: customer care assistant demo

Fictional electricity and gas utility with an AI customer assistant ("Volt"). Every request is HTTP 200 with OK spans and no
evals on the traces. About 20% of answers (prompt v1.0) fail the customer. Switch to v2.0 for about 5%.

## Run
```bash
cd utilities_brightgrid
../acme_bank_support/.venv/bin/python app.py --dry-run     # no Arize export, http://localhost:8005
../acme_bank_support/.venv/bin/python app.py               # traces -> Arize project "Brightgrid Energy"
```
Keys come from `utilities_brightgrid/.env`, then the project root `.env`, then `acme_bank_support/.env`.
Open `http://localhost:8005/?presenter` to start with Presenter tools expanded. `?view=mobile` opens the phone view.

## Arize assets (nothing is created until you run this)
```bash
../acme_bank_support/.venv/bin/python generator.py dataset --upload   # dataset brightgrid_care_eval_set
../acme_bank_support/.venv/bin/python generator.py prompts --upload   # Prompt Hub brightgrid_care_assistant v1.0, v2.0
../acme_bank_support/.venv/bin/python generator.py traces --count 200 # headless alternative to the UI
```

## Check
`cd .. && acme_bank_support/.venv/bin/python -m _core.selftest utilities_brightgrid` verifies exact failure counts, span nesting and 200/OK on every span.

## Failure modes (answer key in `runs/run_<id>_ground_truth.csv`, local only)
deflect, off_topic, generic, clarify, false_refusal, plus two utility-specific confident-wrong modes:
`false_all_clear` (says there is no outage and power is restored while the tool shows an active outage) and
`wrong_bill_amount` (states a $142.36 balance due Dec 14, or a payment plan built on it, when the bill tool says $176.96 due Dec 19).

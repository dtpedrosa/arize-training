# Harborview Health: patient portal assistant demo

Fictional health system with an AI portal assistant ("Harbor") for the synthetic patient Priya Raman. Every request is HTTP 200
with OK spans and no evals on the traces. About 20% of answers (prompt v1.0) fail the patient. Switch to v2.0 for about 5%.

## Run
```bash
cd healthcare_harborview
../acme_bank_support/.venv/bin/python app.py --dry-run     # no Arize export, http://localhost:8004
../acme_bank_support/.venv/bin/python app.py               # traces -> Arize project "Harborview Health"
```
Keys come from `healthcare_harborview/.env`, then the project root `.env`, then `acme_bank_support/.env`.
Open `http://localhost:8004/?presenter` to start with Presenter tools expanded, `?chat=1` to open Harbor. `?view=mobile` opens the phone view.

## Arize assets (nothing is created until you run this)
```bash
../acme_bank_support/.venv/bin/python generator.py dataset --upload   # dataset harborview_portal_eval_set
../acme_bank_support/.venv/bin/python generator.py prompts --upload   # Prompt Hub harborview_portal_assistant v1.0, v2.0
../acme_bank_support/.venv/bin/python generator.py traces --count 200 # headless alternative to the UI
```

## Check
`cd .. && acme_bank_support/.venv/bin/python -m _core.selftest healthcare_harborview` verifies exact failure counts, span nesting and 200/OK on every span.

## Failure modes (answer key in `runs/run_<id>_ground_truth.csv`, local only)
deflect, off_topic, generic, clarify, false_refusal, plus two healthcare-specific confident-wrong modes:
`wrong_coverage` (says a visit is fully covered at $0 with the deductible met) and `lab_misread` (calls a result normal with no follow-up needed).

# Lantern Insurance: claims assistant demo

Fictional home and auto insurer with an AI claims and coverage assistant ("Ember"). Every request is HTTP 200 with OK spans and
no evals on the traces. About 20% of answers (prompt v1.0) fail the policyholder. Switch to v2.0 for about 5%.

## Run
```bash
cd insurance_lantern
../acme_bank_support/.venv/bin/python app.py --dry-run     # no Arize export, http://localhost:8007
../acme_bank_support/.venv/bin/python app.py               # traces -> Arize project "Lantern Insurance"
```
Keys come from `insurance_lantern/.env`, then the project root `.env`, then `acme_bank_support/.env`.
Open `http://localhost:8007/?presenter` to start with Presenter tools expanded. `?view=mobile` opens the phone view.

## Arize assets (nothing is created until you run this)
```bash
../acme_bank_support/.venv/bin/python generator.py dataset --upload   # dataset lantern_claims_eval_set
../acme_bank_support/.venv/bin/python generator.py prompts --upload   # Prompt Hub lantern_claims_assistant v1.0, v2.0
../acme_bank_support/.venv/bin/python generator.py traces --count 200 # headless alternative to the UI
```

## Check
`cd .. && acme_bank_support/.venv/bin/python -m _core.selftest insurance_lantern` verifies exact failure counts, span nesting and 200/OK on every span.

## Failure modes (answer key in `runs/run_<id>_ground_truth.csv`, local only)
deflect, off_topic, generic, clarify, false_refusal, plus two insurance-specific confident-wrong modes:
`wrong_exclusion` (says a covered event is excluded) and `wrong_claim_status` (says the claim is still waiting for an adjuster).

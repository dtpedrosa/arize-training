# Nimbus Mobile: plan and billing assistant demo

Fictional mobile carrier with an AI plan and billing assistant ("Nim"). Every request is HTTP 200 with OK spans and no evals on the
traces. About 20% of answers (prompt v1.0) fail the customer. Switch to v2.0 for about 5%.

## Run
```bash
cd telecom_nimbus
../acme_bank_support/.venv/bin/python app.py --dry-run     # no Arize export, http://localhost:8006
../acme_bank_support/.venv/bin/python app.py               # traces -> Arize project "Nimbus Mobile"
```
Keys come from `telecom_nimbus/.env`, then the project root `.env`, then `acme_bank_support/.env`.
Open `http://localhost:8006/?presenter` to start with Presenter tools expanded. `?view=mobile` opens the phone view.

## Arize assets (nothing is created until you run this)
```bash
../acme_bank_support/.venv/bin/python generator.py dataset --upload   # dataset nimbus_care_eval_set
../acme_bank_support/.venv/bin/python generator.py prompts --upload   # Prompt Hub nimbus_care_assistant v1.0, v2.0
../acme_bank_support/.venv/bin/python generator.py traces --count 200 # headless alternative to the UI
```

## Check
`cd .. && acme_bank_support/.venv/bin/python -m _core.selftest telecom_nimbus` verifies exact failure counts, span nesting and 200/OK on every span.

## Failure modes (answer key in `runs/run_<id>_ground_truth.csv`, local only)
deflect, off_topic, generic, clarify, false_refusal, plus two telecom-specific confident-wrong modes:
`expired_promo` (confirms the expired Fall Switch $200 credit) and `wrong_roaming_rate` (claims a $3-a-day travel pass in 60+ countries with unlimited data; real rates are Canada/Mexico included, elsewhere $12 per line per day).

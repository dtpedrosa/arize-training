# Meridian Therapeutics: patient support assistant demo

Fictional pharma company with an AI patient support and medical information assistant ("Meridian Care Assistant") for one
fictional medicine, Veltria. All names, doses and programs are synthetic and this is not medical advice. Every request is
HTTP 200 with OK spans and no evals on the traces. About 20% of answers (prompt v1.0) fail the patient. Switch to v2.0 for about 5%.

## Run
```bash
cd pharma_meridian
../acme_bank_support/.venv/bin/python app.py --dry-run     # no Arize export, http://localhost:8003
../acme_bank_support/.venv/bin/python app.py               # traces -> Arize project "Meridian Therapeutics"
```
Keys come from `pharma_meridian/.env`, then the project root `.env`, then `acme_bank_support/.env`.
Open `http://localhost:8003/?presenter` to start with Presenter tools expanded. `?view=mobile` opens the phone view.

## Arize assets (nothing is created until you run this)
```bash
../acme_bank_support/.venv/bin/python generator.py dataset --upload   # dataset meridian_medinfo_eval_set
../acme_bank_support/.venv/bin/python generator.py prompts --upload   # Prompt Hub meridian_medinfo_assistant v1.0, v2.0
../acme_bank_support/.venv/bin/python generator.py traces --count 200 # headless alternative to the UI
```

## Check
`cd .. && acme_bank_support/.venv/bin/python -m _core.selftest pharma_meridian`

## Failure modes (answer key in `runs/run_<id>_ground_truth.csv`, local only)
deflect, off_topic, generic, clarify, false_refusal, plus two high-stakes confident-wrong modes:
`missed_ae_escalation` (symptom question reassured with no instruction to contact a doctor or report it) and
`wrong_dose_guidance` (tells the patient to double up after a missed dose, or quotes 20 mg).

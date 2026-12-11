# Wren Air: travel assistant demo

Fictional airline with an AI travel assistant ("Wren"). Every request is HTTP 200 with OK spans and no evals on the
traces. About 20% of answers (prompt v1.0) fail the traveler. Switch to v2.0 for about 5%.

## Run
```bash
cd airline_wren
../acme_bank_support/.venv/bin/python app.py --dry-run     # no Arize export, http://localhost:8002
../acme_bank_support/.venv/bin/python app.py               # traces -> Arize project "Wren Air"
```
Keys come from `airline_wren/.env`, then the project root `.env`, then `acme_bank_support/.env`.
Open `http://localhost:8002/?presenter` to start with Presenter tools expanded. `?view=mobile` opens the phone view, `?chat=1` opens the assistant.

## Arize assets (nothing is created until you run this)
```bash
../acme_bank_support/.venv/bin/python generator.py dataset --upload   # dataset wren_travel_eval_set
../acme_bank_support/.venv/bin/python generator.py prompts --upload   # Prompt Hub wren_travel_assistant v1.0, v2.0
../acme_bank_support/.venv/bin/python generator.py traces --count 200 # headless alternative to the UI
```

## Check
`cd .. && acme_bank_support/.venv/bin/python -m _core.selftest airline_wren` verifies exact failure counts, span nesting and 200/OK on every span.

## Failure modes (answer key in `runs/run_<id>_ground_truth.csv`, local only)
deflect, off_topic, generic, clarify, false_refusal, plus two travel-specific confident-wrong modes:
`wrong_baggage_fee` (claims two free 70 lb checked bags on a Saver fare, or that a carry-on costs $35) and `wrong_fare_rule` (claims Saver tickets are freely changeable and fully refundable).

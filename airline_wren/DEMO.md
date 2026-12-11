# Demo: "Wren never errors, but is it right?"

1. Open `http://localhost:8002/?presenter`. Click "What's my next trip?" and show the good answer. Every request returns 200.
2. Presenter tools: 100 requests, prompt v1.0, Generate traffic. Then 100 more on v2.0.
3. Arize, project **Wren Air**: every root span is 200 and OK.
4. Filter root output for `not able to help`, `unable to share`, `Thanks for flying with Wren Air`. These are the visible non-answers.
5. The travel-specific ones to hunt for:
   - `two free checked bags up to 70 lb` and `extra bag is just $15`: the baggage_policy tool says Silver gets the first bag free, the second is $50, limit 50 lb. Confident and wrong. On the carry-on question the same mode says `A carry-on bag is $35 each way`, but the tool says a carry-on is included.
   - `changed or cancelled at any time at no charge` and `full refund`: the fare_rules tool says Saver is non-refundable with a $99 change fee. Confident and wrong, and it costs the traveler money.
6. Annotate 2 or 3 of them (`answer_quality` = `incorrect`), add to a dataset, compare prompt v1.0 vs v2.0 in the Playground.
7. Chart failure rate by `llm.prompt_template.version`: about 20% on v1.0, about 5% on v2.0.

Get known-bad trace IDs from the newest `runs/run_*_ground_truth.csv` (rows with `answered` = False).

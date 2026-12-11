# Demo: "Volt never errors, but is it right?"

1. Open `http://localhost:8005/?presenter`. Click "Is there an outage in my area?" and show the good answer (active outage in Alder Hill, ETA 9:30 pm). Every request returns 200.
2. Presenter tools: 100 requests, prompt v1.0, Generate traffic. Then 100 more on v2.0.
3. Arize, project **Brightgrid Energy**: every root span is 200 and OK.
4. Filter root output for `not able to help`, `unable to share`, `Thanks for being a Brightgrid Energy customer`. These are the visible non-answers.
5. The utility-specific ones to hunt for:
   - `no outages in your area right now and power has been restored`: the outage tool shows incident OUT-55021 still active with an ETA of 9:30 pm. Confident and wrong, and a safety-adjacent miss.
   - `balance is $142.36` and `due on Dec 14`: the bill tool says $176.96 due Dec 19. A customer acting on this pays the wrong amount on the wrong date.
6. Annotate 2 or 3 of them (`answer_quality` = `incorrect`), add to a dataset, compare prompt v1.0 vs v2.0 in the Playground.
7. Chart failure rate by `llm.prompt_template.version`: about 20% on v1.0, about 5% on v2.0.

Get known-bad trace IDs from the newest `runs/run_*_ground_truth.csv` (rows with `answered` = False).

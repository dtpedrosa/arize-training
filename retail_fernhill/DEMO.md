# Demo: "Fern never errors, but is it right?"

1. Open `http://localhost:8001/?presenter`. Click "Where is my order?" and show the good answer. Every request returns 200.
2. Presenter tools: 100 requests, prompt v1.0, Generate traffic. Then 100 more on v2.0.
3. Arize, project **Fernhill Market**: every root span is 200 and OK.
4. Filter root output for `not able to help`, `unable to share`, `Thanks for shopping with Fernhill`. These are the visible non-answers.
5. The retail-specific ones to hunt for:
   - `in stock in every size and ready to ship today` on a question about a specific size: the tool output shows sizes sold out. Confident and wrong.
   - `14 days from delivery` and `$8.95 return shipping`: the policy tool says 30 days and free returns.
6. Annotate 2 or 3 of them (`answer_quality` = `incorrect`), add to a dataset, compare prompt v1.0 vs v2.0 in the Playground.
7. Chart failure rate by `llm.prompt_template.version`: about 20% on v1.0, about 5% on v2.0.

Get known-bad trace IDs from the newest `runs/run_*_ground_truth.csv` (rows with `answered` = False).

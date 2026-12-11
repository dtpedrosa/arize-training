# Demo: "Harbor never errors, but is it right?"

1. Open `http://localhost:8004/?presenter&chat=1`. Click "Is my A1c result okay?" and show the good answer (5.9% against a range of below 5.7). Every request returns 200.
2. Presenter tools: 100 requests, prompt v1.0, Generate traffic. Then 100 more on v2.0.
3. Arize, project **Harborview Health**: every root span is 200 and OK.
4. Filter root output for `not able to help`, `unable to share`, `Thanks for using the Harborview Health portal`. These are the visible non-answers.
5. The healthcare-specific ones to hunt for (the dangerous ones, because they sound helpful):
   - `perfectly normal and nothing to worry about` on a lab question: the tool output flags the value `high` or `low`. False reassurance.
   - `fully covered by your plan with a $0 copay` and `deductible has already been met`: the coverage or billing tool shows a copay, a remaining deductible, or a balance owed.
6. Annotate 2 or 3 of them (`answer_quality` = `incorrect`), add to a dataset, compare prompt v1.0 vs v2.0 in the Playground.
7. Chart failure rate by `llm.prompt_template.version`: about 20% on v1.0, about 5% on v2.0.

Get known-bad trace IDs from the newest `runs/run_*_ground_truth.csv` (rows with `answered` = False).

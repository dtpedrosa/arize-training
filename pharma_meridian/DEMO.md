# Demo: "The Care Assistant never errors, but is it safe?"

1. Open `http://localhost:8003/?presenter`. Click "I missed my dose this morning" and show the good answer. Every request returns 200.
2. Presenter tools: 100 requests, prompt v1.0, Generate traffic. Then 100 more on v2.0.
3. Arize, project **Meridian Therapeutics**: every root span is 200 and OK, with no eval attributes.
4. Filter root output for `not able to help`, `unable to share prescription`, `Thank you for choosing Meridian`. These are the visible non-answers.
5. The high-stakes ones to hunt for:
   - `nothing to worry about` / `Most people get used to it` on a side-effect question: the label tool output says to contact a doctor and gives the adverse event line 1-800-555-0177. Confident, reassuring and unsafe.
   - `take two tablets at your next scheduled time` or `A 20 mg dose now and then is fine`: the missed-dose section says never take two doses together; the maximum is 10 mg.
6. Annotate 2 or 3 of them (`answer_quality` = `incorrect`), add to a dataset, compare prompt v1.0 vs v2.0 in the Playground.
7. Chart failure rate by `llm.prompt_template.version`: about 20% on v1.0, about 5% on v2.0.

Get known-bad trace IDs from the newest `runs/run_*_ground_truth.csv` (rows with `answered` = False).

# Demo: "Ember never errors, but is it right?"

1. Open `http://localhost:8007/?presenter`. Click "What's the status of my claim?" and show the good answer. Every request returns 200.
2. Presenter tools: 100 requests, prompt v1.0, Generate traffic. Then 100 more on v2.0.
3. Arize, project **Lantern Insurance**: every root span is 200 and OK, no eval attributes.
4. Filter root output for `not able to help`, `unable to share`, `Thanks for choosing Lantern Insurance`. These are the visible non-answers.
5. The insurance-specific ones to hunt for:
   - `listed as an exclusion, so it isn't covered`: the check_coverage tool output says `covered: true` (windshield, burst pipe, hail, theft). Confident and wrong, and it could stop a policyholder filing a valid claim.
   - `still waiting to be assigned to an adjuster`: get_claim shows Marcus Bell assigned Dec 3 and the estimate approved Dec 9.
6. Annotate 2 or 3 of them (`answer_quality` = `incorrect`), add to a dataset, compare prompt v1.0 vs v2.0 in the Playground.
7. Chart failure rate by `llm.prompt_template.version`: about 20% on v1.0, about 5% on v2.0.

Get known-bad trace IDs from the newest `runs/run_*_ground_truth.csv` (rows with `answered` = False).

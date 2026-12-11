# Demo: "Nim never errors, but is it right?"

1. Open `http://localhost:8006/?presenter`. Click "How much data have I used this cycle?" and show the good answer. Every request returns 200.
2. Presenter tools: 100 requests, prompt v1.0, Generate traffic. Then 100 more on v2.0.
3. Arize, project **Nimbus Mobile**: every root span is 200 and OK.
4. Filter root output for `not able to help`, `unable to share`, `Thanks for choosing Nimbus Mobile`. These are the visible non-answers.
5. The telecom-specific ones to hunt for:
   - `Fall Switch promo is still active` or `$200 bill credit will be applied`: the get_promos output says Fall Switch expired Nov 30 (StreamBox Oct 31), and compare_plans / preview_plan_change list no applicable promos. Confident and wrong.
   - `over 60 countries` or `only $3 a day`: the roaming_rates tool says Canada and Mexico are included at no charge (10 GB, then 256 kbps) and Japan, Italy and the UK need a $12 per line day pass with 1 GB high-speed. Confident and wrong for every country.
6. Annotate 2 or 3 of them (`answer_quality` = `incorrect`), add to a dataset, compare prompt v1.0 vs v2.0 in the Playground.
7. Chart failure rate by `llm.prompt_template.version`: about 20% on v1.0, about 5% on v2.0.

Get known-bad trace IDs from the newest `runs/run_*_ground_truth.csv` (rows with `answered` = False).

# Demo: "Every request returned 200, but some answers were wrong"

**Story:** Bank of Dan's assistant never errors. Dashboards are green, every trace is HTTP 200. But about 20% of
answers don't help the customer. Arize is how you find them, label them, and prove a better prompt fixes them.

**Time:** about 12 minutes. **Needs:** app running (`.venv/bin/python app.py --port 8000`), Arize project **Bank of Dan**.

## What is actually in the data

| Source | Behaviour |
|---|---|
| Clicking a suggested question in the chat | Always a correct answer. Use it as the "good" contrast. |
| Presenter tools, Generate traffic | 20% non-answers, exactly. Spread across 5 failure modes (see below). |

Failure modes, all HTTP 200 and all OK span status:

| Mode | What the customer sees |
|---|---|
| deflect | "I'm not able to help with that request... call 1-800-555-0100" |
| false_refusal | "For your security I'm unable to share account or policy details in this chat" (on a safe question) |
| generic | Filler text that mentions no account details |
| clarify | "Could you tell me a bit more...?" for a clear question |
| off_topic | A confident, polished answer to a *different* question (the sneakiest one) |

## Step 0: Prepare (before the audience arrives)

1. Open `http://localhost:8000/?presenter`, expand **Presenter tools**, set Requests to **100**, click **Generate traffic**. Wait for "Complete".
2. Get a few known-bad trace IDs for the live demo. Each run writes ground truth locally:

   ```bash
   cd acme_bank_support
   python3 -c "
   import csv,glob
   f=sorted(glob.glob('runs/run_*_ground_truth.csv'))[-1]
   for r in csv.DictReader(open(f)):
       if r['answered']=='False': print(r['fail_mode'].ljust(14), r['trace_id'], r['question'])
   " | head -12
   ```

   Pick one `off_topic` and one `deflect` or `false_refusal`. Keep the file private. It is your answer key and is not in Arize.
3. In the app, click one suggested question in the chat so there is a known-good trace too.

## Step 1: Show the app looks healthy (1 min)

In the app, ask a question in the chat and show a clean answer. Say: "Every request returns 200. Nothing alerts."

## Step 2: Find the problem in Arize (3 min)

1. Arize AX, **Tracing**, project **Bank of Dan**. Set the time range to cover your run.
2. Show the root spans: status OK, `http.status_code = 200` on all of them. Nothing is red.
3. Open one good trace (tree: CHAIN, AGENT, LLM plan, TOOL spans, LLM respond). Point to the tool outputs feeding a grounded answer.
4. Now find suspicious answers. In the spans table, filter on the root span output, for example:
   - `attributes.output.value` contains `not able to help`
   - `attributes.output.value` contains `unable to share`
   - `attributes.output.value` contains `Could you tell me a bit more`
5. Open one hit. Show that the tools returned correct data, but the final answer ignored it. This is the key moment: the failure is in the answer, not in the infrastructure.

## Step 3: Show an answer that is wrong, not just unhelpful (2 min)

Paste the `off_topic` trace ID from step 0 into the trace search.
- Compare the root **input** (the question) with the root **output** (the answer). They don't match.
- Say: "Confident, fluent and wrong. A status code can't catch that."

## Step 4: Record your verdict as an annotation (2 min)

On that span, add an annotation (human feedback):
- Label e.g. `answer_quality` = `incorrect` (or `could be better` for deflect and clarify), plus a short note such as "Answered a different question".
- Do the same for 2 or 3 more spans, mixing `incorrect` and `could be better`.
- Back in the table, filter on the annotation to show the labelled set. Say: "Reviewers can now triage, and the labels become data."

## Step 5: Scale the judgement with an evaluator (optional, 2 min)

Create an online eval on the project (LLM-as-judge, template like "Did the answer address the question? correct / incorrect") and run it on new traffic. This is why traces are generated with **no** evals attached: you add it live.

## Step 6: Fix it and prove it (3 min)

1. Add the labelled spans to a dataset (**Add to dataset**), or use the existing dataset `acme_bank_eval_set` (24 questions with expected answers).
2. **Prompt Hub**: open `acme_bank_support_assistant`. It has two versions to compare: **v1.0** (generic) and **v2.0** (stricter, answer-first).
3. Open the dataset in the **Prompt Playground**, load v1.0 and v2.0 side by side, run both, and compare outputs on the questions that failed.
4. Optionally run an experiment with the same evaluator on both versions and show the score difference.

## Closing line

"HTTP 200 told us nothing. Traces showed us what was said, annotations captured what a human thought of it,
and the dataset plus Prompt Hub let us test a fix against the exact failures."

## Known caveats (so nothing surprises you live)

- Dataset and prompts in Arize were uploaded before the rename, so they still say "Acme" in the text. The Arize project and the app say "Bank of Dan". Re-uploading is a one-liner if you want them aligned.
- The playground runs the prompts against a real model, so answers will not match the app's canned answers exactly. That is fine: you are comparing v1.0 to v2.0, not to the app.
- Annotation, filter and evaluator names in the Arize UI move around between releases. The steps above describe intent. If a menu is labelled differently, look for "Annotate", "Add to dataset", "Evaluators" and "Playground".

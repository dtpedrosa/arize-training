# Dashboard spec: "Bank of Dan: Answer Quality"

The `ax` CLI has no dashboard command, so build this one in the Arize UI (**Dashboards → New dashboard**).
Data source for every widget: project **Bank of Dan**, root spans only (filter `parent_id is null`, or span kind = CHAIN).

## What the data shows (217 root traces, 2026-12-09)

| Signal | Value |
|---|---|
| HTTP status | 217 of 217 are 200 |
| Span status | 217 of 217 are OK |
| Evaluator "Bank of Dan Inappropriate Refusal" | 37 `inappropriate_refusal`, 180 `appropriate_response` (17.1% bad) |
| Non-answers visible in output text | 33 (deflect 9, false_refusal 8, clarify 8, generic 8) |
| Evaluator catches beyond text patterns | 5 more, the `off_topic` answers that read as normal |
| Evaluator vs text patterns | 32 agree, 5 only the evaluator caught, 1 text-pattern hit the evaluator passed |
| Prompt version | all v1.0 (so no v2.0 comparison yet) |
| Latency (root) | p50 0.3 ms, p95 0.8 ms. Synthetic, so latency is not a useful story here |

Headline: infrastructure metrics are perfectly healthy while about 1 in 6 answers fails the quality eval.

## Widgets

Row 1, the contrast (the point of the demo)
1. **HTTP 200 rate**, statistic, `http.status_code = 200` as a share of all requests. Expect 100%.
2. **Answer quality failure rate**, statistic, share of root spans where eval `Bank of Dan Inappropriate Refusal` = `inappropriate_refusal`. Expect about 17%.
3. **Total requests**, statistic, count of root spans.

Row 2, trend
4. **Failure rate over time**, time series, same metric as widget 2, hourly buckets. Overlay HTTP 200 rate so the flat green line sits above the quality dip.
5. **Requests over time**, time series, count of root spans, split by eval label.

Row 3, where it fails
6. **Failures by question**, bar chart, count of `inappropriate_refusal` grouped by `input.value`, top 10. Shows which questions the assistant fails on most (balance, overdraft fee, $500 transactions).
7. **Failure type**, bar or pie, count grouped by a derived label. Arize cannot derive it from text, so either (a) filter four widgets on `output.value` contains `not able to help` / `unable to share` / `Could you tell me a bit more` / `Thank you for banking`, or (b) add an `answer_mode` attribute to the traces (see below).

Row 4, act on it
8. **Latest failing traces**, table, filter `eval = inappropriate_refusal`, columns: time, `input.value`, `output.value`, `session.id`, newest first. Click through to the trace.
9. **Prompt version comparison**, bar, failure rate grouped by `llm.prompt_template.version`. Today it shows one bar (v1.0). After you run traffic on v2.0 it becomes the proof slide.

## Optional improvement

Widget 7 is much cleaner if root spans carry the failure mode. I did not add it because the demo premise is that the app does not know it failed. If you want it only for the dashboard, say so and I'll add an `app.answer_mode` attribute to the trace generator (it would be a presenter-visible label, not something the UI shows).

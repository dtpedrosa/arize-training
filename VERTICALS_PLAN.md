# Plan: multi-vertical Arize demo apps

Goal: for each industry, a fictional company with an AI assistant, a UI you can interact with, and a load generator
(driven from that UI) that sends realistic OpenInference traces to Arize. Same story as Bank of Dan: every request is
HTTP 200, about 20% of answers fail the customer, and nothing in the UI or the traces says so.

## 1. Verticals and agent use cases

Wave 1 is the five you named plus two high-value extras. Wave 2 is optional.

| # | Vertical | Company (fictional, placeholder) | Agent use case | Tools the agent calls | Vertical-specific "silent" failure |
|---|---|---|---|---|---|
| 0 | Banking (done) | Bank of Dan | Customer support | balances, limits, fees, disputes | already built |
| 1 | Retail | Fernhill Market | Shopping assistant: find products, sizing, stock, order status, returns | search_catalog, check_inventory, get_order, start_return | Recommends an out-of-stock item; quotes the wrong return window |
| 2 | Airline | Wren Air | Travel booking assistant: search and rebook flights, baggage, check-in, delay compensation | search_flights, get_booking, fare_rules, baggage_policy | States the wrong baggage fee or fare rule for the ticket class |
| 3 | Pharma | Meridian Therapeutics | Patient support and medical information assistant, label-grounded: dosing and missed dose, interactions, side effects, copay and assistance programs | get_label_section, check_interaction, copay_program, pharmacy_locator | Misses an adverse-event report that should be escalated; gives dosing from the wrong product |
| 4 | Healthcare | Harborview Health | Patient portal assistant: appointments, plain-language lab results, coverage and bills, refills | find_slots, get_lab_result, check_coverage, refill_status | Refuses a safe lab-result explanation; mixes up coverage rules |
| 5 | Utilities | Brightgrid Energy | Customer assistant: outages, bill explanation, usage, payment plans, move in/out | outage_status, get_bill, get_usage, payment_plan | Says there is no outage while one is active in the area |
| 6 | Telecom | Nimbus Mobile | Plan and billing assistant: plan changes, data usage, roaming, device troubleshooting | get_plan, get_usage, roaming_rates, troubleshoot | Quotes a promo that has expired |
| 7 | Insurance | Lantern Insurance | Claims and coverage assistant: claim status, what is covered, start a claim | get_claim, check_coverage, start_claim, find_repair_shop | Says a covered event is excluded |

Wave 2 ideas: hospitality (hotel concierge), public sector (permits and benefits), higher education (student services),
enterprise IT/HR helpdesk (internal), automotive (service booking and warranty), real estate / mortgage.

Pharma is the use case I chose: it has the strongest "why observability matters" angle (wrong or missing safety
information), and every drug, label and program is fictional.

## 2. Architecture: shared core, thin verticals

Eight copies of one generator would drift apart. Instead:

```
arize-training/
  _core/                      shared engine and UI kit (no vertical content)
    tracer.py                 OpenInference single-agent trace tree, Arize registration
    failures.py               20% scenario builder + failure modes
    server.py                 stdlib HTTP server, /api/chat, /api/load/*, ground-truth CSVs
    arize_assets.py           dataset + Prompt Hub upload (v1.0 / v2.0)
    web/                      shared UI parts: assistant widget (pop-out, drag), presenter tools,
                              desktop/mobile preview switch
  acme_bank_support/          existing banking demo (unchanged for now)
  retail_fernhill/            one folder per vertical, runnable on its own
  airline_wren/
  pharma_meridian/
  healthcare_harborview/
  utilities_brightgrid/
  telecom_nimbus/
  insurance_lantern/
  hub/                        optional launcher page listing every demo
```

Each vertical folder contains:
- `vertical.py`: the whole spec. Brand, persona, 24+ question/answer rows with their tool calls and tool outputs, the failure texts, system prompts v1.0 and v2.0, port.
- `web/index.html`: its own UI, not a recolour (see section 3).
- `app.py`: a three-line launcher around `_core/server.py`.
- `generator.py` CLI (`traces | dataset | prompts | all`) for headless runs.
- `DEMO.md` (vertical-specific talk track), `DASHBOARD.md`, `README.md`, `.env.example`.
- `runs/` for the local ground-truth answer keys.

Ports: banking 8000, then 8001 to 8007 in the order above. One shared `.env` at the project root holds the Arize keys.

## 3. UI per vertical

Each UI follows the shape of the real product category, then gets the shared assistant, presenter tools, pop-out and
desktop/mobile switch.

| Vertical | UI shape |
|---|---|
| Retail | Storefront: product grid, order tracking card, cart; assistant as a shopping helper |
| Airline | Booking flow: search form, upcoming trip card, boarding pass, flight status |
| Pharma | Calm clinical reference: medication page, dosing schedule, support programs |
| Healthcare | Patient portal: upcoming appointments, recent results, messages, billing |
| Utilities | Usage chart, current bill, outage map card, payment plan |
| Telecom | Plan card, data meter, devices, roaming banner |
| Insurance | Policies list, open claim tracker, document upload card |

Design work uses Impeccable (one short brief per vertical, then craft, detector, desktop and phone screenshots).

## 4. Traffic and failure design

Kept from banking: HTTP 200 and OK status on every span, no `eval.*` on traces, root output equals the final answer,
exactly 20% non-answers per run, ground truth only in the local CSV.

Improvements I'd make for all verticals:
1. **Realistic latency, tokens and cost.** Banking spans run in under 1 ms, so latency and cost dashboards are meaningless. Add plausible LLM and tool timings, and token counts per span.
2. **Wrong-but-confident failures, not just non-answers.** Keep the five generic modes (deflect, off_topic, generic, clarify, false_refusal) and add one or two vertical-specific modes from the table above, so an evaluator has something richer to catch.
3. **Multi-turn sessions.** Two to four questions per session, so session-level views make sense.
4. **Prompt-version switch in Presenter tools.** v1.0 gives about 20% failures, v2.0 about 5%. Run traffic on v1.0, then v2.0, and the before/after chart builds itself in Arize.
5. **Load profiles:** steady, ramp, spike.

## 5. Arize assets per vertical (uploaded by the generator CLI)

- Project named after the company, dataset of the question bank with expected answers.
- Two system-prompt versions in Prompt Hub.
- A ready-to-paste LLM-as-judge evaluator template ("did the answer address the question?" tuned to the vertical).
- `DASHBOARD.md` spec (the CLI cannot create dashboards) and an annotation-queue suggestion.

## 6. Build phases

| Phase | What | Output |
|---|---|---|
| 0 | Extract `_core` from the banking generator and server. Prove parity: same trace tree, exactly 20%, same ground-truth format | Banking still works, now on the core |
| 1 | Pilot vertical: Retail, end to end including UI, upload and verification | You review it before the rest are built |
| 2 | Remaining wave 1 verticals in parallel, one agent each | Six more folders |
| 3 | Hub launcher page, per-vertical DEMO.md and DASHBOARD.md polish | One page to start any demo |

Verification for every vertical: dry-run of 200 requests gives exactly 40 failures; detector clean; desktop and phone
screenshots checked; a small live run lands in Arize with the right project name.

## 7. Decisions for you (defaults in bold)

1. Wave 1 scope: **all seven (Retail, Airline, Pharma, Healthcare, Utilities, Telecom, Insurance)**, or only your five?
2. Banking: **leave as is for now, migrate to `_core` after the pilot**, or migrate in Phase 0?
3. Brand names: **neutral fictional names above**, or the "... of Dan" pattern (Shop of Dan, Air of Dan...)?
4. Failure design: **add wrong-but-confident modes and realistic latency/tokens**, or keep it identical to banking?
5. Arize uploads: **generator CLI creates dataset and prompts when you run it**, so nothing is created until you say go.

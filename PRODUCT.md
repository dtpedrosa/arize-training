# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
Demo viewers: prospects and workshop attendees watching an Arize AX observability demo, guided by a presenter. They need the app to look like a real retail bank so the traces it produces feel real. The presenter is a secondary user who runs the traffic simulator.

## Product Purpose
Bank of Dan is a fictional retail banking web app with an AI support assistant. It exists to generate realistic, UI-driven traffic that is traced to Arize AX. Success is a demo where the app looks healthy while the traces reveal a hidden quality problem.

## Positioning
Every request returns HTTP 200 and nothing looks broken, yet about 20% of assistant replies don't answer the customer's question. The failure is only visible in the traces, which is the observability story the demo tells.

## Operating Context
Run locally (`python app.py`, http://localhost:8000). The UI sends requests to a small backend that emits OpenInference traces to Arize (project `Bank of Dan`). Load is generated from the UI: a traffic simulator (default 200 requests) and an assistant chat with suggested questions.

## Capabilities and Constraints
- Account overview, recent activity, card and limits, assistant chat, traffic simulator.
- Non-answers must look like normal successful responses in the UI: no error styling, labels or warnings.
- The assistant has suggested questions only; free-text chat is not built (undecided: keyword matching versus a live LLM call).

## Brand Commitments
The user wants Bank of Dan to look like a modern bank: the category standard, played straight. Craft-level references: Monzo / N26 and Revolut / Wise (their quality bar, not their branding). Name: Bank of Dan (fictional).

## Evidence on Hand
Synthetic demo data in `acme_bank_support/generator.py` (24 questions with expected answers, balances, loan, limits, transactions) and `acme_bank_support/dataset.csv`. The footer of the app states that Bank of Dan is fictional and all data is synthetic (stated in the repo; not separately confirmed as a binding constraint). No real brand assets, logo files, testimonials or customer data exist.

## Product Principles
- The interface looks trustworthy and finished; the problem lives in the traces, not in the UI.
- Believable beats flashy: a calm, credible banking look over novelty.
- Presenter controls are clearly separate from the customer experience.

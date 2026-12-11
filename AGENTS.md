# AGENTS.md

Guidance for coding agents (Claude Code, Codex, Cursor, etc.) working in this repository.

## What this is

A suite of eight Arize AX observability demos. Each is a fictional company with a simulated AI assistant that
emits OpenInference traces. The point of the demo: **every request is HTTP 200 with OK spans, yet ~20% of answers
(prompt v1.0) or ~5% (v2.0) silently fail the user.** Arize is where that gets found. No real LLM is called.

## Set up and run

```bash
make setup     # .venv, dependencies, .env, doctor. Idempotent.
make hub       # http://localhost:8090 (dry run by default)
make doctor    # diagnose problems
make check     # offline self-test of all verticals (run after any change to _core or a vertical)
```

Always use `.venv/bin/python` from the repo root. Python 3.10+. macOS/Linux only (the hub uses process groups).

## Layout

- `hub/app.py` launches apps as child processes from a fixed registry (`DEMOS`), exposes `/api/demos`, `/api/start`,
  `/api/stop`, and reverse-proxies `<host>.localhost:8090` to each app. `hub/web/index.html` is the landing page.
- `_core/` is shared by the seven verticals: `engine.py` (scenarios, failure modes, trace builder, dataset and prompt
  builders), `server.py` (stdlib HTTP server, `/api/chat`, `/api/load/*`, `/api/config`), `currency.py`,
  `web/kit.js`, `web/kit.css`, `web/currency.js`, `web/resize.js`, `selftest.py`.
- Each vertical folder (`retail_fernhill`, `airline_wren`, `pharma_meridian`, `healthcare_harborview`,
  `utilities_brightgrid`, `telecom_nimbus`, `insurance_lantern`) has `vertical.py` (content: questions, tools,
  answers, prompt versions, extra failure modes), `web/index.html` (branded UI that loads the kit), `app.py` and
  `generator.py` (thin wrappers around `_core`), `README.md`, `DEMO.md`.
- `acme_bank_support/` is the original Bank of Dan demo. It is standalone (own `app.py`, `generator.py`, page); it
  does not use `_core/server.py`, but imports `_core/currency.py` and serves `_core/web/currency.js` and `resize.js`.

## Invariants (do not break)

1. Every request returns HTTP 200 and every span has OK status. The UI must **never** hint that an answer failed.
2. No `eval.*` attributes on spans. Ground truth lives only in local `runs/*_ground_truth.csv`.
3. Failure counts are exact: prompt v1.0 fails 20% of N, v2.0 fails 5% of N. Every failure mode eligible for a
   vertical appears at least once per run. `make check` verifies this.
4. Trace shape: root CHAIN (`http.status_code=200`) > AGENT > LLM plan > TOOL spans > LLM respond, with
   `llm.prompt_template.version` on the trace.
5. Ports are fixed: bank 8000, retail 8001, airline 8002, pharma 8003, health 8004, utilities 8005, telecom 8006,
   insurance 8007, hub 8090.
6. Source text uses US dollars (`$89`). The currency feature rewrites amounts at display and trace time.

## Safety rules

- **Never commit `.env`** or print credentials. `.env` is git-ignored; use `.env.example` for new variables.
- **Dry run is the default.** Do not start apps without `--dry-run`, or use the hub's Live mode, unless the user
  asked to send data to Arize. Live mode creates Arize projects and sends traces.
- Do not run `make assets`, `generator.py ... --upload`, or any `ax ... create` command without the user's go-ahead:
  they write to the user's Arize space.
- Pharma and healthcare content is fictional. Keep fictional drug names and clearly invented data.

## Conventions

- Dependencies are in `requirements.txt` only; keep the stack minimal (stdlib server, vanilla JS, no build step).
- Shared UI behaviour goes in `_core/web/` so every app gets it. Verticals map their palette onto `--k-*` CSS variables.
- To add a vertical: copy an existing folder, edit `vertical.py` (queries, tools, answers, `EXTRA_MODES`, prompts),
  add a `DEMOS` entry in `hub/app.py` and a group in `hub/web/index.html`, run `make check`.
- Verify UI changes visually at desktop (1440px) and phone (390px) widths, in light and dark where supported.

## Useful facts

- `_core/engine.py` uses the global `random` module; the server serialises trace creation with a lock.
- Prompt names, dataset names and the LLM model label are set in each `vertical.py`.
- Hub logs for apps it launches: `/tmp/hub_<id>.log`.
- Arize CLI: `ax` (install with `uv tool install arize-ax-cli`, sign in with `ax profiles create`).

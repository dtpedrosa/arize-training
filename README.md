# Arize AX demo suite

Eight fictional companies, each with an AI assistant, a branded web UI and a built-in traffic generator. Every
request returns **HTTP 200** and every span is OK, yet about **20% of answers quietly fail the user** (about 5%
after you switch to the improved prompt). The only place to see it is Arize AX: traces, evaluations, annotation
queues, datasets, Prompt Hub and the Playground. Use it to demo why status codes are not enough for AI apps.

| App | Industry | Port |
|---|---|---|
| Bank of Dan | Banking | 8000 |
| Fernhill | Retail | 8001 |
| Wren Air | Airline | 8002 |
| Meridian Therapeutics | Pharma (fictional drug) | 8003 |
| Harborview Health | Healthcare | 8004 |
| Brightgrid Energy | Utilities | 8005 |
| Nimbus Mobile | Telecom | 8006 |
| Lantern Insurance | Insurance | 8007 |
| **Demo hub** (start here) | Launches and links all of the above | 8090 |

No LLM keys are needed: the assistants are simulated and the traces are synthetic but realistic
(agent, LLM and tool spans, timings, token counts).

## Quick start (about two minutes)

Needs macOS or Linux (Windows: use WSL) and Python 3.10+.

```bash
git clone https://github.com/dtpedrosa/arize-demo-suite.git && cd arize-demo-suite
make setup      # creates .venv, installs dependencies, creates .env, runs the doctor
make hub        # open http://localhost:8090
```

In the hub, click **Launch** on any app. The default mode is **Dry run**: everything works, nothing is sent
anywhere, no credentials are needed. Ask the assistant a question, or open "Presenter tools" and generate traffic.

## Send traces to Arize (Live mode)

1. Put your credentials in `.env`: `ARIZE_SPACE_ID` and `ARIZE_API_KEY` (Arize: Settings, API keys).
2. In the hub, switch to **Live to Arize** and confirm. Launch an app. Each app creates its own Arize project
   on its first trace (for example `Bank of Dan`, `Wren Air`).
3. Generate traffic from the app's Presenter tools, then open the project in Arize.

Apps launched in one mode keep it until restarted; the hub shows a Restart button if the mode does not match.

## Create the Prompt Hub prompts and datasets (optional)

Each app has a prompt with two versions (v1.0 baseline, v2.0 grounded) and an eval dataset, so you can compare
versions in the Playground. Install the Arize CLI and sign in once, then upload:

```bash
uv tool install arize-ax-cli     # or: pipx install arize-ax-cli
ax profiles create               # follow the prompts
make assets
```

Re-running `make assets` against names that already exist may fail or create duplicates.

## Commands

| Command | What it does |
|---|---|
| `make setup` | Create `.venv`, install dependencies, create `.env`, run the doctor. Safe to re-run |
| `make hub` | Start the hub on http://localhost:8090 |
| `make doctor` | Check Python, dependencies, credentials, `ax` CLI and free ports |
| `make check` | Offline self-test of all seven vertical demos (no network) |
| `make assets` | Upload prompts and datasets to Arize |

Run a single app without the hub: `cd retail_fernhill && ../.venv/bin/python app.py --dry-run`.

## Presenting

Each app folder has a `DEMO.md` with a walkthrough (find a wrong answer in Arize, fix the prompt, prove it).
The hub page also explains the architecture and the value story. `acme_bank_support/DASHBOARD.md` has a dashboard spec.

## Repository layout

```
hub/                 launcher + reverse proxy (name.localhost:8090) and the landing page
_core/               shared engine, web server, UI kit, currency and resize helpers, self-test
acme_bank_support/   Bank of Dan (original demo, standalone)
retail_fernhill/ airline_wren/ pharma_meridian/ healthcare_harborview/
utilities_brightgrid/ telecom_nimbus/ insurance_lantern/     one vertical each
scripts/             doctor, offline check, asset upload
AGENTS.md            guide for coding agents working in this repo
```

## Working with a coding agent

This repo is set up for agents (Claude Code, Codex, Cursor and others). Point your agent at
[AGENTS.md](AGENTS.md); it explains the layout, the commands, the invariants and what not to touch.
A good first prompt: "Read AGENTS.md, run make setup, then start the hub and confirm Fernhill answers a question."

## Troubleshooting

- **Nothing in Arize:** the app is probably in Dry run. Switch the hub to Live and use Restart on the app.
- **`make setup` says Python is too old:** install Python 3.10 or newer and re-run.
- **A port is busy:** `make doctor` lists what is using 8000-8007 and 8090.
- **`name.localhost` does not open (Safari):** use the direct `http://localhost:<port>` address.
- **Currency selector, resizable chat, mobile preview:** these are built into every app; see the hub page.

## Security and disclaimers

- Everything is fictional: the companies, people, products (including the pharma drug), policies and numbers.
  Any resemblance to real organisations or medicines is coincidental. Nothing here is medical, legal or financial advice.
- The servers bind to `127.0.0.1` only and reject cross-site and non-localhost requests. They have no login, so do not
  expose them to a network or the internet.
- Credentials live only in `.env`, which is git-ignored. Dry run (the default) sends nothing anywhere. Live mode sends
  synthetic traces to your own Arize space.
- Dynatrace and Arize names and logos are trademarks of their owners and are used here only to label the demo.
- The page loads fonts from Google Fonts. Remove the `<link>` tags if you need a fully offline setup.

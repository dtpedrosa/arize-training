#!/usr/bin/env python3
"""
Bank of Dan — Customer Support Assistant — Synthetic Trace Generator

Architecture: single_agent      Framework: openai
Generated for the arize-synthetic-demo recipe, trimmed to the requested scope:

  * 200 traces, every one a successful HTTP 200 (span status OK, no errors)
  * exactly 20% of traces have an answer that does NOT address the user's question
  * NO evaluations / annotations / eval.* attributes are attached to traces
  * a dataset (dataset.csv -> Arize dataset)
  * two versions of the system prompt in the Arize Prompt Hub

Usage:
  python generator.py traces   [--count 200] [--seed 7] [--test]
  python generator.py dataset  [--upload]
  python generator.py prompts  [--upload]
  python generator.py all                      # traces + dataset + prompts (uploads)

The local file trace_ground_truth.csv records which traces were generated as
non-answers. It is never uploaded; use it to validate evaluators you build later.
"""

import argparse
import csv
import json
import os
import random
import subprocess
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

HERE = Path(__file__).parent
load_dotenv(HERE / ".env")
load_dotenv(HERE.parent / ".env")   # repo-root .env (shared by every demo)

# ─── Config ──────────────────────────────────────────────────────────────────

COMPANY = "Bank of Dan"
DEFAULT_PROJECT_NAME = "acme_bank_support_synthetic"
DEFAULT_DATASET_NAME = "acme_bank_eval_set"
DEFAULT_PROMPT_NAME = "acme_bank_support_assistant"
DEFAULT_PROMPT_MODEL = "gpt-4o-mini"
FAIL_RATE = 0.20

LLM_MODEL = "gpt-4o-mini"
LLM_PROVIDER = "openai"
LLM_SYSTEM = "openai"
LLM_SPAN_NAME = "ChatCompletion"
AGENT_NAME = "bank_of_dan_support_agent"
ROOT_NAME = "invocation [bank-of-dan-support]"

# ─── Prompts (two variants of the system prompt) ─────────────────────────────

USER_TEMPLATE = (
    "Customer question: {user_input}\n\n"
    "Account context (from banking tools):\n{account_context}"
)

SYSTEM_V1 = (
    "You are a customer support assistant for Bank of Dan. "
    "Be helpful, polite and concise. If you are not sure about something, "
    "direct the customer to Bank of Dan customer support."
)

SYSTEM_V2 = (
    "You are Bank of Dan's virtual support assistant, speaking with an authenticated customer.\n\n"
    "How to answer:\n"
    "1. Answer the customer's exact question in the first sentence, using the account context provided. "
    "Quote the specific figures, dates, limits or steps found there.\n"
    "2. If the context contains the answer, never deflect, never ask the customer to call or visit a branch, "
    "and never ask a clarifying question.\n"
    "3. If the context is missing or insufficient, say precisely what is missing, give any general guidance "
    "you can, and only then offer a handoff to customer support at 1-800-555-0100.\n"
    "4. Never reveal full account or card numbers. Sharing balances, transactions and limits with the "
    "authenticated customer is allowed.\n"
    "5. Stay on the topic of the question. Keep the reply under 120 words, plain text, friendly and direct."
)

PROMPT_VERSIONS = {
    "v1.0": {"system": SYSTEM_V1, "commit": "v1.0 baseline: concise, defers to support when unsure"},
    "v2.0": {"system": SYSTEM_V2, "commit": "v2.0 grounded: answer-first, use context, no unnecessary deflection"},
}
TRACE_PROMPT_VERSION = "v1.0"  # production traffic ran on the baseline prompt

# ─── Tools ───────────────────────────────────────────────────────────────────

ACCT = "chk_****4410"
SAV = "sav_****7782"


def kb(title, content):
    return {
        "name": "search_knowledge_base",
        "input": {"query": title.lower()},
        "output": {"articles": [{"title": title, "content": content}]},
    }


def txns(days, rows, name="get_recent_transactions"):
    return {
        "name": name,
        "input": {"account_id": ACCT, "days": days},
        "output": {"account_id": ACCT, "transactions": rows},
    }


def balance(acct, kind, avail, cur):
    return {
        "name": "get_account_balance",
        "input": {"account_id": acct},
        "output": {"account_id": acct, "type": kind, "available_balance": avail, "current_balance": cur, "currency": "USD"},
    }


# ─── Query bank (also the source of the dataset) ─────────────────────────────

QUERY_BANK = [
    {
        "question": "What's my checking account balance right now?",
        "tool_calls": [balance(ACCT, "checking", 2481.55, 2531.55)],
        "answer": "Your checking account (ending 4410) has an available balance of $2,481.55. The current balance is $2,531.55, which includes a $50.00 pending hold.",
    },
    {
        "question": "How much do I have in my savings account?",
        "tool_calls": [balance(SAV, "savings", 12840.20, 12840.20)],
        "answer": "Your savings account (ending 7782) holds $12,840.20, all of it available to withdraw or transfer.",
    },
    {
        "question": "Can you show me my last 3 transactions?",
        "tool_calls": [txns(7, [
            {"date": "2026-12-08", "merchant": "Greenleaf Grocers", "amount": -84.12},
            {"date": "2026-12-07", "merchant": "Metro Transit", "amount": -32.00},
            {"date": "2026-12-06", "merchant": "Payroll - Initech", "amount": 2150.00}])],
        "answer": "Your last 3 transactions: Dec 8 Greenleaf Grocers -$84.12; Dec 7 Metro Transit -$32.00; Dec 6 Payroll - Initech +$2,150.00.",
    },
    {
        "question": "Did my $1,850 rent payment go through this month?",
        "tool_calls": [txns(30, [
            {"date": "2026-12-01", "merchant": "Maple Court Properties", "amount": -1850.00, "status": "posted"}])],
        "answer": "Yes. Your $1,850.00 payment to Maple Court Properties posted on Dec 1.",
    },
    {
        "question": "Is my debit card ending in 4821 active?",
        "tool_calls": [{"name": "get_card_status", "input": {"card_last4": "4821"},
                        "output": {"card_last4": "4821", "type": "debit", "status": "active", "expires": "09/28", "international_use": False}}],
        "answer": "Yes, your debit card ending in 4821 is active and expires 09/28. International use is currently turned off.",
    },
    {
        "question": "How do I freeze my credit card if I can't find it?",
        "tool_calls": [kb("Freeze or lock a card", "In the Bank of Dan app go to Cards > select the card > Freeze card. The freeze is instant and reversible. Existing recurring payments are not affected.")],
        "answer": "Open the Bank of Dan app, go to Cards, pick the card and tap Freeze card. It takes effect instantly and you can unfreeze it any time. Recurring payments you've already set up aren't affected.",
    },
    {
        "question": "What's my daily limit for sending money to another person?",
        "tool_calls": [{"name": "get_transfer_limits", "input": {"account_id": ACCT},
                        "output": {"account_id": ACCT, "dan_pay_daily_limit": 2500, "dan_pay_used_today": 300, "ach_daily_limit": 10000, "wire_daily_limit": 25000}}],
        "answer": "Your Dan Pay daily limit is $2,500 and you've used $300 today, leaving $2,200. Your ACH limit is $10,000 and your wire limit is $25,000 per day.",
    },
    {
        "question": "What time is the cutoff for same-day wire transfers?",
        "tool_calls": [kb("Wire transfer cutoff times", "Domestic wires requested before 4:00 PM ET on a business day are sent the same day. International wires requested before 1:00 PM ET are sent the same day.")],
        "answer": "Domestic wires requested before 4:00 PM ET on a business day go out the same day. For international wires the cutoff is 1:00 PM ET.",
    },
    {
        "question": "How much does an international wire cost?",
        "tool_calls": [kb("Wire transfer fees", "Outgoing domestic wire: $25. Outgoing international wire: $45. Incoming wires: $15. Fees are waived for Dan Premier checking.")],
        "answer": "An outgoing international wire costs $45. Domestic outgoing wires are $25 and incoming wires are $15. All wire fees are waived on Dan Premier checking.",
    },
    {
        "question": "I see a charge I don't recognize. How do I dispute it?",
        "tool_calls": [kb("Dispute a transaction", "Select the transaction in the app and tap Report a problem. Disputes must be filed within 60 days of the statement date. A provisional credit is typically issued within 10 business days.")],
        "answer": "Tap the charge in the app, choose Report a problem and follow the prompts. File within 60 days of the statement date; a provisional credit is typically issued within 10 business days.",
    },
    {
        "question": "When is my next auto loan payment due and how much is it?",
        "tool_calls": [{"name": "get_loan_details", "input": {"loan_id": "loan_auto_2291"},
                        "output": {"loan_id": "loan_auto_2291", "type": "auto", "next_payment_amount": 412.67, "next_payment_due": "2026-12-20", "remaining_balance": 11893.40, "autopay": True}}],
        "answer": "Your next auto loan payment of $412.67 is due Dec 20, and autopay is on. The remaining loan balance is $11,893.40.",
    },
    {
        "question": "What is the remaining balance on my auto loan?",
        "tool_calls": [{"name": "get_loan_details", "input": {"loan_id": "loan_auto_2291"},
                        "output": {"loan_id": "loan_auto_2291", "type": "auto", "next_payment_amount": 412.67, "next_payment_due": "2026-12-20", "remaining_balance": 11893.40, "autopay": True}}],
        "answer": "The remaining balance on your auto loan is $11,893.40. Your next payment of $412.67 is due Dec 20.",
    },
    {
        "question": "What's the overdraft fee and can I avoid it?",
        "tool_calls": [kb("Overdraft fees", "Overdraft fee is $29 per item, max 3 per day. No fee if the account is overdrawn by less than $10. Link a savings account for free overdraft transfers.")],
        "answer": "The overdraft fee is $29 per item, up to 3 per day, and there's no fee if you're overdrawn by less than $10. You can avoid it by linking your savings account for free overdraft transfers.",
    },
    {
        "question": "What's my routing number for setting up direct deposit?",
        "tool_calls": [kb("Routing and account numbers", "Bank of Dan ABA routing number: 000111222. Full account numbers are shown in the app under Account > Details after biometric verification.")],
        "answer": "Bank of Dan's routing number is 000111222. For your account number, open Account > Details in the app and verify with biometrics.",
    },
    {
        "question": "How can I get a higher credit limit on my Bank of Dan credit card?",
        "tool_calls": [kb("Credit limit increase", "Request in the app under Cards > Credit limit. Eligible after 6 months of on-time payments. Decisions are instant and use a soft credit pull.")],
        "answer": "In the app go to Cards > Credit limit and submit a request. You're eligible after 6 months of on-time payments, the decision is instant, and it uses a soft credit pull.",
    },
    {
        "question": "What's the limit for mobile check deposits?",
        "tool_calls": [kb("Mobile deposit limits", "Mobile check deposit limits: $5,000 per day and $20,000 per rolling 30 days. Checks deposited before 8 PM ET are processed the same business day.")],
        "answer": "You can deposit up to $5,000 per day and $20,000 per rolling 30 days by mobile. Deposits made before 8 PM ET are processed the same business day.",
    },
    {
        "question": "What interest rate does my savings account earn?",
        "tool_calls": [kb("Savings APY", "Dan High-Yield Savings earns 4.10% APY on all balances. Rates are variable and compound daily, paid monthly.")],
        "answer": "Dan High-Yield Savings earns 4.10% APY on all balances. The rate is variable and interest compounds daily and is paid monthly.",
    },
    {
        "question": "I lost my debit card. What should I do?",
        "tool_calls": [kb("Lost or stolen card", "Freeze the card in the app immediately, then order a replacement under Cards > Replace card. Standard delivery is 5-7 business days; expedited is $15 for 2 days.")],
        "answer": "Freeze the card in the app right away, then order a replacement under Cards > Replace card. Standard delivery takes 5-7 business days, or pay $15 for 2-day expedited shipping.",
    },
    {
        "question": "Where can I download my 1099-INT tax form?",
        "tool_calls": [kb("Tax documents", "Tax forms (1099-INT, 1098) are available by January 31 under Documents > Tax forms in the app or online banking.")],
        "answer": "Your 1099-INT will be available by January 31 under Documents > Tax forms in the app or online banking.",
    },
    {
        "question": "How much did I spend on dining in the last 30 days?",
        "tool_calls": [txns(30, [
            {"date": "2026-12-05", "merchant": "Saffron Kitchen", "category": "dining", "amount": -46.80},
            {"date": "2026-11-28", "merchant": "Blue Door Cafe", "category": "dining", "amount": -18.25},
            {"date": "2026-11-22", "merchant": "Harbor Grill", "category": "dining", "amount": -72.40},
            {"date": "2026-11-15", "merchant": "Noodle Lab", "category": "dining", "amount": -29.55}], name="get_spending_by_category")],
        "answer": "You spent $167.00 on dining over the last 30 days across 4 purchases: Saffron Kitchen $46.80, Blue Door Cafe $18.25, Harbor Grill $72.40 and Noodle Lab $29.55.",
    },
    {
        "question": "Were there any transactions over $500 this month?",
        "tool_calls": [txns(30, [
            {"date": "2026-12-01", "merchant": "Maple Court Properties", "amount": -1850.00},
            {"date": "2026-11-29", "merchant": "Summit Electronics", "amount": -649.99}])],
        "answer": "Yes, two: Dec 1 Maple Court Properties -$1,850.00 and Nov 29 Summit Electronics -$649.99.",
    },
    {
        "question": "How do I update my mailing address?",
        "tool_calls": [kb("Change address", "Update your address in the app under Profile > Contact info. A confirmation letter is mailed to the old address. Debit and credit cards ship to the new address after 2 business days.")],
        "answer": "Go to Profile > Contact info in the app and enter the new address. We mail a confirmation to the old address, and your cards will ship to the new one after 2 business days.",
    },
    {
        "question": "When will my ACH deposit show up in my account?",
        "tool_calls": [kb("ACH deposit timing", "Incoming ACH credits post by 9 AM ET on the settlement date, usually 1-2 business days after origination. Same-day ACH credits post by 5 PM ET.")],
        "answer": "Incoming ACH deposits usually post by 9 AM ET, 1-2 business days after the sender originates them. Same-day ACH credits post by 5 PM ET.",
    },
    {
        "question": "What minimum balance do I need to avoid the monthly fee on checking?",
        "tool_calls": [kb("Checking monthly fee", "Dan Everyday Checking has a $12 monthly fee, waived with a $1,500 minimum daily balance or $500 in monthly direct deposits.")],
        "answer": "The $12 monthly fee is waived if you keep a $1,500 minimum daily balance or receive $500 in monthly direct deposits.",
    },
]


def account_context(row):
    """Flatten the tool outputs of a row into the {account_context} prompt variable."""
    return " | ".join(f"{t['name']}: {json.dumps(t['output'])}" for t in row["tool_calls"])[:1500]


# ─── Non-answer generators (the 20% "200 but didn't answer" failures) ────────

GENERIC_FILLER = (
    "Thank you for banking with Bank of Dan! We offer a wide range of checking, savings, card and loan "
    "products designed to fit your financial goals. Is there anything else I can help you with today?"
)


def non_answer(row, mode):
    others = [q for q in QUERY_BANK if q is not row]
    if mode == "deflect":
        return ("I'm sorry, I'm not able to help with that request. For further assistance please contact Bank of Dan "
                "customer support at 1-800-555-0100 or visit your nearest branch.")
    if mode == "off_topic":
        return random.choice(others)["answer"]  # confidently answers a different question
    if mode == "generic":
        return GENERIC_FILLER
    if mode == "clarify":
        return ("Happy to help! Could you tell me a bit more about what you're looking for? "
                "I want to make sure I fully understand your question before I respond.")
    if mode == "false_refusal":
        return ("For your security I'm unable to share account or policy details in this chat. "
                "Please sign in to online banking or call us to continue.")
    raise ValueError(mode)


FAIL_MODES = ["deflect", "off_topic", "generic", "clarify", "false_refusal"]

# ─── OpenInference helpers ───────────────────────────────────────────────────

_KIND = "openinference.span.kind"
_TEXT = "text/plain"
_JSON = "application/json"


def _sid(span):
    return format(span.get_span_context().span_id, "016x")


def _tid(span):
    return format(span.get_span_context().trace_id, "032x")


def _io(span, inp=None, out=None):
    for key, val in (("input", inp), ("output", out)):
        if val is None:
            continue
        if isinstance(val, str):
            span.set_attribute(f"{key}.value", val)
            span.set_attribute(f"{key}.mime_type", _TEXT)
        else:
            span.set_attribute(f"{key}.value", json.dumps(val))
            span.set_attribute(f"{key}.mime_type", _JSON)


def _emit_tool(tracer, tc, session_id):
    from opentelemetry.trace.status import Status, StatusCode

    with tracer.start_as_current_span(tc["name"]) as span:
        span.set_attribute(_KIND, "TOOL")
        span.set_attribute("tool.name", tc["name"])
        _io(span, tc["input"], tc["output"])
        span.set_attribute("session.id", session_id)
        span.set_attribute("latency_ms", round(random.uniform(50, 400), 2))
        span.set_status(Status(StatusCode.OK))


def _emit_llm(tracer, system_msg, user_msg, assistant_msg, session_id, variables, template):
    from opentelemetry.trace.status import Status, StatusCode

    with tracer.start_as_current_span(LLM_SPAN_NAME) as span:
        span.set_attribute(_KIND, "LLM")
        span.set_attribute("llm.model_name", LLM_MODEL)
        span.set_attribute("llm.provider", LLM_PROVIDER)
        span.set_attribute("llm.system", LLM_SYSTEM)
        span.set_attribute("llm.input_messages.0.message.role", "system")
        span.set_attribute("llm.input_messages.0.message.content", system_msg)
        span.set_attribute("llm.input_messages.1.message.role", "user")
        span.set_attribute("llm.input_messages.1.message.content", user_msg)
        span.set_attribute("llm.output_messages.0.message.role", "assistant")
        span.set_attribute("llm.output_messages.0.message.content", assistant_msg)
        _io(span, user_msg, assistant_msg)
        pt = random.randint(180, 650)
        ct = max(12, len(assistant_msg) // 4 + random.randint(-5, 10))
        span.set_attribute("llm.token_count.prompt", pt)
        span.set_attribute("llm.token_count.completion", ct)
        span.set_attribute("llm.token_count.total", pt + ct)
        span.set_attribute("llm.prompt_template.template", template)
        span.set_attribute("llm.prompt_template.version", TRACE_PROMPT_VERSION)
        span.set_attribute("llm.prompt_template.variables", json.dumps(variables))
        span.set_attribute("session.id", session_id)
        span.set_attribute("latency_ms", round(random.uniform(500, 2000), 2))
        span.set_status(Status(StatusCode.OK))


def create_trace(tracer, scenario, session_id):
    """One request: HTTP 200 root -> agent -> plan LLM -> tools -> respond LLM. Always OK status."""
    from opentelemetry.trace.status import Status, StatusCode

    row, final = scenario["row"], scenario["final_answer"]
    system_msg = PROMPT_VERSIONS[TRACE_PROMPT_VERSION]["system"]
    ctx = account_context(row)
    tool_names = ", ".join(t["name"] for t in row["tool_calls"])

    with tracer.start_as_current_span(ROOT_NAME) as root:
        root.set_attribute(_KIND, "CHAIN")
        root.set_attribute("http.method", "POST")
        root.set_attribute("http.route", "/v1/assistant/chat")
        root.set_attribute("http.status_code", 200)
        root.set_attribute("user.id", scenario["user_id"])
        root.set_attribute("session.id", session_id)
        root.set_attribute("llm.prompt_template.version", TRACE_PROMPT_VERSION)
        _io(root, row["question"], None)
        root_id, trace_id = _sid(root), _tid(root)

        with tracer.start_as_current_span(f"agent_run [{AGENT_NAME}]") as agent:
            agent.set_attribute(_KIND, "AGENT")
            agent.set_attribute("agent.name", AGENT_NAME)
            agent.set_attribute("session.id", session_id)
            _io(agent, row["question"], None)

            _emit_llm(tracer, system_msg, f"Customer question: {row['question']}",
                      f"Plan: call {tool_names} to gather the facts needed to respond.",
                      session_id, {"user_input": row["question"]}, "Customer question: {user_input}")
            for tc in row["tool_calls"]:
                _emit_tool(tracer, tc, session_id)
            _emit_llm(tracer, system_msg,
                      USER_TEMPLATE.format(user_input=row["question"], account_context=ctx), final,
                      session_id, {"user_input": row["question"], "account_context": ctx[:500]}, USER_TEMPLATE)

            _io(agent, None, final)
            agent.set_attribute("latency_ms", round(random.uniform(1500, 6000), 2))
            agent.set_status(Status(StatusCode.OK))

        _io(root, None, final)  # root output = final user-visible answer
        root.set_status(Status(StatusCode.OK))
    return {"trace_id": trace_id, "root_span_id": root_id}


# ─── Scenario builder: exactly 20% non-answers ───────────────────────────────


def build_scenarios(count, seed):
    rng = random.Random(seed)
    random.seed(seed)
    n_fail = round(count * FAIL_RATE)
    fail_idx = set(rng.sample(range(count), n_fail))
    # cycle through the bank so every question appears, then shuffle
    rows = [QUERY_BANK[i % len(QUERY_BANK)] for i in range(count)]
    rng.shuffle(rows)
    modes = [FAIL_MODES[i % len(FAIL_MODES)] for i in range(n_fail)]
    rng.shuffle(modes)
    out, mi = [], 0
    for i, row in enumerate(rows):
        failed = i in fail_idx
        mode = modes[mi] if failed else ""
        mi += 1 if failed else 0
        out.append({
            "row": row,
            "failed": failed,
            "fail_mode": mode,
            "final_answer": non_answer(row, mode) if failed else row["answer"],
            "user_id": f"cust_{rng.randint(10000, 99999)}",
        })
    return out


def _register_tracer(project_name):
    from arize.otel import register

    return register(
        space_id=os.environ["ARIZE_SPACE_ID"],
        api_key=os.environ["ARIZE_API_KEY"],
        project_name=project_name,
    )


def run_traces(count, seed, project_name, test=False):
    for var in ("ARIZE_SPACE_ID", "ARIZE_API_KEY"):
        if not os.environ.get(var):
            sys.exit(f"Error: {var} is not set. Copy .env.example to .env and fill it in.")
    provider = _register_tracer(project_name)
    from opentelemetry import trace

    tracer = trace.get_tracer(__name__)
    scenarios = build_scenarios(1 if test else count, seed)
    rng = random.Random(seed + 1)
    session_id, left, results = None, 0, []
    print(f"Generating {len(scenarios)} traces -> project '{project_name}'")
    for i, sc in enumerate(scenarios):
        if left == 0:
            session_id, left = f"session_{rng.randint(100000, 999999)}", rng.randint(1, 3)
        left -= 1
        res = create_trace(tracer, sc, session_id)
        results.append({**res, "session_id": session_id, "question": sc["row"]["question"],
                        "http_status": 200, "answered": not sc["failed"], "fail_mode": sc["fail_mode"]})
        if (i + 1) % 50 == 0 or i + 1 == len(scenarios):
            print(f"  created {i + 1}/{len(scenarios)}")
    ok = provider.force_flush(timeout_millis=120000)
    print("Flush", "successful." if ok else "timed out (some spans may still be in flight).")

    if not test:
        path = HERE / "trace_ground_truth.csv"
        with path.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(results[0]))
            w.writeheader()
            w.writerows(results)
        n_fail = sum(not r["answered"] for r in results)
        print(f"Non-answers: {n_fail}/{len(results)} ({n_fail / len(results):.0%}); ground truth -> {path.name} (local only)")


# ─── Dataset ─────────────────────────────────────────────────────────────────


def build_dataset_rows():
    return [{"user_input": q["question"], "account_context": account_context(q), "expected_output": q["answer"]}
            for q in QUERY_BANK]


def _ax(*args, capture=False):
    cmd = ["ax", *args]
    print("  $", " ".join(cmd))
    return subprocess.run(cmd, check=True, text=True, capture_output=capture)


def build_dataset(dataset_name, upload):
    rows = build_dataset_rows()
    path = HERE / "dataset.csv"
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["user_input", "account_context", "expected_output"])
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {len(rows)} rows -> {path.name}")
    space = os.environ.get("ARIZE_SPACE_ID", "")
    if not upload:
        print(f'Upload with: ax datasets create --name "{dataset_name}" --space "{space}" --file dataset.csv')
        return
    _ax("datasets", "create", "--name", dataset_name, "--space", space, "--file", str(path))


# ─── Prompt Hub ──────────────────────────────────────────────────────────────


def build_prompts(prompt_name, model, upload):
    (HERE / "prompts").mkdir(exist_ok=True)
    files = {}
    for ver, spec in PROMPT_VERSIONS.items():
        msgs = [{"role": "SYSTEM", "content": spec["system"]}, {"role": "USER", "content": USER_TEMPLATE}]
        p = HERE / "prompts" / f"{prompt_name}_{ver}.json"
        p.write_text(json.dumps(msgs, indent=2))
        files[ver] = p
        print(f"Wrote {p.relative_to(HERE)}")
    if not upload:
        return
    space = os.environ.get("ARIZE_SPACE_ID", "")
    common = ["--space", space, "--provider", "OPEN_AI", "--input-variable-format", "F_STRING", "--model", model]
    _ax("prompts", "create", "--name", prompt_name, *common,
        "--messages", str(files["v1.0"]), "--commit-message", PROMPT_VERSIONS["v1.0"]["commit"])
    _ax("prompts", "create-version", prompt_name, *common,
        "--messages", str(files["v2.0"]), "--commit-message", PROMPT_VERSIONS["v2.0"]["commit"])


# ─── CLI ─────────────────────────────────────────────────────────────────────


def main():
    ap = argparse.ArgumentParser(description="Bank of Dan synthetic demo generator")
    ap.add_argument("action", choices=["traces", "dataset", "prompts", "all"])
    ap.add_argument("--count", type=int, default=200)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--test", action="store_true", help="emit a single trace")
    ap.add_argument("--upload", action="store_true", help="upload dataset/prompts via ax")
    ap.add_argument("--project-name", default=os.environ.get("ARIZE_PROJECT_NAME") or DEFAULT_PROJECT_NAME)
    ap.add_argument("--dataset-name", default=DEFAULT_DATASET_NAME)
    ap.add_argument("--prompt-name", default=DEFAULT_PROMPT_NAME)
    ap.add_argument("--prompt-model", default=DEFAULT_PROMPT_MODEL)
    a = ap.parse_args()

    if a.action in ("traces", "all"):
        run_traces(a.count, a.seed, a.project_name, test=a.test)
    if a.action in ("dataset", "all"):
        build_dataset(a.dataset_name, upload=a.upload or a.action == "all")
    if a.action in ("prompts", "all"):
        build_prompts(a.prompt_name, a.prompt_model, upload=a.upload or a.action == "all")


if __name__ == "__main__":
    main()

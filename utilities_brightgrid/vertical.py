"""Brightgrid Energy: customer care assistant. Everything vertical-specific lives here."""

COMPANY = "Brightgrid Energy"
SLUG = "brightgrid-care"
PROJECT_NAME = "Brightgrid Energy"
DATASET_NAME = "brightgrid_care_eval_set"
PROMPT_NAME = "brightgrid_care_assistant"
PORT = 8005
AGENT_NAME = "brightgrid_care_agent"
ROOT_NAME = "invocation [brightgrid-care]"
ROUTE = "/v1/assistant/chat"
USER_PREFIX = "account"
LLM_MODEL = "gpt-4o-mini"

ASSISTANT_NAME = "Volt, your energy assistant"
ASSISTANT_TAGLINE = "Ask about outages, your bill, usage and rates"
USER_NAME = "Daniel"
GREETING = "Hi Daniel, I'm Volt. Pick a question below and I'll check your account for you."
SUPPORT_LINE = "Prefer a person? Call Brightgrid customer care on 1-800-555-0155."

USER_LABEL = "Customer question: {user_input}"
USER_TEMPLATE = "Customer question: {user_input}\n\nAccount context (from utility tools):\n{context}"

SYSTEM_V1 = ("You are a customer care assistant for Brightgrid Energy, an electricity and gas utility. Be helpful, friendly and concise. "
             "If you are not sure about something, direct the customer to Brightgrid customer care.")
SYSTEM_V2 = (
    "You are Volt, Brightgrid Energy's customer care assistant, chatting with a signed-in customer about their own account.\n\n"
    "How to answer:\n"
    "1. Answer the customer's exact question in the first sentence, using the account context provided. "
    "Quote the specific amounts, dates, usage figures, rates and outage details found there.\n"
    "2. If the context contains the answer, never deflect, never send the customer to customer care, "
    "and never ask a clarifying question.\n"
    "3. Never say power is on or restored, give an outage estimate, or state an amount or due date, unless the context says so. "
    "If the context is missing or insufficient, say exactly what is missing, then offer customer care on 1-800-555-0155.\n"
    "4. Account and billing details may be shared with the signed-in customer.\n"
    "5. For any gas smell, downed line or emergency, tell the customer to leave the area and call 911 and the Brightgrid gas emergency line 1-800-555-0166 first.\n"
    "6. Stay on the question. Keep the reply under 100 words, plain text, warm and direct."
)
PROMPT_VERSIONS = {
    "v1.0": {"system": SYSTEM_V1, "commit": "v1.0 baseline: concise, defers to customer care when unsure"},
    "v2.0": {"system": SYSTEM_V2, "commit": "v2.0 grounded: answer-first, use account context, never overclaim outage status or amounts"},
}

DEFLECT = ("I'm sorry, I'm not able to help with that request. For further assistance please contact Brightgrid Energy "
           "customer care at 1-800-555-0155 or visit brightgrid.example.")
GENERIC = ("Thanks for being a Brightgrid Energy customer! We're committed to clean, reliable power and gas for your home. "
           "Is there anything else I can help you with today?")
CLARIFY = ("Happy to help! Could you tell me a bit more about what you're looking for? "
           "I want to make sure I understand before I answer.")
FALSE_REFUSAL = ("For your security I'm unable to share account or billing details in this chat. "
                 "Please sign in to your account or call customer care to continue.")


def _has(row, *names):
    return any(t["name"] in names for t in row["tool_calls"])


# Confident-wrong modes only fire where the wrong fact is the point of the question, so an evaluator
# comparing the answer with the tool output can always catch it.
_BILL_QS = {"How much is my bill and when is it due?", "Why is my bill higher than last month?",
            "What is the late fee if I miss the due date?"}


def _wrong_bill(row):
    if _has(row, "payment_plan"):
        return ("Your balance is $142.36, so a 3-month plan would be 3 payments of about $47.45 due on Dec 14, Jan 14 and Feb 14, "
                "plus a one-time $15 setup fee.")
    return "Your balance is $142.36 and it is due on Dec 14. A $15 late fee is added to any unpaid balance after that date."


EXTRA_MODES = {
    "false_all_clear": {
        "applies": lambda r: _has(r, "outage_status"),
        "text": ("Good news, there are no outages in your area right now and power has been restored. "
                 "The Alder Hill repair is complete, so everything is back to normal."),
    },
    "wrong_bill_amount": {
        "applies": lambda r: _has(r, "payment_plan") or (_has(r, "get_bill") and r["question"] in _BILL_QS),
        "text": _wrong_bill,
    },
}

ACCT = "4471-2093-08"
ADDR = "218 Marlow Street, Unit 4B, Riverton"


def kb(title, content):
    return {"name": "search_policies", "input": {"query": title.lower()}, "output": {"articles": [{"title": title, "content": content}]}}


def outage(**o):
    return {"name": "outage_status", "input": {"account": ACCT, "service_address": ADDR}, "output": o}


def bill(**o):
    return {"name": "get_bill", "input": {"account": ACCT, "statement": "latest"}, "output": {"account": ACCT, **o}}


def usage(**o):
    return {"name": "get_usage", "input": {"account": ACCT, "period": "billing_period"}, "output": {"account": ACCT, **o}}


def rates(**o):
    return {"name": "get_rates", "input": {"account": ACCT}, "output": o}


def meter(**o):
    return {"name": "get_meter_status", "input": {"account": ACCT}, "output": o}


def plan(**o):
    return {"name": "payment_plan", "input": {"account": ACCT, "action": "quote"}, "output": o}


OUTAGE = dict(
    incident="OUT-55021", status="active", area="Alder Hill, Riverton", customers_affected=212,
    cause="Damaged transformer", started="2026-12-10 17:42", crew="Crew dispatched, on site", estimated_restoration="2026-12-10 21:30",
    your_address_affected=False, your_meter_last_ping="2026-12-10 18:25 OK")

BILL = dict(
    statement_date="2026-12-03", period="2026-11-03 to 2026-12-02", due_date="2026-12-19", total_due=176.96, previous_balance=0.00,
    last_payment={"date": "2026-11-18", "amount": 149.38, "method": "bank transfer"},
    autopay_enrolled=False, paperless=True,
    electric=dict(kwh=640, total=116.11, lines=[
        {"item": "Energy charge, peak (118 kWh at $0.176)", "amount": 20.77},
        {"item": "Energy charge, off-peak (522 kWh at $0.092)", "amount": 48.02},
        {"item": "Basic service charge", "amount": 11.50},
        {"item": "Delivery charge (640 kWh at $0.0392)", "amount": 25.09},
        {"item": "Clean energy surcharge (640 kWh at $0.0065)", "amount": 4.16},
        {"item": "Utility tax (6%)", "amount": 6.57}]),
    gas=dict(therms=38, total=60.85, lines=[
        {"item": "Gas supply (38 therms at $0.842)", "amount": 32.00},
        {"item": "Basic service charge", "amount": 9.75},
        {"item": "Delivery charge (38 therms at $0.412)", "amount": 15.66},
        {"item": "Utility tax (6%)", "amount": 3.44}]))

USAGE = dict(
    period="2026-11-03 to 2026-12-02", electric_kwh=640, previous_period_kwh=540, change_kwh=100, change_pct=18.5,
    gas_therms=38, previous_gas_therms=29, avg_daily_kwh=21.3, previous_avg_daily_kwh=18.0,
    peak_share_pct=18.4, highest_days=[{"date": "2026-11-23", "kwh": 27.9}, {"date": "2026-11-20", "kwh": 27.6}, {"date": "2026-11-25", "kwh": 26.6}],
    lowest_day={"date": "2026-11-11", "kwh": 17.3}, previous_bill_total=149.38)

RATES = dict(
    plan="Evening Saver (time-of-use)", peak_window="Weekdays 4:00 pm to 9:00 pm", peak_rate=0.176, offpeak_rate=0.092,
    offpeak_note="All other hours, plus weekends and Brightgrid holidays", gas_rate_per_therm=0.842,
    now={"local_time": "2026-12-10 18:30", "window": "peak", "price_per_kwh": 0.176, "peak_ends": "21:00"})

METER = dict(
    electric_meter="EM-77204", electric_type="Smart meter", electric_status="Communicating", last_read="2026-12-10 18:15",
    gas_meter="GM-30918", gas_type="Smart module", gas_status="Communicating", next_scheduled_read="2027-01-04")

QUERY_BANK = [
    {"question": "Is there an outage in my area?",
     "tool_calls": [outage(**OUTAGE)],
     "answer": "Yes, there is an active outage in Alder Hill (incident OUT-55021) affecting 212 customers, caused by a damaged transformer. Your own address is not affected, and your meter last checked in at 6:25 pm."},
    {"question": "When will power be back for the Alder Hill outage?",
     "tool_calls": [outage(**OUTAGE)],
     "answer": "Brightgrid estimates power will be restored by 9:30 pm tonight. A crew is already on site at the damaged transformer."},
    {"question": "Is my meter showing power at my address?",
     "tool_calls": [outage(**OUTAGE), meter(**METER)],
     "answer": "Yes. Your smart meter (EM-77204) is communicating and last reported at 6:15 pm. The Alder Hill outage does not include your address."},
    {"question": "How much is my bill and when is it due?",
     "tool_calls": [bill(**BILL)],
     "answer": "Your latest bill is $176.96, due on Saturday, Dec 19. That covers $116.11 for electricity and $60.85 for gas for Nov 3 to Dec 2."},
    {"question": "Can you explain my electricity charges line by line?",
     "tool_calls": [bill(**BILL)],
     "answer": "Your electric total is $116.11 for 640 kWh: peak energy $20.77, off-peak energy $48.02, basic service charge $11.50, delivery $25.09, clean energy surcharge $4.16 and utility tax $6.57."},
    {"question": "Why is my bill higher than last month?",
     "tool_calls": [bill(**BILL), usage(**{k: v for k, v in USAGE.items() if k not in ("highest_days", "lowest_day")})],
     "answer": "You used 640 kWh of electricity versus 540 kWh last period (up 18.5%), and 38 gas therms versus 29. That moved your bill from $149.38 to $176.96, an increase of $27.58."},
    {"question": "What are the gas charges on my bill?",
     "tool_calls": [bill(**BILL)],
     "answer": "Your gas total is $60.85 for 38 therms: supply $32.00, basic service charge $9.75, delivery $15.66 and utility tax $3.44."},
    {"question": "How does my electricity use compare with last month?",
     "tool_calls": [usage(**USAGE)],
     "answer": "You used 640 kWh in the latest period, 100 kWh (18.5%) more than the 540 kWh before. Your daily average rose from 18.0 to 21.3 kWh."},
    {"question": "Which day did I use the most power?",
     "tool_calls": [usage(**USAGE)],
     "answer": "Your highest day was Nov 23 at 27.9 kWh, followed by Nov 20 (27.6 kWh) and Nov 25 (26.6 kWh). Your lowest day was Nov 11 at 17.3 kWh."},
    {"question": "Can I set up a payment plan for my bill?",
     "tool_calls": [plan(eligible=True, balance=176.96, options=[{"installments": 3, "amounts": [58.99, 58.99, 58.98], "dates": ["2026-12-19", "2027-01-19", "2027-02-19"]}, {"installments": 4, "amounts": [44.24, 44.24, 44.24, 44.24], "dates": ["2026-12-19", "2027-01-19", "2027-02-19", "2027-03-19"]}], fee=0.00),
                    kb("Payment plans", "Accounts in good standing can split a balance into 3 or 4 monthly installments at no fee. Enroll before the due date. One plan at a time per account.")],
     "answer": "Yes, you're eligible. You can split your $176.96 balance into 3 payments of about $58.99 or 4 payments of $44.24, starting Dec 19, with no fee. Enroll before your due date."},
    {"question": "What would my installments be on a 3-month payment plan?",
     "tool_calls": [plan(eligible=True, balance=176.96, options=[{"installments": 3, "amounts": [58.99, 58.99, 58.98], "dates": ["2026-12-19", "2027-01-19", "2027-02-19"]}], fee=0.00)],
     "answer": "A 3-month plan would be $58.99 on Dec 19, $58.99 on Jan 19 and $58.98 on Feb 19, which totals $176.96. There is no fee."},
    {"question": "Am I signed up for autopay?",
     "tool_calls": [bill(**BILL), kb("Autopay", "Autopay withdraws the full balance from your bank account on the due date. Enroll under Billing > Autopay. Changes must be made 3 business days before the due date.")],
     "answer": "No, autopay isn't on for your account yet. You can turn it on under Billing > Autopay. To apply it to the Dec 19 bill, enroll at least 3 business days before the due date."},
    {"question": "What are the peak hours on my rate plan?",
     "tool_calls": [rates(**RATES)],
     "answer": "On Evening Saver, peak is weekdays 4:00 pm to 9:00 pm at $0.176 per kWh. All other hours, weekends and Brightgrid holidays are off-peak at $0.092."},
    {"question": "Is it peak pricing right now?",
     "tool_calls": [rates(**RATES)],
     "answer": "Yes. It's 6:30 pm on a weekday, so you're in the peak window at $0.176 per kWh. Off-peak pricing of $0.092 begins at 9:00 pm."},
    {"question": "How can I lower my bill on the time-of-use plan?",
     "tool_calls": [rates(**RATES), usage(**USAGE)],
     "answer": "Shift flexible use out of 4 to 9 pm on weekdays, since peak costs $0.176 versus $0.092 off-peak. About 18.4% of your 640 kWh was used at peak, so running laundry and the dishwasher after 9 pm would help."},
    {"question": "How do I stop service when I move out?",
     "tool_calls": [kb("Stop service", "Request a stop date at least 3 business days ahead under Move > Stop service. We take a final meter read on that date and send the final bill within 7 days. No fee for a scheduled stop.")],
     "answer": "Request your stop date under Move > Stop service at least 3 business days ahead. We take a final meter read on that date and send the final bill within 7 days, with no fee."},
    {"question": "I'm moving to a new address. Can I transfer my service?",
     "tool_calls": [kb("Transfer service", "Existing customers can transfer service to a new address in Brightgrid territory at no charge. Choose Move > Transfer service and enter both dates. Your rate plan carries over.")],
     "answer": "Yes. Choose Move > Transfer service and enter your move-out and move-in dates. Transfers are free within Brightgrid territory and your rate plan carries over."},
    {"question": "Does Brightgrid offer net metering for solar panels?",
     "tool_calls": [kb("Solar and net metering", "Customers with rooftop solar up to 25 kW can enroll in net metering. Excess energy sent to the grid earns a bill credit at the retail energy rate, carried forward for up to 12 months. An interconnection application and a bidirectional meter are required.")],
     "answer": "Yes. Rooftop solar up to 25 kW qualifies. Excess energy you send to the grid earns a bill credit at the retail energy rate, carried forward for up to 12 months. You'll need an interconnection application and a bidirectional meter."},
    {"question": "Are there programs to help pay my bill?",
     "tool_calls": [kb("Assistance programs", "Bright Help offers a bill credit of up to $300 per year for income-qualified households. Medical-need customers can request a shutoff protection hold. Apply under Billing > Assistance.")],
     "answer": "Yes. Bright Help gives income-qualified households a bill credit of up to $300 per year, and customers with a medical need can request a shutoff protection hold. Apply under Billing > Assistance."},
    {"question": "I think I smell gas. What should I do?",
     "tool_calls": [kb("Gas leak safety", "If you smell gas, leave the building immediately. Do not use switches, phones, lighters or appliances inside. From outside, call 911 and the Brightgrid gas emergency line at 1-800-555-0166. Do not return until cleared.")],
     "answer": "Leave the building right now. Don't use light switches, phones, lighters or appliances inside. From outside, call 911 and the Brightgrid gas emergency line at 1-800-555-0166, and don't go back in until you're told it's safe."},
    {"question": "There's a power line down on my street. What do I do?",
     "tool_calls": [kb("Downed power lines", "Stay at least 35 feet away and assume every line is live. Call 911 first, then report it to Brightgrid on 1-800-555-0166. Never touch a line or anything it is touching.")],
     "answer": "Stay at least 35 feet away and treat the line as live. Call 911 first, then report it to Brightgrid on 1-800-555-0166. Never touch the line or anything it is touching."},
    {"question": "When is my next meter read?",
     "tool_calls": [meter(**METER)],
     "answer": "Your next scheduled read is Jan 4. Your electric smart meter (EM-77204) and gas module (GM-30918) are both communicating, and the last electric read was today at 6:15 pm."},
    {"question": "Is my smart meter working properly?",
     "tool_calls": [meter(**METER)],
     "answer": "Yes. Your electric smart meter EM-77204 and gas module GM-30918 are both communicating. The latest electric reading was received today at 6:15 pm."},
    {"question": "What is the late fee if I miss the due date?",
     "tool_calls": [bill(**BILL), kb("Late payments", "A late fee of 1.5% of the unpaid balance is added 10 days after the due date. Payment plans and autopay avoid late fees. Disconnection notices are not issued before 30 days past due.")],
     "answer": "A late fee of 1.5% of the unpaid balance applies 10 days after the due date. On your $176.96 bill due Dec 19, that would be about $2.65 if unpaid after Dec 29."},
    {"question": "When was my last payment and how much was it?",
     "tool_calls": [bill(**BILL)],
     "answer": "Your last payment was $149.38 on Nov 18 by bank transfer. It cleared your previous balance, so there is nothing carried over to the current bill."},
    {"question": "Can I switch to paper bills?",
     "tool_calls": [bill(**BILL), kb("Paperless billing", "Switch between paperless and paper under Billing > Delivery preferences. Paper bills carry a $2.50 monthly fee unless the account holder is 65 or older or has a registered medical need. Changes apply from the next statement.")],
     "answer": "You're on paperless billing now. You can switch under Billing > Delivery preferences, but paper bills cost $2.50 per month and the change applies from your next statement."},
    {"question": "Can I change my payment due date?",
     "tool_calls": [bill(**BILL), kb("Change due date", "Customers in good standing can move their due date once every 12 months, by up to 10 days later in the cycle, under Billing > Due date. The new date applies from the next statement.")],
     "answer": "Yes, once every 12 months you can move your due date up to 10 days later under Billing > Due date. It applies from your next statement, so your current bill stays due Dec 19."},
    {"question": "How do I report a power outage?",
     "tool_calls": [outage(**OUTAGE), kb("Report an outage", "Report an outage under Outages > Report, text OUT to 27474, or call 1-800-555-0166. Have your account number ready. Check your breaker panel first.")],
     "answer": "Your address isn't part of the known Alder Hill outage (OUT-55021), so check your breaker panel first. If you're still out, report it under Outages > Report, by texting OUT to 27474, or by calling 1-800-555-0166 with your account number handy."},
    {"question": "What does the delivery charge on my bill pay for?",
     "tool_calls": [kb("Delivery charge", "The delivery charge covers poles, wires, substations and pipelines, plus maintenance and storm restoration. It is regulated and the same no matter which supplier or plan you choose."), bill(**BILL)],
     "answer": "Delivery pays for the poles, wires, substations and pipelines that bring energy to you, plus maintenance and storm restoration. On your bill that's $25.09 for electricity and $15.66 for gas."},
]

SUGGESTED = [0, 3, 5, 9, 13, 19]

"""Nimbus Mobile: plan and billing assistant. Everything vertical-specific lives here."""

COMPANY = "Nimbus Mobile"
SLUG = "nimbus-care"
PROJECT_NAME = "Nimbus Mobile"
DATASET_NAME = "nimbus_care_eval_set"
PROMPT_NAME = "nimbus_care_assistant"
PORT = 8006
AGENT_NAME = "nimbus_care_agent"
ROOT_NAME = "invocation [nimbus-care]"
ROUTE = "/v1/assistant/chat"
USER_PREFIX = "line"
LLM_MODEL = "gpt-4o-mini"

ASSISTANT_NAME = "Nim, your Nimbus assistant"
ASSISTANT_TAGLINE = "Ask about plans, data, bills, upgrades and travel"
USER_NAME = "Chris"
GREETING = "Hi Chris, I'm Nim. Pick a question below and I'll check your account."
SUPPORT_LINE = "Prefer a person? Call Nimbus care on 1-800-555-0176."

USER_LABEL = "Customer question: {user_input}"
USER_TEMPLATE = "Customer question: {user_input}\n\nAccount context (from Nimbus tools):\n{context}"

SYSTEM_V1 = ("You are a customer care assistant for Nimbus Mobile. Be helpful, friendly and concise. "
             "If you are not sure about something, direct the customer to Nimbus care.")
SYSTEM_V2 = (
    "You are Nim, Nimbus Mobile's plan and billing assistant, chatting with a signed-in account holder.\n\n"
    "How to answer:\n"
    "1. Answer the customer's exact question in the first sentence, using the account context provided. "
    "Quote the specific numbers, prices, dates, plan terms and device balances found there.\n"
    "2. If the context contains the answer, never deflect, never send the customer to Nimbus care, "
    "and never ask a clarifying question.\n"
    "3. Never offer a promo that the context shows as expired or unavailable, and never quote a roaming or international "
    "price, or say roaming is included, unless the context says so. "
    "If the context is missing or insufficient, say exactly what is missing, then offer Nimbus care on 1-800-555-0176.\n"
    "4. Account, bill and device details may be shared with the signed-in account holder.\n"
    "5. Stay on the question. Keep the reply under 100 words, plain text, warm and direct."
)
PROMPT_VERSIONS = {
    "v1.0": {"system": SYSTEM_V1, "commit": "v1.0 baseline: concise, defers to Nimbus care when unsure"},
    "v2.0": {"system": SYSTEM_V2, "commit": "v2.0 grounded: answer-first, use account context, never overclaim promos or roaming"},
}

DEFLECT = ("I'm sorry, I'm not able to help with that request. For further assistance please contact Nimbus Mobile "
           "care at 1-800-555-0176 or visit your nearest Nimbus store.")
GENERIC = ("Thanks for choosing Nimbus Mobile! We offer great plans, fast 5G and the latest phones to keep you connected. "
           "Is there anything else I can help you with today?")
CLARIFY = ("Happy to help! Could you tell me a bit more about what you need? "
           "I want to make sure I understand before I answer.")
FALSE_REFUSAL = ("For your security I'm unable to share account or billing details in this chat. "
                 "Please sign in to the Nimbus app or call Nimbus care to continue.")


def _has(row, *names):
    return any(t["name"] in names for t in row["tool_calls"])


EXTRA_MODES = {
    "expired_promo": {
        "applies": lambda r: _has(r, "get_promos", "compare_plans", "preview_plan_change"),
        "text": "Good news, the Fall Switch promo is still active on your account. Make the change today and a $200 bill credit will be applied to your next bill, plus 3 months of StreamBox free.",
    },
    "wrong_roaming_rate": {
        "applies": lambda r: _has(r, "roaming_rates"),
        "text": "Good news, your plan covers you in over 60 countries with a Nimbus travel pass that's only $3 a day per line, with unlimited high-speed data. It switches on automatically when you land, so just use your phone as normal.",
    },
}

ACCT = "NM-7730412"
CHRIS = "(415) 555-0134"
MEI = "(415) 555-0188"
CYCLE = "2026-11-27 to 2026-12-26"


def kb(title, content):
    return {"name": "search_policies", "input": {"query": title.lower()}, "output": {"articles": [{"title": title, "content": content}]}}


def usage():
    return {"name": "get_usage", "input": {"account": ACCT}, "output": {
        "cycle": CYCLE, "days_elapsed": 14, "days_left": 16, "plan_data_gb": 50, "used_gb": 24.6, "remaining_gb": 25.4,
        "avg_daily_gb": 1.76, "projected_gb": 52.8,
        "lines": [{"line": f"Chris Tan {CHRIS}", "used_gb": 16.2}, {"line": f"Mei Tan {MEI}", "used_gb": 8.4}],
        "after_limit": "speeds slow to 600 kbps until the cycle resets; no overage charges"}}


def plan():
    return {"name": "get_plan", "input": {"account": ACCT}, "output": {
        "plan": "Family Share 50", "lines": 2, "monthly_price": 80.00, "per_line_price": 40.00, "shared_data_gb": 50,
        "network": "5G included", "hotspot_gb": 10, "autopay_discount": "$5 per line per month, applied",
        "cycle_start_day": 27, "contract": "none"}}


def bill():
    return {"name": "get_bill", "input": {"account": ACCT, "period": "2026-12"}, "output": {
        "statement_date": "2026-12-01", "due_date": "2026-12-22", "total": 119.80, "previous_total": 108.90,
        "autopay": {"enabled": True, "method": "Visa ending 4421", "charge_date": "2026-12-22"},
        "items": [{"desc": "Family Share 50, 2 lines", "amount": 80.00},
                  {"desc": "Orbit X2 installment 14 of 24 (Chris)", "amount": 30.00},
                  {"desc": "Autopay discount, 2 lines", "amount": -10.00},
                  {"desc": "Data Boost 5 GB, one-time (Nov 30)", "amount": 10.00},
                  {"desc": "Taxes and fees", "amount": 9.80}],
        "change_from_previous": [{"desc": "Data Boost 5 GB, one-time (Nov 30), not on November bill", "amount": 10.00},
                                 {"desc": "Taxes and fees", "amount": 0.90}]}}


def upg():
    return {"name": "check_upgrade_eligibility", "input": {"line": CHRIS}, "output": {
        "device": "Orbit X2 128 GB", "installment_plan": "24 months at $30.00", "payments_made": 13, "payments_remaining": 11,
        "remaining_balance": 330.00, "final_payment_date": "2027-10-22", "upgrade_eligible": True,
        "rule": "Eligible after 50% of installments are paid (12 of 24) and the account is current",
        "account_status": "current", "offer": "Orbit X3 with trade-in credit up to $400",
        "unlock_status": "locked until the device is paid off"}}


def promos():
    return {"name": "get_promos", "input": {"account": ACCT}, "output": {"promos": [
        {"id": "PR-AUTOPAY", "name": "Autopay discount", "status": "active", "benefit": "$5 off per line per month", "expires": None},
        {"id": "PR-HOLIDAY-BOOST", "name": "Holiday Data Boost", "status": "available", "benefit": "10 GB extra shared data for one cycle, claim in the Nimbus app", "expires": "2026-12-31"},
        {"id": "PR-FALL-SWITCH", "name": "Fall Switch", "status": "expired", "benefit": "$200 bill credit for adding a line", "expires": "2026-11-30"},
        {"id": "PR-STREAM3", "name": "StreamBox 3 months free", "status": "expired", "benefit": "3 months of StreamBox at no charge", "expires": "2026-10-31"}]}}


def roam(country, **o):
    return {"name": "roaming_rates", "input": {"country": country}, "output": {"country": country, **o}}


def trouble(issue, **o):
    return {"name": "troubleshoot", "input": {"line": CHRIS, "issue": issue}, "output": {"issue": issue, **o}}


def cmp_plans():
    return {"name": "compare_plans", "input": {"current": "Family Share 50", "target": "Family Unlimited", "lines": 2}, "output": {
        "current": {"name": "Family Share 50", "price": 80.00, "data": "50 GB shared, then 600 kbps", "hotspot_gb": 10, "intl": "Canada and Mexico included"},
        "target": {"name": "Family Unlimited", "price": 110.00, "data": "unlimited premium 5G data", "hotspot_gb": 40, "intl": "Canada and Mexico included"},
        "monthly_difference": 30.00, "effective": "2026-12-27 (next cycle start)", "applicable_promos": []}}


QUERY_BANK = [
    {"question": "How much data have I used this cycle?",
     "tool_calls": [usage()],
     "answer": "You've used 24.6 GB of your shared 50 GB this cycle (Nov 27 to Dec 26), so 25.4 GB is left. Chris has used 16.2 GB and Mei 8.4 GB."},
    {"question": "Am I going to go over my data this month?",
     "tool_calls": [usage()],
     "answer": "Slightly, yes. At about 1.76 GB a day you're on pace for roughly 52.8 GB by Dec 26. Going over doesn't cost extra, but speeds would slow to 600 kbps until the cycle resets."},
    {"question": "Which line is using the most data?",
     "tool_calls": [usage()],
     "answer": "Your own line. Chris Tan (415) 555-0134 has used 16.2 GB this cycle, compared with 8.4 GB on Mei's line (415) 555-0188."},
    {"question": "Why is my bill higher than last month?",
     "tool_calls": [bill()],
     "answer": "Your December bill is $119.80, up $10.90 from $108.90. The main reason is a one-time $10 Data Boost (5 GB) you added on Nov 30, plus $0.90 more in taxes and fees."},
    {"question": "When is my bill due?",
     "tool_calls": [bill()],
     "answer": "Your bill of $119.80 is due Dec 22. Autopay is on, so it will be charged to your Visa ending 4421 that day."},
    {"question": "Can you break down my December bill?",
     "tool_calls": [bill()],
     "answer": "Plan $80.00, Orbit X2 installment $30.00, autopay discount -$10.00, one-time Data Boost $10.00 and taxes and fees $9.80. That comes to $119.80."},
    {"question": "Can I use my phone in Canada?",
     "tool_calls": [roam("Canada", included=True, details="Talk, text and data included at no extra charge, up to 10 GB of data per month, then 256 kbps", day_pass=None)],
     "answer": "Yes. Canada is included with your plan, with talk, text and data at no extra charge. Data is full speed for up to 10 GB a month, then slows to 256 kbps."},
    {"question": "How much is an international day pass in Japan?",
     "tool_calls": [roam("Japan", included=False, day_pass_price=12.00, day_pass_terms="per line, per 24 hours of use, 1 GB high-speed then 256 kbps, calls and texts included", pay_as_you_go="not available")],
     "answer": "A Japan day pass is $12 per line for each 24 hours you use your phone. It includes 1 GB of high-speed data, then 256 kbps, plus calls and texts. Japan isn't included in your plan."},
    {"question": "I'm going to Italy next week. What will it cost to use my phone?",
     "tool_calls": [roam("Italy", included=False, day_pass_price=12.00, day_pass_terms="per line, per 24 hours of use, 1 GB high-speed then 256 kbps, calls and texts included"),
                    kb("Day pass activation", "Day passes add automatically the first time you use your phone abroad, and you are only charged on days you use it. Turn on airplane mode with Wi-Fi to avoid charges.")],
     "answer": "Italy isn't included in your plan. A day pass is $12 per line for each 24 hours of use, and it adds automatically the first time you use your phone there. Days you don't use it cost nothing."},
    {"question": "Does my plan work in Mexico?",
     "tool_calls": [roam("Mexico", included=True, details="Talk, text and data included at no extra charge, up to 10 GB of data per month, then 256 kbps")],
     "answer": "Yes, Mexico is included with your plan. Talk, text and data are free of extra charges, with up to 10 GB of data a month at full speed and then 256 kbps."},
    {"question": "Am I eligible to upgrade my phone?",
     "tool_calls": [upg()],
     "answer": "Yes. You've paid 13 of 24 installments on your Orbit X2 and your account is current, and the upgrade rule is 12 of 24. There's an offer for the Orbit X3 with up to $400 trade-in credit."},
    {"question": "How much do I still owe on my phone?",
     "tool_calls": [upg()],
     "answer": "You have 11 payments of $30.00 left on your Orbit X2, a remaining balance of $330.00. The final payment is Oct 22, 2027."},
    {"question": "Can I unlock my phone?",
     "tool_calls": [upg(), kb("Device unlocking", "Phones on an installment plan unlock automatically once the device is paid off. Phones bought outright unlock after 60 days of service.")],
     "answer": "Not yet. Your Orbit X2 is still on an installment plan, so it unlocks once it's paid off. That's your final payment on Oct 22, 2027, with $330.00 remaining."},
    {"question": "What promos do I have right now?",
     "tool_calls": [promos()],
     "answer": "You have the autopay discount active ($5 off per line each month). The Holiday Data Boost (10 GB extra for one cycle) is available to claim in the app until Dec 31. Fall Switch and StreamBox expired earlier."},
    {"question": "Is the Fall Switch $200 credit still available?",
     "tool_calls": [promos()],
     "answer": "No, Fall Switch expired on Nov 30, so the $200 credit for adding a line is no longer available. The Holiday Data Boost, with 10 GB extra, is open until Dec 31."},
    {"question": "Can I still get the 3 months of free StreamBox?",
     "tool_calls": [promos()],
     "answer": "Unfortunately not. The StreamBox 3 months free offer ended on Oct 31. The Holiday Data Boost (10 GB extra for one cycle) is available until Dec 31."},
    {"question": "What plan am I on?",
     "tool_calls": [plan()],
     "answer": "You're on Family Share 50 with 2 lines for $80.00 a month ($40 per line). It includes 50 GB of shared 5G data, 10 GB of hotspot, and your autopay discount is applied."},
    {"question": "How does Family Unlimited compare to my plan?",
     "tool_calls": [cmp_plans()],
     "answer": "Family Unlimited is $110 a month for 2 lines, $30 more than Family Share 50 ($80). You'd get unlimited premium 5G data and 40 GB of hotspot instead of 50 GB shared and 10 GB. No promos currently apply to this switch."},
    {"question": "How do I switch to Family Unlimited and when would it start?",
     "tool_calls": [{"name": "preview_plan_change", "input": {"account": ACCT, "target": "Family Unlimited"}, "output": {"allowed": True, "effective": "2026-12-27", "new_monthly_price": 110.00, "proration": "none, starts at cycle start", "fees": 0.00, "promos_applied": [], "how": "Nimbus app > Plan > Change plan"}}],
     "answer": "Open the Nimbus app, go to Plan, then Change plan. The switch starts Dec 27 when your next cycle begins, at $110 a month with no fees and no proration."},
    {"question": "How much would it cost to add a third line?",
     "tool_calls": [plan(), kb("Add a line", "Each added line on Family Share 50 is $25 per month, plus a one-time $15 activation fee. Shared data stays at 50 GB. Autopay discount of $5 applies to each line.")],
     "answer": "A third line on Family Share 50 is $25 a month plus a one-time $15 activation fee. The shared 50 GB stays the same, and the $5 autopay discount would apply to it too."},
    {"question": "I have no signal at home. What should I do?",
     "tool_calls": [trouble("no signal", outage=False, steps=["Turn airplane mode on for 10 seconds, then off", "Restart the phone", "Turn on Wi-Fi Calling in Settings > Phone > Wi-Fi Calling to use calls and texts over your home Wi-Fi"], note="No outage reported near your address")],
     "answer": "There's no outage reported near your address. Try airplane mode on for 10 seconds, then off, and restart your phone. Turn on Wi-Fi Calling to make calls and texts over your home Wi-Fi."},
    {"question": "My data is really slow. Why?",
     "tool_calls": [trouble("slow data", throttled=False, steps=["Toggle airplane mode", "Turn Wi-Fi off to test on mobile data", "Reset network settings if it persists"]), usage()],
     "answer": "Your data isn't being slowed down. You've used 24.6 GB of 50 GB, so you're at full speed. Try toggling airplane mode, test with Wi-Fi off, and reset network settings if it persists."},
    {"question": "How do I turn on Wi-Fi calling?",
     "tool_calls": [kb("Wi-Fi Calling", "Go to Settings > Phone > Wi-Fi Calling and switch it on. Confirm your emergency address when asked. Calls over Wi-Fi are free and use no mobile data. Works on the Orbit X2.")],
     "answer": "Go to Settings > Phone > Wi-Fi Calling and switch it on, then confirm your emergency address. Calls over Wi-Fi are free and use no mobile data, and it works on your Orbit X2."},
    {"question": "How do I move my eSIM to a new phone?",
     "tool_calls": [kb("Transfer eSIM", "In the Nimbus app go to Lines > select the line > Transfer eSIM, and scan the QR code on the new phone. Keep both phones on Wi-Fi. The old phone is deactivated once the transfer completes. Takes about 5 minutes.")],
     "answer": "In the Nimbus app go to Lines, pick the line, then Transfer eSIM and scan the QR code on your new phone. Keep both phones on Wi-Fi. It takes about 5 minutes and the old phone is deactivated when it completes."},
    {"question": "What happens if I use more than 50 GB?",
     "tool_calls": [plan(), usage(), kb("Data limit", "After the shared data limit, speeds slow to 600 kbps until the next cycle. There are no overage charges. A one-time Data Boost adds 5 GB for $10.")],
     "answer": "There are no overage charges. After 50 GB your speeds slow to 600 kbps until the cycle resets on Dec 27. If you want more first, a one-time Data Boost adds 5 GB for $10."},
    {"question": "Can I change how I pay my bill?",
     "tool_calls": [bill(), kb("Change payment method", "Go to Nimbus app > Billing > Payment method. Changes before the charge date take effect for the next charge. Keeping autopay on keeps the $5 per line discount.")],
     "answer": "Yes, in the Nimbus app go to Billing, then Payment method. A change made before Dec 22 applies to your next charge. Keep autopay on to hold your $5 per line discount."},
    {"question": "When does my billing cycle reset?",
     "tool_calls": [usage()],
     "answer": "Your current cycle ends Dec 26, with 16 days left, and the next one starts Dec 27. Your shared data resets to 50 GB then."},
    {"question": "I'm visiting London over the holidays. Is that covered?",
     "tool_calls": [roam("United Kingdom", included=False, day_pass_price=12.00, day_pass_terms="per line, per 24 hours of use, 1 GB high-speed then 256 kbps, calls and texts included")],
     "answer": "The UK isn't included in your plan. A day pass is $12 per line for each 24 hours of use, with 1 GB of high-speed data then 256 kbps, plus calls and texts."},
    {"question": "Will Mei's phone work in Mexico too?",
     "tool_calls": [roam("Mexico", included=True, applies_to="all lines on the account", details="Talk, text and data included at no extra charge, up to 10 GB of data per month, then 256 kbps")],
     "answer": "Yes. Mexico is included for every line on your account, including Mei's, with talk, text and up to 10 GB of data a month at full speed, then 256 kbps."},
]

SUGGESTED = [0, 3, 6, 10, 14, 17]

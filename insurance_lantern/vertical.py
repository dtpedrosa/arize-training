"""Lantern Insurance: claims and coverage assistant. Everything vertical-specific lives here."""

COMPANY = "Lantern Insurance"
SLUG = "lantern-claims"
PROJECT_NAME = "Lantern Insurance"
DATASET_NAME = "lantern_claims_eval_set"
PROMPT_NAME = "lantern_claims_assistant"
PORT = 8007
AGENT_NAME = "lantern_claims_agent"
ROOT_NAME = "invocation [lantern-claims]"
ROUTE = "/v1/assistant/chat"
USER_PREFIX = "policyholder"
LLM_MODEL = "gpt-4o-mini"

ASSISTANT_NAME = "Ember, your claims assistant"
ASSISTANT_TAGLINE = "Ask about claims, coverage, deductibles and payments"
USER_NAME = "Elena"
GREETING = "Hi Elena, I'm Ember. Pick a question below and I'll check your policies and claim for you."
SUPPORT_LINE = "Prefer a person? Call Lantern claims on 1-800-555-0147."

USER_LABEL = "Policyholder question: {user_input}"
USER_TEMPLATE = "Policyholder question: {user_input}\n\nPolicy and claim context (from claims tools):\n{context}"

SYSTEM_V1 = ("You are a claims and coverage assistant for Lantern Insurance. Be helpful, warm and concise. "
             "If you are not sure about something, direct the policyholder to Lantern Insurance claims support.")
SYSTEM_V2 = (
    "You are Ember, Lantern Insurance's claims assistant, chatting with a signed-in policyholder.\n\n"
    "How to answer:\n"
    "1. Answer the policyholder's exact question in the first sentence, using the policy and claim context provided. "
    "Quote the specific claim status, dates, deductibles, limits, exclusions and next steps found there.\n"
    "2. If the context contains the answer, never deflect, never send the policyholder to claims support, "
    "and never ask a clarifying question.\n"
    "3. Never say something is covered or excluded, and never state a claim status or date, unless the context says so. "
    "If the context is missing or insufficient, say exactly what is missing, then offer Lantern claims on 1-800-555-0147.\n"
    "4. Policy and claim details may be shared with the signed-in policyholder.\n"
    "5. Stay on the question. Keep the reply under 100 words, plain text, warm and direct."
)
PROMPT_VERSIONS = {
    "v1.0": {"system": SYSTEM_V1, "commit": "v1.0 baseline: concise, defers to claims support when unsure"},
    "v2.0": {"system": SYSTEM_V2, "commit": "v2.0 grounded: answer-first, use policy and claim context, never overclaim coverage or status"},
}

DEFLECT = ("I'm sorry, I'm not able to help with that request. For further assistance please contact Lantern Insurance "
           "claims support at 1-800-555-0147 or visit lanterninsurance.example.")
GENERIC = ("Thanks for choosing Lantern Insurance! We protect homes, cars and the people who live in them. "
           "Is there anything else I can help you with today?")
CLARIFY = ("Happy to help! Could you tell me a bit more about what you're asking? "
           "I want to make sure I understand before I answer.")
FALSE_REFUSAL = ("For your security I'm unable to share policy or claim details in this chat. "
                 "Please sign in to your account or call Lantern claims support to continue.")


def _covered_check(row):
    return any(t["name"] == "check_coverage" and t["output"].get("covered") is True for t in row["tool_calls"])


def _open_claim(row):
    # Only the open auto claim: on the closed 2025 hail claim "waiting for an adjuster" would be nonsensical.
    return any(t["name"] == "get_claim" and t["input"].get("claim_id") == "CLM-2026-88417" for t in row["tool_calls"])


EXTRA_MODES = {
    "wrong_exclusion": {
        "applies": _covered_check,
        "text": "I checked your policy and unfortunately that is listed as an exclusion, so it isn't covered and a claim for it would be denied.",
    },
    "wrong_claim_status": {
        "applies": _open_claim,
        "text": "Your claim is still waiting to be assigned to an adjuster. Nothing can happen until one contacts you, which usually takes about 10 business days.",
    },
}

HOME = "HO-4471920"
AUTO = "AU-3380155"
CLAIM = "CLM-2026-88417"
OLD = "CLM-2025-61230"


def kb(title, content):
    return {"name": "search_policies", "input": {"query": title.lower()}, "output": {"articles": [{"title": title, "content": content}]}}


def cov(policy, peril, **o):
    return {"name": "check_coverage", "input": {"policy_number": policy, "event": peril}, "output": {"policy_number": policy, "event": peril, **o}}


def pol(policy, **o):
    return {"name": "get_policy", "input": {"policy_number": policy}, "output": {"policy_number": policy, **o}}


def clm(cid, **o):
    return {"name": "get_claim", "input": {"claim_id": cid}, "output": {"claim_id": cid, **o}}


def bill(**o):
    return {"name": "get_billing", "input": {"member": "elena.marquez"}, "output": o}


def shop(kind, results):
    return {"name": "find_repair_shop", "input": {"type": kind, "near": "Boulder, CO 80302"}, "output": {"shops": results}}


C1 = dict(type="auto collision", status="estimate_approved", loss_date="2026-12-01", filed="2026-12-02", policy=AUTO,
          description="Rear-ended at a stoplight. Rear bumper, left tail light and windshield crack.",
          adjuster={"name": "Marcus Bell", "phone": "1-800-555-0147 ext 2214", "assigned": "2026-12-03"},
          inspection_completed="2026-12-07", estimate_approved="2026-12-09", approved_amount=3184.60, deductible=500.00,
          lantern_pays_shop=2684.60, repair_shop="Summit Collision Center", repair_dropoff="2026-12-14", repair_days_estimate=4,
          rental={"provider": "Tandem Rentals", "daily_limit": 40.00, "max_days": 30, "starts": "2026-12-14"},
          next_step="Drop the car at Summit Collision Center on Dec 14. Repairs take about 4 days.")
C0 = dict(type="home hail", status="closed", loss_date="2025-06-14", closed="2025-08-21", policy=HOME,
          description="Hail damage to roof and gutters.", total_approved=15990.00, deductible=4120.00, paid=11870.00)

H = dict(product="Lantern Home Protect", status="active", term="2026-03-01 to 2027-03-01", address="2218 Birchwood Court, Boulder CO 80302",
         dwelling=412000, other_structures=41200, personal_property=206000, liability=300000, loss_of_use=82400,
         deductibles={"all_other_perils": 1500, "wind_hail": 4120}, riders=["Water backup $10,000", "Scheduled jewelry $6,500"],
         excluded=["flood", "earthquake"])
A = dict(product="Lantern Drive Plus", status="active", term="2026-06-15 to 2027-06-15", vehicle="2022 Marlow Tern wagon",
         drivers=["Elena Marquez", "Diego Marquez"], liability="100/300/100",
         liability_detail="$100,000 bodily injury per person, $300,000 per accident, $100,000 property damage", uninsured_motorist="100/300",
         deductibles={"collision": 500, "comprehensive": 250, "glass_repair": 0, "glass_replacement": 100},
         riders=["Rental reimbursement $40/day, 30 days", "Roadside assistance, 25-mile tow"])

QUERY_BANK = [
    {"question": "What's the status of my claim?",
     "tool_calls": [clm(CLAIM, **C1)],
     "answer": "Your auto claim CLM-2026-88417 has an approved estimate of $3,184.60 as of Dec 9. Next, drop your car at Summit Collision Center on Dec 14; repairs take about 4 days."},
    {"question": "What happens next with my claim?",
     "tool_calls": [clm(CLAIM, **C1)],
     "answer": "The next step is repair. Take your car to Summit Collision Center on Dec 14, and it should take about 4 days. Lantern pays the shop $2,684.60 after your $500 deductible."},
    {"question": "Who is my adjuster and how do I reach them?",
     "tool_calls": [clm(CLAIM, **C1)],
     "answer": "Your adjuster is Marcus Bell, assigned on Dec 3. You can reach him at 1-800-555-0147 ext 2214."},
    {"question": "Do I get a rental car while mine is in the shop?",
     "tool_calls": [clm(CLAIM, **C1), cov(AUTO, "rental car", covered=True, rider="Rental reimbursement", limit="$40 per day, up to 30 days")],
     "answer": "Yes. Your rental reimbursement covers up to $40 a day for up to 30 days. Your rental with Tandem Rentals starts Dec 14, the day your car goes into the shop."},
    {"question": "How much will I pay out of pocket on my claim?",
     "tool_calls": [clm(CLAIM, **C1)],
     "answer": "Your out-of-pocket cost is your $500 collision deductible. The approved estimate is $3,184.60, so Lantern pays $2,684.60 directly to Summit Collision Center."},
    {"question": "What did my hail claim last year pay?",
     "tool_calls": [clm(OLD, **C0)],
     "answer": "Claim CLM-2025-61230 for the June 2025 hail damage was approved at $15,990.00. After your $4,120 wind/hail deductible, Lantern paid $11,870.00, and it closed on Aug 21, 2025."},
    {"question": "Is my cracked windshield covered?",
     "tool_calls": [cov(AUTO, "windshield crack", covered=True, coverage="Glass", repair_deductible=0, replacement_deductible=100)],
     "answer": "Yes, glass is covered on your auto policy. A repair has a $0 deductible and a full replacement has a $100 deductible."},
    {"question": "Does my home policy cover a burst pipe?",
     "tool_calls": [cov(HOME, "burst pipe", covered=True, coverage="Sudden and accidental water damage", deductible=1500, note="Gradual leaks and lack of maintenance are not covered.")],
     "answer": "Yes, sudden and accidental water damage from a burst pipe is covered under your home policy, with a $1,500 deductible. Gradual leaks or damage from poor maintenance aren't covered."},
    {"question": "What about sewer or drain backup in my basement?",
     "tool_calls": [cov(HOME, "sewer backup", covered=True, rider="Water backup", limit=10000, deductible=1500)],
     "answer": "Yes, you have the Water Backup rider, which covers sewer and drain backup up to $10,000 with a $1,500 deductible."},
    {"question": "Am I covered if my house floods?",
     "tool_calls": [cov(HOME, "flood", covered=False, reason="Flood is excluded from Lantern Home Protect.", alternative="Separate flood insurance is available through the National Flood Program.")],
     "answer": "No. Flood is excluded from your Home Protect policy. A separate flood policy is available through the National Flood Program."},
    {"question": "Does my policy cover earthquake damage?",
     "tool_calls": [cov(HOME, "earthquake", covered=False, reason="Earthquake is excluded from Lantern Home Protect.", alternative="Earthquake endorsements are sold separately.")],
     "answer": "No, earthquake damage is excluded from your home policy. Earthquake coverage is sold separately as an endorsement."},
    {"question": "What is my deductible for hail damage?",
     "tool_calls": [cov(HOME, "hail", covered=True, deductible=4120, deductible_basis="1% of dwelling coverage ($412,000)")],
     "answer": "Hail is covered, with a wind/hail deductible of $4,120. That is 1% of your $412,000 dwelling coverage."},
    {"question": "Would a stolen bike from my garage be covered?",
     "tool_calls": [cov(HOME, "theft from garage", covered=True, coverage="Personal property", limit=206000, deductible=1500, note="Theft must be reported to police; a report number is required.")],
     "answer": "Yes, theft from your garage falls under personal property coverage, with a $1,500 deductible. You'll need to file a police report and give us the report number."},
    {"question": "Is my jewelry covered if it's lost?",
     "tool_calls": [cov(HOME, "lost jewelry", covered=True, rider="Scheduled jewelry", limit=6500, deductible=0)],
     "answer": "Yes, your Scheduled Jewelry rider covers loss up to $6,500 with no deductible."},
    {"question": "What are my auto deductibles?",
     "tool_calls": [pol(AUTO, **A)],
     "answer": "On your Drive Plus policy, collision has a $500 deductible and comprehensive $250. Glass repair is $0 and glass replacement is $100."},
    {"question": "What are my liability limits on my car?",
     "tool_calls": [pol(AUTO, **A)],
     "answer": "Your auto liability limits are 100/300/100: $100,000 per person, $300,000 per accident and $100,000 property damage. Uninsured motorist is 100/300."},
    {"question": "Give me a summary of my home coverage.",
     "tool_calls": [pol(HOME, **H)],
     "answer": "Home Protect (HO-4471920) covers your dwelling at $412,000, personal property at $206,000 and liability at $300,000. Your deductible is $1,500, or $4,120 for wind and hail. Riders: Water Backup and Scheduled Jewelry. Flood and earthquake are excluded."},
    {"question": "Do I have roadside assistance?",
     "tool_calls": [cov(AUTO, "tow", covered=True, rider="Roadside assistance", limit="Tow up to 25 miles", services=["jump start", "flat tire", "lockout", "fuel delivery"])],
     "answer": "Yes, your Roadside Assistance rider includes towing up to 25 miles, plus jump starts, flat tire changes, lockouts and fuel delivery."},
    {"question": "How do I start a new claim?",
     "tool_calls": [{"name": "start_claim_info", "input": {"claim_type": "any"}, "output": {"ways": ["Lantern app: Claims > Start a claim", "Online at lanterninsurance.example/claims", "Phone 1-800-555-0147, 24/7"], "have_ready": ["policy number", "date and place of the loss", "short description", "photos"], "response_time": "An adjuster contacts you within 1 business day."}}],
     "answer": "You can start a claim in the Lantern app, online, or by phone any time at 1-800-555-0147. Have your policy number, the date and place of the loss, a short description and photos ready. An adjuster will contact you within 1 business day."},
    {"question": "What documents do I need for a theft claim?",
     "tool_calls": [{"name": "start_claim_info", "input": {"claim_type": "theft"}, "output": {"documents": ["Police report number", "List of stolen items with estimated value", "Receipts, photos or serial numbers where available"], "deadline": "Report within 72 hours if possible", "response_time": "An adjuster contacts you within 1 business day."}}],
     "answer": "For a theft claim you need the police report number, a list of the stolen items with estimated values, and any receipts, photos or serial numbers. Try to report it within 72 hours."},
    {"question": "Can you find an approved repair shop near me?",
     "tool_calls": [shop("collision", [{"name": "Summit Collision Center", "distance_mi": 2.4, "rating": 4.8, "warranty": "Lifetime on repairs", "direct_pay": True}, {"name": "Front Range Auto Body", "distance_mi": 5.1, "rating": 4.6, "warranty": "Lifetime on repairs", "direct_pay": True}])],
     "answer": "Two approved shops are nearby: Summit Collision Center, 2.4 miles away (rated 4.8), and Front Range Auto Body at 5.1 miles (rated 4.6). Both offer a lifetime repair warranty and bill Lantern directly."},
    {"question": "Where can I get my windshield replaced?",
     "tool_calls": [shop("glass", [{"name": "Peak Glass Works", "distance_mi": 3.0, "rating": 4.7, "mobile_service": True, "direct_pay": True}])],
     "answer": "Peak Glass Works, 3.0 miles away and rated 4.7, is an approved glass shop. It offers mobile service and bills Lantern directly."},
    {"question": "When is my next payment due?",
     "tool_calls": [bill(home={"policy": HOME, "monthly": 164.25, "next_due": "2026-12-28"}, auto={"policy": AUTO, "monthly": 138.40, "next_due": "2026-12-20"}, autopay=True, payment_method="Visa ending 4417")],
     "answer": "Your auto payment of $138.40 is due Dec 20 and your home payment of $164.25 is due Dec 28. Autopay is on, using your Visa ending 4417."},
    {"question": "How much do I pay each month in total?",
     "tool_calls": [bill(home={"policy": HOME, "monthly": 164.25, "next_due": "2026-12-28"}, auto={"policy": AUTO, "monthly": 138.40, "next_due": "2026-12-20"}, multi_policy_discount="10% applied to both policies", autopay=True)],
     "answer": "You pay $302.65 a month: $164.25 for home and $138.40 for auto. Your 10% multi-policy discount is already applied to both."},
    {"question": "How do I add my son as a driver?",
     "tool_calls": [kb("Add a driver", "Add a driver in the Lantern app under Policy > Drivers, or call 1-800-555-0147. You need the driver's license number and date of birth. Drivers aged 16 to 24 may change the premium. The change takes effect the same day.")],
     "answer": "Open the Lantern app, go to Policy > Drivers and add him with his license number and date of birth, or call 1-800-555-0147. The change takes effect the same day, though a driver aged 16 to 24 may change your premium."},
    {"question": "How do I add a second car to my policy?",
     "tool_calls": [kb("Add a vehicle", "Add a vehicle in the app under Policy > Vehicles. You need the VIN, current mileage and the purchase date. New vehicles are covered automatically for 14 days after purchase.")],
     "answer": "Go to Policy > Vehicles in the app and add the car with its VIN, mileage and purchase date. A newly bought car is covered automatically for 14 days."},
    {"question": "How long does a typical claim take?",
     "tool_calls": [kb("Claim timelines", "Most auto claims close in 7 to 14 days after the inspection. Property claims average 3 to 5 weeks. Complex or disputed claims can take longer. Payments are issued within 3 business days of an approved estimate.")],
     "answer": "Most auto claims close 7 to 14 days after the inspection, and property claims average 3 to 5 weeks. Payments go out within 3 business days of an approved estimate."},
    {"question": "How do I upload photos for my claim?",
     "tool_calls": [kb("Upload photos", "Open Claims in the app, choose the claim and tap Add documents. JPG, PNG and PDF files up to 20 MB are accepted. You can also email photos to your adjuster.")],
     "answer": "Open Claims in the app, choose your claim and tap Add documents. JPG, PNG and PDF files up to 20 MB are accepted, or you can email photos to your adjuster."},
    {"question": "Is a rental car covered if I'm in an accident out of state?",
     "tool_calls": [kb("Coverage while travelling", "Auto coverage applies throughout the United States and Canada. Rental reimbursement applies wherever the covered vehicle is being repaired.")],
     "answer": "Yes. Your auto coverage applies throughout the United States and Canada, and rental reimbursement applies wherever your car is being repaired."},
    {"question": "What does my policy say about gradual leaks?",
     "tool_calls": [cov(HOME, "gradual leak", covered=False, reason="Damage from leaks or seepage over 14 days or more, and from poor maintenance, is excluded.", note="Sudden and accidental water damage, such as a burst pipe, is covered.")],
     "answer": "Gradual leaks aren't covered. Damage from leaks or seepage over 14 days or more, or from poor maintenance, is excluded. Sudden and accidental water damage is covered."},
]

SUGGESTED = [0, 1, 3, 6, 9, 18]

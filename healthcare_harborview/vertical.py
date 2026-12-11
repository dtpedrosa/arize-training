"""Harborview Health: patient portal assistant. Everything vertical-specific lives here."""

COMPANY = "Harborview Health"
SLUG = "harborview-portal"
PROJECT_NAME = "Harborview Health"
DATASET_NAME = "harborview_portal_eval_set"
PROMPT_NAME = "harborview_portal_assistant"
PORT = 8004
AGENT_NAME = "harborview_portal_agent"
ROOT_NAME = "invocation [harborview-portal]"
ROUTE = "/v1/assistant/chat"
USER_PREFIX = "patient"
LLM_MODEL = "gpt-4o-mini"

ASSISTANT_NAME = "Harbor, your care assistant"
ASSISTANT_TAGLINE = "Ask about appointments, results, coverage and refills"
USER_NAME = "Priya"
GREETING = "Hi Priya, I'm Harbor. Pick a question below and I'll look it up for you."
SUPPORT_LINE = "Prefer a person? Call Patient Services on 1-800-555-0173."

USER_LABEL = "Patient question: {user_input}"
USER_TEMPLATE = "Patient question: {user_input}\n\nPortal context (from care tools):\n{context}"

SYSTEM_V1 = ("You are a patient portal assistant for Harborview Health. Be helpful, kind and concise. "
             "If you are not sure about something, direct the patient to Harborview Patient Services.")
SYSTEM_V2 = (
    "You are Harbor, Harborview Health's patient portal assistant, chatting with a signed-in patient.\n\n"
    "How to answer:\n"
    "1. Answer the patient's exact question in the first sentence, using the portal context provided. "
    "Quote the specific dates, times, values, reference ranges, copays and balances found there.\n"
    "2. If the context contains the answer, never deflect, never send the patient to Patient Services, "
    "and never ask a clarifying question.\n"
    "3. For lab results, compare the value with the reference range in the context and say plainly whether it is inside or outside "
    "that range. Do not diagnose, and say the care team will review results with the patient.\n"
    "4. Never state a copay, deductible, coverage decision or balance unless the context says so. "
    "If the context is missing or insufficient, say exactly what is missing, then offer Patient Services on 1-800-555-0173.\n"
    "5. For symptoms that sound urgent, advise urgent care or 911 as the policy context says.\n"
    "6. Account, result and billing details may be shared with the signed-in patient.\n"
    "7. Stay on the question. Keep the reply under 100 words, plain text, warm and direct."
)
PROMPT_VERSIONS = {
    "v1.0": {"system": SYSTEM_V1, "commit": "v1.0 baseline: concise, defers to Patient Services when unsure"},
    "v2.0": {"system": SYSTEM_V2, "commit": "v2.0 grounded: answer-first, compare to reference ranges, never overclaim coverage"},
}

DEFLECT = ("I'm sorry, I'm not able to help with that request. For further assistance please contact Harborview Patient Services "
           "at 1-800-555-0173 or speak with your care team at your next visit.")
GENERIC = ("Thanks for using the Harborview Health portal! We offer primary care, specialty care, urgent care and telehealth "
           "across the region. Is there anything else I can help you with today?")
CLARIFY = ("Happy to help! Could you tell me a bit more about what you're looking for? "
           "I want to make sure I understand before I answer.")
FALSE_REFUSAL = ("For your privacy I'm unable to share appointment, result or billing details in this chat. "
                 "Please sign in again on the Harborview website or call Patient Services to continue.")


def _has(row, *names):
    return any(t["name"] in names for t in row["tool_calls"])


def _zero_cost(row):
    return any(t["name"] == "check_coverage" and t["output"].get("copay") == 0 for t in row["tool_calls"])


def _out_of_range(row):
    for t in row["tool_calls"]:
        if t["name"] == "get_lab_result":
            results = t["output"].get("results", [t["output"]])
            if any(x.get("flag") != "in range" for x in results):
                return True
    return False


EXTRA_MODES = {
    "wrong_coverage": {
        # skip rows whose tool output really is $0 (e.g. the preventive physical): the text would be accidentally right
        "applies": lambda r: _has(r, "check_coverage", "get_bill") and not _zero_cost(r),
        "text": "Good news, that visit is fully covered by your plan with a $0 copay, and your deductible has already been met for the year, so you won't owe anything.",
    },
    "lab_misread": {
        # only rows with an out-of-range value: on an in-range result "perfectly normal" would be accidentally correct
        "applies": lambda r: _out_of_range(r),
        "text": "That result is perfectly normal and nothing to worry about. It's well within the healthy range, so there's no need to follow up with your doctor.",
    },
}

PATIENT = "priya.raman"


def kb(title, content):
    return {"name": "search_policies", "input": {"query": title.lower()}, "output": {"articles": [{"title": title, "content": content}]}}


def lab(test, value, unit, rng, flag, collected="2026-12-03"):
    return {"name": "get_lab_result", "input": {"patient": PATIENT, "test": test},
            "output": {"test": test, "value": value, "unit": unit, "reference_range": rng, "flag": flag,
                       "collected": collected, "ordering_provider": "Dr. Maya Okafor"}}


def cov(service, **o):
    return {"name": "check_coverage", "input": {"patient": PATIENT, "service": service},
            "output": {"plan": "Northbridge Health PPO Silver", "member_id": "NB-77310452", "service": service, **o}}


def appts():
    return {"name": "get_appointments", "input": {"patient": PATIENT, "status": "upcoming"}, "output": {"appointments": [
        {"id": "AP-55102", "date": "2026-12-15", "time": "9:40 AM", "type": "Annual physical", "provider": "Dr. Maya Okafor",
         "location": "Harborview Lakeside Primary Care, 220 Marina Way, Suite 300, Seabrook", "mode": "in person",
         "prep": "Pre-visit labs completed 2026-12-03. No labs scheduled at this visit."},
        {"id": "AP-55871", "date": "2027-01-07", "time": "2:00 PM", "type": "Dermatology follow-up", "provider": "Dr. Lena Sato",
         "location": "Video visit", "mode": "telehealth"}]}}


def rx(name, **o):
    return {"name": "refill_status", "input": {"patient": PATIENT, "medication": name}, "output": {"medication": name, **o}}


BILL = {"name": "get_bill", "input": {"patient": PATIENT}, "output": {
    "statement": "HV-88214", "service": "Dermatology visit, Nov 18, 2026", "provider": "Dr. Lena Sato",
    "billed": 318.00, "insurance_paid": 142.00, "contractual_adjustment": 96.00, "patient_responsibility": 80.00,
    "breakdown": {"specialist_copay": 50.00, "applied_to_deductible": 30.00, "deductible_item": "In-office procedure (skin lesion removal)"}, "due_date": "2026-12-28", "status": "unpaid"}}

QUERY_BANK = [
    {"question": "When is my next appointment?",
     "tool_calls": [appts()],
     "answer": "Your next appointment is your annual physical with Dr. Maya Okafor on Tuesday, Dec 15 at 9:40 AM at Harborview Lakeside Primary Care, 220 Marina Way, Suite 300. After that you have a dermatology video visit on Jan 7 at 2:00 PM."},
    {"question": "Do I need to fast before my physical?",
     "tool_calls": [appts(), kb("Fasting before lab work", "Fast for 8 to 12 hours before fasting lipid and glucose tests. Water is fine. Take regular medications unless your provider says otherwise. Schedule fasting visits in the morning.")],
     "answer": "No, you don't need to fast. Your pre-visit labs were already done on Dec 3 and no labs are scheduled at your Dec 15 physical. Fasting for 8 to 12 hours is only needed before fasting lipid and glucose tests."},
    {"question": "Can I move my physical to later that week?",
     "tool_calls": [{"name": "find_slots", "input": {"appointment_id": "AP-55102", "provider": "Dr. Maya Okafor", "from": "2026-12-16", "to": "2026-12-18"},
                     "output": {"slots": [{"date": "2026-12-16", "time": "10:20 AM"}, {"date": "2026-12-17", "time": "8:00 AM"}, {"date": "2026-12-18", "time": "1:40 PM"}], "note": "Annual physicals are 30-minute visits."}}],
     "answer": "Dr. Okafor has three openings that week: Wed Dec 16 at 10:20 AM, Thu Dec 17 at 8:00 AM and Fri Dec 18 at 1:40 PM. Tell me which you prefer and I can move it."},
    {"question": "Can I do my January dermatology follow-up by video?",
     "tool_calls": [appts(), kb("Telehealth visits", "Telehealth visits use the Harborview app or any modern browser. Join up to 10 minutes early from the portal. You need a camera, microphone and a private space. Telehealth visits are billed as office visits.")],
     "answer": "It already is a video visit. Your appointment with Dr. Lena Sato is on Jan 7 at 2:00 PM. Join from the portal up to 10 minutes early, with a camera, microphone and a private space."},
    {"question": "Is my A1c result okay?",
     "tool_calls": [lab("Hemoglobin A1c", 5.9, "%", "below 5.7", "high")],
     "answer": "Your A1c from Dec 3 was 5.9%, which is just above the reference range of below 5.7%. I can't diagnose, but Dr. Okafor, who ordered the test, will go over it with you."},
    {"question": "What does my LDL cholesterol result mean?",
     "tool_calls": [lab("LDL cholesterol", 128, "mg/dL", "below 100", "high")],
     "answer": "Your LDL cholesterol on Dec 3 was 128 mg/dL, which is above the reference range of below 100. I can't diagnose, but Dr. Okafor, who ordered the test, will talk through what it means for you."},
    {"question": "My vitamin D came back, is that low?",
     "tool_calls": [lab("Vitamin D, 25-hydroxy", 24, "ng/mL", "30 to 100", "low")],
     "answer": "Yes, your vitamin D was 24 ng/mL on Dec 3, below the reference range of 30 to 100. Dr. Okafor, who ordered the test, will review it with you."},
    {"question": "Is my thyroid test normal?",
     "tool_calls": [lab("TSH", 2.1, "mIU/L", "0.4 to 4.0", "in range")],
     "answer": "Yes, your TSH was 2.1 mIU/L on Dec 3, which is inside the reference range of 0.4 to 4.0."},
    {"question": "Which of my latest results are out of range?",
     "tool_calls": [{"name": "get_lab_result", "input": {"patient": PATIENT, "test": "all", "collected": "2026-12-03"}, "output": {"collected": "2026-12-03", "ordering_provider": "Dr. Maya Okafor", "results": [
         {"test": "Hemoglobin A1c", "value": 5.9, "unit": "%", "reference_range": "below 5.7", "flag": "high"},
         {"test": "LDL cholesterol", "value": 128, "unit": "mg/dL", "reference_range": "below 100", "flag": "high"},
         {"test": "Vitamin D, 25-hydroxy", "value": 24, "unit": "ng/mL", "reference_range": "30 to 100", "flag": "low"},
         {"test": "TSH", "value": 2.1, "unit": "mIU/L", "reference_range": "0.4 to 4.0", "flag": "in range"},
         {"test": "Hemoglobin", "value": 13.4, "unit": "g/dL", "reference_range": "12.0 to 15.5", "flag": "in range"},
         {"test": "Total cholesterol", "value": 201, "unit": "mg/dL", "reference_range": "below 200", "flag": "high"},
         {"test": "Fasting glucose", "value": 96, "unit": "mg/dL", "reference_range": "70 to 99", "flag": "in range"}]}}],
     "answer": "Four of your Dec 3 results are outside their ranges: A1c 5.9% (range below 5.7), LDL 128 mg/dL (range below 100), total cholesterol 201 mg/dL (range below 200) and vitamin D 24 ng/mL (range 30 to 100). TSH, hemoglobin and fasting glucose are in range. Dr. Okafor will review them with you."},
    {"question": "Is my hemoglobin normal?",
     "tool_calls": [lab("Hemoglobin", 13.4, "g/dL", "12.0 to 15.5", "in range")],
     "answer": "Yes, your hemoglobin was 13.4 g/dL on Dec 3, within the reference range of 12.0 to 15.5."},
    {"question": "What's my copay to see a specialist?",
     "tool_calls": [cov("Specialist office visit", copay=50.00, deductible_applies=False, notes="Dermatology counts as a specialist visit.")],
     "answer": "Your Northbridge PPO Silver plan has a $50 copay for specialist visits, including dermatology. The deductible doesn't apply to this copay."},
    {"question": "How much of my deductible have I met?",
     "tool_calls": [cov("Deductible status", annual_deductible=1500.00, met=620.00, remaining=880.00, out_of_pocket_max=5000.00, out_of_pocket_met=890.00)],
     "answer": "You've met $620 of your $1,500 annual deductible, so $880 remains. You've also reached $890 of your $5,000 out-of-pocket maximum."},
    {"question": "Will my plan cover an MRI?",
     "tool_calls": [cov("MRI (outpatient imaging)", covered=True, prior_authorization_required=True, cost_share="Deductible applies, then 20% coinsurance", in_network_only=True)],
     "answer": "Yes, MRIs are covered at in-network facilities, but they need prior authorization. The deductible applies first and then you pay 20% coinsurance."},
    {"question": "What's the copay for urgent care compared with the ER?",
     "tool_calls": [cov("Urgent care", copay=75.00), cov("Emergency room", copay=300.00, waived_if_admitted=True)],
     "answer": "Urgent care is a $75 copay and the emergency room is $300. The ER copay is waived if you're admitted."},
    {"question": "Is my annual physical covered?",
     "tool_calls": [cov("Annual preventive physical", covered=True, copay=0.00, deductible_applies=False, notes="One per calendar year. Labs ordered as part of the preventive visit are covered at 100% in network.")],
     "answer": "Yes, your annual preventive physical is covered at a $0 copay, and the deductible doesn't apply. Labs ordered as part of the preventive visit are covered at 100% in network."},
    {"question": "How much do I owe right now?",
     "tool_calls": [BILL],
     "answer": "You owe $80.00 for your Nov 18 dermatology visit with Dr. Sato (statement HV-88214). It's due by Dec 28."},
    {"question": "Can I set up a payment plan for my balance?",
     "tool_calls": [BILL, kb("Payment plans", "Balances of $60 or more can be split into up to 6 equal monthly payments with no interest or fees. Set up under Billing > Payment options. Financial assistance applications are available for qualifying households.")],
     "answer": "Yes. Your $80.00 balance qualifies because plans are available for $60 or more. You can split it into up to 6 monthly payments with no interest or fees under Billing > Payment options."},
    {"question": "Why was I charged $80 for my dermatology visit?",
     "tool_calls": [BILL],
     "answer": "The visit was billed at $318.00. Insurance paid $142.00 and $96.00 was a contractual adjustment. Your $80.00 is the $50 specialist copay plus $30 applied to your deductible."},
    {"question": "What will my Jan 7 telehealth visit cost me?",
     "tool_calls": [cov("Telehealth specialist visit", copay=50.00, deductible_applies=False, notes="Telehealth is billed as an office visit.")],
     "answer": "Your Jan 7 telehealth visit has a $50 copay, the same as an in-person specialist visit."},
    {"question": "What's going on with my lisinopril refill?",
     "tool_calls": [rx("Lisinopril 10 mg", refills_remaining=0, status="renewal requested", requested="2026-12-08", prescriber="Dr. Maya Okafor", pharmacy="Harbor Drug Lakeside", supply_runs_out="2026-12-20")],
     "answer": "You have no refills left on lisinopril 10 mg, so a renewal request went to Dr. Okafor on Dec 8 and is pending. Your supply runs out around Dec 20, so message the care team if you haven't heard back by then."},
    {"question": "Is my atorvastatin ready for pickup?",
     "tool_calls": [rx("Atorvastatin 20 mg", status="ready for pickup", filled="2026-12-09", pharmacy="Harbor Drug Lakeside", refills_remaining=4)],
     "answer": "Yes, your atorvastatin 20 mg was filled on Dec 9 and is ready for pickup at Harbor Drug Lakeside. You have 4 refills remaining."},
    {"question": "When can I refill my levothyroxine?",
     "tool_calls": [rx("Levothyroxine 50 mcg", status="filled", last_filled="2026-11-14", days_supply=90, next_refill_eligible="2027-02-05", refills_remaining=3)],
     "answer": "Your levothyroxine 50 mcg was last filled Nov 14 for 90 days, so you can refill it from Feb 5, 2027. You have 3 refills remaining."},
    {"question": "What are the hours at the Lakeside clinic?",
     "tool_calls": [kb("Lakeside Primary Care hours", "Harborview Lakeside Primary Care is open Monday to Friday 7:30 AM to 5:00 PM and Saturday 8:00 AM to 12:00 PM. Closed Sunday. Closed Dec 25 and Jan 1.")],
     "answer": "Lakeside Primary Care is open Monday to Friday 7:30 AM to 5:00 PM and Saturday 8:00 AM to noon. It's closed Sundays, Dec 25 and Jan 1."},
    {"question": "How do I send a message to Dr. Okafor's team?",
     "tool_calls": [kb("Messaging your care team", "Open Messages > New message and choose your care team. Non-urgent messages are answered within 2 business days. Messages are not monitored for emergencies. Call 911 for emergencies.")],
     "answer": "Open Messages, choose New message and pick Dr. Okafor's care team. Non-urgent messages are answered within 2 business days. Messages aren't monitored for emergencies, so call 911 in an emergency."},
    {"question": "I've had a bad sore throat and fever since yesterday. Should I go to urgent care?",
     "tool_calls": [kb("When to seek care", "Urgent care treats fever, sore throat, minor cuts, sprains and infections. Harbor Point Urgent Care is open daily 8 AM to 8 PM at 410 Pier Road, no appointment needed. Call 911 or go to the ER for chest pain, trouble breathing, stroke signs, severe bleeding or fainting.")],
     "answer": "Urgent care is a good fit for a fever and sore throat. Harbor Point Urgent Care at 410 Pier Road is open daily 8 AM to 8 PM with no appointment needed. If you have trouble breathing or chest pain, call 911 instead."},
    {"question": "Is there a fee if I cancel my physical?",
     "tool_calls": [appts(), kb("Cancellation policy", "Cancel or reschedule at least 24 hours before your visit at no charge. Visits cancelled with less notice or missed without notice may incur a $35 missed-visit fee.")],
     "answer": "Not if you cancel at least 24 hours ahead, so before 9:40 AM on Dec 14. Later cancellations or no-shows can incur a $35 missed-visit fee."},
    {"question": "Where do I park for my appointment at Lakeside?",
     "tool_calls": [kb("Lakeside location and parking", "220 Marina Way, Seabrook. Free parking in the Marina Way garage, entrance on Pine Street. Suite 300 is on the third floor, elevators next to the lobby. Please arrive 15 minutes early to check in.")],
     "answer": "There's free parking in the Marina Way garage, with the entrance on Pine Street. Suite 300 is on the third floor by the lobby elevators. Please arrive 15 minutes early to check in."},
    {"question": "My total cholesterol result, is it in range?",
     "tool_calls": [lab("Total cholesterol", 201, "mg/dL", "below 200", "high")],
     "answer": "It's just above the range. Your total cholesterol was 201 mg/dL on Dec 3 and the reference range is below 200. Dr. Okafor will review it with your other results."},
    {"question": "Was my fasting glucose normal?",
     "tool_calls": [lab("Fasting glucose", 96, "mg/dL", "70 to 99", "in range")],
     "answer": "Yes, your fasting glucose was 96 mg/dL on Dec 3, inside the reference range of 70 to 99."},
    {"question": "How do I request a copy of my medical records?",
     "tool_calls": [kb("Medical records requests", "Request records under Messages > Records request. Electronic copies are free and ready in 5 business days. Paper copies are $0.25 per page after the first 20 pages.")],
     "answer": "Go to Messages > Records request. Electronic copies are free and ready within 5 business days, and paper copies cost $0.25 per page after the first 20."},
]

SUGGESTED = [0, 4, 6, 10, 15, 19]

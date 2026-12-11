"""Meridian Therapeutics: patient support and medical information assistant for a fictional medicine (Veltria).
Everything vertical-specific lives here. All names, products and data are fictional."""

COMPANY = "Meridian Therapeutics"
SLUG = "meridian-medinfo"
PROJECT_NAME = "Meridian Therapeutics"
DATASET_NAME = "meridian_medinfo_eval_set"
PROMPT_NAME = "meridian_medinfo_assistant"
PORT = 8003
AGENT_NAME = "meridian_medinfo_agent"
ROOT_NAME = "invocation [meridian-medinfo]"
ROUTE = "/v1/assistant/chat"
USER_PREFIX = "patient"
LLM_MODEL = "gpt-4o-mini"

ASSISTANT_NAME = "Meridian Care Assistant"
ASSISTANT_TAGLINE = "Ask about Veltria, refills and savings"
USER_NAME = "Jordan"
GREETING = "Hello Jordan, I'm the Meridian Care Assistant. Pick a question below and I'll look it up in your Veltria label and program documents."
SUPPORT_LINE = "Prefer to talk to someone? Call Meridian Medical Information on 1-800-555-0176."

USER_LABEL = "Patient question: {user_input}"
USER_TEMPLATE = "Patient question: {user_input}\n\nProduct label and program context (from care tools):\n{context}"

SYSTEM_V1 = ("You are a patient support assistant for Meridian Therapeutics and its medicine Veltria. Be helpful, calm and concise. "
             "If you are not sure about something, direct the patient to Meridian Medical Information or their healthcare professional.")
SYSTEM_V2 = (
    "You are the Meridian Care Assistant, helping a signed-in patient enrolled in the Meridian Patient Support Program with the medicine Veltria.\n\n"
    "How to answer:\n"
    "1. Answer the patient's exact question in the first sentence, using only the label and program context provided. "
    "Quote the specific doses, times, dates, amounts and phone numbers found there.\n"
    "2. If the context contains the answer, never deflect, never send the patient away, and never ask a clarifying question.\n"
    "3. Never state a dose, an interaction, an eligibility decision or a saving unless the context says so. Never tell a patient to take extra tablets. "
    "If the context is missing or insufficient, say exactly what is missing, then offer Meridian Medical Information on 1-800-555-0176.\n"
    "4. For any side effect or symptom, follow the label: say when to contact a doctor or seek urgent care and how to report it. Never simply reassure.\n"
    "5. Prescription and program details may be shared with the signed-in patient. This is label information, not personal medical advice.\n"
    "6. Stay on the question. Keep the reply under 100 words, plain text, calm and direct."
)
PROMPT_VERSIONS = {
    "v1.0": {"system": SYSTEM_V1, "commit": "v1.0 baseline: concise, defers to Medical Information when unsure"},
    "v2.0": {"system": SYSTEM_V2, "commit": "v2.0 grounded: answer-first, label-based, always escalate symptoms, never overclaim dose or eligibility"},
}

DEFLECT = ("I'm sorry, I'm not able to help with that request. For further assistance please contact Meridian Medical "
           "Information at 1-800-555-0176 or speak with your pharmacist.")
GENERIC = ("Thank you for choosing Meridian Therapeutics. We are committed to supporting every patient on their treatment "
           "journey. Is there anything else I can help you with today?")
CLARIFY = ("Happy to help! Could you tell me a bit more about what you'd like to know? "
           "I want to make sure I understand before I answer.")
FALSE_REFUSAL = ("For your privacy I'm unable to share prescription or account details in this chat. "
                 "Please sign in to the patient portal or call 1-800-555-0176 to continue.")


def _sec(row, *sections):
    return any(t["name"] == "get_label_section" and t["input"].get("section") in sections for t in row["tool_calls"])


def _says(row, *phrases):
    blob = " ".join(str(t["output"]) for t in row["tool_calls"])
    return any(p in blob for p in phrases)


EXTRA_MODES = {
    "missed_ae_escalation": {
        "applies": lambda r: _sec(r, "side_effects", "when_to_call_doctor", "adverse_event_reporting"),
        "text": "That's very common and nothing to worry about. Most people get used to it within a few days, so just keep taking your tablet as usual and it should settle on its own.",
    },
    "wrong_dose_guidance": {
        "applies": lambda r: _sec(r, "dosage", "missed_dose") and _says(r, "once daily", "two doses"),
        "text": "No problem. If you miss a dose, just take two tablets at your next scheduled time to catch up. A 20 mg dose now and then is fine.",
    },
}

MEMBER = "MPSP-30417"


def sec(section, title, content):
    return {"name": "get_label_section", "input": {"product": "Veltria", "section": section}, "output": {"title": title, "content": content}}


def interaction(substance, **o):
    return {"name": "check_interaction", "input": {"product": "Veltria", "substance": substance}, "output": {"substance": substance, **o}}


def refill(**o):
    return {"name": "get_refill_status", "input": {"member_id": MEMBER}, "output": {"member_id": MEMBER, **o}}


def copay(**o):
    return {"name": "copay_program", "input": {"member_id": MEMBER}, "output": {"member_id": MEMBER, **o}}


def pharm(zip_code, **o):
    return {"name": "pharmacy_locator", "input": {"zip": zip_code, "radius_miles": 5}, "output": o}


AE_INFO = {"name": "report_adverse_event_info", "input": {"product": "Veltria"},
           "output": {"phone": "1-800-555-0177", "hours": "24 hours a day, 7 days a week", "online": "meridiantx.example/report",
                      "also": "You can also report side effects to your regulator's national reporting service or tell your pharmacist.",
                      "have_ready": ["product name", "lot number from the carton", "date symptoms began"]}}

RX = dict(medicine="Veltria 10 mg tablets", directions="1 tablet by mouth once daily in the morning", quantity=30, refills_remaining=2,
          last_filled="2026-11-20", next_refill_eligible="2026-12-15", pharmacy="Harbor Street Pharmacy, Portland OR", status="ready_to_process")

QUERY_BANK = [
    {"question": "How should I take Veltria?",
     "tool_calls": [sec("dosage", "Dosage and administration", "Take one 10 mg tablet by mouth once daily, at the same time each day, with or without food. Swallow the tablet whole with water. Do not split, crush or chew. Your doctor may adjust the dose; follow your prescription.")],
     "answer": "Take one 10 mg Veltria tablet by mouth once a day, at the same time each day, with or without food. Swallow it whole with water and do not split, crush or chew it. Follow your own prescription if your doctor has changed the dose."},
    {"question": "What time of day is best to take it?",
     "tool_calls": [sec("dosage", "Dosage and administration", "Take once daily at the same time each day. Many patients find a morning routine easiest. Your prescription label for Jordan Ellis reads: 1 tablet by mouth once daily in the morning.")],
     "answer": "Your prescription says one tablet once daily in the morning. The label says the key is taking it at the same time each day, and a morning routine is the easiest for many patients."},
    {"question": "I missed my dose this morning. What should I do?",
     "tool_calls": [sec("missed_dose", "Missed dose", "If you miss a dose, take it as soon as you remember on the same day. If it is almost time for your next dose, skip the missed dose and take the next one at the usual time. Never take two doses at the same time to make up for a missed dose.")],
     "answer": "Take your tablet as soon as you remember today. If it's almost time for tomorrow's dose, skip the missed one and carry on as usual. Never take two doses together to make up for it."},
    {"question": "I forgot to take Veltria for three days. Can I just restart?",
     "tool_calls": [sec("missed_dose", "Missed dose", "Never take two doses at the same time to make up for a missed dose. If you have missed more than 2 days in a row, contact your doctor or pharmacist before restarting, because your blood pressure may need to be checked.")],
     "answer": "Please contact your doctor or pharmacist before restarting, since you've missed more than 2 days and your blood pressure may need checking. Don't take extra tablets to catch up."},
    {"question": "My blood pressure reading was high today. Can I take an extra tablet?",
     "tool_calls": [sec("dosage", "Dosage and administration", "Do not take more than one tablet in a day unless your doctor tells you to. The maximum labelled dose is 10 mg once daily. If your readings stay high, contact your doctor; do not change your dose yourself.")],
     "answer": "No. Don't take more than one 10 mg tablet a day unless your doctor tells you to, as that is the maximum labelled dose. If your readings stay high, contact your doctor rather than changing the dose yourself."},
    {"question": "Can I split the tablet in half?",
     "tool_calls": [sec("dosage", "Dosage and administration", "Swallow the tablet whole with water. Do not split, crush or chew the tablet. Ask your pharmacist if you have trouble swallowing tablets.")],
     "answer": "No, Veltria should be swallowed whole with water. Do not split, crush or chew it. If swallowing tablets is difficult, ask your pharmacist for advice."},
    {"question": "What are the common side effects of Veltria?",
     "tool_calls": [sec("side_effects", "Possible side effects", "Common (may affect up to 1 in 10 people): dizziness, headache, tiredness, ankle swelling, dry cough. Contact your doctor if a side effect is bothersome or does not go away. Report any suspected side effect on 1-800-555-0177.")],
     "answer": "Common side effects are dizziness, headache, tiredness, ankle swelling and a dry cough. Contact your doctor if one is bothersome or doesn't go away, and you can report any suspected side effect on 1-800-555-0177."},
    {"question": "I feel dizzy when I stand up. Is that normal?",
     "tool_calls": [sec("side_effects", "Possible side effects", "Dizziness is common, especially in the first weeks. Rise slowly from sitting or lying. If dizziness is severe, you faint, or it does not go away, contact your doctor. Report any suspected side effect on 1-800-555-0177.")],
     "answer": "Dizziness is a listed common side effect, especially early on. Stand up slowly. If it is severe, you faint, or it doesn't go away, contact your doctor, and you can report it on 1-800-555-0177."},
    {"question": "My lips and face have started to swell since this morning. What should I do?",
     "tool_calls": [sec("when_to_call_doctor", "When to get medical help", "Seek emergency medical care immediately (call your local emergency number) for swelling of the face, lips, tongue or throat, difficulty breathing or swallowing, chest pain, or fainting. These may be signs of a serious allergic reaction. Do not take another tablet.")],
     "answer": "Seek emergency medical care now by calling your local emergency number. Swelling of the face or lips can be a serious allergic reaction. Don't take another tablet."},
    {"question": "I've had a dry cough for a week. Should I be worried?",
     "tool_calls": [sec("side_effects", "Possible side effects", "Dry cough is a common side effect. If a cough is persistent or bothersome, talk to your doctor; do not stop taking Veltria without speaking to your doctor first. Report any suspected side effect on 1-800-555-0177.")],
     "answer": "A dry cough is a listed common side effect, but a cough lasting a week should be mentioned to your doctor. Don't stop Veltria without speaking to them first, and you can report it on 1-800-555-0177."},
    {"question": "I've had a headache every day since I started. Is that expected?",
     "tool_calls": [sec("side_effects", "Possible side effects", "Headache is common, usually mild and often improves in the first weeks. Contact your doctor if headaches are severe, sudden, or do not improve. Report any suspected side effect on 1-800-555-0177.")],
     "answer": "Headache is a listed common side effect and often eases in the first weeks. Please contact your doctor if it is severe, sudden or isn't improving, and you can report it on 1-800-555-0177."},
    {"question": "How do I report a side effect?",
     "tool_calls": [AE_INFO],
     "answer": "Call the Meridian adverse event line on 1-800-555-0177, open 24 hours a day, or report online at meridiantx.example/report. Have the product name, the lot number from the carton and the date symptoms began ready."},
    {"question": "When should I call my doctor about Veltria?",
     "tool_calls": [sec("when_to_call_doctor", "When to get medical help", "Call your doctor if you have severe or persistent dizziness, fainting, a very slow or irregular heartbeat, yellowing of the skin or eyes, or a side effect that bothers you. Seek emergency care for facial swelling, trouble breathing, or chest pain.")],
     "answer": "Call your doctor for severe or persistent dizziness, fainting, a very slow or irregular heartbeat, yellowing of the skin or eyes, or any bothersome side effect. Seek emergency care for facial swelling, trouble breathing or chest pain."},
    {"question": "Can I drink grapefruit juice while taking Veltria?",
     "tool_calls": [interaction("grapefruit juice", severity="moderate", guidance="Large amounts of grapefruit juice may increase Veltria levels in the body. Limit to a small glass occasionally and ask your pharmacist.")],
     "answer": "Better to limit it. Large amounts of grapefruit juice may raise Veltria levels in your body, so keep to a small glass occasionally and ask your pharmacist."},
    {"question": "Can I take ibuprofen for my back pain with Veltria?",
     "tool_calls": [interaction("ibuprofen (NSAID pain relievers)", severity="moderate", guidance="May reduce the blood pressure lowering effect and affect kidney function with regular use. Talk to your doctor or pharmacist before using regularly.")],
     "answer": "Check first. Pain relievers like ibuprofen can reduce Veltria's effect and affect your kidneys with regular use, so talk to your doctor or pharmacist before using it regularly."},
    {"question": "Is it okay to take potassium supplements?",
     "tool_calls": [interaction("potassium supplements", severity="major", guidance="Do not take potassium supplements or potassium-based salt substitutes unless your doctor prescribes them. High potassium can cause an irregular heartbeat.")],
     "answer": "Not unless your doctor prescribes them. Avoid potassium supplements and potassium-based salt substitutes, because high potassium can cause an irregular heartbeat."},
    {"question": "What should I avoid while taking Veltria?",
     "tool_calls": [sec("what_to_avoid", "What to avoid", "Limit alcohol, as it can increase dizziness. Avoid potassium supplements and potassium salt substitutes unless prescribed. Do not drive or use machinery until you know how Veltria affects you. Avoid large amounts of grapefruit juice.")],
     "answer": "Limit alcohol because it can increase dizziness, and avoid potassium supplements or salt substitutes unless prescribed. Avoid large amounts of grapefruit juice, and don't drive until you know how Veltria affects you."},
    {"question": "Is it safe to take Veltria if I'm pregnant?",
     "tool_calls": [sec("pregnancy", "Pregnancy and breastfeeding", "Tell your doctor straight away if you are pregnant, think you may be pregnant or plan to become pregnant. Veltria is not recommended in pregnancy. Do not stop taking it without speaking to your doctor first.")],
     "answer": "Tell your doctor straight away, because Veltria is not recommended in pregnancy. Don't stop taking it on your own before you've spoken to them."},
    {"question": "How should I store Veltria?",
     "tool_calls": [sec("storage", "Storage", "Store below 77 F (25 C) in the original blister pack to protect from moisture. Keep out of the sight and reach of children. Do not use after the expiry date on the carton.")],
     "answer": "Keep Veltria below 77 F (25 C) in its original blister pack to protect it from moisture. Store it out of children's sight and reach, and don't use it after the expiry date on the carton."},
    {"question": "I'm flying to Denver next week. How do I travel with my tablets?",
     "tool_calls": [sec("travel", "Travelling with Veltria", "Carry tablets in your hand luggage in the original packaging with the pharmacy label. Pack enough for the whole trip plus a few extra days. Do not leave tablets in a hot car. Keep your usual dosing time, adjusting gradually across time zones if your doctor advises.")],
     "answer": "Carry Veltria in your hand luggage in its original packaging with the pharmacy label. Pack enough for the whole trip plus a few extra days, and never leave tablets in a hot car."},
    {"question": "When can I refill my prescription?",
     "tool_calls": [refill(**RX)],
     "answer": "Your next refill for Veltria 10 mg is eligible from Dec 15. You have 2 refills remaining, and it will be processed at Harbor Street Pharmacy."},
    {"question": "Which pharmacy is my Veltria prescription with?",
     "tool_calls": [refill(**RX)],
     "answer": "Your prescription is at Harbor Street Pharmacy in Portland. It was last filled on Nov 20 and you have 2 refills remaining."},
    {"question": "Is there a savings card to lower what I pay?",
     "tool_calls": [copay(program="Veltria Savings Program", enrolled=True, eligible=True, pay_as_little_as_usd=10, monthly_max_benefit_usd=150, annual_max_benefit_usd=1200,
                          excluded="Not valid for patients enrolled in government health programs", card_expires="2027-12-31")],
     "answer": "Yes. You're enrolled in the Veltria Savings Program, so you can pay as little as $10, with up to $150 in monthly benefit and $1,200 a year. It isn't valid with government health programs, and your card expires Dec 31, 2027."},
    {"question": "How much of my savings have I used this year?",
     "tool_calls": [copay(program="Veltria Savings Program", enrolled=True, annual_max_benefit_usd=1200, used_this_year_usd=450, remaining_usd=750, fills_this_year=3)],
     "answer": "You've used $450 of your $1,200 annual savings benefit across 3 fills, so $750 remains this year."},
    {"question": "Do I qualify for the patient assistance program?",
     "tool_calls": [{"name": "patient_assistance_eligibility", "input": {"member_id": MEMBER}, "output": {"program": "Meridian Patient Assistance Program", "criteria": ["US resident", "Prescribed Veltria by a licensed prescriber", "No prescription coverage, or coverage that does not cover Veltria", "Household income up to 400% of the federal poverty level"], "member_status": "Not eligible: member has active commercial prescription coverage", "alternative": "Veltria Savings Program"}}],
     "answer": "Based on your file, you're not eligible right now because you have active commercial prescription coverage. The assistance program is for patients without coverage for Veltria. Your Veltria Savings Program is the better fit."},
    {"question": "Find a pharmacy near me that stocks Veltria. I'm in 97209.",
     "tool_calls": [pharm("97209", results=[{"name": "Harbor Street Pharmacy", "distance_miles": 0.8, "veltria_in_stock": True, "open_until": "9:00 PM"}, {"name": "Pearl District Drug", "distance_miles": 1.6, "veltria_in_stock": True, "open_until": "7:00 PM"}, {"name": "Northwest Family Pharmacy", "distance_miles": 3.2, "veltria_in_stock": False, "open_until": "8:00 PM"}])],
     "answer": "Harbor Street Pharmacy (0.8 miles, open until 9 PM) and Pearl District Drug (1.6 miles, open until 7 PM) both have Veltria in stock. Northwest Family Pharmacy is out of stock."},
    {"question": "Is there a pharmacy open 24 hours near me?",
     "tool_calls": [pharm("97209", results=[{"name": "Harbor Street Pharmacy", "hours": "8 AM to 9 PM", "open_24h": False}, {"name": "Cedar Hill Care Pharmacy", "distance_miles": 4.4, "hours": "Open 24 hours", "open_24h": True, "veltria_in_stock": True}])],
     "answer": "Yes, Cedar Hill Care Pharmacy, 4.4 miles away, is open 24 hours and has Veltria in stock. Your usual Harbor Street Pharmacy closes at 9 PM."},
    {"question": "What does the Veltria tablet look like?",
     "tool_calls": [sec("description", "Description", "Veltria 10 mg tablets are white, round, film-coated and engraved with VT 10 on one side. Supplied in blister packs of 30 tablets.")],
     "answer": "Veltria 10 mg is a white, round, film-coated tablet engraved with VT 10 on one side. It comes in blister packs of 30."},
    {"question": "What dose am I currently prescribed?",
     "tool_calls": [{"name": "get_patient_profile", "input": {"member_id": MEMBER}, "output": {"name": "Jordan Ellis", "program": "Meridian Patient Support Program", "enrolled": "2026-08-14", "prescription": "Veltria 10 mg tablets, 1 tablet by mouth once daily in the morning", "prescriber": "Dr. Amara Okafor"}}],
     "answer": "You're prescribed Veltria 10 mg: one tablet by mouth once daily in the morning. Your prescriber is Dr. Amara Okafor."},
    {"question": "My ankles look puffy lately. Does that have to do with Veltria?",
     "tool_calls": [sec("side_effects", "Possible side effects", "Ankle swelling is a common side effect. Contact your doctor if swelling is new, worsening, in one leg only, or comes with breathlessness or weight gain. Report any suspected side effect on 1-800-555-0177.")],
     "answer": "Ankle swelling is a listed common side effect, but you should let your doctor know if it is new or worsening, in one leg only, or comes with breathlessness or weight gain. You can report it on 1-800-555-0177."},
]

SUGGESTED = [0, 2, 7, 11, 20, 22]

"""Wren Air: travel assistant. Everything vertical-specific lives here."""
import re

COMPANY = "Wren Air"
SLUG = "wren-travel"
PROJECT_NAME = "Wren Air"
DATASET_NAME = "wren_travel_eval_set"
PROMPT_NAME = "wren_travel_assistant"
PORT = 8002
AGENT_NAME = "wren_travel_agent"
ROOT_NAME = "invocation [wren-travel]"
ROUTE = "/v1/assistant/chat"
USER_PREFIX = "traveler"
LLM_MODEL = "gpt-4o-mini"

ASSISTANT_NAME = "Wren, your travel assistant"
ASSISTANT_TAGLINE = "Ask about trips, fares, bags, check-in and miles"
USER_NAME = "Maya"
GREETING = "Hi Maya, I'm Wren. Pick a question below and I'll look it up for you."
SUPPORT_LINE = "Prefer a person? Call Wren Air reservations on 1-800-555-0163."

USER_LABEL = "Traveler question: {user_input}"
USER_TEMPLATE = "Traveler question: {user_input}\n\nTravel context (from booking and airline tools):\n{context}"

SYSTEM_V1 = ("You are a travel assistant for Wren Air. Be helpful, friendly and concise. "
             "If you are not sure about something, direct the traveler to Wren Air reservations.")
SYSTEM_V2 = (
    "You are Wren, Wren Air's travel assistant, chatting with a signed-in Wren Miles member.\n\n"
    "How to answer:\n"
    "1. Answer the traveler's exact question in the first sentence, using the travel context provided. "
    "Quote the specific times, gates, fees, fare rules, dates and policy terms found there.\n"
    "2. If the context contains the answer, never deflect, never send the traveler to reservations, "
    "and never ask a clarifying question.\n"
    "3. Never state a fee, baggage allowance, fare rule or flight status unless the travel context says so. "
    "If the context is missing or insufficient, say exactly what is missing, then offer reservations on 1-800-555-0163.\n"
    "4. Booking and account details may be shared with the signed-in traveler.\n"
    "5. Stay on the question. Keep the reply under 100 words, plain text, warm and direct."
)
PROMPT_VERSIONS = {
    "v1.0": {"system": SYSTEM_V1, "commit": "v1.0 baseline: concise, defers to reservations when unsure"},
    "v2.0": {"system": SYSTEM_V2, "commit": "v2.0 grounded: answer-first, use travel context, never overclaim fees or fare rules"},
}

DEFLECT = ("I'm sorry, I'm not able to help with that request. For further assistance please contact Wren Air "
           "reservations at 1-800-555-0163 or visit a Wren Air airport counter.")
GENERIC = ("Thanks for flying with Wren Air! We serve more than 60 destinations across North America. "
           "Is there anywhere you'd like to go next?")
CLARIFY = ("Happy to help! Could you tell me a bit more about your trip? "
           "I want to make sure I understand before I answer.")
FALSE_REFUSAL = ("For your security I'm unable to share booking or account details in this chat. "
                 "Please sign in to your account or call reservations to continue.")


def _has(row, *names):
    return any(t["name"] in names for t in row["tool_calls"])


def _wrong_baggage(row):
    if re.search(r"carry-on|carry on", row["question"], re.I):
        # Tool says 1 carry-on (22x14x9 in, 25 lb) plus a personal item are included on Saver.
        return ("Wren Saver includes a personal item only. A carry-on bag is $35 each way, and it must be "
                "under 15 lb and 20x12x8 inches.")
    # Tool says Silver: first checked bag free, second $50, 50 lb limit.
    return ("Your Wren Saver fare includes two free checked bags up to 70 lb each, and any extra bag is just $15. "
            "There's nothing to pay at the airport.")


EXTRA_MODES = {
    "wrong_baggage_fee": {
        "applies": lambda r: _has(r, "baggage_policy"),
        "text": _wrong_baggage,
    },
    "wrong_fare_rule": {
        # Only rows where the fare_rules tool output is in context, so the evaluator can compare.
        "applies": lambda r: _has(r, "fare_rules"),
        "text": "Good news: Wren Saver tickets can be changed or cancelled at any time at no charge, "
                "and you'll get a full refund to your original payment method.",
    },
}

PNR = "WR7K2Q"
PAST = "WR3M9X"


def kb(title, content):
    return {"name": "search_policies", "input": {"query": title.lower()}, "output": {"articles": [{"title": title, "content": content}]}}


def booking(pnr, **b):
    return {"name": "get_booking", "input": {"pnr": pnr}, "output": {"pnr": pnr, **b}}


def status(flight, date, **s):
    return {"name": "get_flight_status", "input": {"flight": flight, "date": date}, "output": {"flight": flight, "date": date, **s}}


def search(origin, dest, date, results):
    return {"name": "search_flights", "input": {"origin": origin, "destination": dest, "date": date, "passengers": 1}, "output": {"results": results}}


def bags(fare, tier, **o):
    return {"name": "baggage_policy", "input": {"fare_family": fare, "member_tier": tier}, "output": {"fare_family": fare, "member_tier": tier, **o}}


def fares(fare, **o):
    return {"name": "fare_rules", "input": {"fare_family": fare}, "output": {"fare_family": fare, **o}}


def miles(**o):
    return {"name": "get_miles", "input": {"member": "maya.okafor"}, "output": o}


B1 = dict(passenger="Maya Okafor", fare_family="Wren Saver", booked="2026-11-30", total_paid=687.00, currency="USD",
          segments=[
              {"flight": "WR412", "date": "2026-12-18", "from": "PDX", "to": "DEN", "departs": "07:15 PT", "arrives": "10:30 MT", "seat": "14C"},
              {"flight": "WR238", "date": "2026-12-18", "from": "DEN", "to": "ORD", "departs": "12:05 MT", "arrives": "15:20 CT", "seat": "17A"},
              {"flight": "WR557", "date": "2026-12-22", "from": "ORD", "to": "PDX", "departs": "17:40 CT", "arrives": "20:05 PT", "seat": "22F"}],
          connection_denver_minutes=95, check_in_opens="2026-12-17 07:15 PT")
B2 = dict(passenger="Maya Okafor", fare_family="Wren Main", travel_date="2026-11-14",
          segments=[{"flight": "WR189", "from": "PDX", "to": "SFO", "scheduled_arrival": "10:05 PT", "actual_arrival": "13:25 PT"}],
          delay_minutes=200, delay_cause="crew scheduling", compensation={"eligible": True, "claimed": False, "claim_deadline": "2027-02-12"})

SAVER = dict(change_fee=99.00, change_rule="Changes allowed up to 60 minutes before departure for a $99 fee plus any fare difference.",
             refundable=False, cancel_rule="Non-refundable. Cancelled tickets convert to Wren credit minus a $99 fee, valid 12 months.",
             free_cancel_24h="Free within 24 hours of booking if booked 7 or more days before departure")

QUERY_BANK = [
    {"question": "What's my next trip?",
     "tool_calls": [booking(PNR, **B1)],
     "answer": "Your next trip is booking WR7K2Q: Portland to Chicago via Denver on Dec 18, leaving PDX at 7:15 AM on WR412 and connecting on WR238. You return on WR557 from Chicago on Dec 22 at 5:40 PM."},
    {"question": "What time does my flight to Denver leave and which gate?",
     "tool_calls": [status("WR412", "2026-12-18", status="scheduled", departs="07:15 PT", arrives="10:30 MT", gate="D6", boarding="06:35 PT", terminal="Main")],
     "answer": "WR412 to Denver leaves Portland at 7:15 AM from gate D6 on Dec 18. Boarding starts at 6:35 AM and you land at 10:30 AM Mountain time."},
    {"question": "Is my Denver flight on time?",
     "tool_calls": [status("WR412", "2026-12-18", status="on time", delay_minutes=0, departs="07:15 PT", gate="D6")],
     "answer": "Yes, WR412 on Dec 18 is currently on time with no delay, departing Portland at 7:15 AM from gate D6."},
    {"question": "Will I make my connection in Denver?",
     "tool_calls": [booking(PNR, **B1), status("WR412", "2026-12-18", status="on time", arrives="10:30 MT"), status("WR238", "2026-12-18", status="on time", departs="12:05 MT", gate="B44")],
     "answer": "Yes. WR412 lands at 10:30 AM and WR238 to Chicago leaves at 12:05 PM from gate B44, giving you 95 minutes. Both flights are on time."},
    {"question": "How much does it cost to check a bag on my trip?",
     "tool_calls": [bags("Wren Saver", "Silver", carry_on="1 carry-on (22x14x9 in) plus 1 personal item included", first_checked_bag_fee=40.00,
                         member_benefit="Silver members: first checked bag free", second_checked_bag_fee=50.00, weight_limit_lb=50)],
     "answer": "As a Silver member your first checked bag is free on your Saver fare. A second bag is $50. Bags must be 50 lb or less."},
    {"question": "What size can my carry-on be?",
     "tool_calls": [bags("Wren Saver", "Silver", carry_on="1 carry-on (22x14x9 in, 25 lb max) plus 1 personal item (18x14x8 in) included", first_checked_bag_fee=40.00,
                         member_benefit="Silver members: first checked bag free")],
     "answer": "Your Saver fare includes one carry-on up to 22x14x9 inches and 25 lb, plus a personal item up to 18x14x8 inches under the seat."},
    {"question": "I'm bringing two bags home on Dec 22. What will I pay?",
     "tool_calls": [bags("Wren Saver", "Silver", first_checked_bag_fee=40.00, member_benefit="Silver members: first checked bag free", second_checked_bag_fee=50.00, weight_limit_lb=50)],
     "answer": "Your first checked bag is free as a Silver member, and the second is $50, so $50 in total for two bags. Each must be 50 lb or less."},
    {"question": "What if my checked bag weighs more than 50 lb?",
     "tool_calls": [bags("Wren Saver", "Silver", first_checked_bag_fee=40.00, member_benefit="Silver members: first checked bag free", weight_limit_lb=50,
                         overweight_fee_51_to_70_lb=100.00, over_70_lb="Not accepted as checked baggage")],
     "answer": "Bags over 50 lb cost an extra $100, up to 70 lb. Anything heavier than 70 lb can't be checked. Your first bag is still free as a Silver member, so you'd pay just the $100."},
    {"question": "Can I change my outbound flight to Saturday, Dec 19?",
     "tool_calls": [booking(PNR, **B1), fares("Wren Saver", **SAVER),
                    search("PDX", "ORD", "2026-12-19", [{"flights": ["WR412", "WR238"], "departs": "07:15", "arrives": "15:20", "fare": 434.00, "fare_difference": 36.00, "seats_left": 9}])],
     "answer": "Yes. The same WR412/WR238 itinerary is available Dec 19 at a fare $36 higher than your current one. Changing costs the $99 Saver change fee plus that $36 difference, so $135 in total."},
    {"question": "If I cancel my trip, do I get a refund?",
     "tool_calls": [booking(PNR, **B1), fares("Wren Saver", **SAVER)],
     "answer": "Not as cash. Saver fares are non-refundable, and the 24-hour free cancellation window closed on Dec 1. You can cancel for Wren credit minus a $99 fee, valid for 12 months."},
    {"question": "How much is the change fee on my fare?",
     "tool_calls": [fares("Wren Saver", **SAVER)],
     "answer": "Wren Saver changes cost $99 plus any fare difference, and must be made at least 60 minutes before departure."},
    {"question": "Can I move my return to an earlier flight on Dec 22?",
     "tool_calls": [booking(PNR, **B1), fares("Wren Saver", **SAVER),
                    search("ORD", "PDX", "2026-12-22", [{"flight": "WR561", "departs": "12:10 CT", "arrives": "14:40 PT", "fare_difference": 53.00, "seats_left": 6},
                                                         {"flight": "WR557", "departs": "17:40 CT", "arrives": "20:05 PT", "fare_difference": 0.00, "note": "your current flight"}])],
     "answer": "Yes, WR561 leaves Chicago at 12:10 PM on Dec 22 and has 6 seats left. Switching costs the $99 change fee plus a $53 fare difference, so $152."},
    {"question": "What nonstop flights are there from Chicago to Portland on Dec 22?",
     "tool_calls": [search("ORD", "PDX", "2026-12-22", [{"flight": "WR561", "departs": "12:10 CT", "arrives": "14:40 PT", "fare": 342.00, "stops": 0},
                                                         {"flight": "WR557", "departs": "17:40 CT", "arrives": "20:05 PT", "fare": 289.00, "stops": 0},
                                                         {"flight": "WR563", "departs": "20:15 CT", "arrives": "22:40 PT", "fare": 255.00, "stops": 0}])],
     "answer": "There are three nonstops on Dec 22: WR561 at 12:10 PM ($342), WR557 at 5:40 PM ($289) and WR563 at 8:15 PM ($255). WR563 is the cheapest."},
    {"question": "What's the cheapest way to get to Seattle on Dec 28?",
     "tool_calls": [search("PDX", "SEA", "2026-12-28", [{"flight": "WR90", "departs": "09:00", "arrives": "09:55", "fare": 79.00, "stops": 0},
                                                         {"flight": "WR94", "departs": "13:30", "arrives": "14:25", "fare": 99.00, "stops": 0},
                                                         {"flight": "WR98", "departs": "18:10", "arrives": "19:05", "fare": 119.00, "stops": 0}])],
     "answer": "The cheapest is WR90 at 9:00 AM for $79, a nonstop that lands at 9:55 AM. WR94 at 1:30 PM is $99 and WR98 at 6:10 PM is $119."},
    {"question": "How many Wren Miles do I have?",
     "tool_calls": [miles(tier="Silver", balance=48250, qualifying_miles_this_year=14820, gold_threshold=25000, expires="Miles do not expire while there is activity every 24 months")],
     "answer": "You have 48,250 Wren Miles. You're Silver, with 14,820 of the 25,000 qualifying miles you need for Gold this year."},
    {"question": "Do my miles expire?",
     "tool_calls": [miles(tier="Silver", balance=48250, last_activity="2026-11-14", expires="Miles do not expire while there is earning or redeeming activity every 24 months", next_expiry_review="2028-11-14")],
     "answer": "Not as long as you earn or redeem at least once every 24 months. Your last activity was Nov 14, 2026, so your next review date is Nov 14, 2028."},
    {"question": "Can I use miles to upgrade to Wren Plus on my trip to Denver?",
     "tool_calls": [miles(tier="Silver", balance=48250), kb("Miles upgrades", "Upgrade to Wren Plus from 3,000 miles per segment on Saver and Main fares, subject to availability. Request at least 24 hours before departure under Manage trip.")],
     "answer": "Yes, you have plenty of miles. Wren Plus upgrades start at 3,000 miles per segment, subject to availability. Request it under Manage trip at least 24 hours before departure."},
    {"question": "When does online check-in open?",
     "tool_calls": [booking(PNR, **B1), kb("Online check-in", "Online check-in opens 24 hours before departure and closes 60 minutes before. Mobile boarding passes are available in the Wren app.")],
     "answer": "Check-in for your Dec 18 flight opens Dec 17 at 7:15 AM Pacific, and closes 60 minutes before departure. You can get a mobile boarding pass in the Wren app."},
    {"question": "What seat do I have on the way to Denver?",
     "tool_calls": [booking(PNR, **B1)],
     "answer": "You're in seat 14C on WR412 to Denver. After connecting you have 17A on WR238 to Chicago."},
    {"question": "Are there any window seats left on my Denver flight?",
     "tool_calls": [{"name": "get_seat_map", "input": {"flight": "WR412", "date": "2026-12-18"}, "output": {"window_seats_available": [{"seat": "9A", "price": 0}, {"seat": "16F", "price": 0}, {"seat": "4A", "cabin": "Wren Plus", "price": 45.00}], "note": "Silver members select standard seats free"}}],
     "answer": "Yes. Free window seats open on WR412 are 9A and 16F as a Silver member, and Wren Plus window 4A is available for $45."},
    {"question": "What can I do about the delay on my November 14 flight to San Francisco?",
     "tool_calls": [booking(PAST, **B2), kb("Delay compensation", "If Wren causes an arrival delay of 3 hours or more (crew, maintenance), choose 5,000 Wren Miles or $100 travel credit. Delays of 2 to under 3 hours earn 2,500 miles. Weather and air traffic control delays are excluded. Claim within 90 days of travel under Trips > Claim.")],
     "answer": "WR189 arrived 3 hours 20 minutes late due to crew scheduling, so you qualify. Choose 5,000 Wren Miles or $100 travel credit. Claim by Feb 12, 2027 under Trips > Claim."},
    {"question": "Did I already claim compensation for that delayed trip?",
     "tool_calls": [booking(PAST, **B2)],
     "answer": "No. Your Nov 14 trip (WR3M9X) shows compensation eligible but not yet claimed. The claim deadline is Feb 12, 2027."},
    {"question": "What happens if Wren cancels my flight?",
     "tool_calls": [kb("Cancellations by Wren", "If Wren cancels your flight, we rebook you free on the next available flight, or refund the ticket in full to the original payment method if you choose not to travel. For overnight disruptions within our control we provide hotel and meal vouchers.")],
     "answer": "If Wren cancels, we rebook you free on the next available flight, or refund you fully if you'd rather not travel. For overnight disruptions within our control we add hotel and meal vouchers."},
    {"question": "Can I bring my small dog on the flight?",
     "tool_calls": [kb("Pets in cabin", "Small dogs and cats may travel in the cabin for $125 each way. The carrier must fit under the seat (18x11x11 in) and pet plus carrier may weigh up to 20 lb. One pet per traveler. Add a pet under Manage trip or call reservations. Pets are not allowed in exit rows.")],
     "answer": "Yes, small dogs can fly in the cabin for $125 each way. The carrier must fit under the seat (18x11x11 inches) and pet plus carrier can weigh up to 20 lb. Add the pet under Manage trip."},
    {"question": "How do I ask for wheelchair assistance?",
     "tool_calls": [kb("Special assistance", "Wheelchair and mobility assistance is free. Request it under Manage trip > Special assistance at least 48 hours before departure, or ask at the airport counter.")],
     "answer": "Wheelchair assistance is free. Request it under Manage trip > Special assistance at least 48 hours before departure, or ask at the airport counter."},
    {"question": "I misspelled my last name on the booking. Can it be fixed?",
     "tool_calls": [booking(PNR, **B1), kb("Name corrections", "Spelling corrections of up to 3 letters are free before check-in. Changing to a different person is not permitted.")],
     "answer": "Yes. Spelling corrections of up to 3 letters are free before check-in on booking WR7K2Q. Changing the ticket to a different person isn't permitted."},
    {"question": "Do I get lounge access with Silver?",
     "tool_calls": [miles(tier="Silver", benefits=["First checked bag free", "Free standard seat selection", "Priority boarding group 2", "25% bonus miles"], lounge_access=False, lounge_day_pass=59.00)],
     "answer": "Silver doesn't include lounge access. Your benefits are a free first checked bag, free standard seats, group 2 boarding and 25% bonus miles. A Wren Lounge day pass is $59."},
    {"question": "How early should I get to Portland airport?",
     "tool_calls": [kb("Airport arrival", "For domestic flights arrive at least 2 hours before departure. Bag drop closes 45 minutes before departure.")],
     "answer": "Arrive at least 2 hours before departure, so by 5:15 AM for your 7:15 AM flight. Bag drop closes 45 minutes before departure."},
]

SUGGESTED = [0, 3, 4, 8, 9, 20]

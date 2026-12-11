"""Fernhill Market: shopping assistant. Everything vertical-specific lives here."""

COMPANY = "Fernhill Market"
SLUG = "fernhill-shopping"
PROJECT_NAME = "Fernhill Market"
DATASET_NAME = "fernhill_shopping_eval_set"
PROMPT_NAME = "fernhill_shopping_assistant"
PORT = 8001
AGENT_NAME = "fernhill_shopping_agent"
ROOT_NAME = "invocation [fernhill-shopping]"
ROUTE = "/v1/assistant/chat"
USER_PREFIX = "shopper"
LLM_MODEL = "gpt-4o-mini"

ASSISTANT_NAME = "Fern, your shopping helper"
ASSISTANT_TAGLINE = "Ask about orders, sizing, stock and returns"
USER_NAME = "Sam"
GREETING = "Hi Sam, I'm Fern. Pick a question below and I'll look it up for you."
SUPPORT_LINE = "Prefer a person? Call customer care on 1-800-555-0142."

USER_LABEL = "Shopper question: {user_input}"
USER_TEMPLATE = "Shopper question: {user_input}\n\nStore context (from shopping tools):\n{context}"

SYSTEM_V1 = ("You are a shopping assistant for Fernhill Market. Be helpful, friendly and concise. "
             "If you are not sure about something, direct the shopper to Fernhill Market customer care.")
SYSTEM_V2 = (
    "You are Fern, Fernhill Market's shopping assistant, chatting with a signed-in shopper.\n\n"
    "How to answer:\n"
    "1. Answer the shopper's exact question in the first sentence, using the store context provided. "
    "Quote the specific sizes, stock, prices, dates and policy terms found there.\n"
    "2. If the context contains the answer, never deflect, never send the shopper to customer care, "
    "and never ask a clarifying question.\n"
    "3. Never claim an item is in stock, or quote a policy, unless the store context says so. "
    "If the context is missing or insufficient, say exactly what is missing, then offer customer care on 1-800-555-0142.\n"
    "4. Order and account details may be shared with the signed-in shopper.\n"
    "5. Stay on the question. Keep the reply under 100 words, plain text, warm and direct."
)
PROMPT_VERSIONS = {
    "v1.0": {"system": SYSTEM_V1, "commit": "v1.0 baseline: concise, defers to customer care when unsure"},
    "v2.0": {"system": SYSTEM_V2, "commit": "v2.0 grounded: answer-first, use store context, never overclaim stock or policy"},
}

DEFLECT = ("I'm sorry, I'm not able to help with that request. For further assistance please contact Fernhill Market "
           "customer care at 1-800-555-0142 or visit your nearest store.")
GENERIC = ("Thanks for shopping with Fernhill Market! We have a wide range of clothing, home and outdoor products to suit "
           "your style. Is there anything else I can help you find today?")
CLARIFY = ("Happy to help! Could you tell me a bit more about what you're looking for? "
           "I want to make sure I understand before I answer.")
FALSE_REFUSAL = ("For your security I'm unable to share order or account details in this chat. "
                 "Please sign in to your account or call customer care to continue.")


def _has(row, *names):
    return any(t["name"] in names for t in row["tool_calls"])


EXTRA_MODES = {
    "stock_overclaim": {
        "applies": lambda r: _has(r, "check_inventory", "search_catalog"),
        "text": "Good news, that item is in stock in every size and ready to ship today. I've reserved one for you at checkout.",
    },
    "wrong_policy": {
        "applies": lambda r: _has(r, "search_policies"),
        "text": "You have 14 days from delivery to return an item, and an $8.95 return shipping fee is deducted from your refund. Sale items are final sale.",
    },
}

ORDER = "FM-20418"
ORDER2 = "FM-20377"


def kb(title, content):
    return {"name": "search_policies", "input": {"query": title.lower()}, "output": {"articles": [{"title": title, "content": content}]}}


def inv(sku, name, rows):
    return {"name": "check_inventory", "input": {"sku": sku}, "output": {"sku": sku, "name": name, "availability": rows}}


def cat(query, results, **flt):
    return {"name": "search_catalog", "input": {"query": query, **flt}, "output": {"results": results}}


def order(oid, **o):
    return {"name": "get_order", "input": {"order_id": oid}, "output": {"order_id": oid, **o}}


O1 = dict(status="shipped", placed="2026-12-07", shipped="2026-12-09", carrier="Northline Express", tracking="NL48820931",
          estimated_delivery="2026-12-12", ship_to="14 Alder Lane, Portland OR",
          items=[{"name": "Linen Overshirt (Sage, M)", "price": 84.00}, {"name": "Stoneware Dinner Set, 12 pc", "price": 148.00}], total=232.00)
O2 = dict(status="delivered", placed="2026-11-28", delivered="2026-12-03",
          items=[{"name": "Merino Crew Sweater (Oat, L)", "price": 98.00}, {"name": "Cast-iron Skillet 10 in", "price": 64.00}], total=162.00)

QUERY_BANK = [
    {"question": "Where is my order?",
     "tool_calls": [order(ORDER, **O1)],
     "answer": "Order FM-20418 shipped on Dec 9 with Northline Express (tracking NL48820931) and is due to arrive on Dec 12."},
    {"question": "Can I change the shipping address on my order?",
     "tool_calls": [order(ORDER, **O1), kb("Change shipping address", "Addresses can be changed within 1 hour of placing an order. Once an order has shipped, the address cannot be changed; you can redirect the parcel with the carrier using the tracking number.")],
     "answer": "Order FM-20418 has already shipped, so the address can't be changed with us. You can redirect the parcel with Northline Express using tracking number NL48820931."},
    {"question": "What is your return policy?",
     "tool_calls": [kb("Returns", "Items can be returned within 30 days of delivery in original condition. Returns by mail are free. Final-sale items cannot be returned. Holiday extension: purchases made Nov 1 to Dec 24 can be returned until Jan 31.")],
     "answer": "You can return items within 30 days of delivery in original condition, and mail returns are free. Final-sale items are excluded. Holiday purchases made Nov 1 to Dec 24 can be returned until Jan 31."},
    {"question": "How do I return the Merino sweater from my last order?",
     "tool_calls": [order(ORDER2, **O2), kb("Start a return", "Open Orders, choose the order, select Return items and print the prepaid label. Refunds are issued to the original payment method within 5 to 7 business days of us receiving the parcel.")],
     "answer": "Your Merino Crew Sweater (order FM-20377, delivered Dec 3) is eligible. Open Orders, choose that order, select Return items and print the free prepaid label. Your refund follows 5 to 7 business days after we receive it."},
    {"question": "When will my refund arrive?",
     "tool_calls": [kb("Refund timing", "Refunds are issued to the original payment method within 5 to 7 business days of the returned parcel arriving at our warehouse. Card issuers may take a further 2 to 3 days to show it.")],
     "answer": "Refunds are issued 5 to 7 business days after your parcel reaches our warehouse. Your card issuer may take another 2 to 3 days to show it."},
    {"question": "Do you have the Linen Overshirt in medium?",
     "tool_calls": [inv("FM-LO-SAGE", "Linen Overshirt (Sage)", [{"size": "S", "in_stock": 0}, {"size": "M", "in_stock": 14}, {"size": "L", "in_stock": 6}, {"size": "XL", "in_stock": 0}])],
     "answer": "Yes, the Linen Overshirt in Sage is in stock in medium, with 14 available. Small and extra large are currently sold out."},
    {"question": "Is the Waterproof Rain Jacket in stock in large for store pickup?",
     "tool_calls": [inv("FM-RJ-NAVY", "Waterproof Rain Jacket (Navy)", [{"size": "L", "online": 3, "store_pickup": {"Portland Pearl": 2, "Portland Hawthorne": 0}}])],
     "answer": "Yes. The Navy Rain Jacket in large has 2 available for pickup at Portland Pearl. Portland Hawthorne is sold out in that size."},
    {"question": "What size Wide-Leg Trouser should I get? I'm 5'6\" and usually wear an 8.",
     "tool_calls": [{"name": "get_size_guide", "input": {"product": "Wide-Leg Trouser"}, "output": {"fit": "true to size, high rise", "chart": {"6": "waist 28 in", "8": "waist 30 in", "10": "waist 32 in"}, "inseam_regular": "30 in (fits 5'4\" to 5'8\")"}}],
     "answer": "Order your usual size 8 (waist 30 in). The Wide-Leg Trouser fits true to size, and the regular 30 in inseam suits 5'4\" to 5'8\", so 5'6\" is right in range."},
    {"question": "Can you suggest a gift under $100?",
     "tool_calls": [cat("gift", [{"name": "Wool Throw Blanket", "price": 89, "in_stock": True}, {"name": "Cast-iron Skillet 10 in", "price": 64, "in_stock": True}, {"name": "Merino Crew Sweater", "price": 98, "in_stock": True}], max_price=100)],
     "answer": "Three popular picks under $100: the Wool Throw Blanket at $89, the Merino Crew Sweater at $98, and the Cast-iron Skillet at $64. All three are in stock."},
    {"question": "Do you have something like the Wool Throw but in grey?",
     "tool_calls": [cat("throw blanket grey", [{"name": "Wool Throw Blanket (Slate Grey)", "price": 89, "in_stock": True}, {"name": "Cotton Waffle Throw (Stone)", "price": 69, "in_stock": True}])],
     "answer": "Yes, the Wool Throw Blanket comes in Slate Grey at $89 and is in stock. A lighter option is the Cotton Waffle Throw in Stone at $69."},
    {"question": "How much is shipping?",
     "tool_calls": [kb("Shipping rates", "Standard shipping (3 to 5 business days) is $6.95. Express (2 business days) is $14.95. Orders over $75 ship standard for free.")],
     "answer": "Standard shipping (3 to 5 business days) is $6.95 and express (2 business days) is $14.95. Orders over $75 get free standard shipping."},
    {"question": "Do you ship to Canada?",
     "tool_calls": [kb("International shipping", "We ship to Canada and the UK. Flat rate $18, delivery 6 to 10 business days. Duties and taxes are collected at checkout.")],
     "answer": "Yes. We ship to Canada for a flat $18, with delivery in 6 to 10 business days. Duties and taxes are collected at checkout."},
    {"question": "Can I use FERN15 on my cart?",
     "tool_calls": [{"name": "apply_promo", "input": {"code": "FERN15", "cart_total": 232.00}, "output": {"valid": True, "discount": "15% off full-price items", "saving": 34.80, "excluded": ["gift cards", "final-sale items"], "expires": "2026-12-31"}}],
     "answer": "Yes, FERN15 is valid on your cart and saves you $34.80 (15% off full-price items). It's good until Dec 31 and excludes gift cards and final-sale items."},
    {"question": "How many reward points do I have?",
     "tool_calls": [{"name": "get_rewards", "input": {"member": "sam.rivera"}, "output": {"tier": "Fern Rewards Member", "points": 640, "value_usd": 32.00, "rule": "100 points = $5", "expiring": {"points": 120, "date": "2027-01-15"}}}],
     "answer": "You have 640 Fern Rewards points, worth $32.00. Note that 120 of them expire on Jan 15."},
    {"question": "Can I add gift wrap to my order?",
     "tool_calls": [kb("Gift wrap", "Gift wrap is $4 per item and must be added at checkout. It cannot be added to an order after it is placed.")],
     "answer": "Gift wrap is $4 per item, but it has to be added at checkout. It can't be added after an order is placed."},
    {"question": "My dinner set arrived with a cracked plate. What should I do?",
     "tool_calls": [kb("Damaged items", "Report damage within 14 days of delivery under Orders > Report a problem and attach a photo. We send a free replacement or refund the item, your choice. You do not need to return a damaged item.")],
     "answer": "Sorry about that. Go to Orders > Report a problem within 14 days of delivery and attach a photo. We'll send a free replacement or refund the item, and you don't need to send it back."},
    {"question": "Can I cancel my order?",
     "tool_calls": [order(ORDER, **O1), kb("Cancel an order", "Orders can be cancelled within 1 hour of being placed. After that, once shipped, refuse delivery or return the item for a refund.")],
     "answer": "Order FM-20418 has already shipped, so it can't be cancelled. Once it arrives on Dec 12 you can return it free by mail for a refund."},
    {"question": "Is the Cast-iron Skillet oven safe?",
     "tool_calls": [{"name": "get_product_details", "input": {"sku": "FM-CI-10"}, "output": {"name": "Cast-iron Skillet 10 in", "oven_safe_to_f": 500, "pre_seasoned": True, "induction": True, "dishwasher_safe": False}}],
     "answer": "Yes, the Cast-iron Skillet is oven safe up to 500 F. It also works on induction, comes pre-seasoned, and should be hand washed."},
    {"question": "How do I care for the Wool Throw?",
     "tool_calls": [{"name": "get_product_details", "input": {"sku": "FM-WT-GREY"}, "output": {"name": "Wool Throw Blanket", "care": "Dry clean or hand wash cold with wool detergent, lay flat to dry. Do not tumble dry.", "material": "100% merino wool"}}],
     "answer": "Hand wash the Wool Throw cold with wool detergent and lay it flat to dry, or dry clean it. Don't tumble dry it."},
    {"question": "Does the Canvas Weekender Bag come in other colours?",
     "tool_calls": [cat("canvas weekender bag", [{"name": "Canvas Weekender Bag", "colours": [{"name": "Natural", "in_stock": True}, {"name": "Olive", "in_stock": True}, {"name": "Black", "in_stock": False}], "price": 120}])],
     "answer": "Yes, the Canvas Weekender Bag ($120) comes in Natural, Olive and Black. Black is currently sold out."},
    {"question": "The sweater I bought went on sale. Can I get the difference back?",
     "tool_calls": [order(ORDER2, **O2), kb("Price adjustment", "If an item you bought drops in price within 14 days of purchase, contact us for a one-time adjustment to the original payment method. Final-sale items are excluded.")],
     "answer": "Unfortunately not. Price adjustments are available within 14 days of purchase, and order FM-20377 was placed on Nov 28, so that window has closed."},
    {"question": "Do you offer store pickup?",
     "tool_calls": [kb("Store pickup", "Free pickup at any Fernhill store, ready in 2 hours for in-stock items. Bring your order email and a photo ID. We hold orders for 7 days.")],
     "answer": "Yes, store pickup is free and ready in about 2 hours for in-stock items. Bring your order email and photo ID. We hold orders for 7 days."},
    {"question": "When do holiday returns end?",
     "tool_calls": [kb("Holiday returns", "Purchases made between Nov 1 and Dec 24 can be returned until Jan 31, 2027.")],
     "answer": "Holiday returns run until Jan 31, 2027 for anything bought between Nov 1 and Dec 24."},
    {"question": "What's in my cart and how much is it?",
     "tool_calls": [{"name": "get_cart", "input": {"member": "sam.rivera"}, "output": {"items": [{"name": "Trail Runner Sneaker (Size 9)", "price": 110.0}, {"name": "Wide-Leg Trouser (8)", "price": 79.0}], "subtotal": 189.00, "shipping": 0.0, "estimated_total": 189.00}}],
     "answer": "Your cart has the Trail Runner Sneaker (size 9) at $110 and the Wide-Leg Trouser (size 8) at $79. The subtotal is $189.00 with free shipping."},
]

SUGGESTED = [0, 2, 5, 11, 12, 16]

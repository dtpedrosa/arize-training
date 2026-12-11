"""Demo currency localisation. Source text is written in US dollars ("$89", "$1,250.00").
localize() rewrites those amounts for the chosen display currency using fixed, illustrative
rates (not live FX). Keep RATES in step with web/currency.js."""
import re

CURRENCIES = {            # code: (symbol, illustrative rate per 1 USD)
    "USD": ("$", 1.0),
    "GBP": ("£", 0.79),
    "EUR": ("€", 0.92),
    "AUD": ("A$", 1.52),
    "CAD": ("C$", 1.37),
}
_AMT = re.compile(r"\$(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?")


def _fmt(m, sym, rate):
    whole, dec = m.group(1), m.group(2)
    val = float(whole.replace(",", "") + (dec or "")) * rate
    if dec:
        return f"{sym}{val:,.2f}"
    return f"{sym}{int(val + 0.5):,}"


def localize(text, code):
    if code not in CURRENCIES or code == "USD" or not isinstance(text, str) or "$" not in text:
        return text
    sym, rate = CURRENCIES[code]
    return _AMT.sub(lambda m: _fmt(m, sym, rate), text)


def localize_obj(obj, code):
    """Deep copy of obj with every string localised."""
    if code not in CURRENCIES or code == "USD":
        return obj
    if isinstance(obj, str):
        return localize(obj, code)
    if isinstance(obj, dict):
        return {k: localize_obj(v, code) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return type(obj)(localize_obj(v, code) for v in obj)
    return obj

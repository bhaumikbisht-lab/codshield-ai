"""Explainable COD RTO risk scorer.

Design choice: a transparent weighted score, not a black-box model.
Every point comes with a human-readable reason, so a merchant (or a panel
judge) can ask "why 62?" and get an answer line by line. Weights are set
a priori from domain logic - past behaviour is the strongest signal,
address/phone problems are fixable signals, name/landmark are weak ones -
and are NOT fitted on the evaluation set.

On top of the score we return three things a merchant actually acts on:
  - action + prepaid_amount   (what to do, and how much to ask upfront)
  - expected_loss_inr         (score translated into rupees at risk)
  - counterfactuals           ("fix X and the score drops to Y") - this
                               turns a rejection into a repair conversation
"""

import math
import re

from address_parser import parse_address_rules
from cities import pincode_matches_city

RTO_COST_INR = 120  # forward + return shipping assumption (see README)

WEIGHTS = {
    "past_rto_2plus": 25,
    "past_rto_1": 12,
    "pincode_city_mismatch": 20,
    "address_incomplete": 15,
    "phone_invalid": 15,
    "first_order_high_value": 10,
    "gibberish_name": 8,
    "landmark_missing": 7,
}


def _clean_phone(phone) -> str:
    digits = re.sub(r"\D", "", str(phone or ""))
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    if len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    return digits


def is_valid_phone(phone) -> bool:
    digits = _clean_phone(phone)
    if len(digits) != 10 or digits[0] not in "6789":
        return False
    if len(set(digits)) == 1:               # 8888888888
        return False
    if digits in ("1234567890", "9876543210"):
        return False
    return True


def looks_gibberish(name) -> bool:
    """Random-letter names: almost no vowels, or a long consonant run."""
    text = re.sub(r"[^a-z]", "", str(name or "").lower())
    if len(text) < 4:
        return True
    vowels = sum(1 for c in text if c in "aeiou")
    if vowels / len(text) < 0.18:
        return True
    if re.search(r"[^aeiou]{6,}", text):
        return True
    return False


def _action_for(score: int, order_value: float):
    if score < 35:
        return "ship", 0
    if score < 60:
        return "call_verify", 0
    if score < 80:
        prepaid = max(99, round(order_value * 0.10))
        return "partial_prepaid", int(prepaid)
    return "hold", 0


ACTION_LABELS = {
    "ship": "Ship karo",
    "call_verify": "Call-verify karo",
    "partial_prepaid": "Partial prepaid mango, baaki COD",
    "hold": "Hold karo",
}


def _estimated_probability(score: int) -> float:
    """Heuristic score -> probability mapping for the rupee estimate.
    Deliberately NOT score/100: a score of 35 does not mean 35% RTO.
    The evaluation report shows the actual RTO rate per score band so
    this mapping can be checked against reality (calibration table)."""
    return round(1.0 / (1.0 + math.exp(-(score - 48) / 16.0)), 3)


def score_order(order: dict, cancelled_phones=None) -> dict:
    """order keys: name, phone, address, pincode, city, order_value,
    past_orders, past_rto, is_first_order.
    cancelled_phones: optional set of phone numbers with repeat
    cancellations on this store (from the merchant's own history)."""
    cancelled_phones = {_clean_phone(p) for p in (cancelled_phones or set())}
    order_value = float(order.get("order_value") or 0)
    past_rto = int(order.get("past_rto") or 0)
    is_first = bool(order.get("is_first_order")) or int(order.get("past_orders") or 0) == 0

    parsed = order.get("parsed_address") or parse_address_rules(order.get("address", ""))
    # Order-level city/pincode win over parsed ones (checkout form fields).
    city = order.get("city") or parsed.get("city") or ""
    pincode = str(order.get("pincode") or parsed.get("pincode") or "")

    reasons = []          # human strings, e.g. "+25 Past me 3 RTO..."
    details = []          # structured, for the UI
    fixes = []            # counterfactuals

    def add(key, points, text, fix=None):
        reasons.append(f"+{points} {text}")
        details.append({"signal": key, "points": points, "reason": text})
        if fix:
            fixes.append({"fix": fix, "points_saved": points})

    if past_rto >= 2:
        add("past_rto_2plus", WEIGHTS["past_rto_2plus"],
            f"Past me {past_rto} RTO - repeat return pattern")
    elif past_rto == 1:
        add("past_rto_1", WEIGHTS["past_rto_1"], "Past me 1 RTO hua hai")

    if re.fullmatch(r"\d{6}", pincode) and city and not pincode_matches_city(pincode, city):
        add("pincode_city_mismatch", WEIGHTS["pincode_city_mismatch"],
            f"Pincode {pincode} {city} ka nahi lagta - mismatch",
            fix="Customer se sahi pincode/city confirm karo")

    if not parsed.get("house_no") or not parsed.get("street"):
        missing = []
        if not parsed.get("house_no"):
            missing.append("house/flat number")
        if not parsed.get("street"):
            missing.append("street/area")
        add("address_incomplete", WEIGHTS["address_incomplete"],
            f"Address incomplete hai ({', '.join(missing)} missing)",
            fix="House/flat number aur street/area maango")

    phone = _clean_phone(order.get("phone"))
    if not is_valid_phone(phone):
        add("phone_invalid", WEIGHTS["phone_invalid"],
            "Phone number invalid lag raha hai",
            fix="Sahi 10-digit mobile number lo aur OTP/call se verify karo")
    elif phone in cancelled_phones:
        add("phone_invalid", WEIGHTS["phone_invalid"],
            "Ye number pehle repeat-cancel kar chuka hai",
            fix="Call karke order confirm karo")

    if is_first and order_value > 3000:
        add("first_order_high_value", WEIGHTS["first_order_high_value"],
            f"First order aur value Rs {int(order_value):,} (Rs 3,000 se upar)")

    if looks_gibberish(order.get("name")):
        add("gibberish_name", WEIGHTS["gibberish_name"],
            "Naam gibberish/random letters jaisa hai",
            fix="Customer ka asli pura naam confirm karo")

    if not parsed.get("landmark"):
        add("landmark_missing", WEIGHTS["landmark_missing"],
            "Address me landmark nahi hai",
            fix="Paas ka landmark maango (mandir, school, dukaan...)")

    score = min(100, sum(d["points"] for d in details))
    action, prepaid = _action_for(score, order_value)
    p_rto = _estimated_probability(score)

    for fix in fixes:
        fix["score_after_fix"] = max(0, score - fix["points_saved"])

    if action == "ship":
        next_step = "Order ship karo. Koi extra verification nahi chahiye."
    elif action == "call_verify":
        next_step = (
            "Ship se pehle call/WhatsApp par address aur COD amount confirm karo: "
            f"'Namaste, aapka Rs {int(order_value):,} ka COD order confirm karna tha. "
            "Delivery par cash/UPI ready rahega?'"
        )
    elif action == "partial_prepaid":
        next_step = (
            f"Customer ko Rs {prepaid:,} ka partial-prepaid payment link bhejo "
            f"(Razorpay/UPI), baaki Rs {int(order_value - prepaid):,} delivery par COD. "
            "Chhota prepaid commitment fake orders ko filter karta hai, "
            "genuine customer ko pura advance nahi dena padta."
        )
    else:
        next_step = (
            "Order hold karo. Call par verify hue bina ship mat karo - "
            "is score par expected RTO loss shipping se zyada hai."
        )

    return {
        "score": score,
        "reasons": reasons,
        "reason_details": details,
        "action": action,
        "action_label": ACTION_LABELS[action],
        "prepaid_amount": prepaid,
        "cod_amount_remaining": int(order_value - prepaid) if order_value else 0,
        "estimated_rto_probability": p_rto,
        "expected_loss_inr": round(p_rto * RTO_COST_INR),
        "counterfactuals": fixes,
        "next_step": next_step,
        "parsed_address": parsed,
    }

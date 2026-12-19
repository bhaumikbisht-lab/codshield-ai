"""Generate 400 synthetic COD orders -> data/orders.csv

Methodology (the part that keeps evaluation honest)
---------------------------------------------------
A lazy generator would do:  label = 1 if (past_rto + mismatch + ...) else 0
That is circular: the scorer would just rediscover the rule that made the
label, and precision/recall would look perfect for a useless reason.

Instead each order starts from a hidden customer segment (genuine /
careless / fake-impulsive) and three *hidden* traits the scorer never sees:

  intent        - does the customer actually plan to accept/pay?
  reachability  - will the courier be able to find/reach them?
  cash_readiness- will they have cash / be home at delivery time?

Observable features (past RTOs, address quality, phone validity, name,
pincode mismatch, order value...) are *sampled from* those hidden traits,
so they are noisy signals, not the answer. The label is then drawn from a
hidden probability built from the traits plus pure luck (delivery-day
noise). The scorer only ever sees the observable columns.

So a good evaluation score here means the scorer's signals genuinely carry
information about the hidden traits - the same situation as real data,
where the true reason for an RTO is never fully observed.

Fixed seed => the CSV is reproducible byte for byte.
"""

import csv
import math
import os
import random

from cities import CITY_PINCODE

SEED = 42
N_ORDERS = 400

FIRST_NAMES = [
    "Aarav", "Priya", "Rahul", "Sneha", "Amit", "Kavita", "Rohan", "Anjali",
    "Vikram", "Pooja", "Arjun", "Neha", "Karan", "Divya", "Manish", "Ritu",
    "Suresh", "Geeta", "Nikhil", "Shreya", "Imran", "Farhan", "Lakshmi",
    "Deepak", "Meera", "Sanjay", "Anita", "Varun", "Kiran", "Aditya",
]
LAST_NAMES = [
    "Sharma", "Patel", "Khan", "Iyer", "Singh", "Deshmukh", "Nair", "Gupta",
    "Reddy", "Joshi", "Mehta", "Rao", "Verma", "Kulkarni", "Chavan", "Das",
    "Mishra", "Pawar", "Sheikh", "Bisht",
]
AREAS = [
    "MG Road", "Station Road", "Gandhi Nagar", "Shivaji Chowk", "Lake Town",
    "Civil Lines", "Main Bazaar", "College Road", "Nehru Nagar", "Ring Road",
]
LANDMARKS = [
    "near City Mall", "opp. Bus Stand", "behind SBI Bank", "near Hanuman Mandir",
    "beside Petrol Pump", "near Railway Station", "opp. Government School",
]
HINGLISH_LANDMARKS = [
    "mandir ke paas", "bus stand ke samne", "school ke peeche wala ghar",
    "kirana dukaan ke upar", "chowk se left wala makan",
]


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


def _valid_phone(rng: random.Random) -> str:
    return rng.choice("6789") + "".join(rng.choice("0123456789") for _ in range(9))


def _invalid_phone(rng: random.Random) -> str:
    kind = rng.choice(["short", "bad_start", "repeated"])
    if kind == "short":
        return "".join(rng.choice("0123456789") for _ in range(rng.choice([7, 8, 9])))
    if kind == "bad_start":
        return rng.choice("12345") + "".join(rng.choice("0123456789") for _ in range(9))
    return rng.choice("6789") * 10


def _gibberish_name(rng: random.Random) -> str:
    return "".join(rng.choice("bcdfghjklmnpqrstvwxz") for _ in range(rng.randint(5, 9)))


def _make_address(rng, city, pincode, quality):
    """quality in [0,1]: higher = more complete address. Returns text only;
    the scorer/parser must judge completeness from the text, like real life."""
    parts = []
    house_no = rng.randint(1, 480)
    area = rng.choice(AREAS)
    if quality > 0.35:
        style = rng.random()
        if style < 0.4:
            parts.append(f"House No. {house_no}")
        elif style < 0.7:
            parts.append(f"Flat {rng.randint(101, 1404)}, {rng.choice(['Shree', 'Sai', 'Om'])} Heights")
        else:
            parts.append(f"Plot {house_no}, {rng.choice(['A', 'B', 'C'])} Wing")
    if quality > 0.25:
        parts.append(area)
    if quality > 0.55:
        if rng.random() < 0.35:  # messy Hinglish landmark
            parts.append(rng.choice(HINGLISH_LANDMARKS))
        else:
            parts.append(rng.choice(LANDMARKS))
    parts.append(city)
    parts.append(pincode)
    if quality <= 0.25:
        # very thin address: just area/city/pincode, sometimes Hinglish filler
        if rng.random() < 0.4:
            parts.insert(0, rng.choice(["ghar ke paas aa jana", "address yahi hai", "call kar lena"]))
    return ", ".join(parts)


def generate(n: int = N_ORDERS, seed: int = SEED):
    rng = random.Random(seed)
    cities = list(CITY_PINCODE)
    orders = []

    for i in range(1, n + 1):
        # ---- hidden customer segment + traits (never written to CSV) ----
        # Real COD traffic is a mixture: mostly genuine buyers, a careless
        # group (bad addresses, not home), and a fake/impulsive group.
        segment = rng.choices(
            ["genuine", "careless", "fake"], weights=[0.55, 0.30, 0.15]
        )[0]
        if segment == "genuine":
            intent = rng.betavariate(5.0, 1.5)
            reachability = rng.betavariate(5.0, 1.8)
            cash_readiness = rng.betavariate(5.0, 1.6)
        elif segment == "careless":
            intent = rng.betavariate(2.5, 2.0)
            reachability = rng.betavariate(1.8, 2.2)
            cash_readiness = rng.betavariate(2.0, 2.0)
        else:  # fake / impulsive
            intent = rng.betavariate(1.2, 4.0)
            reachability = rng.betavariate(1.6, 2.6)
            cash_readiness = rng.betavariate(1.5, 3.0)
        luck = rng.gauss(0, 0.45)                    # delivery-day noise
        # One sloppy checkout session produces several sloppy fields at
        # once (bad address + wrong phone + wrong pincode together).
        # Without this, defects would be independent and almost no order
        # would ever show the multi-signal pattern real fake orders show.
        sloppy_session = rng.random() < {
            "genuine": 0.05, "careless": 0.35, "fake": 0.65
        }[segment]

        # ---- observable features, sampled noisily from the traits ----
        city = rng.choice(cities)
        mismatch = rng.random() < (0.01 + 0.35 * (1 - reachability) ** 2 + (0.18 if sloppy_session else 0))
        if mismatch:
            other = rng.choice([c for c in cities if c != city])
            pincode = CITY_PINCODE[other]
        else:
            pincode = CITY_PINCODE[city]

        address_quality = min(1.0, max(0.0, reachability + rng.gauss(0, 0.15) - (0.38 if sloppy_session else 0)))
        address = _make_address(rng, city, pincode, address_quality)

        phone_ok = rng.random() < (0.60 + 0.39 * intent - (0.35 if sloppy_session else 0))
        phone = _valid_phone(rng) if phone_ok else _invalid_phone(rng)

        gibberish = rng.random() < (0.005 + 0.25 * (1 - intent) ** 2 + (0.15 if sloppy_session else 0))
        name = (
            _gibberish_name(rng)
            if gibberish
            else f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
        )

        is_first_order = rng.random() < (0.55 - 0.35 * intent)
        if is_first_order:
            past_orders, past_rto = 0, 0
        else:
            past_orders = rng.choices(range(1, 11), weights=[22,18,15,12,10,8,6,4,3,2])[0]
            # past RTOs reflect intent, but with plenty of noise
            p_past_rto = 0.005 + 0.75 * (1 - intent) ** 2.5
            past_rto = sum(1 for _ in range(past_orders) if rng.random() < p_past_rto)
            past_rto = min(past_rto, 5)

        # order value: log-normal-ish, impulsive high-value orders skew low-intent
        base_value = math.exp(rng.gauss(7.35, 0.62))          # median ~Rs 1,550
        if intent < 0.35 and rng.random() < 0.35:
            base_value *= rng.uniform(1.8, 3.2)
        order_value = int(round(base_value / 10.0) * 10)

        # ---- hidden RTO probability -> label ----
        # Coefficients here are NOT the scorer's weights; the scorer has to
        # earn its accuracy from the observable signals above.
        logit = (
            -2.90
            + 2.3 * (1 - intent)
            + 1.5 * (1 - reachability)
            + 1.1 * (1 - cash_readiness)
            + (0.45 if is_first_order and order_value > 3000 else 0.0)
            + (0.5 if sloppy_session else 0.0)
            + luck
        )
        p_rto = _sigmoid(logit)
        label_rto = 1 if rng.random() < p_rto else 0

        orders.append(
            {
                "order_id": f"ORD{i:04d}",
                "name": name,
                "phone": phone,
                "address": address,
                "pincode": pincode,
                "city": city,
                "order_value": order_value,
                "past_orders": past_orders,
                "past_rto": past_rto,
                "is_first_order": int(is_first_order),
                "label_rto": label_rto,
            }
        )
    return orders


def main():
    orders = generate()
    out = os.path.join(os.path.dirname(__file__), "data", "orders.csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(orders[0].keys()))
        writer.writeheader()
        writer.writerows(orders)
    rto = sum(o["label_rto"] for o in orders)
    print(f"Wrote {len(orders)} orders to {out}")
    print(f"RTO rate: {rto}/{len(orders)} = {rto / len(orders):.1%}")


if __name__ == "__main__":
    main()

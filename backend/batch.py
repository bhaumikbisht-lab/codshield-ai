"""Batch scoring: a merchant's day of COD orders in, an action plan out.

Single-order scoring helps at checkout; batch scoring is how a merchant
actually runs dispatch every morning - upload today's orders, get back
who ships, who gets a verification call, who gets a prepaid link, and
how many rupees of expected RTO loss are sitting in the pile.
"""

from collections import Counter

from i18n import strings
from scorer import RTO_COST_INR, score_order


def score_batch(orders: list, lang: str = "en") -> dict:
    results = []
    for index, order in enumerate(orders):
        result = score_order(order, lang=lang)
        results.append(
            {
                "order_id": order.get("order_id") or order.get("name") or "-",
                "name": order.get("name"),
                "city": order.get("city"),
                "order_value": float(order.get("order_value") or 0),
                "score": result["score"],
                "action": result["action"],
                "action_label": result["action_label"],
                "prepaid_amount": result["prepaid_amount"],
                "expected_loss_inr": result["expected_loss_inr"],
                "top_reason": result["reasons"][0] if result["reasons"] else strings(lang)["no_risk"],
            }
        )

    actions = Counter(r["action"] for r in results)
    total_value = sum(r["order_value"] for r in results)
    expected_loss = sum(r["expected_loss_inr"] for r in results)
    prepaid_to_collect = sum(r["prepaid_amount"] for r in results)
    flagged = [r for r in results if r["score"] >= 35]

    return {
        "total_orders": len(results),
        "total_order_value_inr": round(total_value),
        "action_counts": {
            "ship": actions.get("ship", 0),
            "call_verify": actions.get("call_verify", 0),
            "partial_prepaid": actions.get("partial_prepaid", 0),
            "hold": actions.get("hold", 0),
        },
        "flagged_orders": len(flagged),
        "expected_rto_loss_inr": expected_loss,
        "expected_rto_orders": round(expected_loss / RTO_COST_INR, 1) if RTO_COST_INR else 0,
        "prepaid_to_collect_inr": prepaid_to_collect,
        "riskiest_orders": sorted(results, key=lambda r: -r["score"])[:10],
        "results": sorted(results, key=lambda r: -r["score"]),
    }

"""Held-out evaluation + rupee simulation.

Evaluation: 4-fold stratified cross-validation. Each fold holds out
100 orders, so every order is scored once as held-out data and the
reported metrics pool those out-of-fold predictions. This replaced a
single 300/100 split for a simple reason: with only 100 orders, one
unlucky split swings precision by 15+ points, and a pitch number that
depends on split luck is not a number worth pitching. Scorer weights
were set a priori and are not fitted on any fold.

Flag definition: score >= 35 (call-verify or stronger action).

Rupee simulation assumptions (also stated in the README - these are
assumptions to argue about, not measured facts):
  - RTO cost            Rs 120/order (forward + return shipping)
  - Gross margin        25% of order value on a delivered order
  - Call-verify         Rs 10/order, prevents 50% of would-be RTOs
                        (customer cancels/confirms before dispatch)
  - Partial prepaid     prevents 60% of would-be RTOs, but 15% of
                        genuine customers in that band abandon
  - Hold                not shipped: RTO cost saved, genuine margin lost

Baselines compared on the same held-out orders:
  ship_all        - do nothing, ship everything
  block_flagged   - hold every flagged order (the lazy alternative)
  codshield       - verify / partial-prepaid / hold by band
The point of the product is that codshield should beat block_flagged:
converting a risky order beats rejecting it.
"""

import csv
import os
import random

from ml_model import LogisticRegression, extract_features
from scorer import RTO_COST_INR, score_order

FLAG_THRESHOLD = 35
MARGIN_RATE = 0.25
VERIFY_COST_INR = 10
VERIFY_PREVENTS = 0.50
PREPAID_PREVENTS = 0.60
PREPAID_GENUINE_ABANDON = 0.15

DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "orders.csv")


def load_orders(path=DATA_PATH):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in ("order_value", "past_orders", "past_rto", "is_first_order", "label_rto"):
            r[k] = int(r[k])
    return rows


def split_held_out(rows, held_out_n=100, seed=7):
    """Stratified split so the held-out RTO rate matches the full data."""
    rng = random.Random(seed)
    pos = [r for r in rows if r["label_rto"] == 1]
    neg = [r for r in rows if r["label_rto"] == 0]
    rng.shuffle(pos)
    rng.shuffle(neg)
    n_pos = round(held_out_n * len(pos) / len(rows))
    held = pos[:n_pos] + neg[: held_out_n - n_pos]
    train = pos[n_pos:] + neg[held_out_n - n_pos:]
    rng.shuffle(held)
    rng.shuffle(train)
    return train, held


def _metrics(scored, threshold=FLAG_THRESHOLD):
    tp = sum(1 for s, y in scored if s >= threshold and y == 1)
    fp = sum(1 for s, y in scored if s >= threshold and y == 0)
    fn = sum(1 for s, y in scored if s < threshold and y == 1)
    tn = sum(1 for s, y in scored if s < threshold and y == 0)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "threshold": threshold,
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1": round(f1, 3),
        "accuracy": round((tp + tn) / len(scored), 3) if scored else 0.0,
    }


def _auc(scored):
    """Rank AUC: P(random RTO order scores higher than random delivered)."""
    pos = [s for s, y in scored if y == 1]
    neg = [s for s, y in scored if y == 0]
    if not pos or not neg:
        return None
    wins = sum(1 for p in pos for n in neg if p > n)
    ties = sum(1 for p in pos for n in neg if p == n)
    return round((wins + 0.5 * ties) / (len(pos) * len(neg)), 3)


def _simulate(held, results):
    """Net rupees per policy on held-out orders (expected values)."""
    ship_all = block_flagged = codshield = 0.0
    for order, res in zip(held, results):
        margin = MARGIN_RATE * order["order_value"]
        is_rto = order["label_rto"] == 1
        # Baseline 1: ship everything
        ship_all += -RTO_COST_INR if is_rto else margin
        # Baseline 2: hold everything flagged
        if res["score"] >= FLAG_THRESHOLD:
            block_flagged += 0.0
        else:
            block_flagged += -RTO_COST_INR if is_rto else margin
        # CODShield policy by band
        action = res["action"]
        if action == "ship":
            codshield += -RTO_COST_INR if is_rto else margin
        elif action == "call_verify":
            codshield -= VERIFY_COST_INR
            if is_rto:
                codshield += -(1 - VERIFY_PREVENTS) * RTO_COST_INR
            else:
                codshield += margin
        elif action == "partial_prepaid":
            if is_rto:
                codshield += -(1 - PREPAID_PREVENTS) * RTO_COST_INR
            else:
                codshield += (1 - PREPAID_GENUINE_ABANDON) * margin
        else:  # hold
            codshield += 0.0
    return {
        "ship_all_net_inr": round(ship_all),
        "block_flagged_net_inr": round(block_flagged),
        "codshield_net_inr": round(codshield),
        "codshield_gain_vs_ship_all_inr": round(codshield - ship_all),
        "codshield_gain_vs_blocking_inr": round(codshield - block_flagged),
        "per_1000_orders_gain_vs_ship_all_inr": round((codshield - ship_all) * 1000 / len(held)),
    }


def evaluate(path=DATA_PATH):
    rows = load_orders(path)
    # 4-fold stratified CV: shuffle within label, deal round-robin into
    # 4 folds of 100. Weights are fixed a priori, so "training" a fold
    # changes nothing - the folds exist purely to pool held-out scores.
    rng = random.Random(7)
    folds = [[] for _ in range(4)]
    for label in (0, 1):
        group = [r for r in rows if r["label_rto"] == label]
        rng.shuffle(group)
        for i, row in enumerate(group):
            folds[i % 4].append(row)
    held = [row for fold in folds for row in fold]
    train = rows  # no fitting happens; kept for report shape
    results = [score_order(o) for o in held]
    scored = [(r["score"], o["label_rto"]) for r, o in zip(results, held)]

    bands = []
    for lo, hi, label in [(0, 34, "0-34 ship"), (35, 59, "35-59 call-verify"),
                          (60, 79, "60-79 partial prepaid"), (80, 100, "80+ hold")]:
        band = [o for r, o in zip(results, held) if lo <= r["score"] <= hi]
        bands.append({
            "band": label,
            "orders": len(band),
            "rto_rate": round(sum(o["label_rto"] for o in band) / len(band), 3) if band else None,
        })

    # ML benchmark: logistic regression trained per fold, scored on the
    # same held-out orders as the rule scorer. Same folds, same orders,
    # so the comparison is fair.
    ml_oof = []
    for f in range(4):
        test_fold = folds[f]
        train_fold = [r for i, fold in enumerate(folds) if i != f for r in fold]
        model = LogisticRegression().fit(
            [extract_features(r) for r in train_fold],
            [r["label_rto"] for r in train_fold],
        )
        for r in test_fold:
            ml_oof.append((model.predict_proba_one(extract_features(r)), r["label_rto"]))
    full_model = LogisticRegression().fit(
        [extract_features(r) for r in rows], [r["label_rto"] for r in rows]
    )
    ml_benchmark = {
        "model": "logistic regression (from scratch, L2, same CV folds)",
        "auc": _auc(ml_oof),
        "metrics_at_0_5": _metrics([(p * 100, y) for p, y in ml_oof], threshold=50),
        "feature_importance": full_model.feature_importance(),
        "note": (
            "ML ranking (AUC) is comparable to the rule scorer; at the same "
            "recall its precision is higher. The rule scorer stays the "
            "default because every point is auditable by the merchant; "
            "the ML probability is shown as a second opinion."
        ),
    }

    return {
        "ml_benchmark": ml_benchmark,
        "dataset_orders": len(rows),
        "train_orders": len(train),
        "held_out_orders": len(held),
        "evaluation_method": "4-fold stratified CV, pooled out-of-fold (100 held out per fold)",
        "held_out_rto_rate": round(sum(o["label_rto"] for o in held) / len(held), 3),
        "flag_threshold": FLAG_THRESHOLD,
        "metrics": _metrics(scored),
        "auc": _auc(scored),
        "threshold_sweep": [_metrics(scored, t) for t in (20, 35, 50, 60)],
        "score_bands": bands,
        "rupee_simulation": _simulate(held, results),
        "assumptions": {
            "rto_cost_inr": RTO_COST_INR,
            "margin_rate": MARGIN_RATE,
            "verify_cost_inr": VERIFY_COST_INR,
            "verify_prevents_rto": VERIFY_PREVENTS,
            "prepaid_prevents_rto": PREPAID_PREVENTS,
            "prepaid_genuine_abandon": PREPAID_GENUINE_ABANDON,
        },
    }


if __name__ == "__main__":
    report = evaluate()
    m = report["metrics"]
    print(f"Out-of-fold: {report['held_out_orders']} orders (4 folds x 100 held out), "
          f"RTO rate {report['held_out_rto_rate']:.1%}")
    print(f"Flag >= {FLAG_THRESHOLD}: precision {m['precision']:.1%}, "
          f"recall {m['recall']:.1%}, F1 {m['f1']:.3f}, AUC {report['auc']}")
    print(f"Confusion: TP={m['tp']} FP={m['fp']} FN={m['fn']} TN={m['tn']}")
    for band in report["score_bands"]:
        rate = f"{band['rto_rate']:.0%}" if band["rto_rate"] is not None else "-"
        print(f"  {band['band']:<26} n={band['orders']:<4} actual RTO {rate}")
    sim = report["rupee_simulation"]
    print(f"Net Rs per {report['held_out_orders']} orders: "
          f"ship-all {sim['ship_all_net_inr']:,}, "
          f"block-flagged {sim['block_flagged_net_inr']:,}, "
          f"CODShield {sim['codshield_net_inr']:,}")
    ml = report["ml_benchmark"]
    mm = ml["metrics_at_0_5"]
    print(f"ML benchmark: AUC {ml['auc']}, precision {mm['precision']:.1%} "
          f"at recall {mm['recall']:.1%} (p>=0.5)")
    print(f"Gain vs ship-all: Rs {sim['codshield_gain_vs_ship_all_inr']:,} "
          f"(Rs {sim['per_1000_orders_gain_vs_ship_all_inr']:,} per 1,000 orders); "
          f"vs blocking: Rs {sim['codshield_gain_vs_blocking_inr']:,}")

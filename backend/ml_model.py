"""Logistic-regression benchmark, written from scratch (no sklearn).

Why this exists: the panel question "why not ML?" deserves a measured
answer, not a hand-wave. So we train a real ML model on the same
cross-validation folds and compare it with the explainable rule scorer
on identical held-out orders.

Features are the same observable signals the rule scorer uses, plus
past-RTO *rate* and log order value. Training is plain gradient descent
on standardized features with L2 regularization - small enough to read
in one sitting and explain line by line, which is the point.

The rule scorer stays the product default: its points are auditable by
a merchant. This model is the benchmark it has to beat, and the seed of
the production model once real merchant labels exist.
"""

import math
import re

from address_parser import parse_address_rules
from cities import pincode_matches_city
from scorer import is_valid_phone, looks_gibberish

FEATURE_NAMES = [
    "past_rto_capped",
    "past_rto_rate",
    "pincode_city_mismatch",
    "address_incomplete",
    "phone_invalid",
    "first_order_high_value",
    "gibberish_name",
    "landmark_missing",
    "is_first_order",
    "log_order_value",
]


def extract_features(order: dict) -> list:
    parsed = order.get("parsed_address") or parse_address_rules(order.get("address", ""))
    city = order.get("city") or parsed.get("city") or ""
    pincode = str(order.get("pincode") or parsed.get("pincode") or "")
    past_orders = int(order.get("past_orders") or 0)
    past_rto = int(order.get("past_rto") or 0)
    is_first = bool(order.get("is_first_order")) or past_orders == 0
    value = float(order.get("order_value") or 0)
    mismatch = (
        1.0
        if re.fullmatch(r"\d{6}", pincode) and city and not pincode_matches_city(pincode, city)
        else 0.0
    )
    return [
        min(past_rto, 3) / 3.0,
        (past_rto / past_orders) if past_orders else 0.0,
        mismatch,
        0.0 if (parsed.get("house_no") and parsed.get("street")) else 1.0,
        0.0 if is_valid_phone(order.get("phone")) else 1.0,
        1.0 if (is_first and value > 3000) else 0.0,
        1.0 if looks_gibberish(order.get("name")) else 0.0,
        0.0 if parsed.get("landmark") else 1.0,
        1.0 if is_first else 0.0,
        math.log1p(value) / 10.0,
    ]


def _sigmoid(x: float) -> float:
    if x < -30:
        return 0.0
    if x > 30:
        return 1.0
    return 1.0 / (1.0 + math.exp(-x))


class LogisticRegression:
    """Gradient descent + L2. Deterministic: zero init, fixed epochs."""

    def __init__(self, lr=0.5, epochs=600, l2=0.02):
        self.lr, self.epochs, self.l2 = lr, epochs, l2
        self.weights = []
        self.bias = 0.0
        self.means = []
        self.stds = []

    def fit(self, X, y):
        n, d = len(X), len(X[0])
        self.means = [sum(row[j] for row in X) / n for j in range(d)]
        self.stds = []
        for j in range(d):
            var = sum((row[j] - self.means[j]) ** 2 for row in X) / n
            self.stds.append(math.sqrt(var) or 1.0)
        Z = [[(row[j] - self.means[j]) / self.stds[j] for j in range(d)] for row in X]
        self.weights = [0.0] * d
        self.bias = 0.0
        for _ in range(self.epochs):
            grad_w = [0.0] * d
            grad_b = 0.0
            for z, label in zip(Z, y):
                p = _sigmoid(sum(w * v for w, v in zip(self.weights, z)) + self.bias)
                err = p - label
                for j in range(d):
                    grad_w[j] += err * z[j]
                grad_b += err
            for j in range(d):
                grad = grad_w[j] / n + self.l2 * self.weights[j]
                self.weights[j] -= self.lr * grad
            self.bias -= self.lr * (grad_b / n)
        return self

    def predict_proba_one(self, x) -> float:
        z = [(x[j] - self.means[j]) / self.stds[j] for j in range(len(x))]
        return _sigmoid(sum(w * v for w, v in zip(self.weights, z)) + self.bias)

    def feature_importance(self):
        """Standardized weights, largest first - what the model learned."""
        pairs = sorted(
            zip(FEATURE_NAMES, self.weights), key=lambda p: abs(p[1]), reverse=True
        )
        return [{"feature": name, "weight": round(w, 3)} for name, w in pairs]

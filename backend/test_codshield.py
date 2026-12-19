"""Tests: python -m unittest test_codshield -v   (from backend/)"""

import unittest

from address_parser import parse_address_rules
from batch import score_batch
from ml_model import LogisticRegression, extract_features
from evaluate import evaluate
from generate_data import generate
from scorer import is_valid_phone, looks_gibberish, score_order

GENUINE = dict(
    name="Priya Sharma", phone="9812345678",
    address="Flat 402, Sai Heights, MG Road, near City Mall, Pune, 411001",
    pincode="411001", city="Pune", order_value=1499,
    past_orders=6, past_rto=0, is_first_order=False,
)
RISKY = dict(
    name="xkjqwrt", phone="12345",
    address="ghar ke paas aa jana, Mumbai, 110001",
    pincode="110001", city="Mumbai", order_value=4999,
    past_orders=3, past_rto=3, is_first_order=False,
)


class TestScorer(unittest.TestCase):
    def test_genuine_order_ships(self):
        result = score_order(GENUINE)
        self.assertEqual(result["score"], 0)
        self.assertEqual(result["action"], "ship")

    def test_risky_order_held_with_reasons(self):
        result = score_order(RISKY)
        self.assertGreaterEqual(result["score"], 80)
        self.assertEqual(result["action"], "hold")
        self.assertTrue(result["reasons"])
        # every point is explained: reasons sum to the score (before cap)
        self.assertEqual(
            sum(d["points"] for d in result["reason_details"]), result["score"]
        )

    def test_partial_prepaid_amount(self):
        order = dict(GENUINE, past_rto=2, pincode="110001",
                     address="Flat 402, Sai Heights, MG Road, Pune, 110001")
        result = score_order(order)  # 25 + 20 + 7 landmark = 52 -> verify
        self.assertEqual(result["action"], "call_verify")
        order["phone"] = "12345"     # +15 -> 67 -> partial prepaid
        result = score_order(order)
        self.assertEqual(result["action"], "partial_prepaid")
        self.assertEqual(result["prepaid_amount"], max(99, round(1499 * 0.10)))

    def test_phone_and_name_checks(self):
        self.assertTrue(is_valid_phone("+91 98123 45678"))
        self.assertFalse(is_valid_phone("8888888888"))
        self.assertFalse(is_valid_phone("1234567890"))
        self.assertTrue(looks_gibberish("xkjqwrt"))
        self.assertFalse(looks_gibberish("Priya Sharma"))

    def test_counterfactuals_reduce_score(self):
        result = score_order(RISKY)
        for fix in result["counterfactuals"]:
            self.assertLess(fix["score_after_fix"], result["score"])


class TestParser(unittest.TestCase):
    def test_hinglish_address(self):
        parsed = parse_address_rules(
            "House No. 12, Station Road, mandir ke paas, Nanded, 431601"
        )
        self.assertEqual(parsed["house_no"], "12")
        self.assertEqual(parsed["city"], "Nanded")
        self.assertEqual(parsed["pincode"], "431601")
        self.assertTrue(parsed["landmark"])
        self.assertTrue(parsed["is_complete"])

    def test_incomplete_address_flags(self):
        parsed = parse_address_rules("ghar ke paas aa jana, Mumbai")
        self.assertFalse(parsed["is_complete"])
        self.assertIn("house_no_missing", parsed["quality_flags"])


class TestDataAndEvaluation(unittest.TestCase):
    def test_generator_reproducible_and_sane(self):
        a, b = generate(), generate()
        self.assertEqual(a, b)
        self.assertEqual(len(a), 400)
        rto_rate = sum(o["label_rto"] for o in a) / len(a)
        self.assertTrue(0.15 < rto_rate < 0.45)

    def test_evaluation_shape(self):
        report = evaluate()
        self.assertEqual(report["held_out_orders"], 400)  # pooled out-of-fold
        self.assertTrue(0 < report["metrics"]["precision"] <= 1)
        bands = [b["rto_rate"] for b in report["score_bands"] if b["orders"] >= 10]
        self.assertEqual(bands, sorted(bands))  # calibration is monotonic


class TestMLAndBatch(unittest.TestCase):
    def test_ml_learns_signal(self):
        from evaluate import load_orders
        rows = load_orders()
        model = LogisticRegression().fit(
            [extract_features(r) for r in rows], [r["label_rto"] for r in rows]
        )
        self.assertGreater(
            model.predict_proba_one(extract_features(RISKY)),
            model.predict_proba_one(extract_features(GENUINE)),
        )
        self.assertTrue(model.feature_importance())

    def test_batch_summary(self):
        summary = score_batch([GENUINE, RISKY])
        self.assertEqual(summary["total_orders"], 2)
        self.assertEqual(summary["action_counts"]["ship"], 1)
        self.assertEqual(summary["action_counts"]["hold"], 1)
        self.assertEqual(summary["riskiest_orders"][0]["score"],
                         max(r["score"] for r in summary["results"]))


class TestI18n(unittest.TestCase):
    def test_three_languages(self):
        labels = {score_order(RISKY, lang=lang)["action_label"] for lang in ("en", "hi", "mr")}
        self.assertEqual(len(labels), 3)
        for lang in ("en", "hi", "mr"):
            result = score_order(RISKY, lang=lang)
            self.assertEqual(result["score"], 83)  # language never changes the score
            self.assertTrue(all(result["reasons"]))
        # unknown language falls back to English
        self.assertEqual(
            score_order(RISKY, lang="xx")["action_label"],
            score_order(RISKY, lang="en")["action_label"],
        )


if __name__ == "__main__":
    unittest.main()

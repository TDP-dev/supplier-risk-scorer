"""Tests for the scoring logic.

Run from the repo root:  python -m unittest discover tests -v
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import scoring  # noqa: E402

RULES = scoring.load_rules(ROOT / "rules.toml")

# A supplier with nothing wrong. Tests copy this and break one thing at a time.
PERFECT = {
    "supplier_name": "Test Supplier",
    "on_time_delivery_pct": "99",
    "lead_time_days": "10",
    "defect_rate_ppm": "100",
    "open_corrective_actions": "0",
    "months_since_audit": "3",
    "financial_health_score": "90",
    "single_source": "no",
    "location_risk": "1",
    "iso_9001_certified": "yes",
}


class NumberRisk(unittest.TestCase):
    def test_good_value_is_zero(self):
        self.assertEqual(scoring.number_risk(98, good=98, bad=85), 0)

    def test_bad_value_is_one_hundred(self):
        self.assertEqual(scoring.number_risk(85, good=98, bad=85), 100)

    def test_halfway_is_fifty(self):
        self.assertAlmostEqual(scoring.number_risk(91.5, good=98, bad=85), 50)

    def test_better_than_good_stays_at_zero(self):
        self.assertEqual(scoring.number_risk(100, good=98, bad=85), 0)

    def test_worse_than_bad_stays_at_one_hundred(self):
        self.assertEqual(scoring.number_risk(60, good=98, bad=85), 100)

    def test_works_when_lower_is_better(self):
        # defect rate: 200 is good, 5000 is bad, 2600 is exactly halfway
        self.assertAlmostEqual(scoring.number_risk(2600, good=200, bad=5000), 50)


class Tiers(unittest.TestCase):
    def test_cutoffs(self):
        tiers = RULES["tiers"]
        self.assertEqual(scoring.tier_for(0, tiers), "Low")
        self.assertEqual(scoring.tier_for(24.9, tiers), "Low")
        self.assertEqual(scoring.tier_for(25, tiers), "Moderate")
        self.assertEqual(scoring.tier_for(45, tiers), "High")
        self.assertEqual(scoring.tier_for(65, tiers), "Critical")
        self.assertEqual(scoring.tier_for(100, tiers), "Critical")


class ScoreSupplier(unittest.TestCase):
    def test_perfect_supplier_scores_zero(self):
        result = scoring.score_supplier(PERFECT, RULES)
        self.assertEqual(result["overall_score"], 0)
        self.assertEqual(result["tier"], "Low")
        self.assertEqual(result["reasons"], [])

    def test_worst_supplier_scores_one_hundred(self):
        worst = dict(PERFECT, on_time_delivery_pct="70", lead_time_days="90", defect_rate_ppm="9000",
                     open_corrective_actions="8", months_since_audit="40", financial_health_score="20",
                     single_source="yes", location_risk="5", iso_9001_certified="no")
        result = scoring.score_supplier(worst, RULES)
        self.assertEqual(result["overall_score"], 100)
        self.assertEqual(result["tier"], "Critical")

    def test_worked_example_by_hand(self):
        # Only on-time delivery is off: 91.5% is halfway between 98 and 85, so 50 risk points.
        # Delivery category = 50 x 0.65 = 32.5.  Overall = 32.5 x 0.35 = 11.375, rounds to 11.4.
        supplier = dict(PERFECT, on_time_delivery_pct="91.5")
        result = scoring.score_supplier(supplier, RULES)
        self.assertEqual(result["category_scores"]["delivery"], 32.5)
        self.assertEqual(result["overall_score"], 11.4)
        self.assertEqual(result["reasons"][0]["text"], "On-time delivery: 91.5% (target 98%)")

    def test_one_very_weak_area_raises_the_tier(self):
        # Terrible continuity, everything else perfect. The average says Moderate (30),
        # but the override should push it to High.
        supplier = dict(PERFECT, financial_health_score="20", single_source="yes",
                        location_risk="5", iso_9001_certified="no")
        result = scoring.score_supplier(supplier, RULES)
        self.assertEqual(result["overall_score"], 30)
        self.assertEqual(result["tier"], "High")
        self.assertEqual(result["raised_by"], "Continuity")

    def test_missing_value_counts_as_worst_case(self):
        supplier = dict(PERFECT, months_since_audit="")
        result = scoring.score_supplier(supplier, RULES)
        self.assertEqual(result["missing"], ["Months since last audit"])
        self.assertEqual(result["category_scores"]["quality"], 30)   # 100 points x 0.3 weight
        self.assertIn("no data", result["reasons"][0]["text"])

    def test_yes_no_factor(self):
        supplier = dict(PERFECT, single_source="yes")
        result = scoring.score_supplier(supplier, RULES)
        self.assertEqual(result["category_scores"]["continuity"], 30)
        self.assertEqual(result["reasons"][0]["text"], "Single source, no backup supplier")


class ScoreAll(unittest.TestCase):
    def test_riskiest_come_first(self):
        risky = dict(PERFECT, supplier_name="Risky", on_time_delivery_pct="80", defect_rate_ppm="6000",
                     single_source="yes", financial_health_score="30")
        results = scoring.score_all([PERFECT, risky], RULES)
        self.assertEqual(results[0]["supplier"]["supplier_name"], "Risky")


class Rules(unittest.TestCase):
    def test_weights_add_up(self):
        total = sum(c["weight"] for c in RULES["categories"].values())
        self.assertAlmostEqual(total, 1)
        for category in RULES["categories"].values():
            self.assertAlmostEqual(sum(f["weight"] for f in category["factors"].values()), 1)


if __name__ == "__main__":
    unittest.main()

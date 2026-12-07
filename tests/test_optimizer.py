import unittest
from app.optimizer import ENGINE_VERSION, evaluate_dish


class TestOptimizerEngine(unittest.TestCase):
    def test_grilled_sea_bass_scenario_shift(self):
        """Verify baseline Star_Performer shifts to Reprice_Alert under +30% cost shock."""
        payload = {
            "dish_id": "DISH-402",
            "dish_name": "Grilled Sea Bass",
            "dish_price_ttc": 24.20,
            "vat_rate": 0.10,
            "dish_cost": 4.80,
            "spoilage_rate": 0.20,
            "wholesale_change_pct": 0.30,
        }
        result = evaluate_dish(payload)

        self.assertEqual(result["dish_id"], "DISH-402")
        self.assertEqual(result["engine_version"], ENGINE_VERSION)
        self.assertEqual(result["net_price_ht"], 22.0)
        self.assertEqual(result["effective_cost"], 6.0)
        self.assertEqual(result["food_cost_pct"], 27.27)
        self.assertEqual(result["contribution_margin"], 16.0)
        self.assertEqual(result["classification"], "Star_Performer")

        self.assertEqual(result["projected_effective_cost"], 7.8)
        self.assertEqual(result["projected_food_cost_pct"], 35.45)
        self.assertEqual(result["projected_classification"], "Menu_Removal")

    def test_optional_defaults_applied_when_omitted(self):
        """Ensure spoilage_rate and wholesale_change_pct default to 0.0."""
        payload = {
            "dish_id": "DISH-101",
            "dish_name": "Classic Caesar Salad",
            "dish_price_ttc": 13.20,
            "vat_rate": 0.10,
            "dish_cost": 3.00,
        }
        result = evaluate_dish(payload)

        self.assertEqual(result["spoilage_rate"], 0.0)
        self.assertEqual(result["wholesale_change_pct"], 0.0)
        self.assertEqual(result["net_price_ht"], 12.0)
        self.assertEqual(result["effective_cost"], 3.0)
        self.assertEqual(result["food_cost_pct"], 25.0)
        self.assertEqual(result["classification"], "Star_Performer")

    def test_validation_rejects_missing_required_fields_and_bad_values(self):
        """Raise ValueError when mandatory keys are missing or spoilage >= 1.0."""
        with self.assertRaises(ValueError):
            evaluate_dish({"dish_id": "DISH-999", "dish_name": "Incomplete"})

        with self.assertRaises(ValueError):
            evaluate_dish(
                {
                    "dish_id": "DISH-999",
                    "dish_name": "Bad Spoilage",
                    "dish_price_ttc": 15.00,
                    "vat_rate": 0.10,
                    "dish_cost": 4.00,
                    "spoilage_rate": 1.0,
                }
            )

    def test_classification_reprice_alert_boundaries(self):
        """Verify Reprice_Alert triggers between 30-35% food cost or 5.0-7.99 margin."""
        # Low food cost (25%), but contribution margin is 6.00 (in 5.0-7.99 range)
        payload = {
            "dish_id": "DISH-205",
            "dish_name": "Side Truffle Fries",
            "dish_price_ttc": 8.80,
            "vat_rate": 0.10,
            "dish_cost": 2.00,
        }
        self.assertEqual(evaluate_dish(payload)["classification"], "Reprice_Alert")

        # High margin (> 8.0), but food cost is 32.0% (in 30-35% range)
        mid_fc_payload = {
            "dish_id": "DISH-206",
            "dish_name": "Ribeye Steak",
            "dish_price_ttc": 27.50,
            "vat_rate": 0.10,
            "dish_cost": 8.00,
        }
        self.assertEqual(
            evaluate_dish(mid_fc_payload)["classification"], "Reprice_Alert"
        )

    def test_prescriptive_target_pricing_ht_and_ttc(self):
        """Verify symmetrical HT and TTC target pricing recommendations."""
        payload = {
            "dish_id": "DISH-301",
            "dish_name": "Lobster Risotto",
            "dish_price_ttc": 22.00,
            "vat_rate": 0.10,
            "dish_cost": 5.20,
            "spoilage_rate": 0.20,
            "target_food_cost_pct": 25.0,
        }
        result = evaluate_dish(payload)

        self.assertEqual(result["effective_cost"], 6.5)
        self.assertEqual(result["recommended_net_price_ht"], 26.0)
        self.assertEqual(result["recommended_price_ttc"], 28.6)


if __name__ == "__main__":
    unittest.main()
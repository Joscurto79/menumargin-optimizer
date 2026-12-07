import unittest
from app import create_app
from app.models import db


class TestContextHydrationContract(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            {
                "TESTING": True,
                "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            }
        )
        self.client = self.app.test_client()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def test_use_case_3_partial_cost_update_resets_shock(self):
        seed_payload = {
            "dish_id": "DISH-402",
            "dish_name": "Grilled Sea Bass",
            "dish_price_ttc": 22.00,
            "vat_rate": 0.10,
            "dish_cost": 5.00,
            "spoilage_rate": 0.20,
            "wholesale_change_pct": 0.30,
            "target_food_cost_pct": 25.0,
        }
        seed_res = self.client.post("/api/v1/evaluate-dish", json=seed_payload)
        self.assertEqual(seed_res.status_code, 201)

        update_res = self.client.post(
            "/api/v1/evaluate-dish",
            json={"dish_id": "DISH-402", "dish_cost": 5.20},
        )
        data = update_res.get_json()

        self.assertEqual(update_res.status_code, 201)
        self.assertEqual(data["food_cost_pct"], 32.5)
        self.assertEqual(data["projected_food_cost_pct"], 32.5)
        self.assertEqual(data["wholesale_change_pct"], 0.0)
        self.assertEqual(data["target_food_cost_pct"], 25.0)
        self.assertEqual(data["recommended_net_price_ht"], 26.0)


if __name__ == "__main__":
    unittest.main()
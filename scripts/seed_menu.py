import random
import requests

API_URL = "https://menumargin-optimizer-1.onrender.com/api/v1/evaluate-dish"

# (dish_id, dish_name, dish_price_ttc, vat_rate, dish_cost, spoilage_rate, target_food_cost_pct)
MENU_CATALOG = [
    ("DISH-101", "Burrata & Heirloom Tomatoes", 14.50, 0.10, 3.60, 0.12, 26.0),
    ("DISH-102", "Beef Carpaccio & Parmesan", 16.00, 0.10, 4.40, 0.15, 28.0),
    ("DISH-103", "Pan-Seared Scallops", 19.50, 0.10, 6.20, 0.22, 30.0),
    ("DISH-201", "Grilled Sea Bass", 24.20, 0.10, 4.80, 0.20, 25.0),
    ("DISH-202", "Ribeye Steak 300g", 29.00, 0.10, 8.90, 0.10, 30.0),
    ("DISH-203", "Truffle Mushroom Risotto", 21.00, 0.10, 4.10, 0.08, 22.0),
    ("DISH-204", "Duck Confit & Sarladaise Potatoes", 23.50, 0.10, 6.40, 0.09, 28.0),
    ("DISH-205", "Lobster Linguine", 32.00, 0.10, 10.50, 0.25, 32.0),
    ("DISH-301", "Tiramisu Classico", 9.50, 0.10, 1.80, 0.10, 20.0),
    ("DISH-302", "Valrhona Chocolate Fondant", 10.50, 0.10, 2.30, 0.07, 22.0),
    ("DISH-401", "Cotes de Provence Rose (Glass)", 7.50, 0.20, 1.40, 0.02, 22.0),
    ("DISH-402", "Espresso Martini", 12.00, 0.20, 2.10, 0.03, 20.0),
]


def seed_database():
    random.seed(42)
    total_created = 0

    for dish_id, name, price, vat, cost, spoilage, target in MENU_CATALOG:
        # 1. Create baseline dish snapshot
        baseline_payload = {
            "dish_id": dish_id,
            "dish_name": name,
            "dish_price_ttc": price,
            "vat_rate": vat,
            "dish_cost": cost,
            "spoilage_rate": spoilage,
            "target_food_cost_pct": target,
        }
        resp = requests.post(API_URL, json=baseline_payload, timeout=15)
        print(f"[BASELINE] {dish_id} ({name}) -> HTTP {resp.status_code}")
        if resp.status_code == 201:
            total_created += 1

        # 2. Simulate two sequential wholesale inflation shocks via context hydration
        shocks = [
            round(random.uniform(0.08, 0.18), 2),
            round(random.uniform(0.22, 0.38), 2),
        ]
        for shock in shocks:
            shock_payload = {
                "dish_id": dish_id,
                "wholesale_change_pct": shock,
            }
            shock_resp = requests.post(API_URL, json=shock_payload, timeout=15)
            print(f"  [SHOCK +{int(shock * 100)}%] {dish_id} -> HTTP {shock_resp.status_code}")
            if shock_resp.status_code == 201:
                total_created += 1

    print(f"\nDone. Inserted {total_created} evaluation snapshots into PostgreSQL.")


if __name__ == "__main__":
    seed_database()
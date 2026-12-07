from typing import Any

ENGINE_VERSION = "2.1.0"


def classify_dish(food_cost_pct: float, contribution_margin: float) -> str:
    """
    Menu engineering matrix classification:
    - Menu_Removal: Food cost exceeds 35.0% OR contribution margin < 5.0.
    - Reprice_Alert: Food cost is > 30.0% (up to 35.0%) OR margin is in [5.0, 8.0).
    - Star_Performer: Food cost is <= 30.0% AND contribution margin >= 8.0.
    """
    if food_cost_pct > 35.0 or contribution_margin < 5.0:
        return "Menu_Removal"
    if food_cost_pct > 30.0 or contribution_margin < 8.0:
        return "Reprice_Alert"
    return "Star_Performer"


def validate_target_food_cost(target: Any) -> float | None:
    """Validates optional target_food_cost_pct within [1.0, 99.0]."""
    if target is None:
        return None
    if isinstance(target, bool):
        raise ValueError("target_food_cost_pct must be numeric.")
    try:
        val = float(target)
    except (TypeError, ValueError) as exc:
        raise ValueError("target_food_cost_pct must be numeric.") from exc

    if not (1.0 <= val <= 99.0):
        raise ValueError("target_food_cost_pct must be between 1.0 and 99.0.")
    return val


def validate_and_normalize_dish(payload: dict[str, Any]) -> dict[str, Any]:
    """Validates required fields, numeric bounds, and applies default optional values."""
    if not isinstance(payload, dict):
        raise ValueError("Dish payload must be a JSON object.")

    required = ["dish_id", "dish_name", "dish_price_ttc", "vat_rate", "dish_cost"]
    for field in required:
        if field not in payload or payload[field] is None:
            raise ValueError(f"Missing required field: '{field}'.")

    dish_id = str(payload["dish_id"]).strip()
    dish_name = str(payload["dish_name"]).strip()
    if not dish_id or not dish_name:
        raise ValueError("dish_id and dish_name must be non-empty strings.")

    def _to_float(val: Any, name: str) -> float:
        if isinstance(val, bool):
            raise ValueError(f"'{name}' must be a valid number.")
        try:
            return float(val)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"'{name}' must be a valid number.") from exc

    price_ttc = _to_float(payload["dish_price_ttc"], "dish_price_ttc")
    vat_rate = _to_float(payload["vat_rate"], "vat_rate")
    dish_cost = _to_float(payload["dish_cost"], "dish_cost")
    spoilage_rate = _to_float(payload.get("spoilage_rate", 0.0), "spoilage_rate")
    wholesale_change_pct = _to_float(
        payload.get("wholesale_change_pct", 0.0), "wholesale_change_pct"
    )
    target_fc = validate_target_food_cost(payload.get("target_food_cost_pct"))

    if price_ttc <= 0:
        raise ValueError("dish_price_ttc must be strictly greater than 0.")
    if dish_cost < 0:
        raise ValueError("dish_cost cannot be negative.")
    if vat_rate < 0:
        raise ValueError("vat_rate cannot be negative.")
    if not (0.0 <= spoilage_rate < 1.0):
        raise ValueError("spoilage_rate must be in [0.0, 1.0).")
    if wholesale_change_pct <= -1.0:
        raise ValueError("wholesale_change_pct must be greater than -1.0.")

    return {
        "dish_id": dish_id,
        "dish_name": dish_name,
        "dish_price_ttc": round(price_ttc, 2),
        "vat_rate": round(vat_rate, 4),
        "dish_cost": round(dish_cost, 2),
        "spoilage_rate": round(spoilage_rate, 4),
        "wholesale_change_pct": round(wholesale_change_pct, 4),
        "target_food_cost_pct": round(target_fc, 2) if target_fc is not None else None,
    }


def evaluate_dish_metrics(normalized: dict[str, Any]) -> dict[str, Any]:
    """Computes baseline, post-shock, and prescriptive target pricing metrics."""
    price_ttc = normalized["dish_price_ttc"]
    vat_rate = normalized["vat_rate"]
    dish_cost = normalized["dish_cost"]
    spoilage_rate = normalized["spoilage_rate"]
    wholesale_change_pct = normalized["wholesale_change_pct"]
    target_fc = normalized["target_food_cost_pct"]

    # Baseline Unit Economics
    net_price_ht = price_ttc / (1.0 + vat_rate)
    effective_cost = dish_cost / (1.0 - spoilage_rate)
    food_cost_pct = (effective_cost / net_price_ht) * 100.0
    contribution_margin = net_price_ht - effective_cost
    classification = classify_dish(food_cost_pct, contribution_margin)

    # Post-Shock Projections
    projected_effective_cost = effective_cost * (1.0 + wholesale_change_pct)
    projected_food_cost_pct = (projected_effective_cost / net_price_ht) * 100.0
    projected_contribution_margin = net_price_ht - projected_effective_cost
    projected_classification = classify_dish(
        projected_food_cost_pct, projected_contribution_margin
    )

    # Symmetrical Prescriptive Pricing
    if target_fc is not None:
        target_ratio = target_fc / 100.0
        rec_ht = effective_cost / target_ratio
        rec_ttc = rec_ht * (1.0 + vat_rate)
        proj_rec_ht = projected_effective_cost / target_ratio
        proj_rec_ttc = proj_rec_ht * (1.0 + vat_rate)

        recommended_net_price_ht = round(rec_ht, 2)
        recommended_price_ttc = round(rec_ttc, 2)
        projected_recommended_net_price_ht = round(proj_rec_ht, 2)
        projected_recommended_price_ttc = round(proj_rec_ttc, 2)
    else:
        recommended_net_price_ht = None
        recommended_price_ttc = None
        projected_recommended_net_price_ht = None
        projected_recommended_price_ttc = None

    return {
        "net_price_ht": round(net_price_ht, 2),
        "effective_cost": round(effective_cost, 2),
        "food_cost_pct": round(food_cost_pct, 2),
        "contribution_margin": round(contribution_margin, 2),
        "classification": classification,
        "projected_effective_cost": round(projected_effective_cost, 2),
        "projected_food_cost_pct": round(projected_food_cost_pct, 2),
        "projected_contribution_margin": round(projected_contribution_margin, 2),
        "projected_classification": projected_classification,
        "recommended_net_price_ht": recommended_net_price_ht,
        "recommended_price_ttc": recommended_price_ttc,
        "projected_recommended_net_price_ht": projected_recommended_net_price_ht,
        "projected_recommended_price_ttc": projected_recommended_price_ttc,
    }


def evaluate_dish(payload: dict[str, Any]) -> dict[str, Any]:
    """
    Convenience entry point combining validation/normalization and metric calculation.
    Returns normalized input fields, engine metadata, and calculated metrics.
    """
    normalized = validate_and_normalize_dish(payload)
    metrics = evaluate_dish_metrics(normalized)
    return {
        **normalized,
        **metrics,
        "engine_version": ENGINE_VERSION,
    }
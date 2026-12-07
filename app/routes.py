from typing import Any
from flask import Blueprint, jsonify, request
from app.models import DishEvaluation, db
from app.optimizer import evaluate_dish_metrics, validate_and_normalize_dish

bp = Blueprint("api", __name__, url_prefix="/api/v1")

HYDRATABLE_FIELDS = [
    "dish_name",
    "dish_price_ttc",
    "vat_rate",
    "dish_cost",
    "spoilage_rate",
    "target_food_cost_pct",
]


def _get_latest_snapshot(dish_id: str) -> DishEvaluation | None:
    """Retrieves the most recently persisted evaluation row for a given dish_id."""
    return (
        DishEvaluation.query.filter_by(dish_id=dish_id)
        .order_by(DishEvaluation.evaluation_id.desc())
        .first()
    )


def _hydrate_payload(raw_payload: dict[str, Any]) -> dict[str, Any]:
    """
    Context Hydration Engine:
    - Use Case 1 (New Dish): Passes full payload directly to validation.
    - Use Case 2 (Shock Simulation): Inherits baseline inputs from latest snapshot.
    - Use Case 3 (Partial Cost/Price Update): Inherits stored fields and resets
      `wholesale_change_pct` to 0.0 unless explicitly provided in the request.
    """
    if not isinstance(raw_payload, dict):
        raise ValueError("Request item must be a JSON object.")

    dish_id = raw_payload.get("dish_id")
    if not dish_id or not str(dish_id).strip():
        raise ValueError("Missing required field: 'dish_id'.")

    clean_id = str(dish_id).strip()
    latest = _get_latest_snapshot(clean_id)

    if latest is None:
        return dict(raw_payload)

    hydrated: dict[str, Any] = {"dish_id": clean_id}
    for field in HYDRATABLE_FIELDS:
        if field in raw_payload:
            hydrated[field] = raw_payload[field]
        else:
            hydrated[field] = getattr(latest, field)

    # State governance: transient shock resets to 0.0 on partial updates unless explicit
    if "wholesale_change_pct" in raw_payload:
        hydrated["wholesale_change_pct"] = raw_payload["wholesale_change_pct"]
    else:
        hydrated["wholesale_change_pct"] = 0.0

    return hydrated


def _evaluate_and_persist(raw_payload: dict[str, Any]) -> DishEvaluation:
    """Hydrates, validates, computes unit economics, and stages a DishEvaluation row."""
    hydrated = _hydrate_payload(raw_payload)
    normalized = validate_and_normalize_dish(hydrated)
    metrics = evaluate_dish_metrics(normalized)

    record = DishEvaluation(**normalized, **metrics)
    db.session.add(record)
    return record


@bp.route("/health", methods=["GET"])
def health_check():
    return jsonify({"status": "ok", "service": "MenuMargin Optimizer v2.1"}), 200


@bp.route("/evaluate-dish", methods=["POST"])
def evaluate_single_dish():
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"error": "Invalid or missing JSON body."}), 400

    try:
        record = _evaluate_and_persist(payload)
        db.session.commit()
        return jsonify(record.to_dict()), 201
    except ValueError as exc:
        db.session.rollback()
        return jsonify({"error": str(exc)}), 400


@bp.route("/evaluate-batch", methods=["POST"])
def evaluate_batch_dishes():
    payload = request.get_json(silent=True)
    if not isinstance(payload, list) or len(payload) == 0:
        return jsonify({"error": "Request body must be a non-empty JSON array."}), 400

    results = []
    errors = []

    for idx, item in enumerate(payload):
        try:
            with db.session.begin_nested():
                record = _evaluate_and_persist(item)
                db.session.flush()
                results.append(record.to_dict())
        except ValueError as exc:
            errors.append(
                {
                    "index": idx,
                    "dish_id": item.get("dish_id") if isinstance(item, dict) else None,
                    "error": str(exc),
                }
            )

    if results:
        db.session.commit()
    else:
        db.session.rollback()

    if errors and results:
        return jsonify({"evaluated": results, "errors": errors}), 207
    if errors and not results:
        return jsonify({"evaluated": [], "errors": errors}), 400
    return jsonify({"evaluated": results, "errors": []}), 201


@bp.route("/dishes/<string:dish_id>", methods=["GET"])
def get_latest_dish(dish_id: str):
    latest = _get_latest_snapshot(dish_id.strip())
    if latest is None:
        return jsonify({"error": f"No evaluations found for dish_id '{dish_id}'."}), 404
    return jsonify(latest.to_dict()), 200


@bp.route("/dishes/<string:dish_id>/history", methods=["GET"])
def get_dish_history(dish_id: str):
    rows = (
        DishEvaluation.query.filter_by(dish_id=dish_id.strip())
        .order_by(DishEvaluation.evaluation_id.desc())
        .all()
    )
    if not rows:
        return jsonify({"error": f"No evaluations found for dish_id '{dish_id}'."}), 404
    return jsonify([row.to_dict() for row in rows]), 200
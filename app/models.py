from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class DishEvaluation(db.Model):
    __tablename__ = "dish_evaluations"

    evaluation_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    dish_id = db.Column(db.String(50), nullable=False, index=True)
    dish_name = db.Column(db.String(120), nullable=False)

    # Inputs (or hydrated values)
    dish_price_ttc = db.Column(db.Float, nullable=False)
    vat_rate = db.Column(db.Float, nullable=False)
    dish_cost = db.Column(db.Float, nullable=False)
    spoilage_rate = db.Column(db.Float, nullable=False, default=0.0)
    wholesale_change_pct = db.Column(db.Float, nullable=False, default=0.0)
    target_food_cost_pct = db.Column(db.Float, nullable=True)

    # Baseline & Post-Shock outputs
    net_price_ht = db.Column(db.Float, nullable=False)
    effective_cost = db.Column(db.Float, nullable=False)
    food_cost_pct = db.Column(db.Float, nullable=False)
    contribution_margin = db.Column(db.Float, nullable=False)
    classification = db.Column(db.String(30), nullable=False, index=True)

    projected_effective_cost = db.Column(db.Float, nullable=False)
    projected_food_cost_pct = db.Column(db.Float, nullable=False)
    projected_contribution_margin = db.Column(db.Float, nullable=False)
    projected_classification = db.Column(db.String(30), nullable=False)

    # Prescriptive target pricing outputs
    recommended_net_price_ht = db.Column(db.Float, nullable=True)
    recommended_price_ttc = db.Column(db.Float, nullable=True)
    projected_recommended_net_price_ht = db.Column(db.Float, nullable=True)
    projected_recommended_price_ttc = db.Column(db.Float, nullable=True)

    evaluated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    def to_dict(self) -> dict:
        """Serializes the database row into a JSON-ready API response dictionary."""
        return {
            "evaluation_id": self.evaluation_id,
            "dish_id": self.dish_id,
            "dish_name": self.dish_name,
            "dish_price_ttc": self.dish_price_ttc,
            "vat_rate": self.vat_rate,
            "dish_cost": self.dish_cost,
            "spoilage_rate": self.spoilage_rate,
            "wholesale_change_pct": self.wholesale_change_pct,
            "target_food_cost_pct": self.target_food_cost_pct,
            "net_price_ht": self.net_price_ht,
            "effective_cost": self.effective_cost,
            "food_cost_pct": self.food_cost_pct,
            "contribution_margin": self.contribution_margin,
            "classification": self.classification,
            "projected_effective_cost": self.projected_effective_cost,
            "projected_food_cost_pct": self.projected_food_cost_pct,
            "projected_contribution_margin": self.projected_contribution_margin,
            "projected_classification": self.projected_classification,
            "recommended_net_price_ht": self.recommended_net_price_ht,
            "recommended_price_ttc": self.recommended_price_ttc,
            "projected_recommended_net_price_ht": self.projected_recommended_net_price_ht,
            "projected_recommended_price_ttc": self.projected_recommended_price_ttc,
            "evaluated_at": self.evaluated_at.isoformat() if self.evaluated_at else None,
        }
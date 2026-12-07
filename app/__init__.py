import os
from flask import Flask
from app.models import db
from app.routes import bp


def create_app(test_config: dict | None = None) -> Flask:
    """
    Application Factory for MenuMargin Optimizer v2.1.
    - Default mode: Uses DATABASE_URL if set, otherwise falls back to local SQLite.
    - Test mode: Accepts `test_config` (e.g. `sqlite:///:memory:`) for isolated runs.
    """
    app = Flask(__name__)

    database_url = os.environ.get("DATABASE_URL", "sqlite:///menumargin.db")
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql+psycopg://", 1)
    elif database_url.startswith("postgresql://"):
       database_url = database_url.replace("postgresql://", "postgresql+psycopg://", 1)

    app.config["SQLALCHEMY_DATABASE_URI"] = database_url
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    if test_config is not None:
        app.config.update(test_config)

    db.init_app(app)
    app.register_blueprint(bp)

    with app.app_context():
        db.create_all()

    return app
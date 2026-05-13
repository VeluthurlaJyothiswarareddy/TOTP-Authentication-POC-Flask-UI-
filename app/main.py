"""
Flask application factory: sessions, DB teardown, blueprints, and table creation.
"""
from datetime import timedelta
from pathlib import Path

from flask import Flask, redirect, url_for

from app.config import get_settings
from app.database import Base, close_db, engine
from app.routers import auth as auth_routes
from app.routers import two_factor as two_factor_routes


def create_app() -> Flask:
    """
    Configure Flask with signed-cookie sessions (SECRET_KEY) and register URL blueprints.
    """
    settings = get_settings()

    # __name__ is ``app.main`` → Flask resolves ``static/`` and ``templates/`` under the ``app/`` package.
    app = Flask(__name__)

    app.config["SECRET_KEY"] = settings.secret_key
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=14)

    static_dir = Path(__file__).resolve().parent / "static"
    static_dir.mkdir(parents=True, exist_ok=True)

    # Create ORM tables on startup (SQLite file appears on first run).
    Base.metadata.create_all(bind=engine)

    @app.teardown_appcontext
    def _teardown_db(_exc):
        close_db()

    app.register_blueprint(auth_routes.bp)
    app.register_blueprint(two_factor_routes.bp)

    @app.route("/")
    def index():
        return redirect(url_for("auth.login"))

    return app


# WSGI entrypoint for ``flask --app app.main:app`` or ``gunicorn app.main:app``.
app = create_app()

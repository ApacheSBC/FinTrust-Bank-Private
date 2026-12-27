"""Flask factory for the local FinTrust training application."""
import hmac
import logging
import secrets

from flask import Flask, abort, request, session


def create_app(config=None):
    app = Flask(__name__, instance_relative_config=True)
    from app.config import get_config
    app.config.from_mapping(get_config())
    if config:
        app.config.update(config)
    app.logger.setLevel(logging.INFO)

    from app.models.store import init_db
    with app.app_context():
        init_db()

    def csrf_token():
        if "_csrf" not in session:
            session["_csrf"] = secrets.token_urlsafe(32)
        return session["_csrf"]

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def protect_forms():
        if request.method == "POST":
            expected = session.get("_csrf")
            supplied = request.form.get("csrf_token", "")
            if not isinstance(expected, str) or not hmac.compare_digest(
                expected.encode(), supplied.encode()
            ):
                abort(400, description="Invalid or missing form token.")

    @app.after_request
    def security_headers(response):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'none'; style-src 'self'; "
            "img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "no-store"
        return response

    from app.routes.public import public_bp
    from app.routes.auth import auth_bp
    from app.routes.dashboard import dashboard_bp
    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    return app

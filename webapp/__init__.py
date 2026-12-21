"""Flask application factory for the model integrity dashboard."""

from __future__ import annotations

import hmac
import logging
import secrets
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, abort, jsonify, render_template, request, session

from fingerprint_ai.config import Settings, load_settings
from fingerprint_ai.services import ensure_bootstrap

from .helpers import (
    assessment_class,
    assessment_label,
    cached_chain_status,
    format_datetime,
    short_hash,
    status_class,
    status_label,
)

logger = logging.getLogger(__name__)


def create_app(
    settings: Settings | None = None,
    *,
    initialize: bool = True,
    testing: bool = False,
) -> Flask:
    settings = settings or load_settings()
    settings.ensure_directories()

    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.update(
        SECRET_KEY=settings.secret_key,
        MAX_CONTENT_LENGTH=max(settings.max_upload_bytes, 64 * 1024) + 64 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=False,
        TESTING=testing,
        CSRF_ENABLED=not testing,
        SETTINGS=settings,
        APP_TITLE="ModelSentinel",
        PROJECT_TITLE=(
            "An AI-Based Framework for Detecting Unauthorized Machine Learning "
            "Model Changes Using Blockchain-Anchored Behavioral Fingerprints"
        ),
    )

    bootstrap_error = None
    if initialize:
        try:
            ensure_bootstrap(settings)
        except Exception as exc:  # noqa: BLE001 - shown on the dashboard
            logger.exception("Bootstrap failed")
            bootstrap_error = str(exc)
    app.extensions["bootstrap_error"] = bootstrap_error

    from .routes import api_bp, main_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(api_bp, url_prefix="/api")

    @app.context_processor
    def inject_globals() -> dict:
        current_settings: Settings = app.config["SETTINGS"]
        return {
            "app_title": app.config["APP_TITLE"],
            "project_title": app.config["PROJECT_TITLE"],
            "settings": current_settings,
            "bootstrap_error": app.extensions.get("bootstrap_error"),
            "chain_sidebar": cached_chain_status(current_settings),
            "csrf_token": csrf_token,
            "current_year": datetime.now(timezone.utc).year,
        }

    @app.before_request
    def protect_post_requests() -> None:
        if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            if not app.config.get("CSRF_ENABLED", True):
                return
            expected = session.get("csrf_token")
            supplied = request.form.get("csrf_token") or request.headers.get(
                "X-CSRF-Token"
            )
            if not expected or not supplied or not hmac.compare_digest(expected, supplied):
                if request.path.startswith("/api/"):
                    abort(400, description="Invalid or missing CSRF token")
                abort(400, description="Invalid or missing CSRF token")

    @app.after_request
    def security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self' 'unsafe-inline'; "
            "script-src 'self' 'unsafe-inline'; img-src 'self' data:; "
            "font-src 'self'; connect-src 'self'; frame-ancestors 'none'",
        )
        response.headers.setdefault(
            "Permissions-Policy", "geolocation=(), microphone=(), camera=()"
        )
        return response

    @app.errorhandler(400)
    def bad_request(error):
        message = getattr(error, "description", "Bad request")
        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "error": message}), 400
        return (
            render_template(
                "error.html",
                code=400,
                title="Invalid request",
                message=message,
            ),
            400,
        )

    @app.errorhandler(404)
    def not_found(error):
        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "error": "Resource not found"}), 404
        return (
            render_template(
                "error.html",
                code=404,
                title="Page not found",
                message="The page or audit record you requested does not exist.",
            ),
            404,
        )

    @app.errorhandler(413)
    def too_large(error):
        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "error": "Upload exceeds the size limit"}), 413
        return (
            render_template(
                "error.html",
                code=413,
                title="Upload too large",
                message=(
                    "The uploaded descriptor exceeded the configured size limit "
                    f"({settings.max_upload_bytes} bytes)."
                ),
            ),
            413,
        )

    @app.errorhandler(500)
    def server_error(error):
        logger.exception("Unhandled server error")
        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "error": "Internal server error"}), 500
        return (
            render_template(
                "error.html",
                code=500,
                title="Internal server error",
                message=(
                    "An unexpected error occurred. Check the application log; no "
                    "secrets are displayed here."
                ),
            ),
            500,
        )

    app.jinja_env.filters.update(
        {
            "datetime": format_datetime,
            "short_hash": short_hash,
            "assessment_label": assessment_label,
            "assessment_class": assessment_class,
            "status_label": status_label,
            "status_class": status_class,
        }
    )

    return app


def csrf_token() -> str:
    """Return a per-session CSRF token, creating one when needed."""
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token

"""Development entry point for the ModelSentinel dashboard.

Usage::

    python run.py

Configuration is read from environment variables and the optional ``.env``
file in the project root (see ``.env.example``). This entry point is intended
for local demonstration; for production use a WSGI server such as waitress or
gunicorn behind TLS, with a strong ``FLASK_SECRET_KEY``.
"""

from __future__ import annotations

import logging
import sys

from webapp import create_app


def configure_logging(debug: bool) -> None:
    logging.basicConfig(
        level=logging.DEBUG if debug else logging.INFO,
        format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


# WSGI entrypoint for production servers (gunicorn/render/etc.)
app = create_app()


def main() -> int:
    settings = app.config["SETTINGS"]
    configure_logging(settings.flask_debug)

    if settings.secret_key == "dev-only-change-me":
        logging.getLogger("run").warning(
            "FLASK_SECRET_KEY is using the insecure development default. "
            "Set FLASK_SECRET_KEY before exposing this application."
        )
    if settings.flask_debug:
        logging.getLogger("run").warning(
            "FLASK_DEBUG is enabled. Do not use debug mode on an untrusted network."
        )

    logging.getLogger("run").info(
        "Starting ModelSentinel on http://%s:%s (data: %s)",
        settings.flask_host,
        settings.flask_port,
        settings.data_dir,
    )

    app.run(
        host=settings.flask_host,
        port=settings.flask_port,
        debug=settings.flask_debug,
        use_reloader=False,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Vercel entrypoint.

Exports a module-level Flask `app` for @vercel/python.
"""

from __future__ import annotations

import os
import traceback

# Ensure serverless-safe data location before app/config import.
os.environ.setdefault("VERCEL", "1")

app = None
_startup_error = None

try:
    from webapp import create_app

    # Skip heavy bootstrap on serverless cold start; UI can still load.
    app = create_app(initialize=False)
except Exception:
    _startup_error = traceback.format_exc()

    def _error_app(environ, start_response):
        body = (
            "ModelSentinel failed to start on Vercel.\n\n" + _startup_error
        ).encode("utf-8", errors="replace")
        headers = [
            ("Content-Type", "text/plain; charset=utf-8"),
            ("Content-Length", str(len(body))),
        ]
        start_response("500 Internal Server Error", headers)
        return [body]

    app = _error_app

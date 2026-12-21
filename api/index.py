from webapp import create_app

# Vercel Python runtime looks for a module-level `app` (Flask) entrypoint.
app = create_app()

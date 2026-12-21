from webapp import create_app

# Vercel Python runtime looks for a module-level `app` (Flask) entrypoint.
# Skip heavy bootstrap on serverless cold start; the UI can still load.
app = create_app(initialize=False)

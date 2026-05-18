"""
SpendWise entry point (project root).

Run from this directory:
  python app.py

Or:
  python -m backend.app

MySQL: apply ``backend/database.sql``. Configure ``.env`` (see ``.env.example``).
"""
import os

from backend.app import create_app

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5001"))
    app.run(host="0.0.0.0", port=port, debug=True)

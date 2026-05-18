"""Flask application factory."""
import os
from pathlib import Path

import pymysql
from pymysql import err as pymysql_err
from flask import Flask, flash, jsonify, render_template, request, session
from flask_mail import Mail, Message

from backend.config import Config, PROJECT_ROOT
from backend.utils.env_loader import load_env
from backend.routes.api import api_bp
from backend.routes.web import register_web_routes
from backend.services.auto_expense_service import auto_detect_expenses


def create_app():
    load_env(Path(PROJECT_ROOT))
    static_dir = Path(__file__).resolve().parent / "static"
    template_dir = Path(__file__).resolve().parent / "templates"
    app = Flask(
        __name__,
        static_folder=str(static_dir),
        template_folder=str(template_dir),
    )
    app.config.from_object(Config)

    from flask_cors import CORS

    CORS(
        app,
        resources={r"/api/*": {"origins": "*"}},
        supports_credentials=False,
        allow_headers=["Content-Type", "Authorization"],
    )

    mail = Mail(app)
    google_bp = None
    google = None
    if app.config.get("GOOGLE_OAUTH_CLIENT_ID") and app.config.get("GOOGLE_OAUTH_CLIENT_SECRET"):
        from flask_dance.contrib.google import google as google_oauth
        from flask_dance.contrib.google import make_google_blueprint

        google_bp = make_google_blueprint(
            client_id=app.config["GOOGLE_OAUTH_CLIENT_ID"],
            client_secret=app.config["GOOGLE_OAUTH_CLIENT_SECRET"],
            scope=[
                "openid",
                "https://www.googleapis.com/auth/userinfo.email",
                "https://www.googleapis.com/auth/userinfo.profile",
            ],
            redirect_to="dashboard",
        )
        app.register_blueprint(google_bp, url_prefix="/login")
        google = google_oauth

        @app.before_request
        def _attach_google_session():
            if google and google.authorized and "user_id" not in session:
                _sync_google_user_to_session(app, google)

    register_web_routes(app, mail, google, google_bp)
    app.register_blueprint(api_bp, url_prefix="/api/v1")

    @app.route("/api/session/sms-sync", methods=["POST"])
    def api_session_sms_sync():
        """Browser / web SMS test: uses logged-in session (no JWT)."""
        from flask import jsonify, session as sess

        if "user_id" not in sess:
            return jsonify({"ok": False, "error": "login_required"}), 401
        data = request.get_json(silent=True) or {}
        message = (data.get("message") or "").strip()
        if not message:
            return jsonify({"ok": False, "error": "message required"}), 400
        uid = sess["user_id"]
        conn = pymysql.connect(
            host=app.config["MYSQL_HOST"],
            port=app.config["MYSQL_PORT"],
            user=app.config["MYSQL_USER"],
            password=app.config["MYSQL_PASSWORD"],
            database=app.config["MYSQL_DB"],
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
        )
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO sms_transactions (user_id, raw_message, is_processed) VALUES (%s, %s, 0)",
                    (uid, message),
                )
                conn.commit()
        finally:
            conn.close()

        detected = auto_detect_expenses(uid)
        return jsonify({"ok": True, "detected": detected})

    @app.errorhandler(pymysql_err.OperationalError)
    def handle_mysql_operational_error(e):
        code = e.args[0] if e.args else None
        if code == 1049:
            msg = (
                "Database 'spendwise' does not exist. From the SpendWise folder run: "
                "mysql -u YOURUSER -p < backend/database.sql"
            )
        else:
            msg = (
                "Cannot connect to MySQL. Copy .env.example to .env, set MYSQL_PASSWORD to your "
                "MySQL user password, then run backend/database.sql if you have not yet."
            )
        return _db_unavailable_response(app, msg, google_bp)

    @app.errorhandler(pymysql_err.ProgrammingError)
    def handle_mysql_programming_error(e):
        code = e.args[0] if e.args else None
        if code == 1146:
            msg = (
                "MySQL tables are missing. From the SpendWise folder run: "
                "mysql -u YOURUSER -p < backend/database.sql"
            )
        else:
            msg = f"Database error ({code}): {e.args[1] if len(e.args) > 1 else e}."
        return _db_unavailable_response(app, msg, google_bp)

    return app


# Note: do not instantiate app at import time (WSGI / tests call create_app()).


def _db_unavailable_response(app, msg: str, google_bp):
    flash(msg, "danger")
    if request.path.startswith("/api/") or request.is_json:
        return jsonify({"ok": False, "error": "database_unavailable"}), 503
    if request.endpoint and str(request.endpoint).endswith("register"):
        return render_template("register.html"), 503
    return render_template("login.html", google_enabled=bool(google_bp)), 503


def _sync_google_user_to_session(app, google):
    if not google or not google.authorized:
        return None
    try:
        resp = google.get("/oauth2/v2/userinfo")
        if not resp.ok:
            return None
        info = resp.json()
        email = (info.get("email") or "").strip().lower()
        name = (info.get("name") or email or "User").strip()
        if not email:
            return None
        conn = pymysql.connect(
            host=app.config["MYSQL_HOST"],
            port=app.config["MYSQL_PORT"],
            user=app.config["MYSQL_USER"],
            password=app.config["MYSQL_PASSWORD"],
            database=app.config["MYSQL_DB"],
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
        )
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT user_id FROM users WHERE email = %s", (email,))
                row = cur.fetchone()
                if row:
                    uid = row["user_id"]
                else:
                    cur.execute(
                        "INSERT INTO users (name, email, password, oauth_provider) VALUES (%s, %s, NULL, %s)",
                        (name, email, "google"),
                    )
                    conn.commit()
                    uid = cur.lastrowid
            session["user_id"] = uid
            session["user_name"] = name
            session["user_email"] = email
            return uid
        finally:
            conn.close()
    except Exception:
        return None


if __name__ == "__main__":
    application = create_app()
    port = int(os.environ.get("PORT", "5001"))
    application.run(host="0.0.0.0", port=port, debug=True)

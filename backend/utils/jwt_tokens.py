"""JWT helpers for mobile / API clients."""
import datetime as dt
from functools import wraps

import jwt
from flask import current_app, jsonify, request


def issue_token(user_id: int, email: str, name: str) -> str:
    exp_h = int(current_app.config.get("JWT_EXPIRY_HOURS", 168))
    payload = {
        "sub": str(user_id),
        "email": email,
        "name": name,
        "exp": dt.datetime.utcnow() + dt.timedelta(hours=exp_h),
        "iat": dt.datetime.utcnow(),
    }
    return jwt.encode(payload, current_app.config["SECRET_KEY"], algorithm="HS256")


def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, current_app.config["SECRET_KEY"], algorithms=["HS256"])
    except jwt.PyJWTError:
        return None


def jwt_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return jsonify({"ok": False, "error": "missing_or_invalid_token"}), 401
        token = auth[7:].strip()
        data = decode_token(token)
        if not data or not data.get("sub"):
            return jsonify({"ok": False, "error": "invalid_token"}), 401
        request.jwt_user_id = int(data["sub"])
        request.jwt_email = data.get("email")
        request.jwt_name = data.get("name")
        return f(*args, **kwargs)

    return decorated

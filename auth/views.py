from bson.errors import InvalidId
from flask import Blueprint, jsonify, request, session

from auth.db_handler import AuthDbHandler
from auth.handlers import AuthHandler

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.route("/register/send-code", methods=["POST"])
def send_registration_code():
    response, status_code = AuthHandler.send_email_verification_code(request.get_json() or {})
    return jsonify(response), status_code


@auth_bp.route("/register/verify-code", methods=["POST"])
def verify_registration_code():
    response, status_code = AuthHandler.verify_email_code(request.get_json() or {})
    return jsonify(response), status_code


@auth_bp.route("/register", methods=["POST"])
def register():
    response, status_code = AuthHandler.register_user(request.get_json() or {})
    return jsonify(response), status_code


@auth_bp.route("/login", methods=["POST"])
def login():
    response, status_code = AuthHandler.login_user(request.get_json() or {})
    return jsonify(response), status_code


@auth_bp.route("/me", methods=["GET"])
def current_user():
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({"success": False, "message": "Authentication required."}), 401

    # MongoDB is the source of truth for account existence and authorization.
    # Do not trust a role copied into an old or stale browser session.
    try:
        user = AuthDbHandler().get_user_by_id(user_id)
    except (InvalidId, TypeError, ValueError):
        user = None

    if isinstance(user, list):
        user = user[0] if user else None
    if not isinstance(user, dict):
        db_name = session.get("DB_NAME")
        session.clear()
        if db_name:
            session["DB_NAME"] = db_name
        return jsonify({"success": False, "message": "Your session is no longer valid. Please sign in again."}), 401

    role = str(user.get("role", "customer")).strip().lower() or "customer"
    # Refresh session identity from the database on every /me check.
    session["user_id"] = str(user["_id"])
    session["role"] = role
    session["user_email"] = user.get("email", "")
    session["user_name"] = user.get("name", "")
    session["phone"] = user.get("phone", "")

    return jsonify({
        "success": True,
        "user": {
            "id": str(user["_id"]),
            "name": user.get("name", ""),
            "email": user.get("email", ""),
            "phone": user.get("phone", ""),
            "role": role,
        },
    }), 200


@auth_bp.route("/logout", methods=["POST"])
def logout():
    response, status_code = AuthHandler.logout_user()
    return jsonify(response), status_code

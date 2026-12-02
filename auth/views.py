from flask import Blueprint, request, jsonify, session
from auth.handlers import AuthHandler

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')


@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json() or {}
    response, status_code = AuthHandler.register_user(data)
    return jsonify(response), status_code


@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    response, status_code = AuthHandler.login_user(data)
    return jsonify(response), status_code


@auth_bp.route('/me', methods=['GET'])
def current_user():
    """Return the identity associated with the current Flask session."""
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({"success": False, "message": "Authentication required."}), 401

    return jsonify({
        "success": True,
        "user": {
            "id": user_id,
            "email": session.get("user_email"),
            "phone": session.get("phone"),
            "role": session.get("role", "customer"),
        }
    }), 200


@auth_bp.route('/logout', methods=['POST'])
def logout():
    response, status_code = AuthHandler.logout_user()
    return jsonify(response), status_code

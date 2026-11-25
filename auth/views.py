from http.client import responses

from flask import Blueprint, request, jsonify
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

@auth_bp.route("/logout", methods=['POST'])
def logout():
    response, status_code = AuthHandler.logout_user()
    return jsonify(response), status_code
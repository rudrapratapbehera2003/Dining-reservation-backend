from flask import Blueprint, request, jsonify
from reservations.handlers import ReservationHandler
from flask import session
from auth.db_handler import AuthDbHandler

reservations_bp = Blueprint('reservations', __name__, url_prefix='/api/reservations')

@reservations_bp.route('', methods=['POST'])
def create_reservation():
    data = request.get_json() or {}
    response, status_code = ReservationHandler.create_reservation(data)
    return jsonify(response), status_code


@reservations_bp.route('/user/<user_id>', methods=['GET'])
def get_user_reservations(user_id):
    response, status_code = ReservationHandler.get_user_reservations(user_id)
    return jsonify(response), status_code

@reservations_bp.route('/<res_id>/status', methods=['PATCH'])
def update_status(res_id):
    data = request.get_json() or {}
    status = data.get("status")
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({"success": False, "message": "Unauthorized. Please log in."}), 401

    # 2. Verify admin permissions server-side
    auth_db = AuthDbHandler()
    user = auth_db.get_user_by_id(user_id)
    user_doc = user[0] if isinstance(user, list) and user else (user if isinstance(user, dict) else None)

    if not user_doc or user_doc.get("role") != "admin" or str(user_doc.get("_id")) != session.get("user_id"):
        return jsonify({"success": False, "message": "Forbidden. Admin access required."}), 403

    response, status_code = ReservationHandler.update_status(res_id, status)
    return jsonify(response), status_code

@reservations_bp.route('/admin/all', methods=['GET'])
def admin_get_all_reservations():
    # 1. Verify session authentication
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({"success": False, "message": "Unauthorized. Please log in."}), 401

    # 2. Verify admin permissions server-side
    auth_db = AuthDbHandler()
    user = auth_db.get_user_by_id(user_id)
    user_doc = user[0] if isinstance(user, list) and user else (user if isinstance(user, dict) else None)

    if not user_doc or user_doc.get("role") != "admin" or str(user_doc.get("_id")) != session.get("user_id"):
        return jsonify({"success": False, "message": "Forbidden. Admin access required."}), 403

    # 3. Retrieve reservations with embedded orders via lookup
    response, status_code = ReservationHandler.get_all_reservations_for_admin()
    return jsonify(response), status_code
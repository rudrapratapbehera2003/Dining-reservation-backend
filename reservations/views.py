from flask import Blueprint, request, jsonify, session

from auth.permissions import is_admin_session
from reservations.handlers import ReservationHandler

reservations_bp = Blueprint('reservations', __name__, url_prefix='/api/reservations')


@reservations_bp.route('', methods=['POST'])
def create_reservation():
    response, status_code = ReservationHandler.create_reservation(request.get_json() or {})
    return jsonify(response), status_code


@reservations_bp.route('/user/<user_id>', methods=['GET'])
def get_user_reservations(user_id):
    response, status_code = ReservationHandler.get_user_reservations(user_id)
    return jsonify(response), status_code


@reservations_bp.route('/<res_id>/status', methods=['PATCH'])
def update_status(res_id):
    if not session.get("user_id"):
        return jsonify({"success": False, "message": "Unauthorized. Please log in."}), 401
    if not is_admin_session():
        return jsonify({"success": False, "message": "Forbidden. Admin access required."}), 403
    data = request.get_json() or {}
    response, status_code = ReservationHandler.update_status(res_id, data.get("status"))
    return jsonify(response), status_code


@reservations_bp.route('/admin/all', methods=['GET'])
def admin_get_all_reservations():
    if not session.get("user_id"):
        return jsonify({"success": False, "message": "Unauthorized. Please log in."}), 401
    if not is_admin_session():
        return jsonify({"success": False, "message": "Forbidden. Admin access required."}), 403
    response, status_code = ReservationHandler.get_all_reservations_for_admin()
    return jsonify(response), status_code

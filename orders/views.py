from flask import Blueprint, request, jsonify
from orders.handlers import OrderHandler

orders_bp = Blueprint('orders', __name__, url_prefix='/api/orders')

@orders_bp.route('', methods=['POST'])
def create_order():
    data = request.get_json() or {}
    response, status_code = OrderHandler.create_order(data)
    return jsonify(response), status_code

@orders_bp.route('/reservation/<reservation_id>', methods=['GET'])
def get_reservation_orders(reservation_id):
    response, status_code = OrderHandler.get_reservation_orders(reservation_id)
    return jsonify(response), status_code

@orders_bp.route('/<order_id>/status', methods=['PATCH'])
def update_status(order_id):
    data = request.get_json() or {}
    status = data.get("status")
    response, status_code = OrderHandler.update_status(order_id, status)
    return jsonify(response), status_code
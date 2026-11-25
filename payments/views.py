from flask import Blueprint, request, jsonify
from payments.hanlders import PaymentHandler

payments_bp = Blueprint('payments', __name__, url_prefix='/api/payments')

@payments_bp.route('/callback', methods=['POST'])
def payment_callback():
    data = request.get_json() or {}
    response, status_code = PaymentHandler.verify_and_process_callback(data)
    return jsonify(response), status_code
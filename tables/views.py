from flask import Blueprint, request, jsonify, session
from tables.handlers import TableHandler

tables_bp = Blueprint('tables', __name__, url_prefix='/api/tables')

@tables_bp.route('', methods=['POST'])
def add_table():
    data = request.get_json() or {}
    response, status_code = TableHandler.create_table(data)
    return jsonify(response), status_code

@tables_bp.route('', methods=['GET'])
def list_tables():
    response, status_code = TableHandler.get_tables()
    return jsonify(response), status_code

@tables_bp.route('/<table_id>/status', methods=['PATCH'])
def update_table_status(table_id):
    data = request.get_json() or {}
    response, status_code = TableHandler.update_status(table_id, data)
    return jsonify(response), status_code
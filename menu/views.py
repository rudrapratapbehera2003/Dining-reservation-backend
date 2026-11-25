from flask import Blueprint, request, jsonify
from menu.handlers import MenuHandler

menu_bp = Blueprint('menu', __name__, url_prefix='/api/menu')

@menu_bp.route('', methods=['POST'])
def add_menu_item():
    data = request.get_json() or {}
    response, status_code = MenuHandler.create_item(data)
    return jsonify(response), status_code

@menu_bp.route('', methods=['GET'])
def list_menu_items():
    category = request.args.get("category")
    response, status_code = MenuHandler.get_items(category=category)
    return jsonify(response), status_code

@menu_bp.route('/<item_id>', methods=['PUT'])
def update_menu_item(item_id):
    data = request.get_json() or {}
    response, status_code = MenuHandler.update_item(item_id, data)
    return jsonify(response), status_code

@menu_bp.route('/<item_id>', methods=['DELETE'])
def delete_menu_item(item_id):
    response, status_code = MenuHandler.delete_item(item_id)
    return jsonify(response), status_code
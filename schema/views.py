from flask import Blueprint, request, jsonify, session
from .handler import SchemaHandler

common_schema_blueprint = Blueprint('schema', __name__, url_prefix='/api/schema')

@common_schema_blueprint.route('/create_default_collection_with_schema', methods=["GET"])
def create_default_collection_with_schema():
    result = SchemaHandler(db_name=session.get('DB_NAME')).create_default_collection_with_schema(
        type_=str(request.args.get("type", 'all')))
    return jsonify(result)

@common_schema_blueprint.route('/update_default_collection_with_schema', methods=["GET"])
def update_default_collection_with_schema():
    result = SchemaHandler(db_name=session.get('DB_NAME', "")).run_schema_to_dbs(
        type_=str(request.args.get("type", 'all')))
    return jsonify(result)
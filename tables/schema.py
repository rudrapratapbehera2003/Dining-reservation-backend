from datetime import datetime

def get_table_schema(pymongo=True):
    table_schema = {
        "$jsonSchema": {
            "required": ["table_number", "capacity", "min_capacity", "zone", "status", "design_id"],
            "created_defaults": ["created_at", "updated_at"],
            "updated_defaults": ["updated_at"],
            "properties": {
                "_id": {
                    "bsonType": "objectId",
                    "description": "_id"
                },
                "table_number": {
                    "bsonType": "string",
                    "maxLength": 50,
                    "description": "Unique table identifier or name (e.g., T-101)"
                },
                "zone": {
                    "bsonType": "string",
                    "description": "Restaurant section (e.g., Indoor, Outdoor, Patio, Bar, Rooftop)"
                },
                "capacity": {
                    "bsonType": "int",
                    "description": "Maximum seating capacity for the table"
                },
                "min_capacity": {
                    "bsonType": "int",
                    "description": "Minimum guest count required to seat at this table"
                },
                "shape": {
                    "bsonType": "string",
                    "description": "Table shape for layout rendering (e.g., ROUND, SQUARE, RECTANGLE, BOOTH)"
                },
                "design_id": {
                    "bsonType": "string",
                    "description": "Google Drive reference ID or asset link for table theme/occasion layouts (e.g., family setup, romantic setup)"
                },
                "status": {
                    "bsonType": "string",
                    "description": "Operational status: AVAILABLE, HELD, OCCUPIED, MAINTENANCE"
                },
                "is_active": {
                    "bsonType": "bool",
                    "description": "Whether the table is currently enabled for service"
                },
                "created_at": {
                    "bsonType": "date",
                    "default": {
                        "created": datetime.utcnow()
                    },
                    "description": "created_at"
                },
                "updated_at": {
                    "bsonType": "date",
                    "default": {
                        "created": datetime.utcnow(),
                        "updated": datetime.utcnow()
                    },
                    "description": "updated_at"
                }
            }
        }
    }

    if pymongo:
        keys_to_remove = ['created_defaults', 'default', 'reference_id', 'updated_defaults']

        def get_table_pymongo(schema=table_schema['$jsonSchema']):
            if not schema.get('properties', None):
                for key in schema:
                    if 'properties' in schema[key]:
                        get_table_pymongo(schema[key]['properties'])
                    if 'items' in schema[key]:
                        get_table_pymongo(schema[key]['items'])

                    for remove_key in keys_to_remove:
                        if remove_key in schema[key]:
                            del schema[key][remove_key]
                for remove_key in keys_to_remove:
                    if remove_key in schema:
                        del schema[remove_key]
            else:
                get_table_pymongo(schema.get('properties'))
                for remove_key in keys_to_remove:
                    if remove_key in schema.keys():
                        del schema[remove_key]
                return table_schema

        return get_table_pymongo()
    else:
        return table_schema

def get_table_index():
    index_list = [
        [("table_number", 1), ("uniqueness", 1)],
        [("zone", 1), ("uniqueness", 0)],
        [("status", 1), ("uniqueness", 0)],
        [("design_id", 1), ("uniqueness", 0)]
    ]
    return index_list
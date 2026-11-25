from datetime import datetime

def get_user_schema(pymongo=True):
    user_schema = {
        "$jsonSchema": {
            "required": ["email", "password", "name", "role","phone"],
            "created_defaults": ["created_at"],
            "updated_defaults": ["created_at"],
            "properties": {
                "_id": {
                    "bsonType": "objectId",
                    "description": "_id"
                },
                "email": {
                    "bsonType": "string",
                    "description": "email"
                },
                "password": {
                    "bsonType": "string",
                    "description": "hashed password"
                },
                "phone": {
                    "bsonType": "string",
                    "description": "Mobile number"
                },
                "name": {
                    "bsonType": "string",
                    "maxLength": 100,
                    "description": "name"
                },
                "role": {
                    "bsonType": "string",
                    "description": "role (customer, admin, staff)"
                },
                "created_at": {
                    "bsonType": "date",
                    "default": {
                        "created": datetime.utcnow()
                    },
                    "description": "created_at"
                }
            }
        }
    }

    if pymongo:
        keys_to_remove = ['created_defaults', 'default', 'reference_id', 'updated_defaults']

        def get_user_pymongo(schema=user_schema['$jsonSchema']):
            if not schema.get('properties', None):
                for key in schema:
                    if 'properties' in schema[key]:
                        get_user_pymongo(schema[key]['properties'])
                    if 'items' in schema[key]:
                        get_user_pymongo(schema[key]['items'])

                    for remove_key in keys_to_remove:
                        if remove_key in schema[key]:
                            del schema[key][remove_key]
                for remove_key in keys_to_remove:
                    if remove_key in schema:
                        del schema[remove_key]
            else:
                get_user_pymongo(schema.get('properties'))
                for remove_key in keys_to_remove:
                    if remove_key in schema.keys():
                        del schema[remove_key]
                return user_schema

        return get_user_pymongo()
    else:
        return user_schema

def get_user_index():
    index_list = [[("email", 1), ("uniqueness", 1)]]
    return index_list
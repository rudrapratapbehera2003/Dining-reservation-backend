from datetime import datetime

def get_menu_schema(pymongo=True):
    menu_schema = {
        "$jsonSchema": {
            "required": ["item_name", "category", "price", "is_available"],
            "created_defaults": ["created_at", "updated_at"],
            "updated_defaults": ["updated_at"],
            "properties": {
                "_id": {
                    "bsonType": "objectId",
                    "description": "_id"
                },
                "item_name": {
                    "bsonType": "string",
                    "maxLength": 100,
                    "description": "item_name"
                },
                "category": {
                    "bsonType": "string",
                    "description": "category (e.g., Appetizer, Main Course, Dessert, Beverage)"
                },
                "price": {
                    "bsonType": ["double", "int"],
                    "description": "price"
                },
                "description": {
                    "bsonType": "string",
                    "description": "description"
                },
                "image_url": {
                    "bsonType": "string",
                    "description": "Google Drive image link or cached CDN URL"
                },
                "is_available": {
                    "bsonType": "bool",
                    "description": "is_available"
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

        def get_menu_pymongo(schema=menu_schema['$jsonSchema']):
            if not schema.get('properties', None):
                for key in schema:
                    if 'properties' in schema[key]:
                        get_menu_pymongo(schema[key]['properties'])
                    if 'items' in schema[key]:
                        get_menu_pymongo(schema[key]['items'])

                    for remove_key in keys_to_remove:
                        if remove_key in schema[key]:
                            del schema[key][remove_key]
                for remove_key in keys_to_remove:
                    if remove_key in schema:
                        del schema[remove_key]
            else:
                get_menu_pymongo(schema.get('properties'))
                for remove_key in keys_to_remove:
                    if remove_key in schema.keys():
                        del schema[remove_key]
                return menu_schema

        return get_menu_pymongo()
    else:
        return menu_schema

def get_menu_index():
    index_list = [[("item_name", 1), ("uniqueness", 0)], [("category", 1), ("uniqueness", 0)]]
    return index_list
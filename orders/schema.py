from datetime import datetime

def get_order_schema(pymongo=True):
    order_schema = {
        "$jsonSchema": {
            "required": ["reservation_id", "user_id", "items", "total_amount", "status"],
            "created_defaults": ["created_at", "updated_at"],
            "updated_defaults": ["updated_at"],
            "properties": {
                "_id": {
                    "bsonType": "objectId",
                    "description": "_id"
                },
                "reservation_id": {
                    "bsonType": "string",
                    "description": "Associated reservation ID"
                },
                "user_id": {
                    "bsonType": "string",
                    "description": "Customer user ID placing the order"
                },
                "items": {
                    "bsonType": "array",
                    "description": "List of ordered items with menu item ID, quantity, and price",
                    "items": {
                        "bsonType": "object",
                        "required": ["item_id", "quantity", "price"],
                        "properties": {
                            "item_id": {"bsonType": "string"},
                            "quantity": {"bsonType": "int"},
                            "price": {"bsonType": ["double", "int"]}
                        }
                    }
                },
                "total_amount": {
                    "bsonType": ["double", "int"],
                    "description": "Total price of the order"
                },
                "status": {
                    "bsonType": "string",
                    "description": "Order status: PENDING, PREPARING, SERVED, COMPLETED, CANCELLED"
                },
                "created_at": {
                    "bsonType": "date",
                    "default": {"created": datetime.utcnow()},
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

        def get_order_pymongo(schema=order_schema['$jsonSchema']):
            if not schema.get('properties', None):
                for key in schema:
                    if 'properties' in schema[key]:
                        get_order_pymongo(schema[key]['properties'])
                    if 'items' in schema[key]:
                        get_order_pymongo(schema[key]['items'])

                    for remove_key in keys_to_remove:
                        if remove_key in schema[key]:
                            del schema[key][remove_key]
                for remove_key in keys_to_remove:
                    if remove_key in schema:
                        del schema[remove_key]
            else:
                get_order_pymongo(schema.get('properties'))
                for remove_key in keys_to_remove:
                    if remove_key in schema.keys():
                        del schema[remove_key]
                return order_schema

        return get_order_pymongo()
    else:
        return order_schema

def get_order_index():
    index_list = [
        [("reservation_id", 1), ("uniqueness", 0)],
        [("user_id", 1), ("uniqueness", 0)],
        [("status", 1), ("uniqueness", 0)]
    ]
    return index_list
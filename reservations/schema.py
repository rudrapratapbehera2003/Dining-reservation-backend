from datetime import datetime

def get_reservation_schema(pymongo=True):
    reservation_schema = {
        "$jsonSchema": {
            "required": ["user_id", "table_id", "guest_count", "reservation_time", "status"],
            "created_defaults": ["created_at", "updated_at"],
            "updated_defaults": ["updated_at"],
            "properties": {
                "_id": {
                    "bsonType": "objectId",
                    "description": "_id"
                },
                "user_id": {
                    "bsonType": "string",
                    "description": "User ID of the customer who booked"
                },
                "user_phone": {
                    "bsonType": "string",
                    "description": "User Mobile Number"
                },
                "table_id": {
                    "bsonType": "string",
                    "description": "Table ID reserved for the booking"
                },
                "guest_count": {
                    "bsonType": "int",
                    "description": "Number of guests attending"
                },
                "reservation_time": {
                    "bsonType": "date",
                    "description": "Start timestamp of the reservation"
                },
                "duration_minutes": {
                    "bsonType": "int",
                    "description": "Duration of the dining slot in minutes (default 90 mins)"
                },
                "special_request": {
                    "bsonType": "string",
                    "description": "Customer special requests or occasion notes"
                },
                "status": {
                    "bsonType": "string",
                    "description": "Reservation state: PENDING, CONFIRMED, SEATED, COMPLETED, CANCELLED"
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

        def get_reservation_pymongo(schema=reservation_schema['$jsonSchema']):
            if not schema.get('properties', None):
                for key in schema:
                    if 'properties' in schema[key]:
                        get_reservation_pymongo(schema[key]['properties'])
                    if 'items' in schema[key]:
                        get_reservation_pymongo(schema[key]['items'])

                    for remove_key in keys_to_remove:
                        if remove_key in schema[key]:
                            del schema[key][remove_key]
                for remove_key in keys_to_remove:
                    if remove_key in schema:
                        del schema[remove_key]
            else:
                get_reservation_pymongo(schema.get('properties'))
                for remove_key in keys_to_remove:
                    if remove_key in schema.keys():
                        del schema[remove_key]
                return reservation_schema

        return get_reservation_pymongo()
    else:
        return reservation_schema

def get_reservation_index():
    index_list = [
        [("table_id", 1), ("reservation_time", 1), ("uniqueness", 0)],
        [("user_id", 1), ("uniqueness", 0)],
        [("status", 1), ("uniqueness", 0)]
    ]
    return index_list
from flask import current_app, session
from db import get_pymongo_db
from datetime import datetime, timedelta
from bson.objectid import ObjectId
from zoneinfo import ZoneInfo


class ReservationDbHandler:
    def __init__(self):
        self.db = get_pymongo_db()

    def _get_db_name(self):
        return session.get("DB_NAME", current_app.config.get("DEFAULT_DB_NAME", "dining_reservation_db"))

    def _get_col_name(self):
        return current_app.config.get('MONGO_COL_RESERVATIONS', 'reservations')

    def insert_reservation(self, res_data):
        res_data["created_at"] = datetime.utcnow()
        res_data["updated_at"] = datetime.utcnow()
        result = self.db.insert_doc(res_data, self._get_db_name(), self._get_col_name())
        return str(result.inserted_id)

    def check_table_conflict(self, table_id, start_time, duration_minutes=90):
        IST = ZoneInfo("Asia/Kolkata")
        if isinstance(start_time, datetime):
            start_time = start_time.replace(tzinfo=IST) if start_time.tzinfo is None else start_time.astimezone(IST)

        end_time = start_time + timedelta(minutes=duration_minutes)
        query = {
            "table_id": str(table_id),
            "status": {"$in": ["PENDING", "CONFIRMED", "SEATED"]},
            "reservation_time": {
                "$lt": end_time,
                "$gte": start_time - timedelta(minutes=duration_minutes)
            }
        }
        conflicts = self.db.filter_docs(self._get_db_name(), self._get_col_name(), query)
        return len(conflicts) > 0

    def get_reservations(self, filter_query=None):
        filter_query = filter_query or {}
        return self.db.filter_docs(self._get_db_name(), self._get_col_name(), filter_query)

    def get_reservation_by_id(self, res_id):
        try:
            obj_id = ObjectId(res_id)
        except Exception:
            return None
        return self.db.filter_one_doc(self._get_db_name(), self._get_col_name(), {"_id": obj_id})

    def update_reservation_status(self, res_id, status):
        try:
            obj_id = ObjectId(res_id)
        except Exception:
            return 0
        result = self.db.update_one_doc(
            {"_id": obj_id},
            {"$set": {"status": status, "updated_at": datetime.utcnow()}},
            self._get_db_name(),
            self._get_col_name()
        )
        return result.modified_count

    def get_all_reservations_with_orders(self):
        db_name = self._get_db_name()
        res_col = self._get_col_name()
        order_col = current_app.config.get('MONGO_COL_ORDERS', 'orders')

        pipeline = [
            {
                "$lookup": {
                    "from": order_col,
                    "let": {"res_id_str": {"$toString": "$_id"}, "res_id_obj": "$_id"},
                    "pipeline": [
                        {
                            "$match": {
                                "$expr": {
                                    "$or": [
                                        {"$eq": ["$reservation_id", "$$res_id_str"]},
                                        {"$eq": ["$reservation_id", "$$res_id_obj"]}
                                    ]
                                }
                            }
                        }
                    ],
                    "as": "orders"
                }
            },
            {
                "$sort": {"created_at": -1}
            }
        ]

        db_instance = self.db.get_db(db_name)
        return list(db_instance[res_col].aggregate(pipeline))
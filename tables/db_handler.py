from flask import current_app, session
from db import get_pymongo_db
from datetime import datetime
from bson.objectid import ObjectId

class TableDbHandler:
    def __init__(self):
        self.db = get_pymongo_db()

    def _get_db_name(self):
        return session.get("DB_NAME", current_app.config.get("DEFAULT_DB_NAME", "dining_reservation_db"))

    def _get_col_name(self):
        return current_app.config['MONGO_COL_TABLES']

    def insert_table(self, table_data):
        table_data["created_at"] = datetime.utcnow()
        table_data["status"] = table_data.get("status", "AVAILABLE")
        result = self.db.insert_doc(table_data, self._get_db_name(), self._get_col_name())
        return str(result.inserted_id)

    def get_all_tables(self, filter_query=None):
        filter_query = filter_query or {}
        return self.db.filter_docs(self._get_db_name(), self._get_col_name(), filter_query)

    def get_table_by_id(self, table_id):
        try:
            obj_id = ObjectId(table_id)
        except Exception:
            return None
        return self.db.filter_one_doc(self._get_db_name(), self._get_col_name(), {"_id": obj_id})

    def update_table_status(self, table_id, status):
        try:
            obj_id = ObjectId(table_id)
        except Exception:
            return 0
        result = self.db.update_one_doc(
            {"_id": obj_id},
            {"$set": {"status": status, "updated_at": datetime.utcnow()}},
            self._get_db_name(),
            self._get_col_name()
        )
        return result.modified_count
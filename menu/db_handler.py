from flask import current_app, session
from db import get_pymongo_db
from datetime import datetime
from bson.objectid import ObjectId

class MenuDbHandler:
    def __init__(self):
        self.db = get_pymongo_db()

    def _get_db_name(self):
        return session.get("DB_NAME", current_app.config.get("DEFAULT_DB_NAME", "dining_reservation_db"))

    def _get_col_name(self):
        return current_app.config['MONGO_COL_MENU']

    def insert_menu_item(self, item_data):
        item_data["created_at"] = datetime.utcnow()
        item_data["updated_at"] = datetime.utcnow()
        result = self.db.insert_doc(item_data, self._get_db_name(), self._get_col_name())
        return str(result.inserted_id)

    def get_all_menu_items(self, filter_query=None):
        filter_query = filter_query or {}
        return self.db.filter_docs(self._get_db_name(), self._get_col_name(), filter_query)

    def get_menu_item_by_id(self, item_id):
        try:
            obj_id = ObjectId(item_id)
        except Exception:
            return None
        return self.db.filter_one_doc(self._get_db_name(), self._get_col_name(), {"_id": obj_id})

    def update_menu_item(self, item_id, update_data):
        try:
            obj_id = ObjectId(item_id)
        except Exception:
            return 0
        update_data["updated_at"] = datetime.utcnow()
        result = self.db.update_one_doc(
            {"_id": obj_id},
            {"$set": update_data},
            self._get_db_name(),
            self._get_col_name()
        )
        return result.modified_count

    def delete_menu_item(self, item_id):
        try:
            obj_id = ObjectId(item_id)
        except Exception:
            return 0
        db = self.db.get_client().get_database(self._get_db_name())
        result = db[self._get_col_name()].delete_one({"_id": obj_id})
        return result.deleted_count
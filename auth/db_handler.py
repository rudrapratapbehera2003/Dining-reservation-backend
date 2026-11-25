from flask import current_app, session
from db import get_pymongo_db
from datetime import datetime
from bson.objectid import ObjectId

class AuthDbHandler:
    def __init__(self):
        self.db = get_pymongo_db()


    def _get_db_name(self):
        return session.get("DB_NAME", current_app.config.get("DEFAULT_DB_NAME", "dining_reservation_db"))

    def get_user_by_email(self, email):
        col_name = current_app.config['MONGO_COL_USERS']
        return self.db.filter_one_doc(self._get_db_name(), col_name, {"email": email})

    def get_user_by_id(self, user_id):
        col_name = current_app.config['MONGO_COL_USERS']
        return self.db.filter_docs(self._get_db_name(), col_name, {"_id":ObjectId(user_id)})

    def create_user(self, user_data):
        col_name = current_app.config['MONGO_COL_USERS']
        user_data["created_at"] = datetime.utcnow()
        result = self.db.insert_doc(user_data, self._get_db_name(), col_name)
        return str(result.inserted_id)
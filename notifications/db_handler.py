from datetime import datetime
from flask import current_app, has_request_context, session
from db import get_pymongo_db


class NotificationDbHandler:
    def __init__(self):
        self.db = get_pymongo_db()

    def _get_db_name(self):
        if has_request_context():
            return session.get("DB_NAME", current_app.config.get("DEFAULT_DB_NAME", "dining_reservation_db"))
        return current_app.config.get("DEFAULT_DB_NAME", "dining_reservation_db")

    def _get_col_name(self):
        return current_app.config.get("MONGO_COL_NOTIFICATIONS", "dining_notifications")

    def log_dispatch(self, recipient_email, template_name, subject, status, payload_context, error=None):
        """
        Dynamically logs notification attempts with any arbitrary payload context
        without enforcing rigid field constraints.
        """
        log_doc = {
            "recipient_email": recipient_email,
            "template_name": template_name,
            "subject": subject,
            "status": status,  # "SENT" or "FAILED"
            "context_data": payload_context,  # Accepts any module-specific dictionary safely
            "error_message": error,
            "created_at": datetime.utcnow()
        }
        try:
            self.db.insert_doc(log_doc, self._get_db_name(), self._get_col_name())
        except Exception as e:
            print(f"[LOGGING WARNING] Failed to write notification log: {e}")
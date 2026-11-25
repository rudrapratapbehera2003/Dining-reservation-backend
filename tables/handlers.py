from tables.db_handler import TableDbHandler
from utils.gdrive_helper import GoogleDriveHelper
from flask import  session

class TableHandler:
    @staticmethod
    def validate_payload(data, is_status_update=False):
        errors = {}
        if is_status_update:
            valid_statuses = ["AVAILABLE", "HELD", "OCCUPIED", "MAINTENANCE"]
            status = data.get("status")
            if not status or status not in valid_statuses:
                errors["status"] = f"Status must be one of {valid_statuses}."
        else:
            if not data.get("table_number"):
                errors["table_number"] = "Table number is required."
            if not data.get("zone"):
                errors["zone"] = "Zone/section is required."
            if not data.get("design_id"):
                errors["design_id"] = "Design ID or layout reference from Drive is required."
            if data.get("capacity") is None or not isinstance(data.get("capacity"), int) or data.get("capacity") <= 0:
                errors["capacity"] = "Valid maximum seating capacity is required."
            if data.get("min_capacity") is None or not isinstance(data.get("min_capacity"), int) or data.get("min_capacity") < 1:
                errors["min_capacity"] = "Valid minimum capacity is required."
        return errors

    @staticmethod
    def create_table(data):
        errors = TableHandler.validate_payload(data, is_status_update=False)
        if errors:
            return {"success": False, "errors": errors}, 400

        if "user_id" not in session:
            return {"success": False, "message": "Unauthorized. Please log in."}, 401

        user_role = session.get("role", "customer")
        if user_role != "admin":
            return {"success": False, "message": "Forbidden. Only admins can create tables."}, 403

        db_handler = TableDbHandler()
        existing = db_handler.get_all_tables({"table_number": data["table_number"]})
        if existing:
            return {"success": False, "message": "Table number already exists."}, 409

        # Normalize Google Drive design link/ID using our helper utility and LRU cache
        normalized_design_id = GoogleDriveHelper.normalize_gdrive_url(data["design_id"])

        table_doc = {
            "table_number": data["table_number"],
            "zone": data["zone"],
            "capacity": int(data["capacity"]),
            "min_capacity": int(data.get("min_capacity", 1)),
            "shape": data.get("shape", "RECTANGLE"),
            "design_id": normalized_design_id,
            "status": "AVAILABLE",
            "is_active": data.get("is_active", True)
        }

        table_id = db_handler.insert_table(table_doc)
        return {"success": True, "message": "Table created successfully.", "table_id": table_id}, 201

    @staticmethod
    def get_tables():
        db_handler = TableDbHandler()
        tables = db_handler.get_all_tables()
        for t in tables:
            t["_id"] = str(t["_id"])
        return {"success": True, "tables": tables}, 200

    @staticmethod
    def update_status(table_id, data):
        errors = TableHandler.validate_payload(data, is_status_update=True)
        if errors:
            return {"success": False, "errors": errors}, 400

        db_handler = TableDbHandler()
        table = db_handler.get_table_by_id(table_id)
        if not table:
            return {"success": False, "message": "Table not found."}, 404

        modified = db_handler.update_table_status(table_id, data["status"])
        if modified > 0 or table["status"] == data["status"]:
            return {"success": True, "message": "Table status updated successfully."}, 200
        return {"success": False, "message": "Failed to update table status."}, 500
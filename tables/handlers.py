from flask import session
from tables.db_handler import TableDbHandler
from utils.gdrive_helper import GoogleDriveHelper


class TableHandler:
    @staticmethod
    def validate_payload(data, is_status_update=False):
        errors = {}
        if is_status_update:
            valid_statuses = ["AVAILABLE", "HELD", "OCCUPIED", "MAINTENANCE"]
            status = data.get("status")
            if status not in valid_statuses:
                errors["status"] = f"Status must be one of {valid_statuses}."
        else:
            if not isinstance(data.get("table_number"), str) or not data["table_number"].strip():
                errors["table_number"] = "Table number is required."
            if not isinstance(data.get("zone"), str) or not data["zone"].strip():
                errors["zone"] = "Zone/section is required."
            image_url = data.get("design_id") or data.get("image_url") or ""
            if image_url and not isinstance(image_url, str):
                errors["design_id"] = "Table image URL must be text."
            for field in ("capacity", "min_capacity"):
                value = data.get(field, 1)
                if isinstance(value, bool) or not str(value).isdigit() or int(value) < 1:
                    errors[field] = "Capacity must be a positive whole number."
        return errors

    @staticmethod
    def _require_admin():
        if not session.get("user_id"):
            return {"success": False, "message": "Unauthorized. Please log in."}, 401
        if session.get("role") != "admin":
            return {"success": False, "message": "Forbidden. Admin access required."}, 403
        return None

    @staticmethod
    def create_table(data):
        denied = TableHandler._require_admin()
        if denied:
            return denied
        errors = TableHandler.validate_payload(data)
        if errors:
            return {"success": False, "errors": errors}, 400

        table_number = data["table_number"].strip()
        db_handler = TableDbHandler()
        if db_handler.get_all_tables({"table_number": table_number}):
            return {"success": False, "message": "Table number already exists."}, 409

        raw_image = data.get("design_id") or data.get("image_url") or ""
        normalized_image = GoogleDriveHelper.normalize_gdrive_url(raw_image)
        table_doc = {
            "table_number": table_number,
            "zone": data["zone"].strip(),
            "capacity": int(data.get("capacity", 1)),
            "min_capacity": int(data.get("min_capacity", 1)),
            "shape": data.get("shape", "RECTANGLE"),
            "design_id": normalized_image,
            "image_url": normalized_image,
            "status": "AVAILABLE",
            "is_active": bool(data.get("is_active", True)),
        }
        table_id = db_handler.insert_table(table_doc)
        return {"success": True, "message": "Table created successfully.", "table_id": table_id}, 201

    @staticmethod
    def get_tables():
        tables = TableDbHandler().get_all_tables()
        for table in tables:
            table["_id"] = str(table["_id"])
            image = table.get("image_url") or table.get("design_id") or ""
            table["image_url"] = GoogleDriveHelper.normalize_gdrive_url(image)
            table["design_id"] = table["image_url"]
        return {"success": True, "tables": tables}, 200

    @staticmethod
    def update_status(table_id, data):
        denied = TableHandler._require_admin()
        if denied:
            return denied
        errors = TableHandler.validate_payload(data, is_status_update=True)
        if errors:
            return {"success": False, "errors": errors}, 400
        db_handler = TableDbHandler()
        table = db_handler.get_table_by_id(table_id)
        if not table:
            return {"success": False, "message": "Table not found."}, 404
        modified = db_handler.update_table_status(table_id, data["status"])
        if modified > 0 or table.get("status") == data["status"]:
            return {"success": True, "message": "Table status updated successfully."}, 200
        return {"success": False, "message": "Failed to update table status."}, 500

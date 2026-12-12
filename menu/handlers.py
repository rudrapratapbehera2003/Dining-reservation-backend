from auth.permissions import is_admin_session
from menu.db_handler import MenuDbHandler
from utils.gdrive_helper import GoogleDriveHelper


class MenuHandler:
    @staticmethod
    def validate_payload(data):
        errors = {}
        if not data.get("item_name"):
            errors["item_name"] = "Item name is required."
        if not data.get("category"):
            errors["category"] = "Category is required."
        if data.get("price") is None or not isinstance(data.get("price"), (int, float)) or data.get("price") < 0:
            errors["price"] = "Valid positive price is required."
        return errors

    @classmethod
    def create_item(cls, data):
        if not is_admin_session():
            return {"success": False, "message": "Admin access required."}, 403
        errors = cls.validate_payload(data)
        if errors:
            return {"success": False, "errors": errors}, 400

        raw_image_url = data.get("image_url", "")
        item_data = {
            "item_name": data["item_name"],
            "category": data["category"],
            "price": float(data["price"]),
            "description": data.get("description", ""),
            "image_url": GoogleDriveHelper.normalize_gdrive_url(raw_image_url),
            "is_available": data.get("is_available", True),
        }
        item_id = MenuDbHandler().insert_menu_item(item_data)
        return {"success": True, "message": "Menu item created successfully.", "item_id": item_id}, 201

    @classmethod
    def get_items(cls, category=None):
        query = {"category": category} if category else {}
        items = MenuDbHandler().get_all_menu_items(query)
        for item in items:
            item["_id"] = str(item["_id"])
            item["image_url"] = GoogleDriveHelper.normalize_gdrive_url(item.get("image_url", ""))
        return {"success": True, "menu_items": items}, 200

    @classmethod
    def update_item(cls, item_id, data):
        if not is_admin_session():
            return {"success": False, "message": "Admin access required."}, 403
        db_handler = MenuDbHandler()
        item = db_handler.get_menu_item_by_id(item_id)
        if not item:
            return {"success": False, "message": "Menu item not found."}, 404

        update_fields = {}
        for field in ("item_name", "category", "description"):
            if field in data:
                update_fields[field] = data[field]
        if "price" in data:
            try:
                price = float(data["price"])
                if price < 0:
                    raise ValueError
                update_fields["price"] = price
            except (TypeError, ValueError):
                return {"success": False, "message": "Price must be a non-negative number."}, 400
        if "image_url" in data:
            update_fields["image_url"] = GoogleDriveHelper.normalize_gdrive_url(data["image_url"])
        if "is_available" in data:
            update_fields["is_available"] = bool(data["is_available"])

        if not update_fields:
            return {"success": False, "message": "No editable fields were provided."}, 400
        modified = db_handler.update_menu_item(item_id, update_fields)
        if modified > 0:
            return {"success": True, "message": "Menu item updated successfully."}, 200
        return {"success": True, "message": "Menu item is already up to date."}, 200

    @classmethod
    def delete_item(cls, item_id):
        if not is_admin_session():
            return {"success": False, "message": "Admin access required."}, 403
        deleted = MenuDbHandler().delete_menu_item(item_id)
        if deleted > 0:
            return {"success": True, "message": "Menu item deleted successfully."}, 200
        return {"success": False, "message": "Menu item not found."}, 404

from flask import session
from reservations.db_handler import ReservationDbHandler
from tables.db_handler import TableDbHandler
from notifications.email_helper import NotificationEngine
from auth.db_handler import AuthDbHandler
from menu.db_handler import MenuDbHandler
from utils.gdrive_helper import GoogleDriveHelper
from zoneinfo import ZoneInfo
from datetime import datetime, timezone

IST = ZoneInfo("Asia/Kolkata")


def _parse_iso_to_ist(value: str) -> datetime:
    dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    return dt.replace(tzinfo=IST) if dt.tzinfo is None else dt.astimezone(IST)


def _serialize_dt_ist(value):
    if isinstance(value, datetime):
        aware = value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value
        return aware.astimezone(IST).isoformat()
    return value


class ReservationHandler:
    @staticmethod
    def validate_payload(data):
        errors = {}
        if not data.get("user_id"):
            errors["user_id"] = "User ID is required."
        if not data.get("table_id"):
            errors["table_id"] = "Table ID is required."
        if not data.get("guest_count") or not isinstance(data.get("guest_count"), int) or data["guest_count"] <= 0:
            errors["guest_count"] = "Valid guest count is required."
        if not data.get("reservation_time"):
            errors["reservation_time"] = "Reservation date/time is required."
        else:
            try:
                res_dt = _parse_iso_to_ist(data["reservation_time"])
                if res_dt < datetime.now(IST):
                    errors["reservation_time"] = "Reservation time must be in the future."
            except (ValueError, AttributeError):
                errors["reservation_time"] = "Invalid ISO date/time format."
        return errors

    @classmethod
    def create_reservation(cls, data):
        errors = cls.validate_payload(data)
        if errors:
            return {"success": False, "errors": errors}, 400
        user = AuthDbHandler().get_user_by_id(data.get("user_id"))
        if isinstance(user, list):
            user = user[0] if user else None
        if not user:
            return {"success": False, "errors": {"unauthorized": "Please login!"}}, 401
        if session.get("user_id") != data.get("user_id"):
            return {"success": False, "errors": {"unauthorized": "Please login with right credentials."}}, 401

        res_time = _parse_iso_to_ist(data["reservation_time"])
        table_db = TableDbHandler()
        table = table_db.get_table_by_id(data["table_id"])
        mobile_no = user.get("phone") or session.get("phone")
        user_email = user.get("email") or session.get("user_email")

        if not table:
            return {"success": False, "message": "Selected table does not exist."}, 404
        if not table.get("is_active", True):
            return {"success": False, "message": "Selected table is inactive."}, 400
        res_db = ReservationDbHandler()
        duration = data.get("duration_minutes", 90)
        if res_db.check_table_conflict(data["table_id"], res_time, duration):
            return {"success": False, "message": "Table is already reserved for the requested time slot."}, 409

        res_doc = {
            "user_id": data["user_id"],
            "user_phone": mobile_no,
            "table_id": data["table_id"],
            "guest_count": data["guest_count"],
            "reservation_time": res_time,
            "duration_minutes": duration,
            "special_request": data.get("special_request", ""),
            "status": "PENDING"
        }
        res_id = res_db.insert_reservation(res_doc)

        if user_email:
            table_image = GoogleDriveHelper.normalize_gdrive_url(
                table.get("image_url") or table.get("design_id") or ""
            )
            notification_context = {
                "user_name": user.get("name", "Valued Guest"),
                "user_email": user_email,
                "user_phone": mobile_no or "",
                "reservation_id": res_id,
                "reservation_time": res_time.strftime("%B %d, %Y at %I:%M %p IST"),
                "guest_count": data["guest_count"],
                "table_number": table.get("table_number", "Assigned at arrival"),
                "table_zone": table.get("zone", ""),
                "table_capacity": table.get("capacity", ""),
                "table_shape": table.get("shape", ""),
                "table_image_url": table_image,
                "reservation_status": "PENDING - awaiting restaurant confirmation",
                "special_request": data.get("special_request", ""),
                "duration_minutes": duration,
            }
            NotificationEngine.send_async(
                recipient_email=user_email,
                subject="Reservation received | DineReserve",
                template_name="reservation_confirmation.html",
                context=notification_context,
            )
        return {"success": True, "message": "Reservation created successfully.", "reservation_id": res_id}, 201

    @classmethod
    def get_user_reservations(cls, user_id):
        if session.get("user_id") != user_id:
            return {"success": False, "message": "You can only view your own reservations."}, 403
        reservations = ReservationDbHandler().get_reservations({"user_id": user_id})
        table_db = TableDbHandler()
        for r in reservations:
            table = table_db.get_table_by_id(str(r.get("table_id", ""))) if r.get("table_id") else None
            r["_id"] = str(r["_id"])
            r["table_id"] = str(r.get("table_id", ""))
            r["reservation_time"] = _serialize_dt_ist(r.get("reservation_time"))
            r["created_at"] = _serialize_dt_ist(r.get("created_at"))
            image = GoogleDriveHelper.normalize_gdrive_url((table or {}).get("image_url") or (table or {}).get("design_id", ""))
            r["table_number"] = (table or {}).get("table_number", "—")
            r["table_image_url"] = image
            r["table"] = {"table_number": r["table_number"], "zone": (table or {}).get("zone", ""), "image_url": image, "design_id": image}
        return {"success": True, "reservations": reservations}, 200

    @classmethod
    def update_status(cls, res_id, status):
        valid_statuses = ["PENDING", "CONFIRMED", "SEATED", "COMPLETED", "CANCELLED"]
        if status not in valid_statuses:
            return {"success": False, "message": f"Status must be one of {valid_statuses}."}, 400
        res_db = ReservationDbHandler()
        reservation = res_db.get_reservation_by_id(res_id)
        if not reservation:
            return {"success": False, "message": "Reservation not found."}, 404
        modified = res_db.update_reservation_status(res_id, status)
        if modified > 0 or reservation["status"] == status:
            return {"success": True, "message": "Reservation status updated successfully."}, 200
        return {"success": False, "message": "Failed to update reservation status."}, 500

    @classmethod
    def get_all_reservations_for_admin(cls):
        reservations = ReservationDbHandler().get_all_reservations_with_orders()
        auth_db = AuthDbHandler()
        table_db = TableDbHandler()
        menu_db = MenuDbHandler()

        for r in reservations:
            user_id = str(r.get("user_id", ""))
            user = auth_db.get_user_by_id(user_id) if user_id else None
            if isinstance(user, list):
                user = user[0] if user else None
            table = table_db.get_table_by_id(str(r.get("table_id", ""))) if r.get("table_id") else None

            r["_id"] = str(r["_id"])
            r["user_id"] = user_id
            r["table_id"] = str(r.get("table_id", ""))
            r["reservation_time"] = _serialize_dt_ist(r.get("reservation_time"))
            r["created_at"] = _serialize_dt_ist(r.get("created_at"))
            r["customer"] = {
                "name": (user or {}).get("name") or "Customer",
                "phone": (user or {}).get("phone") or r.get("user_phone") or "",
                "email": (user or {}).get("email") or ""
            }
            r["user_name"] = r["customer"]["name"]
            r["user_phone"] = r["customer"]["phone"]
            r["user_email"] = r["customer"]["email"]
            r["table_number"] = (table or {}).get("table_number", "—")
            r["table_design_url"] = GoogleDriveHelper.normalize_gdrive_url((table or {}).get("image_url") or (table or {}).get("design_id", ""))
            r["table"] = {
                "table_number": r["table_number"],
                "zone": (table or {}).get("zone", ""),
                "design_id": r["table_design_url"],
                "image_url": r["table_design_url"]
            }

            for order in r.get("orders", []):
                order["_id"] = str(order["_id"])
                order["created_at"] = _serialize_dt_ist(order.get("created_at"))
                order["reservation_id"] = r["_id"]
                order["user_id"] = user_id
                order["customer"] = r["customer"]
                order["table_number"] = r["table_number"]
                for item in order.get("items", []):
                    item_id = str(item.get("item_id", ""))
                    menu_item = menu_db.get_menu_item_by_id(item_id) if item_id else None
                    if menu_item:
                        item["name"] = item.get("name") or menu_item.get("item_name") or "Menu item"
                        item["image_url"] = GoogleDriveHelper.normalize_gdrive_url(item.get("image_url") or menu_item.get("image_url", ""))
                    else:
                        item["name"] = item.get("name") or "Menu item"
                        item["image_url"] = GoogleDriveHelper.normalize_gdrive_url(item.get("image_url", ""))
        return {"success": True, "reservations": reservations}, 200

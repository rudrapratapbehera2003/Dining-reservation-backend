from flask import session
from orders.db_handler import OrderDbHandler
from reservations.db_handler import ReservationDbHandler
from notifications.email_helper import NotificationEngine
from menu.db_handler import MenuDbHandler
from utils.gdrive_helper import GoogleDriveHelper
from zoneinfo import ZoneInfo
from datetime import datetime


class OrderHandler:
    @staticmethod
    def validate_payload(data):
        errors = {}
        if not data.get("reservation_id"):
            errors["reservation_id"] = "Reservation ID is required."
        if not data.get("user_id"):
            errors["user_id"] = "User ID is required."
        items = data.get("items")
        if not items or not isinstance(items, list) or len(items) == 0:
            errors["items"] = "Order items list cannot be empty."
        else:
            for item in items:
                if not isinstance(item, dict) or not item.get("item_id") or not item.get("quantity") or item["quantity"] <= 0:
                    errors["items"] = "Each item must have a valid item_id and positive quantity."
        return errors

    @classmethod
    def create_order(cls, data):
        errors = cls.validate_payload(data)
        if errors:
            return {"success": False, "errors": errors}, 400

        reservation = ReservationDbHandler().get_reservation_by_id(data["reservation_id"])
        if not reservation:
            return {"success": False, "message": "Associated reservation not found."}, 404
        if reservation.get("user_id") != data.get("user_id") or data.get("user_id") != session.get("user_id"):
            return {"success": False, "message": "Please login with right credentials to place order."}, 403
        if reservation.get("status") in ("COMPLETED", "CANCELLED"):
            return {"success": False, "message": "Cannot place an order because the reservation is already completed or cancelled."}, 400

        res_time = reservation.get("reservation_time")
        if not isinstance(res_time, datetime):
            return {"success": False, "message": "Reservation time is missing or invalid."}, 400
        menu_db = MenuDbHandler()
        seen_item_ids = set()
        total_amount = 0.0
        validated_items = []
        for item in data["items"]:
            item_id = str(item.get("item_id", ""))
            if not item_id:
                return {"success": False, "message": "Each order item must include an item_id."}, 400
            if item_id in seen_item_ids:
                return {"success": False, "message": f"Duplicate item_id '{item_id}' is not allowed. Combine quantities instead."}, 400
            seen_item_ids.add(item_id)
            try:
                qty = int(item["quantity"])
            except (KeyError, TypeError, ValueError):
                return {"success": False, "message": f"Invalid quantity for item '{item_id}'."}, 400
            if qty <= 0:
                return {"success": False, "message": f"Quantity must be greater than 0 for item '{item_id}'."}, 400

            menu_item = menu_db.get_menu_item_by_id(item_id)
            if not menu_item:
                return {"success": False, "message": f"Menu item '{item_id}' not found."}, 404
            item_name = menu_item.get("item_name") or menu_item.get("name") or "Menu item"
            if menu_item.get("is_available") is False or menu_item.get("is_active") is False:
                return {"success": False, "message": f"Menu item '{item_name}' is currently unavailable."}, 400

            db_price = float(menu_item["price"])
            total_amount += db_price * qty
            validated_items.append({
                "item_id": item_id,
                "name": item_name,
                "image_url": menu_item.get("image_url", ""),
                "quantity": qty,
                "price": db_price
            })

        user_email = data.get("user_email") or session.get("user_email")
        order_doc = {
            "reservation_id": data["reservation_id"],
            "user_id": data["user_id"],
            "items": validated_items,
            "total_amount": round(total_amount, 2),
            "status": "PENDING"
        }
        order_id = OrderDbHandler().insert_order(order_doc)

        if user_email:
            NotificationEngine.send_async(
                recipient_email=user_email,
                subject="Your Dining Order Receipt",
                template_name="order_receipt.html",
                context={
                    "user_name": session.get("user_name", "Valued Customer"),
                    "order_id": order_id,
                    "total_amount": order_doc["total_amount"],
                    "item_count": len(validated_items)
                }
            )
        return {"success": True, "message": "Order placed successfully.", "order_id": order_id, "total_amount": order_doc["total_amount"]}, 201

    @classmethod
    def get_reservation_orders(cls, reservation_id):
        reservation = ReservationDbHandler().get_reservation_by_id(reservation_id)
        if not reservation:
            return {"success": False, "message": "Reservation not found."}, 404
        if session.get("user_id") != reservation.get("user_id") and session.get("role") != "admin":
            return {"success": False, "message": "You can only view orders for your own reservation."}, 403
        orders = OrderDbHandler().get_orders({"reservation_id": reservation_id})
        menu_db = MenuDbHandler()
        for order in orders:
            order["_id"] = str(order["_id"])
            created_at = order.get("created_at")
            if isinstance(created_at, datetime):
                aware = created_at.replace(tzinfo=ZoneInfo("UTC")) if created_at.tzinfo is None else created_at
                order["created_at"] = aware.astimezone(ZoneInfo("Asia/Kolkata")).isoformat()
            for item in order.get("items", []):
                menu_item = menu_db.get_menu_item_by_id(str(item.get("item_id", ""))) if item.get("item_id") else None
                if menu_item:
                    item["name"] = item.get("name") or menu_item.get("item_name") or "Menu item"
                    item["image_url"] = GoogleDriveHelper.normalize_gdrive_url(item.get("image_url") or menu_item.get("image_url", ""))
        return {"success": True, "orders": orders}, 200

    @classmethod
    def update_status(cls, order_id, status):
        valid_statuses = ["PENDING", "PREPARING", "SERVED", "COMPLETED", "CANCELLED"]
        if status not in valid_statuses:
            return {"success": False, "message": f"Status must be one of {valid_statuses}."}, 400
        if session.get("role") != "admin":
            return {"success": False, "message": "Only admin can update the status."}, 403
        order_db = OrderDbHandler()
        order = order_db.get_order_by_id(order_id)
        if not order:
            return {"success": False, "message": "Order not found."}, 404
        modified = order_db.update_order_status(order_id, status)
        if modified > 0 or order["status"] == status:
            return {"success": True, "message": "Order status updated successfully."}, 200
        return {"success": False, "message": "Failed to update order status."}, 500

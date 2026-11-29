from flask import session

from orders.db_handler import OrderDbHandler
from reservations.db_handler import ReservationDbHandler
from notifications.email_helper import NotificationEngine
from menu.db_handler import MenuDbHandler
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
                if not item.get("item_id") or not item.get("quantity") or item.get("quantity") <= 0:
                    errors["items"] = "Each item must have a valid item_id and positive quantity."
        return errors

    @classmethod
    def create_order(cls, data):
        errors = cls.validate_payload(data)
        if errors:
            return {"success": False, "errors": errors}, 400

        res_db = ReservationDbHandler()
        reservation = res_db.get_reservation_by_id(data["reservation_id"])
        if not reservation:
            return {"success": False, "message": "Associated reservation not found."}, 404

        if reservation.get("user_id") != data.get("user_id") or data.get("user_id") != session.get("user_id"):
            return {"success": False, "message": "Please login with right credentials to place order."}, 403

        res_status = reservation.get("status")
        if res_status == "COMPLETED":
            return {
                "success": False,
                "message": "Cannot place an order because the reservation is already completed."
            }, 400
        if res_status == "CANCELLED":
            return {
                "success": False,
                "message": "Cannot place an order because the reservation is cancelled."
            }, 400

        res_time = reservation.get("reservation_time")
        if not isinstance(res_time, datetime):
            return {
                "success": False,
                "message": "Reservation time is missing or invalid."
            }, 400

        IST = ZoneInfo("Asia/Kolkata")
        # PyMongo returns stored BSON dates in UTC (or naive if unattached); convert to IST
        if res_time.tzinfo is None:
            res_time_ist = res_time.replace(tzinfo=ZoneInfo("UTC")).astimezone(IST)
        else:
            res_time_ist = res_time.astimezone(IST)

        now_ist = datetime.now(IST)
        if res_time_ist.date() != now_ist.date():
            return {
                "success": False,
                "message": "Orders can only be placed on the same day as the reservation."
            }, 400

        menu_db = MenuDbHandler()
        seen_item_ids = set()
        total_amount = 0.0
        validated_items = []

        for item in data["items"]:
            item_id = item.get("item_id")
            if not item_id:
                return {"success": False, "message": "Each order item must include an item_id."}, 400

            # Prevent duplicate items in the same order
            if item_id in seen_item_ids:
                return {
                    "success": False,
                    "message": f"Duplicate item_id '{item_id}' is not allowed. Combine quantities instead."
                }, 400
            seen_item_ids.add(item_id)

            # Validate quantity
            try:
                qty = int(item["quantity"])
            except (KeyError, TypeError, ValueError):
                return {"success": False, "message": f"Invalid quantity for item '{item_id}'."}, 400

            if qty <= 0:
                return {"success": False, "message": f"Quantity must be greater than 0 for item '{item_id}'."}, 400

            # Look up item in Menu collection and verify availability + authoritative price
            menu_item = menu_db.get_menu_item_by_id(item_id)  # match your MenuDbHandler method name
            if not menu_item:
                return {"success": False, "message": f"Menu item '{item_id}' not found."}, 404

            if menu_item.get("is_available") is False or menu_item.get("is_active") is False:
                return {
                    "success": False,
                    "message": f"Menu item '{menu_item.get('name', item_id)}' is currently unavailable."
                }, 400

            db_price = float(menu_item["price"])
            total_amount += db_price * qty

            validated_items.append({
                "item_id": item_id,
                "name": menu_item.get("name", ""),
                "quantity": qty,
                "price": db_price
            })

        # Also good practice: pull user_email from session if not explicitly in payload
        user_email = data.get("user_email") or session.get("user_email")

        order_doc = {
            "reservation_id": data["reservation_id"],
            "user_id": data["user_id"],
            "items": validated_items,
            "total_amount": round(total_amount, 2),
            "status": "PENDING"
        }

        order_db = OrderDbHandler()
        order_id = order_db.insert_order(order_doc)

        # -------------------------------------------------------------
        # Notification Integration: Dispatch Order Receipt Email
        # -------------------------------------------------------------
        if user_email:
            notification_context = {
                "user_name": data.get("user_name", "Valued Customer"),
                "order_id": order_id,
                "total_amount": order_doc["total_amount"],
                "item_count": len(validated_items)
            }
            NotificationEngine.send_async(
                recipient_email=user_email,
                subject="🧾 Your Dining Order Receipt",
                template_name="order_receipt.html",
                context=notification_context
            )

        return {
            "success": True,
            "message": "Order placed successfully.",
            "order_id": order_id,
            "total_amount": order_doc["total_amount"]
        }, 201

    @classmethod
    def get_reservation_orders(cls, reservation_id):
        order_db = OrderDbHandler()
        orders = order_db.get_orders({"reservation_id": reservation_id})
        for o in orders:
            o["_id"] = str(o["_id"])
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
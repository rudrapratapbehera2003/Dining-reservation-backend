from orders.db_handler import OrderDbHandler
from datetime import datetime


class PaymentHandler:
    @classmethod
    def verify_and_process_callback(cls, payment_data):
        """
        Handles payment gateway callbacks, verifies transaction status,
        and updates the corresponding order status in MongoDB.
        """
        order_id = payment_data.get("order_id")
        transaction_id = payment_data.get("transaction_id")
        status = payment_data.get("status")  # e.g., "SUCCESS", "FAILED"

        if not order_id or not status:
            return {"success": False, "message": "order_id and status are required."}, 400

        order_db = OrderDbHandler()
        order = order_db.get_order_by_id(order_id)
        if not order:
            return {"success": False, "message": "Associated order not found."}, 404

        new_order_status = "COMPLETED" if status.upper() == "SUCCESS" else "CANCELLED"

        modified = order_db.update_order_status(order_id, new_order_status)

        if modified > 0 or order["status"] == new_order_status:
            return {
                "success": True,
                "message": f"Payment callback processed successfully. Order status updated to {new_order_status}.",
                "transaction_id": transaction_id,
                "order_id": order_id
            }, 200

        return {"success": False, "message": "Failed to update order status post-payment."}, 500
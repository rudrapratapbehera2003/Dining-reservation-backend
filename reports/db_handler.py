from flask import current_app, session
from db import get_pymongo_db
from datetime import datetime


class ReportDbHandler:
    def __init__(self):
        self.db = get_pymongo_db()

    def _get_db_name(self):
        return session.get("DB_NAME", current_app.config.get("DEFAULT_DB_NAME", "dining_reservation_db"))

    def get_monthly_summary_data(self, year: int, month: int):
        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1)
        else:
            end_date = datetime(year, month + 1, 1)

        db_name = self._get_db_name()

        # 1. Total Reservations
        res_col = current_app.config.get('MONGO_COL_RESERVATIONS', 'dining_reservations')
        reservations = self.db.filter_docs(db_name, res_col, {
            "created_at": {"$gte": start_date, "$lt": end_date}
        })

        # 2. Total Orders & Revenue Aggregation
        order_col = current_app.config.get('MONGO_COL_ORDERS', 'orders')
        orders = self.db.filter_docs(db_name, order_col, {
            "created_at": {"$gte": start_date, "$lt": end_date}
        })

        total_revenue = sum(o.get("total_amount", 0.0) for o in orders if o.get("status") in ["SERVED", "COMPLETED"])

        return {
            "period": f"{start_date.strftime('%B %Y')}",
            "total_reservations": len(reservations),
            "total_orders": len(orders),
            "total_revenue": total_revenue,
            "reservations": reservations,
            "orders": orders
        }
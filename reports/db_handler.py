from datetime import datetime
from flask import current_app, has_request_context, session
from db import get_pymongo_db


class ReportDbHandler:
    def __init__(self, db_name: str | None = None):
        self.db = get_pymongo_db()
        self._explicit_db_name = db_name

    def _get_db_name(self):
        if self._explicit_db_name:
            return self._explicit_db_name
        if has_request_context():
            return session.get("DB_NAME", current_app.config.get("DEFAULT_DB_NAME", "dining_reservation_db"))
        return current_app.config.get("DEFAULT_DB_NAME", "dining_reservation_db")

    def _build_lookup_map(self, docs: list) -> dict:
        lookup = {}
        for doc in docs or []:
            doc_id = doc.get("_id")
            if doc_id is not None:
                lookup[str(doc_id)] = doc
            for alt_key in ("id", "item_id", "menu_item_id", "user_id"):
                if doc.get(alt_key) is not None:
                    lookup[str(doc.get(alt_key))] = doc
        return lookup

    def _extract_item_name(self, raw_item: dict, menu_doc: dict, item_id: str) -> str:
        for container in (raw_item or {}, menu_doc or {}):
            for field in ("name", "item_name", "title", "dish_name", "menu_name"):
                val = container.get(field)
                if val:
                    return str(val).strip()
        return f"Menu Item ({item_id})" if item_id else "Menu Item"

    def _extract_user_name(self, user_doc: dict, order_doc: dict, user_id: str) -> str:
        for container in (user_doc or {}, order_doc or {}):
            for field in ("name", "full_name", "username", "user_name", "email"):
                val = container.get(field)
                if val:
                    return str(val).strip()
        return f"User ({user_id[:6]})" if user_id else "Unknown User"

    def get_monthly_summary_data(self, year: int, month: int):
        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1)
        else:
            end_date = datetime(year, month + 1, 1)

        db_name = self._get_db_name()

        # 1. Reservations in period
        res_col = current_app.config.get("MONGO_COL_RESERVATIONS", "dining_reservations")
        reservations = self.db.filter_docs(db_name, res_col, {
            "created_at": {"$gte": start_date, "$lt": end_date}
        })

        # 2. Orders in period
        order_col = current_app.config.get("MONGO_COL_ORDERS", "orders")
        orders = self.db.filter_docs(db_name, order_col, {
            "created_at": {"$gte": start_date, "$lt": end_date}
        })

        # 3. Lookup Users and Menu Items
        users_col = current_app.config.get("MONGO_COL_USERS", "users")
        menu_col = current_app.config.get("MONGO_COL_MENU", "menu_items")

        all_users = self.db.filter_docs(db_name, users_col, {})
        all_menu_items = self.db.filter_docs(db_name, menu_col, {})

        user_map = self._build_lookup_map(all_users)
        menu_map = self._build_lookup_map(all_menu_items)

        # 4. Build one order group per Order with separate item lines
        consumption_rows = []
        total_items_qty = 0
        total_consumption_amount = 0.0

        for order in orders:
            order_id = str(order.get("_id", ""))
            reservation_id = str(order.get("reservation_id", ""))
            user_id = str(order.get("user_id", ""))

            user_doc = user_map.get(user_id, {})
            user_name = self._extract_user_name(user_doc, order, user_id)
            user_role = str(user_doc.get("role") or order.get("user_role") or order.get("role") or "CUSTOMER").upper()

            status = str(order.get("status", "PENDING")).upper()
            created_at = order.get("created_at")
            created_at_str = (
                created_at.strftime("%Y-%m-%d %H:%M")
                if isinstance(created_at, datetime)
                else str(created_at or "")
            )

            raw_items = order.get("items")
            if not isinstance(raw_items, list):
                raw_items = []

            parsed_items = []
            order_qty = 0
            order_calc_total = 0.0

            for item in raw_items:
                if not isinstance(item, dict):
                    continue
                item_id = str(item.get("item_id") or item.get("menu_item_id") or "")
                menu_doc = menu_map.get(item_id, {})
                item_name = self._extract_item_name(item, menu_doc, item_id)

                qty = int(item.get("quantity", 0) or 0)
                unit_price = float(
                    item.get("price")
                    if item.get("price") is not None
                    else menu_doc.get("price", 0.0)
                )
                line_total = round(unit_price * qty, 2)

                order_qty += qty
                order_calc_total = round(order_calc_total + line_total, 2)

                parsed_items.append({
                    "item_id": item_id,
                    "item_name": item_name,
                    "quantity": qty,
                    "unit_price": round(unit_price, 2),
                    "line_total": line_total,
                })

            if not parsed_items:
                parsed_items.append({
                    "item_id": "-",
                    "item_name": "No items",
                    "quantity": 0,
                    "unit_price": 0.0,
                    "line_total": 0.0,
                })

            order_total = round(
                float(order.get("total_amount"))
                if order.get("total_amount") is not None
                else order_calc_total,
                2,
            )

            total_items_qty += order_qty
            total_consumption_amount = round(total_consumption_amount + order_total, 2)

            consumption_rows.append({
                "user_id": user_id,
                "user_name": user_name,
                "user_role": user_role,
                "reservation_id": reservation_id,
                "order_id": order_id,
                "items": parsed_items,
                "item_names_text": "\n".join(it["item_name"] for it in parsed_items),
                "qty_text": "\n".join(str(it["quantity"]) for it in parsed_items),
                "unit_price_text": "\n".join(f"${it['unit_price']:.2f}" for it in parsed_items),
                "item_amount_text": "\n".join(f"${it['line_total']:.2f}" for it in parsed_items),
                "total_qty": order_qty,
                "order_total": order_total,
                "status": status,
                "created_at": created_at_str,
            })

        total_orders_amount = round(sum(float(o.get("total_amount", 0.0) or 0.0) for o in orders), 2)
        total_revenue = round(sum(
            float(o.get("total_amount", 0.0) or 0.0)
            for o in orders
            if str(o.get("status", "")).upper() in ["SERVED", "COMPLETED"]
        ), 2)

        return {
            "period": f"{start_date.strftime('%B %Y')}",
            "total_reservations": len(reservations),
            "total_orders": len(orders),
            "total_items_qty": total_items_qty,
            "total_consumption_amount": total_consumption_amount,
            "total_orders_amount": total_orders_amount,
            "total_revenue": total_revenue,
            "reservations": reservations,
            "orders": orders,
            "consumption_rows": consumption_rows,
        }
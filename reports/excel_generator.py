import io
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


class ExcelReportGenerator:
    @staticmethod
    def generate_monthly_excel(report_data: dict) -> io.BytesIO:
        wb = Workbook()
        ws = wb.active
        ws.title = "Monthly Consumption"
        ws.views.sheetView[0].showGridLines = True

        # Palette & Styles
        navy_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
        zebra_fill = PatternFill(start_color="F9FAFB", end_color="F9FAFB", fill_type="solid")
        kpi_label_fill = PatternFill(start_color="EEF2F6", end_color="EEF2F6", fill_type="solid")
        total_fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")

        title_font = Font(name="Calibri", size=15, bold=True, color="FFFFFF")
        section_font = Font(name="Calibri", size=11, bold=True, color="1F4E78")
        header_font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        bold_font = Font(name="Calibri", size=10, bold=True, color="111827")
        body_font = Font(name="Calibri", size=10, color="1F2937")

        thin_side = Side(border_style="thin", color="D1D5DB")
        cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

        # --- Banner Title (Row 1) ---
        ws.merge_cells("A1:K1")
        ws["A1"] = f"Monthly Dining & Consumption Report — {report_data['period']}"
        ws["A1"].font = title_font
        ws["A1"].fill = navy_fill
        ws["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws.row_dimensions[1].height = 30

        # --- Executive KPI Block (Rows 4-9) ---
        ws["A3"] = "Executive Summary"
        ws["A3"].font = section_font

        kpis = [
            ("Reporting Period", report_data["period"], None),
            ("Total Reservations", report_data["total_reservations"], "#,##0"),
            ("Total Orders Placed", report_data["total_orders"], "#,##0"),
            ("Total Items Consumed", report_data.get("total_items_qty", 0), "#,##0"),
            (
                "Total Consumption Amount (₹)",
                report_data.get("total_consumption_amount", report_data.get("total_orders_amount", 0.0)),
                "₹#,##0.00",
            ),
            ("Completed Revenue (₹)", report_data["total_revenue"], "₹#,##0.00"),
        ]

        for idx, (label, val, num_fmt) in enumerate(kpis, start=4):
            c_lbl = ws.cell(row=idx, column=1, value=label)
            c_val = ws.cell(row=idx, column=2, value=val)
            c_lbl.font = bold_font
            c_lbl.fill = kpi_label_fill
            c_lbl.border = cell_border
            c_val.font = bold_font
            c_val.border = cell_border
            c_val.alignment = Alignment(horizontal="right" if num_fmt else "left")
            if num_fmt:
                c_val.number_format = num_fmt

        # --- Orders & Consumption Table (Starts Row 12) ---
        ws["A11"] = "Order-Wise & Itemized Monthly Consumption"
        ws["A11"].font = section_font

        headers = [
            "User ID",
            "User Name",
            "Role",
            "Reservation ID",
            "Order ID",
            "Item",
            "Qty",
            "Unit Price (₹)",
            "Item Amount (₹)",
            "Order Total (₹)",
            "Status",
        ]

        header_row_idx = 12
        ws.row_dimensions[header_row_idx].height = 24
        for col_idx, text in enumerate(headers, start=1):
            cell = ws.cell(row=header_row_idx, column=col_idx, value=text)
            cell.fill = navy_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = cell_border

        rows = report_data.get("consumption_rows", [])
        role_fills = {
            "ADMIN": PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid"),
            "STAFF": PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid"),
            "CUSTOMER": PatternFill(start_color="E9EDF4", end_color="E9EDF4", fill_type="solid"),
        }
        status_fills = {
            "COMPLETED": PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid"),
            "SERVED": PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid"),
            "PENDING": PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid"),
            "CANCELLED": PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid"),
        }

        first_data_row = header_row_idx + 1
        current_row = first_data_row

        for idx, entry in enumerate(rows):
            items_list = entry.get("items") or []
            if not items_list:
                items_list = [{
                    "item_name": "No items",
                    "quantity": 0,
                    "unit_price": 0.0,
                    "line_total": 0.0,
                }]

            span_count = len(items_list)
            group_start_row = current_row
            group_end_row = current_row + span_count - 1
            bg_fill = zebra_fill if idx % 2 == 1 else None
            user_role = entry.get("user_role", "CUSTOMER")
            order_status = entry.get("status", "PENDING")

            for item_idx, item in enumerate(items_list):
                r = current_row + item_idx
                ws.row_dimensions[r].height = 20

                row_values = [
                    entry.get("user_id", "") if item_idx == 0 else None,
                    entry.get("user_name", "") if item_idx == 0 else None,
                    user_role if item_idx == 0 else None,
                    entry.get("reservation_id", "") if item_idx == 0 else None,
                    entry.get("order_id", "") if item_idx == 0 else None,
                    item.get("item_name", ""),
                    int(item.get("quantity", 0) or 0),
                    float(item.get("unit_price", 0.0) or 0.0),
                    float(item.get("line_total", 0.0) or 0.0),
                    float(entry.get("order_total", 0.0) or 0.0) if item_idx == 0 else None,
                    order_status if item_idx == 0 else None,
                ]

                for col_idx, val in enumerate(row_values, start=1):
                    cell = ws.cell(row=r, column=col_idx, value=val)
                    cell.font = body_font
                    cell.border = cell_border
                    if bg_fill:
                        cell.fill = bg_fill

                    if col_idx in (7, 11):
                        cell.alignment = Alignment(horizontal="center", vertical="center")
                        if col_idx == 7 and isinstance(val, int):
                            cell.number_format = "#,##0"
                    elif col_idx == 3:
                        cell.alignment = Alignment(horizontal="center", vertical="center")
                        if val in role_fills:
                            cell.fill = role_fills[val]
                            cell.font = bold_font
                    elif col_idx in (8, 9, 10):
                        cell.alignment = Alignment(horizontal="right", vertical="center")
                        if isinstance(val, (int, float)):
                            cell.number_format = "₹#,##0.00"
                    else:
                        cell.alignment = Alignment(horizontal="left", vertical="center")

                    if col_idx == 11 and val in status_fills:
                        cell.fill = status_fills[val]
                        cell.font = bold_font

                    if col_idx == 10 and val is not None:
                        cell.font = bold_font

            if span_count > 1:
                for merge_col in (1, 2, 3, 4, 5, 10, 11):
                    ws.merge_cells(
                        start_row=group_start_row,
                        start_column=merge_col,
                        end_row=group_end_row,
                        end_column=merge_col,
                    )

            current_row = group_end_row + 1

        last_data_row = current_row - 1

        # --- Grand Total Footer Row ---
        ws.row_dimensions[current_row].height = 24
        c_lbl = ws.cell(row=current_row, column=6, value="TOTAL MONTHLY CONSUMPTION")
        c_lbl.font = bold_font
        c_lbl.alignment = Alignment(horizontal="right", vertical="center")

        c_qty = ws.cell(row=current_row, column=7)
        c_qty.value = f"=SUM(G{first_data_row}:G{last_data_row})" if rows else 0
        c_qty.font = bold_font
        c_qty.alignment = Alignment(horizontal="center", vertical="center")
        c_qty.number_format = "#,##0"

        c_item_amt = ws.cell(row=current_row, column=9)
        c_item_amt.value = f"=SUM(I{first_data_row}:I{last_data_row})" if rows else 0.0
        c_item_amt.font = bold_font
        c_item_amt.alignment = Alignment(horizontal="right", vertical="center")
        c_item_amt.number_format = "₹#,##0.00"

        c_order_amt = ws.cell(row=current_row, column=10)
        c_order_amt.value = f"=SUM(J{first_data_row}:J{last_data_row})" if rows else 0.0
        c_order_amt.font = bold_font
        c_order_amt.alignment = Alignment(horizontal="right", vertical="center")
        c_order_amt.number_format = "₹#,##0.00"

        for col_idx in range(1, len(headers) + 1):
            f_cell = ws.cell(row=current_row, column=col_idx)
            f_cell.fill = total_fill
            f_cell.border = cell_border

        col_widths = {
            1: 26,
            2: 20,
            3: 14,
            4: 26,
            5: 26,
            6: 28,
            7: 10,
            8: 14,
            9: 16,
            10: 16,
            11: 14,
        }
        for col_idx, width in col_widths.items():
            ws.column_dimensions[get_column_letter(col_idx)].width = width

        ws.freeze_panes = f"A{header_row_idx + 1}"

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return output
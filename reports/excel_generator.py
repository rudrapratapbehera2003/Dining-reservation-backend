import io
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


class ExcelReportGenerator:
    @staticmethod
    def generate_monthly_excel(report_data: dict) -> io.BytesIO:
        wb = Workbook()

        # --- Sheet 1: Summary Dashboard ---
        ws_summary = wb.active
        ws_summary.title = "Monthly Summary"
        ws_summary.views.sheetView[0].showGridLines = True

        # Header Fill & Typography
        header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        title_font = Font(name="Calibri", size=16, bold=True, color="1F4E78")

        ws_summary.merge_cells("A1:D1")
        ws_summary["A1"] = f"Executive Monthly Report - {report_data['period']}"
        ws_summary["A1"].font = title_font

        # Summary Metrics
        metrics = [
            ("Reporting Period", report_data["period"]),
            ("Total Reservations", report_data["total_reservations"]),
            ("Total Orders Placed", report_data["total_orders"]),
            ("Total Revenue ($)", f"${report_data['total_revenue']:.2f}")
        ]

        ws_summary.append([])
        for label, val in metrics:
            ws_summary.append([label, val])

        # Formatting Summary Table
        for row in ws_summary.iter_rows(min_row=3, max_row=6, min_col=1, max_col=2):
            row[0].font = Font(bold=True)
            row[0].fill = PatternFill(start_color="F2F2F2", fill_type="solid")

        # --- Sheet 2: Itemized Orders ---
        ws_orders = wb.create_sheet(title="Orders Breakdown")
        ws_orders.views.sheetView[0].showGridLines = True

        headers = ["Order ID", "Reservation ID", "User ID", "Total Amount ($)", "Status", "Created At"]
        ws_orders.append(headers)

        for cell in ws_orders[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")

        for order in report_data.get("orders", []):
            ws_orders.append([
                str(order.get("_id", "")),
                str(order.get("reservation_id", "")),
                str(order.get("user_id", "")),
                order.get("total_amount", 0.0),
                order.get("status", "PENDING"),
                str(order.get("created_at", ""))
            ])

        # Auto-adjust Column Widths
        for ws in [ws_summary, ws_orders]:
            for col in ws.columns:
                max_len = max(len(str(cell.value or '')) for cell in col)
                col_letter = get_column_letter(col[0].column)
                ws.column_dimensions[col_letter].width = max(max_len + 3, 12)

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return output
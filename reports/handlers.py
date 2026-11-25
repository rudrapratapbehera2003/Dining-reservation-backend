from reports.db_handler import ReportDbHandler
from reports.excel_generator import ExcelReportGenerator
from notifications.email_helper import NotificationEngine

class ReportHandler:
    @classmethod
    def generate_and_email_monthly_report(cls, recipient_email: str, year: int, month: int):
        db_handler = ReportDbHandler()
        report_data = db_handler.get_monthly_summary_data(year, month)

        # Dispatch Summary Email via Generic Notification Engine
        NotificationEngine.send(
            recipient_email=recipient_email,
            subject=f"📊 Monthly Performance Report - {report_data['period']}",
            template_name="monthly_report_summary.html",
            context={
                "period": report_data["period"],
                "total_reservations": report_data["total_reservations"],
                "total_orders": report_data["total_orders"],
                "total_revenue": report_data["total_revenue"]
            }
        )

        return {"success": True, "message": f"Monthly report dispatched to {recipient_email}."}, 200

    @classmethod
    def export_excel_report(cls, year: int, month: int):
        db_handler = ReportDbHandler()
        report_data = db_handler.get_monthly_summary_data(year, month)
        excel_stream = ExcelReportGenerator.generate_monthly_excel(report_data)
        return excel_stream, report_data["period"]
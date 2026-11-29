import smtplib
import threading
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from flask import current_app, render_template, session
from notifications.db_handler import NotificationDbHandler
from reports.db_handler import ReportDbHandler
from reports.excel_generator import ExcelReportGenerator


class ReportHandler:
    @staticmethod
    def _send_report_email_with_attachment(
        recipient_email: str,
        subject: str,
        template_name: str,
        context: dict,
        excel_bytes: bytes,
        excel_filename: str,
    ) -> bool:
        smtp_server = current_app.config.get("MAIL_SERVER", "smtp.gmail.com")
        smtp_port = current_app.config.get("MAIL_PORT", 587)
        sender_email = current_app.config.get("MAIL_USERNAME")
        sender_password = current_app.config.get("MAIL_PASSWORD")

        success = False
        error_msg = None

        try:
            html_content = render_template(template_name, **context)

            if not sender_email or not sender_password:
                print(
                    f"[DEV MODE] Monthly report email suppressed for {recipient_email}. "
                    f"Attachment: {excel_filename} ({len(excel_bytes)} bytes)"
                )
                success = True
            else:
                msg = MIMEMultipart("mixed")
                msg["Subject"] = subject
                msg["From"] = sender_email
                msg["To"] = recipient_email

                body_part = MIMEMultipart("alternative")
                body_part.attach(MIMEText(html_content, "html"))
                msg.attach(body_part)

                excel_part = MIMEApplication(
                    excel_bytes,
                    _subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
                excel_part.add_header("Content-Disposition", "attachment", filename=excel_filename)
                msg.attach(excel_part)

                with smtplib.SMTP(smtp_server, smtp_port) as server:
                    server.starttls()
                    server.login(sender_email, sender_password)
                    server.sendmail(sender_email, recipient_email, msg.as_string())
                success = True

        except Exception as e:
            error_msg = str(e)
            print(f"[REPORT EMAIL ERROR] {error_msg}")

        log_context = {k: v for k, v in context.items() if k != "consumption_rows"}
        log_context["consumption_row_count"] = len(context.get("consumption_rows", []))
        log_context["attachment"] = excel_filename

        db_handler = NotificationDbHandler()
        db_handler.log_dispatch(
            recipient_email=recipient_email,
            template_name=template_name,
            subject=subject,
            status="SENT" if success else "FAILED",
            payload_context=log_context,
            error=error_msg,
        )
        return success

    @classmethod
    def generate_and_email_monthly_report(cls, recipient_email: str, year: int, month: int):
        flask_app = current_app._get_current_object()
        db_name = session.get("DB_NAME")

        def _build_and_send():
            with flask_app.app_context():
                try:
                    db_handler = ReportDbHandler(db_name=db_name)
                    report_data = db_handler.get_monthly_summary_data(year, month)

                    excel_stream = ExcelReportGenerator.generate_monthly_excel(report_data)
                    excel_filename = f"Dining_Report_{report_data['period'].replace(' ', '_')}.xlsx"

                    context = {
                        "period": report_data["period"],
                        "total_reservations": report_data["total_reservations"],
                        "total_orders": report_data["total_orders"],
                        "total_orders_amount": report_data.get("total_orders_amount", 0.0),
                        "total_revenue": report_data["total_revenue"],
                        "consumption_rows": report_data["consumption_rows"],
                    }

                    cls._send_report_email_with_attachment(
                        recipient_email=recipient_email,
                        subject=f"📊 Monthly Consumption Report - {report_data['period']}",
                        template_name="monthly_report_summary.html",
                        context=context,
                        excel_bytes=excel_stream.getvalue(),
                        excel_filename=excel_filename,
                    )
                except Exception as e:
                    print(f"[REPORT BACKGROUND ERROR] Failed generating report for {recipient_email}: {e}")

        threading.Thread(target=_build_and_send, daemon=True).start()

        return {
            "success": True,
            "message": f"Monthly report generation started. It will be sent to {recipient_email} shortly.",
        }, 202

    @classmethod
    def export_excel_report(cls, year: int, month: int):
        db_handler = ReportDbHandler(db_name=session.get("DB_NAME"))
        report_data = db_handler.get_monthly_summary_data(year, month)
        excel_stream = ExcelReportGenerator.generate_monthly_excel(report_data)
        return excel_stream, report_data["period"]
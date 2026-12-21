import smtplib
import threading
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import current_app, render_template
from notifications.db_handler import NotificationDbHandler


class NotificationEngine:
    @staticmethod
    def _smtp_send(recipient_email, subject, html_content):
        smtp_server = current_app.config.get("MAIL_SERVER", "smtp.gmail.com")
        smtp_port = current_app.config.get("MAIL_PORT", 587)
        sender_email = current_app.config.get("MAIL_USERNAME")
        sender_password = current_app.config.get("MAIL_PASSWORD")
        if not sender_email or not sender_password:
            raise RuntimeError("MAIL_USERNAME and MAIL_PASSWORD must be configured.")

        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = sender_email
        msg["To"] = recipient_email
        msg.attach(MIMEText(html_content, "html", "utf-8"))

        with smtplib.SMTP(smtp_server, smtp_port, timeout=20) as server:
            server.starttls()
            server.login(sender_email, sender_password)
            server.sendmail(sender_email, recipient_email, msg.as_string())

    @staticmethod
    def send_verification_code(recipient_email, user_name, verification_code, expires_minutes=10):
        try:
            html_content = render_template(
                "email_verification_code.html",
                user_name=user_name,
                verification_code=verification_code,
                expires_minutes=expires_minutes,
            )
            NotificationEngine._smtp_send(
                recipient_email,
                "Verify your email address | DineReserve",
                html_content,
            )
            return True
        except Exception as error:
            print(f"[EMAIL VERIFICATION ERROR] {error}")
            return False

    @staticmethod
    def send(recipient_email: str, subject: str, template_name: str, context: dict) -> bool:
        smtp_server = current_app.config.get("MAIL_SERVER", "smtp.gmail.com")
        smtp_port = current_app.config.get("MAIL_PORT", 587)
        sender_email = current_app.config.get("MAIL_USERNAME")
        sender_password = current_app.config.get("MAIL_PASSWORD")
        success = False
        error_msg = None

        try:
            html_content = render_template(template_name, **context)
            if not sender_email or not sender_password:
                print(f"[DEV MODE] Email suppressed for {recipient_email}. Template: {template_name}")
                success = True
            else:
                NotificationEngine._smtp_send(recipient_email, subject, html_content)
                success = True
        except Exception as error:
            error_msg = str(error)
            print(f"[NOTIFICATION ERROR] {error_msg}")

        NotificationDbHandler().log_dispatch(
            recipient_email=recipient_email,
            template_name=template_name,
            subject=subject,
            status="SENT" if success else "FAILED",
            payload_context=context,
            error=error_msg,
        )
        return success

    @staticmethod
    def send_async(recipient_email: str, subject: str, template_name: str, context: dict) -> None:
        flask_app = current_app._get_current_object()

        def _worker():
            with flask_app.app_context():
                NotificationEngine.send(
                    recipient_email=recipient_email,
                    subject=subject,
                    template_name=template_name,
                    context=context,
                )

        threading.Thread(target=_worker, daemon=True).start()

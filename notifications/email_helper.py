import smtplib
import threading
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import current_app, render_template
from notifications.db_handler import NotificationDbHandler


class NotificationEngine:
    @staticmethod
    def send(recipient_email: str, subject: str, template_name: str, context: dict) -> bool:
        """
        Renders any specified HTML template using the passed context dictionary
        and dispatches it securely via Gmail SMTP.
        """
        smtp_server = current_app.config.get("MAIL_SERVER", "smtp.gmail.com")
        smtp_port = current_app.config.get("MAIL_PORT", 587)
        sender_email = current_app.config.get("MAIL_USERNAME")
        sender_password = current_app.config.get("MAIL_PASSWORD")

        success = False
        error_msg = None

        try:
            # Render template dynamically with whatever keys the module passes
            html_content = render_template(template_name, **context)

            if not sender_email or not sender_password:
                print(f"[DEV MODE] Email suppressed for {recipient_email}. Template: {template_name}")
                success = True
            else:
                msg = MIMEMultipart("alternative")
                msg["Subject"] = subject
                msg["From"] = sender_email
                msg["To"] = recipient_email
                msg.attach(MIMEText(html_content, "html"))

                with smtplib.SMTP(smtp_server, smtp_port) as server:
                    server.starttls()
                    server.login(sender_email, sender_password)
                    server.sendmail(sender_email, recipient_email, msg.as_string())
                success = True

        except Exception as e:
            error_msg = str(e)
            print(f"[NOTIFICATION ERROR] {error_msg}")

        # Audit log the attempt with the raw variable context
        db_handler = NotificationDbHandler()
        db_handler.log_dispatch(
            recipient_email=recipient_email,
            template_name=template_name,
            subject=subject,
            status="SENT" if success else "FAILED",
            payload_context=context,
            error=error_msg
        )

        return success

    @staticmethod
    def send_async(recipient_email: str, subject: str, template_name: str, context: dict) -> None:
        """
        Dispatches NotificationEngine.send in a background daemon thread
        with an active Flask application context so HTTP responses aren't blocked.
        """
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
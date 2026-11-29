from datetime import datetime
from functools import wraps
from flask import Blueprint, jsonify, request, send_file, session
from reports.handlers import ReportHandler

reports_bp = Blueprint("reports", __name__, url_prefix="/api/reports")


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id") and not session.get("role"):
            return jsonify({"success": False, "message": "Authentication required."}), 401

        role = str(session.get("role", "")).strip().upper()
        if role != "ADMIN":
            return jsonify({"success": False, "message": "Access denied. Admin privileges required."}), 403

        return fn(*args, **kwargs)
    return wrapper


def _parse_year_month(year_raw, month_raw):
    now = datetime.utcnow()
    try:
        year = int(year_raw) if year_raw is not None else now.year
        month = int(month_raw) if month_raw is not None else now.month
    except (TypeError, ValueError):
        return None, None, "Year and month must be valid integers."

    if not (2000 <= year <= 2100) or not (1 <= month <= 12):
        return None, None, "Month must be between 1 and 12, and year must be valid."

    return year, month, None


@reports_bp.route("/monthly/excel", methods=["GET"])
@admin_required
def download_monthly_excel():
    year, month, err = _parse_year_month(
        request.args.get("year"),
        request.args.get("month"),
    )
    if err:
        return jsonify({"success": False, "message": err}), 400

    excel_stream, period = ReportHandler.export_excel_report(year, month)
    filename = f"Dining_Report_{period.replace(' ', '_')}.xlsx"

    return send_file(
        excel_stream,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=filename,
    )


@reports_bp.route("/monthly/email", methods=["POST"])
@admin_required
def email_monthly_report():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip()

    if not email:
        return jsonify({"success": False, "message": "Recipient email is required."}), 400

    year, month, err = _parse_year_month(data.get("year"), data.get("month"))
    if err:
        return jsonify({"success": False, "message": err}), 400

    response, status_code = ReportHandler.generate_and_email_monthly_report(email, year, month)
    return jsonify(response), status_code
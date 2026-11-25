from flask import Blueprint, request, jsonify, send_file
from reports.handlers import ReportHandler
from datetime import datetime

reports_bp = Blueprint('reports', __name__, url_prefix='/api/reports')


@reports_bp.route('/monthly/excel', methods=['GET'])
def download_monthly_excel():
    year = int(request.args.get('year', datetime.utcnow().year))
    month = int(request.args.get('month', datetime.utcnow().month))

    excel_stream, period = ReportHandler.export_excel_report(year, month)
    filename = f"Dining_Report_{period.replace(' ', '_')}.xlsx"

    return send_file(
        excel_stream,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=filename
    )


@reports_bp.route('/monthly/email', methods=['POST'])
def email_monthly_report():
    data = request.get_json() or {}
    email = data.get("email")
    year = int(data.get("year", datetime.utcnow().year))
    month = int(data.get("month", datetime.utcnow().month))

    if not email:
        return jsonify({"success": False, "message": "Recipient email is required."}), 400

    response, status_code = ReportHandler.generate_and_email_monthly_report(email, year, month)
    return jsonify(response), status_code
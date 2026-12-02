import os
from flask import Flask, session
from db import init_app as init_db_app


# Blueprint Imports (Notifications omitted as it is an internal service engine)
from auth.views import auth_bp
from tables.views import tables_bp
from menu.views import menu_bp
from reservations.views import reservations_bp
from orders.views import orders_bp
from reports.views import reports_bp
from payments.views import payments_bp
from flask_cors import CORS

from dotenv import load_dotenv

load_dotenv()


def _get_allowed_origins():
    raw_origins = os.getenv("CORS_ORIGINS", "")
    if raw_origins.strip():
        return [origin.strip() for origin in raw_origins.split(",") if origin.strip()]
    return ["http://localhost:5173", "http://127.0.0.1:5173"]


def create_app():
    app = Flask(__name__, instance_relative_config=True)

    CORS(
        app,
        resources={r"/api/*": {"origins": _get_allowed_origins()}},
        supports_credentials=True,
        allow_headers=["Content-Type", "Authorization"],
        methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    )

    # Load configuration from instance/config.py
    app.config.from_pyfile('config.py', silent=False)

    # Initialize DB teardown hooks & CLI
    init_db_app(app)

    @app.before_request
    def set_session_defaults():
        if "DB_NAME" not in session:
            session["DB_NAME"] = app.config.get("DEFAULT_DB_NAME", "dining_reservation_db")

    # Register Active Blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(tables_bp)
    app.register_blueprint(menu_bp)
    app.register_blueprint(reservations_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(payments_bp)

    @app.route('/api/health', methods=['GET'])
    def health_check():
        return {"status": "healthy", "message": "Dining Reservation Backend running with enterprise config."}, 200

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)
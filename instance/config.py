# import os
# from dotenv import load_dotenv
#
# load_dotenv()
#
# BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
#
# # OS Settings
# SERVER_TYPE = os.environ.get('SERVER_TYPE', 'LOCAL')
# SECRET_KEY = os.environ['SECRET_KEY']
#
# MONGO_AUTH_USERNAME = os.environ.get("MONGO_AUTH_USERNAME", "")
# MONGO_AUTH_PASSWORD = os.environ.get("MONGO_AUTH_PASSWORD", "")
#
# MONGO_CONNECTION_STRINGS = {
#     "LOCAL": os.environ.get("MONGO_LOCAL_URI", "mongodb://localhost:27017"),
#     "TEST": f"mongodb+srv://{MONGO_AUTH_USERNAME}:{MONGO_AUTH_PASSWORD}@cluster0.mongodb.net/test?retryWrites=true&w=majority",
#     "PROD": f"mongodb+srv://{MONGO_AUTH_USERNAME}:{MONGO_AUTH_PASSWORD}@cluster0.mongodb.net/test?retryWrites=true&w=majority"
# }
# MONGO_ATLAS_CONNECTION_STRING = MONGO_CONNECTION_STRINGS[SERVER_TYPE]
# DEFAULT_DB_NAME = os.environ.get("DB_NAME", "dining_reservation_db")
#
# # Mail server credentials
# MAIL_SERVER = os.environ.get("MAIL_SERVER")
# MAIL_PORT = os.environ.get("MAIL_PORT")
# MAIL_USERNAME = os.environ.get("MAIL_USERNAME")
# MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD")
#
#
# # Collections
# MONGO_COL_USERS: str = "dining_users"
# MONGO_COL_TABLES: str = "dining_tables"
# MONGO_COL_MENU: str = "dining_menu"
# MONGO_COL_RESERVATIONS: str = "dining_reservations"
# MONGO_COL_NOTIFICATIONS: str = "dining_notifications"
# MONGO_COL_ORDERS: str = "orders"


import os
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"), override=False)

# Server / Environment Settings
SERVER_TYPE = os.environ.get("SERVER_TYPE", "LOCAL").upper()
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")

# MongoDB Settings
MONGO_AUTH_USERNAME = os.environ.get("MONGO_AUTH_USERNAME", "")
MONGO_AUTH_PASSWORD = os.environ.get("MONGO_AUTH_PASSWORD", "")

MONGO_CONNECTION_STRINGS = {
    "LOCAL": (
        os.environ.get("MONGO_LOCAL_URI")
        or os.environ.get("MONGO_URI")
        or "mongodb://mongo:27017/dining_reservation_db"
    ),
    "TEST": (
        f"mongodb+srv://{MONGO_AUTH_USERNAME}:{MONGO_AUTH_PASSWORD}"
        "@cluster0.mongodb.net/test?retryWrites=true&w=majority"
    ),
    "PROD": (
        f"mongodb+srv://{MONGO_AUTH_USERNAME}:{MONGO_AUTH_PASSWORD}"
        "@cluster0.mongodb.net/test?retryWrites=true&w=majority"
    ),
}

MONGO_ATLAS_CONNECTION_STRING = MONGO_CONNECTION_STRINGS.get(
    SERVER_TYPE, MONGO_CONNECTION_STRINGS["LOCAL"]
)
DEFAULT_DB_NAME = os.environ.get("DB_NAME", "dining_reservation_db")

# Mail server credentials
MAIL_SERVER = os.environ.get("MAIL_SERVER", "smtp.gmail.com")
MAIL_PORT = int(os.environ.get("MAIL_PORT", 587))
MAIL_USE_TLS = os.environ.get("MAIL_USE_TLS", "True").lower() in ("true", "1", "yes")
MAIL_USERNAME = os.environ.get("MAIL_USERNAME", "")
MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD", "")

# Collections
MONGO_COL_USERS: str = "dining_users"
MONGO_COL_TABLES: str = "dining_tables"
MONGO_COL_MENU: str = "dining_menu"
MONGO_COL_RESERVATIONS: str = "dining_reservations"
MONGO_COL_NOTIFICATIONS: str = "dining_notifications"
MONGO_COL_ORDERS: str = "orders"
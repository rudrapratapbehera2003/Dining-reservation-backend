import os
from dotenv import load_dotenv

dotenv_path = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(dotenv_path)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# OS Settings
SERVER_TYPE = os.environ.get('SERVER_TYPE', 'LOCAL')
SECRET_KEY = os.environ['SECRET_KEY']

MONGO_AUTH_USERNAME = os.environ.get("MONGO_AUTH_USERNAME", "")
MONGO_AUTH_PASSWORD = os.environ.get("MONGO_AUTH_PASSWORD", "")

MONGO_CONNECTION_STRINGS = {
    "LOCAL": os.environ.get("MONGO_LOCAL_URI", "mongodb://localhost:27017"),
    "TEST": f"mongodb+srv://{MONGO_AUTH_USERNAME}:{MONGO_AUTH_PASSWORD}@cluster0.mongodb.net/test?retryWrites=true&w=majority",
    "PROD": f"mongodb+srv://{MONGO_AUTH_USERNAME}:{MONGO_AUTH_PASSWORD}@cluster0.mongodb.net/test?retryWrites=true&w=majority"
}
MONGO_ATLAS_CONNECTION_STRING = MONGO_CONNECTION_STRINGS[SERVER_TYPE]
DEFAULT_DB_NAME = os.environ.get("DB_NAME", "dining_reservation_db")

# Mail server credentials
MAIL_SERVER = os.environ.get("MAIL_SERVER")
MAIL_PORT = os.environ.get("MAIL_PORT")
MAIL_USERNAME = os.environ.get("MAIL_USERNAME")
MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD")


# Collections
MONGO_COL_USERS: str = "dining_users"
MONGO_COL_TABLES: str = "dining_tables"
MONGO_COL_MENU: str = "dining_menu"
MONGO_COL_RESERVATIONS: str = "dining_reservations"
MONGO_COL_NOTIFICATIONS: str = "dining_notifications"
MONGO_COL_ORDERS: str = "orders"
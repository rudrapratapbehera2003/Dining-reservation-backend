from instance import config
from auth.schema import get_user_schema, get_user_index
from tables.schema import get_table_schema, get_table_index
from menu.schema import get_menu_schema, get_menu_index
from reservations.schema import get_reservation_schema, get_reservation_index
from orders.schema import get_order_schema, get_order_index

def get_schema(pymongo: bool = False, type_: str = None, collection: str = None) -> dict:
    schema_information = {
        config.MONGO_COL_USERS: {
            "schema_name": get_user_schema(pymongo=pymongo),
            "index_list": get_user_index()
        },
        config.MONGO_COL_TABLES: {
            "schema_name": get_table_schema(pymongo=pymongo),
            "index_list": get_table_index()
        },
        config.MONGO_COL_MENU: {
            "schema_name": get_menu_schema(pymongo=pymongo),
            "index_list": get_menu_index()
        },
        config.MONGO_COL_RESERVATIONS: {
            "schema_name": get_reservation_schema(pymongo=pymongo),
            "index_list": get_reservation_index()
        },
        config.MONGO_COL_ORDERS: {
            "schema_name": get_order_schema(pymongo=pymongo),
            "index_list": get_order_index()
        }
    }
    if not type_:
        return schema_information[collection]['schema_name'] if schema_information.get(collection) and \
                                                                schema_information[collection].get(
                                                                    'schema_name') else {}
    return schema_information
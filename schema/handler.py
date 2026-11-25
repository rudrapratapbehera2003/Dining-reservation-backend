from pymongo.errors import CollectionInvalid
from db import get_pymongo_db
from instance import config
from .schema_collections import get_schema

class SchemaHandler:
    def __init__(self, db_name):
        self.db = get_pymongo_db(with_session=True)
        self.db_name = db_name

    def create_collection_schema(self, data):
        db = self.db.get_client().get_database(self.db_name)
        try:
            db.create_collection(data["collection_name"], validator=data["schema_name"])
        except CollectionInvalid:
            comm_data = {
                'collMod': data["collection_name"],
                'validator': data["schema_name"]
            }
            db.command(comm_data)
        db.get_collection(data["collection_name"]).drop_indexes()
        for index in data["index_list"]:
            if index:
                last_element = index.pop()
                if last_element[0] == "uniqueness":
                    if last_element[1]:
                        self.db.create_index(self.db_name, data["collection_name"], index, uniqueness=True, sparse=False)
                    else:
                        self.db.create_index(self.db_name, data["collection_name"], index, sparse=False)

    def create_default_collection_with_schema(self, type_=None):
        schema_information = get_schema(pymongo=True, type_=type_)
        for (key, value) in schema_information.items():
            self.create_collection_schema({
                "collection_name": key,
                "schema_name": value["schema_name"],
                "index_list": value["index_list"]
            })
        return {"status_id": 1, "DB_NAME": self.db_name}

    def get_client(self):
        return get_pymongo_db().get_client()

    def connect_db(self, db_name: str):
        return self.get_client()[db_name]

    def get_all_db_names(self):
        return get_pymongo_db().get_all_databases()

    def get_all_collections(self, db_name: str):
        db = self.connect_db(db_name=db_name)
        return db.list_collection_names()

    def run_schema_to_dbs(self, type_=None):
        dbs = self.get_all_db_names()
        for db in dbs:
            schema_result = SchemaHandler(db_name=db).create_default_collection_with_schema(type_=type_)
            if not schema_result.get('status_id'):
                return {'status_id': 0, 'reason': db}
        return {'status_id': 1, 'response': dbs}
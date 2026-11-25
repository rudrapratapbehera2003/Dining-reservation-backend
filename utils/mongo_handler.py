from pymongo import MongoClient
from instance import config

class MongoHandler:
    def __init__(self, with_session=True, load_testing=False):
        from flask import current_app
        mongo_uri = config.MONGO_ATLAS_CONNECTION_STRING
        self.client = MongoClient(mongo_uri)

    def get_database(self, db_name):
        return self.client[db_name]

    def insert_doc(self, insert_data, db_name, col_name):
        db = self.get_database(db_name)
        return db[col_name].insert_one(insert_data)

    def filter_one_doc(self, db_name, col_name, filter_data, project_filter=None):
        db = self.get_database(db_name)
        return db[col_name].find_one(filter_data, project_filter)

    def filter_docs(self, db_name, col_name, filter_data, project_filter=None):
        db = self.get_database(db_name)
        return list(db[col_name].find(filter_data, project_filter))

    def update_one_doc(self, update_filter, update_query, db_name, col_name):
        db = self.get_database(db_name)
        return db[col_name].update_one(update_filter, update_query)

    def aggregate_docs(self, db_name, col_name, pipeline, collation=None):
        db = self.get_database(db_name)
        return db[col_name].aggregate(pipeline, collation=collation)

    def close_client(self):
        if self.client:
            self.client.close()

    # Inside MongoHandler in utils/mongo_handler.py
    def get_db(self, db_name):
        return self.client[db_name]
import os
import pymysql
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

# Shared MongoDB client
mongo_client = MongoClient(os.getenv("MONGO_HOST"))

def get_mysql_connection(use_db=True):
    '''Returns a new connection to the MySQL database.'''
    kwargs = {
        "host": os.getenv("MYSQL_HOST"),
        "user": os.getenv("MYSQL_USER") or "root",
        "password": os.getenv("MYSQL_USER_PASSWORD") or os.getenv("MYSQL_ROOT_PASSWORD"),
        "port": int(os.getenv("MYSQL_PORT") or 3306),
    }
    if use_db:
        kwargs["database"] = os.getenv("MYSQL_DATABASE", "tic_tac_toe_iiith")
    return pymysql.connect(**kwargs)

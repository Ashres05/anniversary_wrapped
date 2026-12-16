import os

from pymongo import MongoClient
from pymongo.database import Database

from functools import lru_cache
from dotenv import load_dotenv

load_dotenv()

@lru_cache(maxsize=1)
def get_client() -> MongoClient:
    uri = os.environ["MONGODB_URI"]
    return MongoClient(
        uri,
        maxPoolSize=10,
        serverSelectionTimeoutMS=5000
    )

def get_db() -> Database:
    client = get_client()
    db_name = os.environ["MONGODB_DATABASE_NAME"]
    return client[db_name]

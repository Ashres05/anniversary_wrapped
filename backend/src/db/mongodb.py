from functools import lru_cache

from pymongo import MongoClient
from pymongo.database import Database
from src.config import get_settings

SETTINGS = get_settings()

@lru_cache(maxsize=1)
def get_client() -> MongoClient:
    return MongoClient(
        SETTINGS.mongodb_uri.get_secret_value(),
        maxPoolSize=10,
        serverSelectionTimeoutMS=5000
    )

def get_db() -> Database:
    client = get_client()
    db_name = SETTINGS.mongodb_database_name
    return client[db_name]

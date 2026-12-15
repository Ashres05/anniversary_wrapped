import os
import warnings
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

import yaml
from pymongo import MongoClient
from pymongo.database import Database
from parsers.sms import parse_sms
from parsers.instagram import parse_instagram

DATA_FOLDER = Path(__file__).parent / "data"
CONFIG_FOLDER = Path(__file__).parent / "config"

SMS_DB_NAME = "sms.db"
INSTAGRAM_FOLDER_NAME = "instagram"
CONFIG_NAME = "config.yaml"

SMS_DB_PATH = DATA_FOLDER / SMS_DB_NAME
INSTAGRAM_FOLDER_PATH = DATA_FOLDER / INSTAGRAM_FOLDER_NAME
CONFIG_PATH = CONFIG_FOLDER / CONFIG_NAME

load_dotenv()

def _stage_and_create_collection(db: Database, name: str, data: list[dict]) -> None:
    """
    Stages and creates a collection in database (db) of name and given data.
    Stages before dropping data in a creation for ACID compliance.
    Args:
        db (Database): _description_
        name (str): _description_
        data (list[dict]): _description_
    """
    if not data:
        warnings.warn(f"ETL Warning: No rows inserted into collection '{name}'.")
        return
    
    data_clean = [d for d in data if isinstance(d.get("timestamp"), datetime)]
    diff = len(data) - len(data_clean)
    if diff:
        warnings.warn(
            f"ETL Warning: Collection '{name}' had data with no timestamp attribute or datetime timestamp. {diff} rows were dropped."
        )
    
    stage_name = f"{name}_staged"
    stage = db[stage_name]
    
    stage.drop() # Drop stage to remove old data
    if data_clean:
        stage.insert_many(data_clean)
    stage.create_index("timestamp")
    stage.rename(name, dropTarget=True) # Switches from stage to target name in Mongo


def main() -> None:
    uri = os.getenv("MONGODB_URI")
    database = os.getenv("MONGODB_DATABASE_NAME")
    sms_collection_name = os.getenv("MONGODB_COLLECTION_SMS")
    ig_collection_name = os.getenv("MONGODB_COLLECTION_INSTAGRAM")
    
    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    handle_id = config["handle_id"]
    
    sms = parse_sms(SMS_DB_PATH, handle_id)
    ig = parse_instagram(INSTAGRAM_FOLDER_PATH)    
    
    with MongoClient(uri) as cluster:
        db = cluster[database]
        _stage_and_create_collection(db, sms_collection_name, sms)
        _stage_and_create_collection(db, ig_collection_name, ig)

if __name__ == "__main__":
    main()

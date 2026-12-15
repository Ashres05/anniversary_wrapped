import os
from pathlib import Path
from dotenv import load_dotenv

import yaml
from pymongo import MongoClient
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
        
        sms_collection = db[sms_collection_name]
        ig_collection = db[ig_collection_name]
        
        # Truncate before insert
        sms_collection.delete_many({})
        ig_collection.delete_many({})
        
        if sms:
            sms_collection.insert_many(sms)
        else:
            raise Warning("ETL Warning: No rows inserted into sms.")
        
        if ig:
            ig_collection.insert_many(ig)
        else:
            raise Warning("ETL Warning: No rows inserted into sms.")

if __name__ == "__main__":
    main()

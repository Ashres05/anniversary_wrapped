import os
import re
import warnings
from datetime import datetime
from pathlib import Path

import yaml
from dotenv import load_dotenv
from parsers.instagram import parse_instagram
from parsers.sms import parse_sms
from parsers.utils import verify_path
from pymongo import MongoClient
from pymongo.database import Database

DATA_FOLDER = Path(__file__).parent / "data"
CONFIG_FOLDER = Path(__file__).parent / "config"

SMS_DB_NAME = "sms.db"
INSTAGRAM_FOLDER_NAME = "instagram"
CONFIG_NAME = "config.yaml"

SMS_DB_PATH = DATA_FOLDER / SMS_DB_NAME
INSTAGRAM_FOLDER_PATH = DATA_FOLDER / INSTAGRAM_FOLDER_NAME
CONFIG_PATH = CONFIG_FOLDER / CONFIG_NAME

load_dotenv()

def _stage_and_create_collection(
    db: Database,
    name: str,
    data: list[dict],
    *,
    requre_timestamp=True) -> None:
    """
    Stages and creates a collection in database (db) of name and given data.
    Stages before dropping data in a creation for ACID compliance.
    Args:
        db (Database): Pymongo Database
        name (str): Name of target collection
        data (list[dict]): Data to insert into target collection
    """
    if not data:
        warnings.warn(f"ETL Warning: No rows inserted into collection '{name}'.")
        return
    
    stage_name = f"{name}_staged"
    stage = db[stage_name]
    
    stage.drop() # Drop stage to remove old data
    if requre_timestamp:
        data_clean = [d for d in data if isinstance(d.get("timestamp"), datetime)]
        diff = len(data) - len(data_clean)
        if diff:
            warnings.warn(
                f"ETL Warning: Collection '{name}' had data with no timestamp attribute or datetime timestamp. {diff} rows to be dropped."
            )
        stage.create_index("timestamp")
        data = data_clean
    
    if not data:
        warnings.warn(f"ETL Warning: No valid rows left to insert into collection '{name}'.")
        return

    stage.insert_many(data)
    stage.rename(name, dropTarget=True) # Switches from stage to target name in Mongo


def get_summary(db: Database, config: dict, *, sms_name: str, ig_name: str) -> list[dict]:
    """
    Fetches summary used for backend KPI lookup.
    Args:
        db (Database): Pymongo Database
        config (dict): config/config.yaml dictionary
        sms_name (str): sms collection name
        ig_name (str): Instagram collection name

    Returns:
        list[dict]: List of 1 dict with KPIs from config queried from sms and IG collections,
                    the overall number of messages (IG and SMS), and number of reels.
    """
    sms = db[sms_name]
    ig = db[ig_name]
    
    sms_msg_num = sms.count_documents({"is_reaction": {"$ne": True}})
    ig_msg_num = ig.count_documents({"is_reaction": {"$ne": True}})
    
    prefix = re.escape("https://www.instagram.com/reel/")
    num_reels_sent = ig.count_documents({
        "is_share": True,
        "share_link": {"$regex": f"^{prefix}"}
    })

    summary = {
        "sms_msg_num": sms_msg_num,
        "ig_msg_num": ig_msg_num,
        "num_reels_sent": num_reels_sent
    }
    
    if not config.get("key_word_groups"):
        warnings.warn(
            f"ETL Warning: {CONFIG_PATH} has no 'key_word_groups'."
        )
        return [summary]
    
    for cohort_name, items in config["key_word_groups"].items():
        if not items:
            continue
        if cohort_name in summary:
            warnings.warn(f"Custom cohort '{cohort_name}' already exists in summary, is being skipped.")
            continue
        
        is_ranked = items.get("is_ranked", False)
        ranked_item_groups = []
        for item_name, words in items.items():
            if not words or item_name == "is_ranked":
                continue
            
            pattern = rf"\b(?:{'|'.join(re.escape(word) for word in words)})\b"
            sms_query_params = {
                "is_reaction": False,
                "$or": [{"body": {"$regex": pattern, "$options": "i"}} for word in words]
            }
            ig_query_params = {
                "is_reaction": False,
                "$or": [{"text": {"$regex": pattern, "$options": "i"}} for word in words]
            }
            ranked_item_groups.append({
                "name": item_name,
                "count": sms.count_documents(sms_query_params) + ig.count_documents(ig_query_params)
            })
        
        if is_ranked:
            ranked_item_groups.sort(key=lambda x: x["count"], reverse=True)
            for rank, item_group in enumerate(ranked_item_groups, start=1):
                item_group["cohort_rank"] = rank
        
        summary[cohort_name] = ranked_item_groups
    
    return [summary]


def main() -> None:
    uri = os.getenv("MONGODB_URI")
    database = os.getenv("MONGODB_DATABASE_NAME")
    sms_collection_name = os.getenv("MONGODB_COLLECTION_SMS")
    ig_collection_name = os.getenv("MONGODB_COLLECTION_INSTAGRAM")
    summary_collection_name = os.getenv("MONGODB_COLLECTION_SUMMARY")
    
    verified_config_path = verify_path(CONFIG_PATH)
    with verified_config_path.open("r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    if not config.get("handle_id"):
        raise AttributeError(
            f"ETL Error: {verified_config_path} has no handle_id (needed for Apple query)."
        )
    handle_id = config["handle_id"]
    
    sms = parse_sms(SMS_DB_PATH, handle_id)
    ig = parse_instagram(INSTAGRAM_FOLDER_PATH)    
    
    with MongoClient(uri) as cluster:
        db = cluster[database]
        _stage_and_create_collection(db, sms_collection_name, sms)
        _stage_and_create_collection(db, ig_collection_name, ig)
        summary = get_summary(
            db,
            config,
            sms_name=sms_collection_name, 
            ig_name=ig_collection_name
        )
        _stage_and_create_collection(
            db,
            summary_collection_name,
            summary,
            requre_timestamp=False
        )

if __name__ == "__main__":
    main()

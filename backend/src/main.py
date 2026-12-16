import os

from fastapi import FastAPI, APIRouter, HTTPException
from pymongo.collection import Collection

from src.db.mongodb import get_db

app = FastAPI()
router = APIRouter(prefix="/api")

DB = get_db()

SMS_COLLECTION = DB[os.getenv("MONGODB_COLLECTION_SMS")]
IG_COLLECTION = DB[os.getenv("MONGODB_COLLECTION_INSTAGRAM")]

@router.get("/wrapped")
def get_wrapped_metrics() -> dict:
    return get_message_stats()


def get_message_stats() -> dict:
    sms_msg_num = SMS_COLLECTION.count_documents({"is_reaction": False})
    ig_msg_num = IG_COLLECTION.count_documents({"is_reaction": False})

    stats = {
        "sms_msg_num": sms_msg_num,
        "ig_msg_num": ig_msg_num
    }
    return stats
    
app.include_router(router)
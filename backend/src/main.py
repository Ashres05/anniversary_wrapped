import os
from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException
from src.db.mongodb import get_db

app = FastAPI()
router = APIRouter(prefix="/api")

DB = get_db()

SUMMARY_COLLECTION = DB[os.getenv("MONGODB_COLLECTION_SUMMARY")]

@router.get("/wrapped")
def get_wrapped_metrics() -> dict:
    return SUMMARY_COLLECTION.find({})
    
app.include_router(router)

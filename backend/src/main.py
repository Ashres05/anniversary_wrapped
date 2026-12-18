import os
from functools import lru_cache

from fastapi import APIRouter, FastAPI, HTTPException, status
from pymongo.errors import (
    ConnectionFailure,
    ExecutionTimeout,
    NetworkTimeout,
    OperationFailure,
    PyMongoError,
    ServerSelectionTimeoutError,
)
from src.db.mongodb import get_db

app = FastAPI()
router = APIRouter(prefix="/api")

DB = get_db()
SUMMARY_COLLECTION = DB[os.getenv("MONGODB_COLLECTION_SUMMARY")]

@router.get("/health", status_code=status.HTTP_200_OK)
def health_check() -> dict:
    return {"status": "healthy"}


@router.get("/wrapped")
def get_cached_wrapped_metrics() -> list[dict]:
    try:
        wrapped = get_wrapped_metrics()
    except (ExecutionTimeout, NetworkTimeout):
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Internal server query timed out."
        )
    except (ServerSelectionTimeoutError, ConnectionFailure):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Internal server is currently unavailable."
        )
    except OperationFailure:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database operation failed."
        )
    except PyMongoError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal database error occured."
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error occured."
        )
    if not wrapped:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No metrics found in wrapped."
        )
    return wrapped

@lru_cache(maxsize=1)
def get_wrapped_metrics() -> list[dict]:
    return list(SUMMARY_COLLECTION.find({}, {"_id": 0}))

# TODO: Create admin endpoint to invalidate/reset cache.

app.include_router(router)

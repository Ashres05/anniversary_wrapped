from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent
ENV_FILE = BASE_DIR / ".env"

class Settings(BaseSettings):
    app_password: SecretStr
    mongodb_uri: SecretStr
    
    mongodb_database_name: str
    aws_s3_bucket: str
    mongodb_collection_summary: str
    mongodb_collection_sms: str
    mongodb_collection_instagram: str
    
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore"
    )

@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

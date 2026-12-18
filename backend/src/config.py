from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent
ENV_FILE = BASE_DIR / ".env"

class Settings(BaseSettings):
    # Required auth
    app_password: SecretStr
    mongodb_uri: SecretStr
    jwt_secret_key: SecretStr
    
    mongodb_database_name: str
    aws_s3_bucket: str
    mongodb_collection_summary: str
    mongodb_collection_sms: str
    mongodb_collection_instagram: str
    
    # Security config
    jwt_token_expiration_sec: int = 3600 # 60 minutes
    jwt_hash_algorithm: str = "HS256"
    
    # Environment type
    environment: str = "production"
    
    # CORS Origins, default for Localhost
    cors_origins: list[str] = [
        "http://localhost:3000",
    ]
    
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore"
    )
    

@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

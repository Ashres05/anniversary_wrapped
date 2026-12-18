from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, ValidationInfo, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent
ENV_FILE = BASE_DIR / ".env"

class Settings(BaseSettings):
    # Required auth
    app_password: SecretStr = Field(min_length=8)
    mongodb_uri: SecretStr = Field(min_length=1)
    jwt_secret_key: SecretStr
    
    mongodb_database_name: str = Field(min_length=1)
    aws_s3_bucket: str = Field(min_length=1)
    aws_s3_region: str = Field(min_length=1)
    mongodb_collection_summary: str = Field(min_length=1)
    mongodb_collection_sms: str = Field(min_length=1)
    mongodb_collection_instagram: str = Field(min_length=1)
    
    # Security config
    jwt_token_expiration_sec: int = 3600 # 60 minutes
    jwt_hash_algorithm: str = "HS256"
    
    # S3 config
    s3_image_url_expiration_sec: int = Field(default=3600, gt=0, le=604800)
    s3_allowed_image_types: tuple =  (".jpg", ".jpeg", ".png", ".webp", ".gif", ".heic")
    
    
    # Environment type
    environment: str = "production"
    
    # CORS Origins, default for Localhost
    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://localhost:5173"
    ]
    
    # Verify fields arent blank of whitespace
    @field_validator("app_password", "jwt_secret_key")
    @classmethod
    def reject_blank_secrets(cls, v: SecretStr, info: ValidationInfo) -> SecretStr:
        if not v.get_secret_value().strip():
            raise ValueError(f"Secret '{info.field_name}' cannot be blank or whitespace.")
        return v
    
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore"
    )
    

@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

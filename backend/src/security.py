import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from src.config import Settings, get_settings

bearer_scheme = HTTPBearer()

def verify_password(attempt: str, settings: Settings) -> bool:
    """
    Securely verifies input and app password in settings are equal.
    Args:
        attempt (str): inputted password field.
        settings (Settings): given settings.

    Returns:
        bool: whether the args are equal or not.
    """
    return secrets.compare_digest(
        attempt.strip().encode("utf-8"),
        settings.app_password.get_secret_value().strip().encode("utf-8")
    )


def generate_token(settings: Settings) -> str:
    expiration = datetime.now(UTC) + timedelta(seconds=settings.jwt_token_expiration_sec)
    payload = {
        "sub": "default",
        "exp": expiration
    }
    return jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_hash_algorithm
    )


def verify_token(
    creds: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
    settings: Annotated[Settings, Depends(get_settings)]
) -> None:
    try:
        jwt.decode(
            creds.credentials,
            settings.jwt_secret_key.get_secret_value(),
            algorithms=[settings.jwt_hash_algorithm]
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired. Please log in again."
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token is invalid."
        )

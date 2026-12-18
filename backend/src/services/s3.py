from functools import lru_cache

import boto3
from botocore.client import BaseClient
from botocore.config import Config
from src.config import get_settings

@lru_cache(maxsize=1)
def get_s3_client(region_name: str) -> BaseClient:
    return boto3.client(
        "s3",
        region_name=region_name,
        config=Config(signature_version="s3v4")
    )


def get_image_urls(
    bucket_name: str,
    region_name: str,
    prefix: str = "",
    expires_in: int | None = None
) -> list[dict[str, str]]:
    settings = get_settings()
    
    client = get_s3_client(region_name = region_name)
    paginator = client.get_paginator("list_objects_v2")
    pages = paginator.paginate(Bucket=bucket_name, Prefix=prefix)
    if not expires_in:
        expires_in = settings.s3_image_url_expiration_sec
    allowed_imgs = tuple(settings.s3_allowed_image_types)
    
    images = []
    for page in pages:
        for obj in page.get("Contents", []):
            key = obj["Key"]
            if key.endswith("/") or not key.lower().endswith(allowed_imgs):
                continue
            
            url = client.generate_presigned_url(
                ClientMethod="get_object",
                Params={"Bucket": bucket_name, "Key": key},
                ExpiresIn=expires_in
            )
            images.append({"key": key, "url": url})

    return images

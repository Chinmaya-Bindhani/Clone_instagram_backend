from functools import  lru_cache
import boto3
from  botocore.config import Config
from django.conf import settings
from botocore.exceptions import ClientError
#================================================

@lru_cache
def client():
    return boto3.client(
        "s3",
        endpoint_url=settings.S3_ENDPOINT_URL,
        aws_access_key_id=settings.S3_ACCESS_KEY,
        aws_secret_access_key=settings.S3_SECRET_KEY,
        region_name=settings.S3_REGION,
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": settings.S3_ADDRESSING_STYLE},
            request_checksum_calculation="when_required",
            response_checksum_validation="when_required",
        ),
    )

def presign_put(key, content_type, size, expires=900):
    return client().generate_presigned_url(
        "put_object",
        Params={
            "Bucket": settings.S3_RAW_BUCKET,
            "Key": key,
            "ContentType": content_type,
            "ContentLength": size,
        },
        ExpiresIn=expires,
    )

def head_raw(key):
    """Returns object metadata, or None if the object doesn't exist."""
    try:
        return client().head_object(Bucket=settings.S3_RAW_BUCKET, Key=key)
    except ClientError as e:
        if e.response["Error"]["Code"] in ("404", "NoSuchKey", "NotFound"):
            return None
        raise


def delete_raw(key):
    client().delete_object(Bucket=settings.S3_RAW_BUCKET, Key=key)


def public_url(key):
    return f"{settings.MEDIA_CDN_BASE_URL}/{key}"

def download_raw(key,path):
    client().download_file(settings.S3_RAW_BUCKET,key,path)

def upload_media(path,key,content_type):
    client().upload_file(
        path, settings.S3_MEDIA_BUCKET,key,
        ExtraArgs = {
            "ContentType":content_type,
            "CacheControl":"public, max-age=31536000, immutable",
        },
    )
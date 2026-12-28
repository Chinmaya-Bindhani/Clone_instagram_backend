import json
import os

import boto3
from botocore.config import Config
import environ
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
environ.Env.read_env(BASE_DIR / ".env.prod", overwrite=True)

MEDIA = os.environ["S3_MEDIA_BUCKET"]
RAW = os.environ["S3_RAW_BUCKET"]

s3 = boto3.client(
    "s3",
    endpoint_url=os.environ["S3_ENDPOINT_URL"],
    aws_access_key_id=os.environ["S3_ACCESS_KEY"],
    aws_secret_access_key=os.environ["S3_SECRET_KEY"],
    region_name=os.environ["S3_REGION"],
    config=Config(
        signature_version="s3v4",
        s3={"addressing_style": os.environ.get("S3_ADDRESSING_STYLE", "path")},
        request_checksum_calculation="when_required",
        response_checksum_validation="when_required",
    ),
)

policy = {
    "Version": "2012-10-17",
    "Statement": [{
        "Effect": "Allow",
        "Principal": {"AWS": ["*"]},
        "Action": ["s3:GetObject"],
        "Resource": [f"arn:aws:s3:::{MEDIA}/*"],
    }],
}
s3.put_bucket_policy(Bucket=MEDIA, Policy=json.dumps(policy))
print("policy set on", MEDIA)

s3.put_bucket_cors(
    Bucket=RAW,
    CORSConfiguration={
        "CORSRules": [{
            "AllowedOrigins": ["http://localhost:5173", "http://127.0.0.1:5173"],
            "AllowedMethods": ["GET", "PUT", "HEAD"],
            "AllowedHeaders": ["*"],
            "ExposeHeaders": ["ETag"],
            "MaxAgeSeconds": 3600,
        }]
    },
)
print("cors set on", RAW)


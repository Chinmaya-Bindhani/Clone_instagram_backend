import os
import boto3
import requests
from botocore.config import Config
import  environ
from pathlib import  Path

BASE_DIR = Path(__file__).resolve().parent.parent
environ.Env.read_env(BASE_DIR / '.env.prod')

RAW = os.environ["S3_RAW_BUCKET"]
MEDIA = os.environ["S3_MEDIA_BUCKET"]
CDN = os.environ["MEDIA_CDN_BASE_URL"]

s3 = boto3.client(
    "s3",
    endpoint_url=os.environ["S3_ENDPOINT_URL"],
    aws_access_key_id=os.environ["S3_ACCESS_KEY"],
    aws_secret_access_key=os.environ["S3_SECRET_KEY"],
    region_name=os.environ["S3_REGION"],
    config=Config(
        signature_version="s3v4",
        s3={"addressing_style": os.getenv("S3_ADDRESSING_STYLE", "path")},
        request_checksum_calculation="when_required",   # add
        response_checksum_validation="when_required",   # add
    ),
)

def step(n): print(f"\n== {n}")

def presign(key, ctype, size):
    return s3.generate_presigned_url(
        "put_object",
        Params={"Bucket": RAW, "Key": key, "ContentType": ctype, "ContentLength": size},
        ExpiresIn=300,
    )

step("1. credentials + both buckets reachable")
for b in (RAW, MEDIA):
    s3.head_bucket(Bucket=b)
    print(b, "OK")

step("2. presigned PUT, correct type and size (expect 200)")
key = "raw/test/hello.txt"
r = requests.put(presign(key, "text/plain", 5), data=b"hello",
                 headers={"Content-Type": "text/plain"})
print("status:", r.status_code)

step("3. wrong Content-Type (expect 403)")
r = requests.put(presign("raw/test/a.txt", "text/plain", 5), data=b"hello",
                 headers={"Content-Type": "application/x-msdownload"})
print("status:", r.status_code)

step("4. body bigger than the signed size (expect 403, if NOT then we rely on head_object)")
r = requests.put(presign("raw/test/b.txt", "text/plain", 5), data=b"a" * 1000,
                 headers={"Content-Type": "text/plain"})
print("status:", r.status_code)

step("5. head_object")
print("ContentLength:", s3.head_object(Bucket=RAW, Key=key)["ContentLength"], "(expect 5)")

step("6. public read: media bucket via r2.dev (expect 200)")
s3.put_object(Bucket=MEDIA, Key="processed/test/pub.txt", Body=b"public",
              ContentType="text/plain")
print("status:", requests.get(f"{CDN}/processed/test/pub.txt").status_code)

step("7. raw bucket must NOT be anonymously readable (expect 4xx)")
raw_url = f"{os.environ['S3_ENDPOINT_URL']}/{RAW}/{key}"
print("status:", requests.get(raw_url).status_code)

step("8. cleanup")
s3.delete_object(Bucket=RAW, Key=key)
s3.delete_object(Bucket=MEDIA, Key="processed/test/pub.txt")
print("done")
import io
import sys
import time

import requests
from PIL import Image

BASE = "http://127.0.0.1:8000/api"
H = {"Authorization": f"Bearer {sys.argv[1]}"}


def upload(color):
    buf = io.BytesIO()
    Image.new("RGB", (400, 300), color).save(buf, "PNG")
    data = buf.getvalue()
    info = requests.post(f"{BASE}/uploads/", headers=H,
                         json={"content_type": "image/png", "size": len(data)}).json()
    requests.put(info["upload_url"], data=data, headers=info["headers"]).raise_for_status()
    requests.post(f"{BASE}/uploads/{info['media_id']}/complete/", headers=H).raise_for_status()
    return info["media_id"]


ids = [upload("red"), upload("blue")]

print("== create post")
r = requests.post(f"{BASE}/posts/", headers=H, json={"caption": "my first post", "media_ids": ids})
print(r.status_code, r.json())
post_id = r.json()["id"]

print("== waiting for processing")
for _ in range(20):
    p = requests.get(f"{BASE}/posts/{post_id}/", headers=H).json()
    print("status:", p["status"])
    if p["status"] == "published":
        break
    time.sleep(1)

print("== post detail")
print(p)

print("== feed")
r = requests.get(f"{BASE}/posts/", headers=H)
print(r.status_code, [x["id"] for x in r.json()["results"]], "next:", r.json()["next"])
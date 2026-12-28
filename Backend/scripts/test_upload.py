import io
import sys

import requests
from PIL import Image

BASE = "http://127.0.0.1:8000/api"
headers = {"Authorization": f"Bearer {sys.argv[1]}"}   # pass the access token

buf = io.BytesIO()
Image.new("RGB", (200, 200), "red").save(buf, "PNG")
data = buf.getvalue()

print("== init")
r = requests.post(f"{BASE}/uploads/",
                  json={"content_type": "image/png", "size": len(data)},
                  headers=headers)
print(r.status_code, r.json())
r.raise_for_status()
info = r.json()

print("== PUT to storage")
r = requests.put(info["upload_url"], data=data, headers=info["headers"])
print(r.status_code)

print("== complete")
r = requests.post(f"{BASE}/uploads/{info['media_id']}/complete/", headers=headers)
print(r.status_code, r.json())
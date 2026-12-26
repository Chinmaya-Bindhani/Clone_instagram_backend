import io
import sys

import requests
from PIL import Image

BASE = "http://127.0.0.1:8000/api"
auth = (sys.argv[1], sys.argv[2])      # username password

buf = io.BytesIO()
Image.new("RGB", (200, 200), "red").save(buf, "PNG")
data = buf.getvalue()

print("== init")
r = requests.post(f"{BASE}/uploads/",
                  json={"content_type": "image/png", "size": len(data)}, auth=auth)
print(r.status_code, r.json())
r.raise_for_status()
info = r.json()

print("== PUT to storage")
r = requests.put(info["upload_url"], data=data, headers=info["headers"])
print(r.status_code)

print("== complete")
r = requests.post(f"{BASE}/uploads/{info['media_id']}/complete/", auth=auth)
print(r.status_code, r.json())
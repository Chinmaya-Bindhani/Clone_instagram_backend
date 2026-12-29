import sys
import requests

BASE = "http://127.0.0.1:8000/api"
H = {"Authorization": f"Bearer {sys.argv[1]}"}
POST = sys.argv[2]


def counts():
    p = requests.get(f"{BASE}/posts/{POST}/", headers=H).json()
    return p["like_count"], p["comment_count"], p["is_liked"]


print("== likes")
print("like     :", requests.post(f"{BASE}/posts/{POST}/like/", headers=H).json())
print("like again:", requests.post(f"{BASE}/posts/{POST}/like/", headers=H).json(), "(still 1)")
print("detail   :", counts(), "(1, 0, True)")
print("unlike   :", requests.delete(f"{BASE}/posts/{POST}/like/", headers=H).json())
print("unlike again:", requests.delete(f"{BASE}/posts/{POST}/like/", headers=H).json(), "(still 0)")

print("== comments")
c = requests.post(f"{BASE}/posts/{POST}/comments/", headers=H, json={"text": "top"}).json()
print("top-level:", c)
r1 = requests.post(f"{BASE}/posts/{POST}/comments/", headers=H,
                   json={"text": "reply 1", "parent_id": c["id"]}).json()
r2 = requests.post(f"{BASE}/posts/{POST}/comments/", headers=H,
                   json={"text": "reply to reply", "parent_id": r1["id"]}).json()
print("reply to reply -> parent_id:", r2["parent_id"], "(should equal", c["id"], ")")
print("detail:", counts(), "(0, 3, False)")

print("== lists")
print("top-level:", [x["text"] for x in requests.get(f"{BASE}/posts/{POST}/comments/", headers=H).json()["results"]])
print("replies  :", [x["text"] for x in requests.get(f"{BASE}/comments/{c['id']}/replies/", headers=H).json()["results"]])

print("== delete reply, then the top-level comment")
print(requests.delete(f"{BASE}/comments/{r2['id']}/", headers=H).status_code, counts(), "(0, 2, False)")
print(requests.delete(f"{BASE}/comments/{c['id']}/", headers=H).status_code, counts(), "(0, 0, False)")

print("== validation")
print("empty text:", requests.post(f"{BASE}/posts/{POST}/comments/", headers=H, json={"text": "  "}).status_code, "(400)")
print("bad parent:", requests.post(f"{BASE}/posts/{POST}/comments/", headers=H, json={"text": "x", "parent_id": 999999}).status_code, "(400)")
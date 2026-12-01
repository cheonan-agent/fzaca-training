# step01/chat_client.py
import requests

BASE = "http://127.0.0.1:8000"

for q in ["연차는 며칠이야?", "그럼 신청은 언제까지 해?"]:
    r = requests.post(f"{BASE}/chat", json={"session_id": "test01", "message": q}, timeout=120)
    print(r.status_code, r.json())

r = requests.get(f"{BASE}/chat/test01/history", timeout=5)
print(r.status_code, len(r.json()), [m["role"] for m in r.json()])

r = requests.post(f"{BASE}/chat", json={"session_id": "test01", "message": "   "}, timeout=5)
print(r.status_code, r.json())

r = requests.post(f"{BASE}/chat", json={"session_id": "test01"}, timeout=5)
try:
    print(r.status_code, r.json()["detail"][0]["msg"])
except:
    pass
r = requests.delete(f"{BASE}/chat/test01", timeout=5)
print(r.status_code)
r = requests.get(f"{BASE}/chat/test01/history", timeout=5)
print(r.status_code, r.json())
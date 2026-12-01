# step01/sync_client.py
import time

import requests

start = time.perf_counter()
for _ in range(3):
    requests.get("http://127.0.0.1:8000/async-wait", timeout=10)
print(f"requests로 3번 순서대로: {time.perf_counter() - start:.1f}초")
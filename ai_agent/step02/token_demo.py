# step02/token_demo.py
import tiktoken

enc = tiktoken.get_encoding("o200k_base")

samples = [
    "What can i do for you?",
    "아 배고프잖슴~",
    "집에 가고 싶다면 운영사무소에 연락을 해야됨.",
]
for text in samples:
    tokens = enc.encode(text)
    print(f"{len(text):>3}글자 → {len(tokens):>3}토큰 | {text}")

print(enc.encode("연차"))
print([enc.decode([t]) for t in enc.encode("전자결재")])
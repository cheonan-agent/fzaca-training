# step02/token_demo.py
import tiktoken

enc = tiktoken.get_encoding("o200k_base")

samples = [
    "How many vacation days do I have?",
    "연차는 며칠이야?",
    "연차는 사용일 3일 전까지 전자결재로 신청해야 한다.",
]
for text in samples:
    tokens = enc.encode(text)
    print(f"{len(text):>3}글자 → {len(tokens):>3}토큰 | {text}")

print(enc.encode("연차"))
print([enc.decode([t]) for t in enc.encode("전자결재")])
# step02/prompt_demo.py
from app.prompts import load_prompt

prompt = load_prompt("system", company="에이랩 주식회사")
print(prompt)
print("-" * 30)
print(len(prompt), "글자")

try:
    load_prompt("system")
except ValueError as e:
    print("에러:", e)
# step02/effort_test.py
import time

from openai import OpenAI

from app.config import MODEL_NAME

client = OpenAI()

RULE = """[에이랩 주식회사 제2조 연차 휴가]
입사 1년 미만 직원은 매월 1일의 연차가 발생한다.
입사 1년 이상 직원은 연 15일의 연차가 부여된다.
연차는 사용일 3일 전까지 전자결재로 신청해야 한다."""

QUESTION = "입사 8개월 됐고 지금까지 연차를 2일 썼어. 다음 주에 7일 연속으로 쉴 수 있어?"

for effort in ["none", "low", "medium"]:
    start = time.perf_counter()
    r = client.responses.create(
        model=MODEL_NAME,
        instructions=f"아래 규정만 근거로 짧게 답한다.\n\n{RULE}",
        input=QUESTION,
        reasoning={"effort": effort},
    )
    elapsed = time.perf_counter() - start
    u = r.usage
    print(f"[{effort}] {elapsed:.1f}초 | 출력 {u.output_tokens} (추론 {u.output_tokens_details.reasoning_tokens})")
    print(f"  {r.output_text}\n")
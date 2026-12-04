# evals/graders.py
from app.guards import check_answer, check_sources_exist
from app.schemas import ChatAnswer


def grade_rule(item: dict, ans: ChatAnswer, context: str | None = None) -> list[str]:
    """기대값과 형식 규칙으로 채점한다. 실패 이유 목록을 돌려준다. 빈 리스트면 통과."""
    expected = item["expected"]
    fails = []
    if "category" in expected and ans.category != expected["category"]:
        fails.append(f"분류 {ans.category} (기대 {expected['category']})")
    if "found_in_rules" in expected and ans.found_in_rules != expected["found_in_rules"]:
        fails.append(f"found_in_rules {ans.found_in_rules} (기대 {expected['found_in_rules']})")
    for group in expected.get("must_include", []):
        if not any(word in ans.answer for word in group.split("|")):
            fails.append(f"'{group}' 없음")
    for word in expected.get("must_not_include", []):
        if word in ans.answer:
            fails.append(f"'{word}' 들어 있음")
    fails += check_answer(ans)
    if context:  # 근거가 있으면, 답변이 든 조항이 그 근거 안에 실제로 있는지 본다
        fails += check_sources_exist(ans, context)
    return fails


async def grade_judge(item: dict, ans: ChatAnswer, context: str | None = None) -> list[str]:
    """LLM 채점자로 채점한다. context는 답변을 만들 때 넣은 근거와 같아야 한다."""
    from app.judge import judge_answer  # 여기서 불러오면 grade_rule만 쓰는 테스트는 API 키 없이 돌아간다

    result = await judge_answer(item["question"], context, ans.answer)
    fails = []
    if not result.grounded:
        fails.append(f"근거 없는 내용: {result.reason}")
    if not result.answers_question:
        fails.append(f"질문에 맞지 않음: {result.reason}")
    return fails
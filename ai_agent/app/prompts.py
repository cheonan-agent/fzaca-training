# app/prompts.py
from pathlib import Path

PROMPT_DIR = Path(__file__).parent.parent / "prompts"


def load_prompt(name: str, **values: str) -> str:
    """prompts/{name}.md를 읽고 {{키}} 자리를 값으로 채운다."""
    text = (PROMPT_DIR / f"{name}.md").read_text(encoding="utf-8").strip()
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    if "{{" in text:
        raise ValueError(f"{name}.md에 채우지 않은 자리가 남아 있다")
    return text
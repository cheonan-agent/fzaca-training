# app/rag/splitter.py
import re

from langchain_core.documents import Document

# 줄 맨 앞의 "제24조 (연차 유급휴가)" 를 찾는다. 괄호 안은 조항 제목이다.
ARTICLE_PATTERN = re.compile(r"^(제\d+조)\s*\(([^)]*)\)", re.MULTILINE)
CHAPTER_PATTERN = re.compile(r"^(제\d+장\s*\S.*)$", re.MULTILINE)
PAGE_NUMBER = re.compile(r"^\s*\d+\s*/\s*\d+\s*$", re.MULTILINE)  # PDF 바닥글 "2 / 5"


def split_by_article(docs: list[Document]) -> list[Document]:
    """문서를 조항 하나 = 청크 하나로 자른다. 메타데이터에 조항 번호·제목·장을 붙인다."""
    text = "\n".join(d.page_content for d in docs)  # 페이지를 넘어가는 조항이 있어 먼저 합친다
    text = PAGE_NUMBER.sub("", text)  # 쪽 번호 줄은 내용이 아니므로 지운다
    source = docs[0].metadata.get("source", "") if docs else ""
    matches = list(ARTICLE_PATTERN.finditer(text))

    chunks = []
    for i, m in enumerate(matches):
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end]
        # 다음 장 제목("제5장 출장과 비용")이 끝에 붙어 있으면 잘라 낸다
        next_chapter = CHAPTER_PATTERN.search(body)
        if next_chapter:
            body = body[: next_chapter.start()]
        # 이 조항이 속한 장: 조항 앞쪽에서 가장 마지막에 나온 장 제목
        chapters = CHAPTER_PATTERN.findall(text[:start])
        chunks.append(
            Document(
                page_content=" ".join(body.split()),  # 줄바꿈·여러 칸 공백을 한 칸으로
                metadata={
                    "source": source,
                    "article": m.group(1),
                    "title": m.group(2),
                    "chapter": chapters[-1].strip() if chapters else "",
                },
            )
        )
    return chunks


def add_chapter_header(chunks: list[Document]) -> list[Document]:
    """조항 앞에 장 이름을 머리말로 붙인다. 예: '[제4장 휴가와 휴직] 제29조 (병가) …' (STEP 04 3장 실험 → 8장 적용)"""
    return [
        Document(page_content=f"[{c.metadata['chapter']}] {c.page_content}" if c.metadata["chapter"] else c.page_content,
                 metadata=c.metadata)
        for c in chunks
    ]
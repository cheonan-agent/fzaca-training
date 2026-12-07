# app/rag/hwp_loader.py
"""
app/rag/hwp_loader.py — 한글(HWP) 문서 로더 (직접 만든 문서 로더)

LangChain에는 HWP 로더가 기본으로 들어 있지 않다. 그래서 '문서 로더를 직접 만드는 법'을 배우기 좋은 예다.

문서 로더 만들기의 규칙은 딱 하나다.
  BaseLoader를 상속하고, lazy_load()에서 Document를 하나씩 내보내면(yield) 된다.
  → load(), lazy_load(), load_and_split()은 BaseLoader가 알아서 만들어 준다.

HWP 파일(.hwp, 'HWP 5.0' 형식)의 생김새
  ┌─ OLE 복합 파일 (파일 안에 작은 파일들이 들어 있는 구조. 옛 MS Office .doc와 같은 방식)
  │   ├─ FileHeader        : 버전, '압축했는가' 표시
  │   ├─ DocInfo           : 글꼴, 스타일 정보
  │   └─ BodyText/
  │        ├─ Section0     : 본문 (zlib으로 압축된 '레코드'들의 나열)
  │        └─ Section1 …   : 구역이 여러 개면 여러 개
  └─ 레코드(record) = [머리말 4바이트: 종류·길이] + [내용]
       종류 67(HWPTAG_PARA_TEXT) = 문단의 글자  ← 우리가 꺼낼 것

※ 최신 한글의 기본 저장 형식인 .hwpx(XML을 압축한 형식)는 이 로더로 읽지 못한다.
   한글에서 '다른 이름으로 저장 → HWP 문서(*.hwp)'로 바꿔서 쓰자.

준비: uv add olefile
"""

import struct
import zlib
from collections.abc import Iterator
from pathlib import Path

import olefile
from langchain_core.document_loaders import BaseLoader
from langchain_core.documents import Document

HWPTAG_PARA_TEXT = 67   # 문단 글자 레코드의 종류 번호 (HWP 5.0 공개 문서에 정해진 값)

# 글자 대신 들어 있는 '제어 문자'. 표·그림 같은 개체 자리 표시로, 글자 8칸(16바이트)을 차지한다.
EXTENDED_CONTROLS = {1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23}


class HWPLoader(BaseLoader):
    """HWP 5.0 파일을 읽어 구역(Section)마다 Document 하나를 만든다."""

    def __init__(self, file_path: str | Path):
        self.file_path = Path(file_path)

    # ── 이것만 만들면 load()도 자동으로 생긴다 ──────────────────────
    def lazy_load(self) -> Iterator[Document]:
        with olefile.OleFileIO(str(self.file_path)) as ole:
            compressed = self._is_compressed(ole)
            sections = sorted(
                (s for s in ole.listdir() if s[0] == "BodyText"),
                key=lambda s: int(s[1].replace("Section", "")),   # Section0, Section1, … 순서대로
            )
            for index, section in enumerate(sections):
                data = ole.openstream(section).read()
                if compressed:
                    data = zlib.decompress(data, -15)   # -15 = 머리말 없는 zlib(raw deflate) 형식
                text = self._extract_text(data)
                yield Document(
                    page_content=text,
                    metadata={"source": self.file_path.as_posix(), "section": index, "total_sections": len(sections)},
                )

    # ── 아래는 HWP 형식을 읽는 도우미 ─────────────────────────────
    @staticmethod
    def _is_compressed(ole: olefile.OleFileIO) -> bool:
        header = ole.openstream("FileHeader").read()
        properties = struct.unpack_from("<I", header, 36)[0]   # 36번째 바이트부터 4바이트 = 속성 값
        return bool(properties & 1)                            # 첫 번째 비트가 1이면 압축됨

    @staticmethod
    def _extract_text(data: bytes) -> str:
        paragraphs = []
        pos = 0
        while pos + 4 <= len(data):
            header = struct.unpack_from("<I", data, pos)[0]
            tag_id = header & 0x3FF            # 아래 10비트: 레코드 종류
            size = (header >> 20) & 0xFFF      # 위 12비트: 내용 길이
            pos += 4
            if size == 0xFFF:                  # 길이가 4095 이상이면 다음 4바이트에 진짜 길이가 있다
                size = struct.unpack_from("<I", data, pos)[0]
                pos += 4
            if tag_id == HWPTAG_PARA_TEXT:
                paragraphs.append(HWPLoader._decode_para_text(data[pos : pos + size]))
            pos += size
        return "\n".join(p for p in paragraphs if p.strip())

    @staticmethod
    def _decode_para_text(raw: bytes) -> str:
        """문단 글자(UTF-16LE)에서 제어 문자를 걸러 내고 글자만 남긴다."""
        chars = []
        i = 0
        while i + 2 <= len(raw):
            code = struct.unpack_from("<H", raw, i)[0]
            if code in EXTENDED_CONTROLS:
                i += 16              # 개체 자리 표시: 8글자(16바이트) 건너뛰기
                continue
            if code in (10, 13):     # 줄바꿈, 문단 끝
                chars.append("\n" if code == 10 else "")
            elif code >= 32:         # 일반 글자
                chars.append(chr(code))
            i += 2
        return "".join(chars).strip()

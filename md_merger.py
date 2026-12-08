# ==========================================
# dependencies = [
#    "fpdf2>=2.9.0",
#    "markdown>=3.11.4",
#]
# ==========================================


import re
from pathlib import Path
from datetime import datetime

import markdown
from fpdf import FPDF, FontFace, TextStyle


SOURCE_DIR = Path(r"C:\Users\ddm\Downloads\step2")
OUTPUT_PDF = Path(r"C:\Users\ddm\Downloads\step2\merged_2.pdf")

FONT_DIR = Path(r"C:\Windows\Fonts")
FONT_REGULAR = FONT_DIR / "malgun.ttf"
FONT_BOLD = FONT_DIR / "malgunbd.ttf"


# ==========================================
# HTML 전처리
# ==========================================

CELL_RE = re.compile(r"(<(t[dh])(?:\s[^>]*)?>)(.*?)(</\2>)", re.S | re.I)
BR_RE = re.compile(r"<br\s*/?>", re.I)
TAG_RE = re.compile(r"<[^>]+>")


def flatten_table_cells(html: str) -> str:
    """<td>/<th> 내부의 인라인 태그(code, strong, a, br 등)를 제거해 순수 텍스트로 만든다."""

    def repl(m):
        inner = BR_RE.sub(" ", m.group(3))
        inner = TAG_RE.sub("", inner).strip()
        return f"{m.group(1)}{inner}{m.group(4)}"

    return CELL_RE.sub(repl, html)


# ==========================================
# PDF 생성 클래스
# ==========================================

class MarkdownPDF(FPDF):

    def __init__(self):
        super().__init__(orientation="P", unit="mm", format="A4")

        self.set_auto_page_break(auto=True, margin=15)

        # 한글 폰트 등록
        self.add_font("Malgun", fname=str(FONT_REGULAR))
        self.add_font("Malgun", style="B", fname=str(FONT_BOLD))

    def add_markdown_file(self, file_path: Path):

        self.add_page()

        modified_date = datetime.fromtimestamp(
            file_path.stat().st_mtime
        ).strftime("%Y-%m-%d %H:%M:%S")

        # 파일명
        self.set_font("Malgun", style="B", size=18)
        self.multi_cell(0, 10, file_path.name)

        # 수정 날짜
        self.set_font("Malgun", size=9)
        self.set_text_color(120, 120, 120)
        self.cell(0, 7, f"수정일: {modified_date}", new_x="LMARGIN", new_y="NEXT")

        self.set_text_color(0, 0, 0)
        self.ln(3)

        # 구분선
        self.line(
            self.l_margin,
            self.get_y(),
            self.w - self.r_margin,
            self.get_y()
        )
        self.ln(5)

        # Markdown 읽기
        md_text = file_path.read_text(encoding="utf-8")

        # Markdown → HTML
        html = markdown.markdown(
            md_text,
            extensions=[
                "tables",
                "fenced_code",
                "nl2br",
            ]
        )

        # 표 셀 내부 인라인 태그 제거 (fpdf2 제한 회피)
        html = flatten_table_cells(html)

        # HTML → PDF
        self.write_html(
            html,
            font_family="Malgun",
            tag_styles={
                # 코드 블록의 폰트
                "pre": TextStyle(font_family="Malgun"),
                # 인라인 코드의 폰트
                "code": FontFace(family="Malgun"),
            }
        )


# ==========================================
# Markdown 파일 검색
# ==========================================

md_files = sorted(
    SOURCE_DIR.rglob("*.md"),
    key=lambda file: file.stat().st_mtime
)

if not md_files:
    raise FileNotFoundError(
        f"Markdown 파일이 없습니다: {SOURCE_DIR}"
    )


# ==========================================
# PDF 생성
# ==========================================

pdf = MarkdownPDF()

for index, md_file in enumerate(md_files, start=1):

    print(f"[{index}/{len(md_files)}] 처리 중: {md_file.name}")

    pdf.add_markdown_file(md_file)

pdf.output(str(OUTPUT_PDF))

print("=" * 50)
print("PDF 생성 완료!")
print(f"파일 수: {len(md_files)}")
print(f"저장 위치: {OUTPUT_PDF}")

# step03/load_pdf.py — 2장: PDF 읽기 (pypdf로 페이지마다 글자 꺼내기)
from pypdf import PdfReader

reader = PdfReader("data/docs/alab_rules.pdf")
print("페이지 수:", len(reader.pages))

for i, page in enumerate(reader.pages):
    text = page.extract_text()
    print(f"- {i + 1}쪽 / {len(text)}자")

print("\n2쪽 끝부분:\n", reader.pages[1].extract_text()[-200:])
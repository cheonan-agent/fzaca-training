# step04/bm25_basic.py — 4장: 한국어 낱말 자르기와 BM25 점수 (API 없이 돈다)
from kiwipiepy import Kiwi
from rank_bm25 import BM25Okapi

KEEP_TAGS = ("NN", "NP", "VV", "VA", "XR", "SL", "SN", "SH")
kiwi = Kiwi()


def kiwi_tokenize(text: str) -> list[str]:
    return [t.form for t in kiwi.tokenize(text) if t.tag.startswith(KEEP_TAGS)]


# ① 띄어쓰기로 자르기 vs 형태소로 자르기
sample = "연차는 사용 예정일 3일 전까지 신청해야 한다."
print("① 띄어쓰기:", sample.split())
print("   형태소  :", kiwi_tokenize(sample))

# ② 작은 문서 세 개로 BM25 점수 보기
docs = ["연차는 3일 전까지 신청한다.", "출장비는 7일 안에 정산한다.", "점심시간은 12시부터다."]
question = "연차 신청"
space_bm25 = BM25Okapi([d.split() for d in docs])
kiwi_bm25 = BM25Okapi([kiwi_tokenize(d) for d in docs])
print(f"\n② 질문 '{question}'의 문서별 점수")
print("   띄어쓰기:", [round(float(s), 3) for s in space_bm25.get_scores(question.split())])
print("   형태소  :", [round(float(s), 3) for s in kiwi_bm25.get_scores(kiwi_tokenize(question))])

# ③ 형태소 분석기도 틀린다 — 같은 말을 다르게 자른다
print("\n③ 같은 낱말, 다른 자르기")
for text in ["할머니가 돌아가시면 경조금은 얼마야?", "제65조 (경조금) 경조사가 있는 직원에게", "비밀번호는 며칠마다 바꿔야 해?", "제52조 (비밀번호) 업무 시스템의 비밀번호는", "육아휴직은 얼마나 쓸 수 있어?"]:
    print(f"   {text:<24} → {kiwi_tokenize(text)}")

# ④ 사용자 사전(corpus)에 낱말을 넣으면 한 덩어리로 자른다
for word in ["경조금", "비밀번호", "육아휴직"]:
    kiwi.add_user_word(word, "NNG")
print("\n④ 사용자 사전을 넣은 뒤")
for text in ["할머니가 돌아가시면 경조금은 얼마야?", "제65조 (경조금) 경조사가 있는 직원에게", "비밀번호는 며칠마다 바꿔야 해?", "제52조 (비밀번호) 업무 시스템의 비밀번호는", "육아휴직은 얼마나 쓸 수 있어?"]:
    print(f"   {text:<24} → {kiwi_tokenize(text)}")
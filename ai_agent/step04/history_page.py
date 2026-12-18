# 확장 1 — step04/history_page.py
import pandas as pd
import streamlit as st

st.title("📊 검색 점수 기록판")
df = pd.read_csv("evals/history.csv", encoding="utf-8-sig")
st.dataframe(df, use_container_width=True)

latest = df.drop_duplicates("label", keep="last").set_index("label")  # label마다 마지막 기록
st.subheader("label별 Hit · MRR")
st.bar_chart(latest[["hit", "mrr"]])
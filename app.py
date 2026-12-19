import streamlit as st

st.set_page_config(
    page_title="LastChance AI",
    page_icon="📦",
    layout="wide"
)

st.title("📦 LastChance AI")
st.subheader("AI 기반 재고 및 할인 전략 추천 서비스")

st.write("""
판매 데이터를 바탕으로 미래 수요를 예측하고,
재고 상황에 적합한 할인 전략을 추천합니다.
""")

st.info("LastChance AI에 오신 것을 환영합니다!")

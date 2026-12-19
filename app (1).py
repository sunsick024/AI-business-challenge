import streamlit as st
import pandas as pd
import numpy as np
import joblib
from datetime import datetime, timedelta

st.set_page_config(
    page_title="LastChance AI",
    page_icon="📦",
    layout="wide"
)
def check_password():
    if st.session_state.get("authenticated", False):
        return True

    st.title("🔒 LastChance AI")
    password = st.text_input(
        "서비스 접속 비밀번호",
        type="password"
    )

    if st.button("로그인"):
        if password == st.secrets["APP_PASSWORD"]:
            st.session_state["authenticated"] = True
            st.rerun()
        else:
            st.error("비밀번호가 올바르지 않습니다.")

    return False


if not check_password():
    st.stop()

@st.cache_resource
def load_files():
    model = joblib.load("lastchance_model.pkl")
    info = joblib.load("lastchance_info.pkl")
    return model, info

import sklearn
st.write("실제 sklearn 버전:", sklearn.__version__)
model, info = load_files()

st.title("📦 LastChance AI")
st.subheader("AI 기반 재고 및 할인 전략 추천 서비스")
st.write("미래 수요를 예측하고 재고 상황에 적합한 할인 전략을 분석합니다.")

st.divider()

# 상품 선택
items = sorted(info["item_mapping"].keys())

st.header("1. 상품 및 재고 정보 입력")

item = st.selectbox("상품 선택", items)

col1, col2 = st.columns(2)

with col1:
    inventory = st.number_input(
        "현재 재고량 (개)",
        min_value=1,
        value=100
    )

    days = st.number_input(
        "판매 가능 기간 (일)",
        min_value=1,
        max_value=28,
        value=3
    )

with col2:
    unit_cost = st.number_input(
        "상품 1개당 원가 ($)",
        min_value=0.01,
        value=1.80,
        step=0.10
    )

    target = st.slider(
        "목표 재고 소진율 (%)",
        min_value=10,
        max_value=100,
        value=60
    )

# 상품 정보
latest = info["latest_features"][item]
history = list(info["sales_history"][item])
avg_price = info["avg_prices"][item]
original_price = float(latest["sell_price"])

st.write(f"**현재 기준 판매가격: ${original_price:.2f}**")

# 미래 수요 예측 함수
def forecast(discount_rate):

    price = original_price * (1 - discount_rate)
    price_ratio = price / avg_price

    sales_history = history.copy()
    predictions = []

    latest_day = int(latest["day_num"])

    for i in range(1, int(days) + 1):

        day_num = latest_day + i
        future_date = datetime(2011, 1, 29) + timedelta(days=day_num - 1)

        features = latest.copy()

        features["sell_price"] = price
        features["price_ratio"] = price_ratio
        features["day_num"] = day_num
        features["day_of_week"] = future_date.weekday()
        features["month"] = future_date.month

        features["lag_1"] = sales_history[-1]
        features["lag_7"] = sales_history[-7]
        features["rolling_mean_7"] = np.mean(sales_history[-7:])
        features["rolling_mean_28"] = np.mean(sales_history[-28:])

        X = pd.DataFrame([features])[info["feature_cols"]]

        predicted = float(model.predict(X)[0])
        predicted = max(0, predicted)

        predictions.append(predicted)
        sales_history.append(predicted)

    return sum(predictions)

# 시나리오 분석
if st.button("🔍 할인 전략 분석하기", type="primary"):

    scenarios = []

    for name, discount in [
        ("기존 가격", 0.0),
        ("10% 할인", 0.1),
        ("20% 할인", 0.2)
    ]:

        demand = forecast(discount)
        actual_sales = min(inventory, demand)

        price = original_price * (1 - discount)
        revenue = actual_sales * price
        profit = actual_sales * (price - unit_cost)
        sellthrough = actual_sales / inventory * 100

        scenarios.append({
            "할인 전략": name,
            "예상 수요": demand,
            "예상 판매량": actual_sales,
            "예상 매출 ($)": revenue,
            "예상 이익 ($)": profit,
            "재고 소진율 (%)": sellthrough
        })

    result = pd.DataFrame(scenarios)

    st.divider()
    st.header("2. 할인 전략 비교")

    st.dataframe(
        result.round(2),
        use_container_width=True,
        hide_index=True
    )

    st.header("3. AI 추천 전략")

    eligible = result[
        result["재고 소진율 (%)"] >= target
    ]

    if len(eligible) > 0:
        best = eligible.loc[
            eligible["예상 이익 ($)"].idxmax()
        ]

        st.success(
            f"추천 전략: {best['할인 전략']}"
        )

        st.write(
            f"예상 이익: ${best['예상 이익 ($)']:.2f}"
        )

        st.write(
            f"예상 재고 소진율: {best['재고 소진율 (%)']:.2f}%"
        )

    else:
        best = result.loc[
            result["재고 소진율 (%)"].idxmax()
        ]

        st.warning(
            "설정한 목표 재고 소진율을 달성하는 전략이 없습니다."
        )

        st.write(
            f"가장 높은 소진율을 보이는 전략: {best['할인 전략']}"
        )

    st.caption(
        "※ 예측 결과는 과거 판매 패턴과 가격 정보를 이용한 시나리오 추정치입니다. "
        "실제 할인에 따른 인과적 판매 증가를 보장하지 않습니다."
    )

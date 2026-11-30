
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from sklearn.preprocessing import QuantileTransformer

# ==========================================
# 1. 페이지 설정
# ==========================================

st.set_page_config(
    page_title="팔 각도와 부상 데이터 분석",
    page_icon="📊",
    layout="wide"
)

st.title("📊 팔 각도와 부상 데이터 분석")

st.markdown("""
팔 각도와 부상 데이터의 분포를 분위수 변환으로 정규화하여
데이터가 몰려 있는 구간을 더 자세히 살펴봅니다.
""")

# ==========================================
# 2. 데이터 불러오기
# ==========================================

SHEET_ID = "1I0jc_dkPFAqInxhxaKKccfLjQ8na9TKx"
GID = "1503298569"

DATA_URL = (
    f"https://docs.google.com/spreadsheets/d/"
    f"{SHEET_ID}/export?format=csv&gid={GID}"
)


@st.cache_data(ttl=3600)
def load_data():

    df = pd.read_csv(DATA_URL)

    if df.shape[1] <= 10:
        raise ValueError(
            f"데이터 열이 부족합니다. 현재 {df.shape[1]}개 열입니다."
        )

    result = pd.DataFrame({
        "선수명": df.iloc[:, 1],
        "팔각도": df.iloc[:, 6],
        "부상횟수": df.iloc[:, 9],
        "부상일수": df.iloc[:, 10]
    })

    for col in ["팔각도", "부상횟수", "부상일수"]:
        result[col] = pd.to_numeric(
            result[col],
            errors="coerce"
        )

    result["선수명"] = result["선수명"].astype(str).str.strip()

    result = result[
        (result["선수명"] != "") &
        (result["선수명"] != "nan")
    ].copy()

    # 팔 각도 -180~180도 유지
    result = result[
        result["팔각도"].between(-180, 180)
    ].copy()

    return result


try:
    df = load_data()

except Exception as e:
    st.error(f"데이터를 불러오는 중 오류가 발생했습니다: {e}")
    st.stop()


# ==========================================
# 3. 데이터 정리
# ==========================================

count_df = df.dropna(
    subset=["팔각도", "부상횟수"]
).copy()

days_df = df.dropna(
    subset=["팔각도", "부상일수"]
).copy()

count_df = count_df[count_df["부상횟수"] >= 0]
days_df = days_df[days_df["부상일수"] >= 0]

if count_df.empty or days_df.empty:
    st.warning("그래프를 그릴 데이터가 없습니다.")
    st.stop()


# ==========================================
# 4. 분위수 변환 함수
# ==========================================

def quantile_normalize(data, columns):

    values = data[columns].to_numpy(dtype=float)

    n_quantiles = min(100, len(data))

    transformer = QuantileTransformer(
        n_quantiles=n_quantiles,
        output_distribution="uniform",
        random_state=42
    )

    transformed = transformer.fit_transform(values)

    return transformed


# ==========================================
# 5. 데이터 요약
# ==========================================

st.subheader("📋 데이터 요약")

col1, col2, col3 = st.columns(3)

col1.metric(
    "분석 선수 수",
    f"{len(df):,}명"
)

col2.metric(
    "평균 팔 각도",
    f"{df['팔각도'].mean():.1f}°"
)

col3.metric(
    "평균 부상 횟수",
    f"{count_df['부상횟수'].mean():.2f}회"
)

st.divider()


# ==========================================
# 6. 첫 번째 그래프
# 팔 각도와 부상 횟수
# ==========================================

st.subheader("📊 팔 각도와 부상 횟수의 관계")

st.caption(
    "팔 각도와 부상 횟수 모두 분위수 변환을 적용했습니다. "
    "각 점은 선수 한 명을 나타냅니다."
)

# 정규화
count_normalized = quantile_normalize(
    count_df,
    ["팔각도", "부상횟수"]
)

count_df["정규화_팔각도"] = count_normalized[:, 0]
count_df["정규화_부상횟수"] = count_normalized[:, 1]

fig1 = go.Figure()

fig1.add_trace(go.Scatter(
    x=count_df["정규화_팔각도"],
    y=count_df["정규화_부상횟수"],
    mode="markers",
    name="선수",

    text=count_df["선수명"],

    customdata=count_df[
        ["팔각도", "부상횟수"]
    ].to_numpy(),

    marker=dict(
        size=8,
        color="#2583D8",
        opacity=0.6
    ),

    hovertemplate=
        "<b>%{text}</b><br>" +
        "실제 팔 각도: %{customdata[0]:.1f}°<br>" +
        "실제 부상 횟수: %{customdata[1]:.0f}회<br>" +
        "정규화 팔 각도: %{x:.3f}<br>" +
        "정규화 부상 횟수: %{y:.3f}" +
        "<extra></extra>"
))

# 추세선
if (
    len(count_df) >= 2
    and count_df["정규화_팔각도"].nunique() >= 2
):

    coefficients = np.polyfit(
        count_df["정규화_팔각도"],
        count_df["정규화_부상횟수"],
        1
    )

    line_x = np.linspace(0, 1, 100)
    line_y = np.polyval(coefficients, line_x)

    fig1.add_trace(go.Scatter(
        x=line_x,
        y=line_y,
        mode="lines",
        name="선형 추세선",
        line=dict(color="red", width=2),
        hoverinfo="skip"
    ))

fig1.update_layout(
    xaxis_title="정규화된 팔 각도",
    yaxis_title="정규화된 부상 횟수",
    xaxis=dict(range=[0, 1]),
    yaxis=dict(range=[0, 1]),
    template="plotly_white",
    height=550,
    hovermode="closest"
)

st.plotly_chart(
    fig1,
    use_container_width=True
)


# ==========================================
# 7. 두 번째 그래프
# 팔 각도와 부상 일수
# ==========================================

st.divider()

st.subheader("📊 팔 각도와 부상 일수의 관계")

st.caption(
    "팔 각도와 부상 일수 모두 분위수 변환을 적용했습니다. "
    "각 점은 선수 한 명을 나타냅니다."
)

# 정규화
days_normalized = quantile_normalize(
    days_df,
    ["팔각도", "부상일수"]
)

days_df["정규화_팔각도"] = days_normalized[:, 0]
days_df["정규화_부상일수"] = days_normalized[:, 1]

fig2 = go.Figure()

fig2.add_trace(go.Scatter(
    x=days_df["정규화_팔각도"],
    y=days_df["정규화_부상일수"],
    mode="markers",
    name="선수",

    text=days_df["선수명"],

    customdata=days_df[
        ["팔각도", "부상일수"]
    ].to_numpy(),

    marker=dict(
        size=8,
        color="#2583D8",
        opacity=0.6
    ),

    hovertemplate=
        "<b>%{text}</b><br>" +
        "실제 팔 각도: %{customdata[0]:.1f}°<br>" +
        "실제 부상 일수: %{customdata[1]:.0f}일<br>" +
        "정규화 팔 각도: %{x:.3f}<br>" +
        "정규화 부상 일수: %{y:.3f}" +
        "<extra></extra>"
))

# 추세선
if (
    len(days_df) >= 2
    and days_df["정규화_팔각도"].nunique() >= 2
):

    coefficients2 = np.polyfit(
        days_df["정규화_팔각도"],
        days_df["정규화_부상일수"],
        1
    )

    line_x2 = np.linspace(0, 1, 100)
    line_y2 = np.polyval(coefficients2, line_x2)

    fig2.add_trace(go.Scatter(
        x=line_x2,
        y=line_y2,
        mode="lines",
        name="선형 추세선",
        line=dict(color="red", width=2),
        hoverinfo="skip"
    ))

fig2.update_layout(
    xaxis_title="정규화된 팔 각도",
    yaxis_title="정규화된 부상 일수",
    xaxis=dict(range=[0, 1]),
    yaxis=dict(range=[0, 1]),
    template="plotly_white",
    height=550,
    hovermode="closest"
)

st.plotly_chart(
    fig2,
    use_container_width=True
)


# ==========================================
# 8. 정규화 설명
# ==========================================

st.divider()

st.subheader("📖 정규화 방법 설명")

st.markdown("""
### 분위수 변환 (Quantile Transformation)

각 데이터의 순위를 기준으로 0~1 사이의 값으로 변환합니다.

- 0에 가까울수록 상대적으로 작은 값
- 0.5에 가까울수록 중간 순위의 값
- 1에 가까울수록 상대적으로 큰 값

### 정규화 적용

**첫 번째 그래프**
- X축: 팔 각도
- Y축: 부상 횟수

**두 번째 그래프**
- X축: 팔 각도
- Y축: 부상 일수

두 그래프 모두 X축과 Y축에 각각 분위수 변환을 적용했습니다.

마우스를 올리면 정규화 이전의 실제 데이터도 확인할 수 있습니다.

※ 정규화는 데이터의 실제 단위와 간격을 바꾸므로,
실제 팔 각도나 부상 일수의 차이를 직접 비교하는 용도로는
원본 데이터 그래프도 함께 확인하는 것이 좋습니다.
""")


import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

# --------------------------------------------------
# 페이지 설정
# --------------------------------------------------
st.set_page_config(
    page_title="야구 선수 팔 각도와 부상 분석",
    page_icon="⚾",
    layout="wide"
)

st.title("⚾ 야구 선수 팔 각도와 부상 분석")
st.write(
    "선수들의 팔 각도와 부상 횟수 및 부상 일수의 관계를 산점도로 살펴봅니다."
)

# --------------------------------------------------
# 데이터 주소
# --------------------------------------------------
SHEET_ID = "1I0jc_dkPFAqInxhxaKKccfLjQ8na9TKx"
GID = "1503298569"

DATA_URL = (
    f"https://docs.google.com/spreadsheets/d/"
    f"{SHEET_ID}/export?format=csv&gid={GID}"
)


# --------------------------------------------------
# 데이터 불러오기
# --------------------------------------------------
@st.cache_data(ttl=3600)
def load_data():
    df = pd.read_csv(DATA_URL)

    # 열 위치로 데이터 선택
    # 1열: 선수 이름
    # 6열: 팔 각도
    # 9열: 부상 횟수
    # 10열: 부상 일수
    if df.shape[1] <= 10:
        raise ValueError(
            "데이터에 필요한 열이 부족합니다. "
            "선수 이름, 팔 각도, 부상 횟수, 부상 일수 열을 확인해 주세요."
        )

    result = pd.DataFrame({
        "선수 이름": df.iloc[:, 1],
        "팔 각도": df.iloc[:, 6],
        "부상 횟수": df.iloc[:, 9],
        "부상 일수": df.iloc[:, 10]
    })

    # 숫자 데이터 변환
    for col in ["팔 각도", "부상 횟수", "부상 일수"]:
        result[col] = pd.to_numeric(
            result[col],
            errors="coerce"
        )

    # 이름이 비어 있는 경우 처리
    result["선수 이름"] = (
        result["선수 이름"]
        .fillna("이름 없음")
        .astype(str)
        .str.strip()
    )

    # 팔 각도가 -180~180도인 데이터만 사용
    # 음수 각도도 그대로 유지
    result = result[
        result["팔 각도"].between(-180, 180)
    ]

    # 부상 횟수와 부상 일수가 유효한 데이터만 사용
    result = result[
        result["부상 횟수"].notna()
        & result["부상 일수"].notna()
        & (result["부상 횟수"] >= 0)
        & (result["부상 일수"] >= 0)
    ]

    return result.reset_index(drop=True)


# --------------------------------------------------
# 데이터 불러오기 및 오류 처리
# --------------------------------------------------
try:
    data = load_data()

except Exception as e:
    st.error("데이터를 불러오는 중 오류가 발생했습니다.")
    st.code(str(e))
    st.stop()


if data.empty:
    st.warning("분석할 데이터가 없습니다.")
    st.stop()


# --------------------------------------------------
# 데이터 요약
# --------------------------------------------------
st.subheader("📊 분석 데이터")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("분석 선수 수", f"{len(data):,}명")

with col2:
    st.metric(
        "팔 각도 범위",
        f"{data['팔 각도'].min():.1f}° ~ {data['팔 각도'].max():.1f}°"
    )

with col3:
    st.metric(
        "최대 부상 일수",
        f"{data['부상 일수'].max():,.0f}일"
    )


with st.expander("원본 분석 데이터 확인하기"):
    st.dataframe(
        data,
        use_container_width=True,
        hide_index=True
    )


st.divider()


# --------------------------------------------------
# 그래프 1. 팔 각도와 부상 횟수
# --------------------------------------------------
st.subheader("1. 팔 각도와 부상 횟수의 관계")

st.write(
    "X축은 팔 각도(도), Y축은 부상 횟수(회)입니다. "
    "두 축 모두 실제 데이터 값을 사용합니다."
)

fig1 = px.scatter(
    data,
    x="팔 각도",
    y="부상 횟수",
    hover_name="선수 이름",
    hover_data={
        "팔 각도": ":.1f",
        "부상 횟수": ":.0f"
    },
    labels={
        "팔 각도": "팔 각도 (°)",
        "부상 횟수": "부상 횟수 (회)"
    }
)

fig1.update_traces(
    marker=dict(
        size=9,
        opacity=0.55
    )
)

fig1.update_layout(
    height=550,
    xaxis=dict(
        title="팔 각도 (°)",
        range=[-180, 180],
        zeroline=True,
        zerolinewidth=1
    ),
    yaxis=dict(
        title="부상 횟수 (회)",
        rangemode="tozero",
        dtick=1
    ),
    hovermode="closest"
)

st.plotly_chart(
    fig1,
    use_container_width=True
)


st.divider()


# --------------------------------------------------
# 그래프 2. 팔 각도와 부상 일수
# --------------------------------------------------
st.subheader("2. 팔 각도와 부상 일수의 관계")

st.write(
    "부상 일수는 0일인 선수부터 수백 일인 선수까지 차이가 큽니다. "
    "따라서 Y축에 로그 눈금을 적용했습니다. "
    "축 눈금과 마우스 오버에는 실제 부상 일수가 표시됩니다."
)

# log1p 변환
# 0일도 로그 변환이 가능하도록 log(1 + 일수) 사용
data["부상 일수 로그"] = np.log1p(data["부상 일수"])

fig2 = go.Figure()

fig2.add_trace(
    go.Scatter(
        x=data["팔 각도"],
        y=data["부상 일수 로그"],
        mode="markers",
        name="선수",
        customdata=np.column_stack([
            data["선수 이름"],
            data["부상 일수"]
        ]),
        marker=dict(
            size=9,
            opacity=0.55
        ),
        hovertemplate=(
            "<b>%{customdata[0]}</b><br>"
            "팔 각도: %{x:.1f}°<br>"
            "부상 일수: %{customdata[1]:.0f}일"
            "<extra></extra>"
        )
    )
)

# 실제 일수에 해당하는 로그 눈금 만들기
tick_candidates = [
    0, 1, 3, 7, 14, 30, 60,
    100, 200, 300, 500, 1000,
    2000, 5000, 10000
]

max_days = float(data["부상 일수"].max())

tick_values = [
    day for day in tick_candidates
    if day <= max_days
]

# 데이터의 최댓값도 눈금에 포함
if max_days > 0 and max_days not in tick_values:
    tick_values.append(max_days)

tick_values = sorted(set(tick_values))

tick_positions = np.log1p(tick_values)

tick_labels = [
    f"{day:,.0f}" for day in tick_values
]

fig2.update_layout(
    height=550,
    xaxis=dict(
        title="팔 각도 (°)",
        range=[-180, 180],
        zeroline=True,
        zerolinewidth=1
    ),
    yaxis=dict(
        title="부상 일수 (일, 로그 눈금)",
        tickmode="array",
        tickvals=tick_positions,
        ticktext=tick_labels,
        rangemode="tozero"
    ),
    hovermode="closest"
)

st.plotly_chart(
    fig2,
    use_container_width=True
)


# --------------------------------------------------
# 안내
# --------------------------------------------------
st.divider()

st.caption(
    "※ 각 점은 데이터의 한 행을 나타냅니다. "
    "팔 각도와 부상 횟수·일수 사이의 관계를 살펴보는 그래프이며, "
    "팔 각도가 부상의 원인이라는 것을 증명하지는 않습니다."
)

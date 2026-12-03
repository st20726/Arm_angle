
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
    "선수별 팔 각도와 부상 횟수 및 부상 일수의 관계를 살펴봅니다."
)

# --------------------------------------------------
# 데이터 불러오기
# --------------------------------------------------
SHEET_ID = "1I0jc_dkPFAqInxhxaKKccfLjQ8na9TKx"
GID = "1503298569"

DATA_URL = (
    f"https://docs.google.com/spreadsheets/d/{SHEET_ID}"
    f"/export?format=csv&gid={GID}"
)


@st.cache_data(ttl=3600)
def load_data():
    df = pd.read_csv(DATA_URL)

    # 열 위치로 데이터 가져오기
    # 1번째 열: 선수 이름
    # 6번째 열: 팔 각도
    # 9번째 열: 부상 횟수
    # 10번째 열: 부상 일수
    result = pd.DataFrame({
        "선수명": df.iloc[:, 1],
        "팔 각도": df.iloc[:, 6],
        "부상 횟수": df.iloc[:, 9],
        "부상 일수": df.iloc[:, 10]
    })

    for col in ["팔 각도", "부상 횟수", "부상 일수"]:
        result[col] = pd.to_numeric(
            result[col], errors="coerce"
        )

    result["선수명"] = (
        result["선수명"]
        .fillna("이름 없음")
        .astype(str)
    )

    return result


try:
    original_df = load_data()

except Exception as e:
    st.error("데이터를 불러오는 중 오류가 발생했습니다.")
    st.code(str(e))
    st.stop()


# --------------------------------------------------
# 데이터 정리
# --------------------------------------------------
df = original_df.copy()

# 팔 각도가 결측치인 선수만 제외
# 음수 팔 각도도 분석에 포함
df = df.dropna(subset=["팔 각도"]).copy()

# 팔 각도 범위: -180° ~ 180°
df = df[
    (df["팔 각도"] >= -180) &
    (df["팔 각도"] <= 180)
].copy()


if df.empty:
    st.warning("분석할 수 있는 데이터가 없습니다.")
    st.stop()


# --------------------------------------------------
# 데이터 요약
# --------------------------------------------------
st.subheader("📊 분석 데이터")

col1, col2, col3 = st.columns(3)

col1.metric(
    "분석 대상 선수 수",
    f"{len(df):,}명"
)

col2.metric(
    "부상 경험이 있는 선수",
    f"{int((df['부상 횟수'] > 0).sum()):,}명"
)

col3.metric(
    "평균 팔 각도",
    f"{df['팔 각도'].mean():.1f}°"
)

st.caption(
    "음수 팔 각도를 가진 언더핸드·사이드암 선수도 분석에 포함했습니다."
)


# --------------------------------------------------
# 그래프 1. 팔 각도 - 부상 횟수
# --------------------------------------------------
st.divider()
st.subheader("1. 팔 각도와 부상 횟수")

count_df = df.dropna(
    subset=["팔 각도", "부상 횟수"]
).copy()

if not count_df.empty:

    fig1 = px.scatter(
        count_df,
        x="팔 각도",
        y="부상 횟수",
        hover_name="선수명",
        hover_data={
            "팔 각도": ":.1f",
            "부상 횟수": True
        },
        labels={
            "팔 각도": "팔 각도 (°)",
            "부상 횟수": "부상 횟수 (회)"
        },
        title="팔 각도에 따른 선수별 부상 횟수"
    )

    fig1.update_traces(
        marker=dict(
            size=9,
            opacity=0.65
        )
    )

    fig1.update_layout(
        xaxis=dict(
            title="팔 각도 (°)",
            range=[-180, 180],
            zeroline=True
        ),
        yaxis=dict(
            title="부상 횟수 (회)",
            rangemode="tozero"
        ),
        hovermode="closest"
    )

    st.plotly_chart(
        fig1,
        use_container_width=True
    )

    st.caption(
        "점 하나는 선수 한 명을 의미합니다. "
        "같은 팔 각도와 부상 횟수를 가진 선수는 한 위치에 겹쳐 보일 수 있습니다."
    )

else:
    st.info("부상 횟수 데이터가 없습니다.")


# --------------------------------------------------
# 그래프 2. 팔 각도 - 부상 일수
# --------------------------------------------------
st.divider()
st.subheader("2. 팔 각도와 부상 일수")

days_df = df.dropna(
    subset=["팔 각도", "부상 일수"]
).copy()

# 부상 일수가 음수인 경우는 분석에서 제외
days_df = days_df[
    days_df["부상 일수"] >= 0
].copy()

if not days_df.empty:

    # 로그 변환
    # 0일도 표시할 수 있도록 log(1 + 일수) 사용
    days_df["로그 부상 일수"] = np.log1p(
        days_df["부상 일수"]
    )

    fig2 = go.Figure()

    fig2.add_trace(
        go.Scatter(
            x=days_df["팔 각도"],
            y=days_df["로그 부상 일수"],
            mode="markers",
            name="선수",
            text=days_df["선수명"],
            customdata=np.column_stack([
                days_df["부상 일수"]
            ]),
            marker=dict(
                size=9,
                opacity=0.65
            ),
            hovertemplate=(
                "선수: %{text}<br>"
                "팔 각도: %{x:.1f}°<br>"
                "부상 일수: %{customdata[0]:.0f}일"
                "<extra></extra>"
            )
        )
    )

    tick_days = [
        0, 1, 3, 7, 14, 30, 60,
        100, 200, 300, 500, 1000
    ]

    max_days = float(days_df["부상 일수"].max())

    tick_days = [
        value for value in tick_days
        if value <= max_days or value == 0
    ]

    fig2.update_layout(
        title="팔 각도에 따른 선수별 부상 일수",
        xaxis=dict(
            title="팔 각도 (°)",
            range=[-180, 180],
            zeroline=True
        ),
        yaxis=dict(
            title="부상 일수 (일, 로그 눈금)",
            tickmode="array",
            tickvals=np.log1p(tick_days),
            ticktext=[str(value) for value in tick_days]
        ),
        hovermode="closest"
    )

    st.plotly_chart(
        fig2,
        use_container_width=True
    )

    st.caption(
        "부상 일수의 차이가 큰 데이터를 한 그래프에서 보기 위해 "
        "로그 눈금을 사용했습니다. 눈금과 마우스 오버에는 실제 일수가 표시됩니다."
    )

else:
    st.info("부상 일수 데이터가 없습니다.")


# --------------------------------------------------
# 그래프 3. 팔 각도 - 부상률
# --------------------------------------------------
st.divider()
st.subheader("3. 팔 각도와 부상률")

rate_df = df.dropna(
    subset=["팔 각도", "부상 횟수"]
).copy()

if not rate_df.empty:

    # 팔 각도를 10도 간격으로 구분
    bins = list(range(-180, 181, 10))
    bins[-1] = 180.000001

    labels = [
        f"{start}°~{start + 10}°"
        for start in range(-180, 180, 10)
    ]

    rate_df["팔 각도 구간"] = pd.cut(
        rate_df["팔 각도"],
        bins=bins,
        labels=labels,
        right=False,
        include_lowest=True
    )

    # 각 구간별 선수 수와 부상 경험 선수 수 계산
    rate_result = (
        rate_df.groupby(
            "팔 각도 구간",
            observed=False
        )
        .agg(
            표본수=("선수명", "count"),
            부상선수수=(
                "부상 횟수",
                lambda x: (x > 0).sum()
            )
        )
        .reset_index()
    )

    # 표본이 없는 구간은 제외
    rate_result = rate_result[
        rate_result["표본수"] > 0
    ].copy()

    # 부상률 계산
    rate_result["부상률"] = (
        rate_result["부상선수수"] /
        rate_result["표본수"] * 100
    )

    fig3 = go.Figure()

    fig3.add_trace(
        go.Bar(
            x=rate_result["팔 각도 구간"].astype(str),
            y=rate_result["부상률"],
            text=[
                f"{value:.1f}%"
                for value in rate_result["부상률"]
            ],
            textposition="outside",
            customdata=np.column_stack([
                rate_result["표본수"],
                rate_result["부상선수수"]
            ]),
            hovertemplate=(
                "팔 각도 구간: %{x}<br>"
                "부상률: %{y:.1f}%<br>"
                "전체 선수 수: %{customdata[0]}명<br>"
                "부상 경험 선수 수: %{customdata[1]}명"
                "<extra></extra>"
            )
        )
    )

    fig3.update_layout(
        title="팔 각도 구간별 부상 경험 선수 비율",
        xaxis_title="팔 각도 구간",
        yaxis_title="부상률 (%)",
        yaxis=dict(
            range=[
                0,
                min(
                    110,
                    max(
                        10,
                        rate_result["부상률"].max() * 1.2
                    )
                )
            ]
        ),
        showlegend=False
    )

    st.plotly_chart(
        fig3,
        use_container_width=True
    )

    # 구간별 표본 수와 부상률 표
    st.markdown("**팔 각도 구간별 표본 및 부상률**")

    display_result = rate_result.copy()

    display_result["부상률"] = (
        display_result["부상률"].map(
            lambda x: f"{x:.1f}%"
        )
    )

    display_result = display_result.rename(
        columns={
            "표본수": "전체 선수 수",
            "부상선수수": "부상 경험 선수 수"
        }
    )

    st.dataframe(
        display_result[
            [
                "팔 각도 구간",
                "전체 선수 수",
                "부상 경험 선수 수",
                "부상률"
            ]
        ],
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "부상률은 각 팔 각도 구간에서 부상 횟수가 1회 이상인 선수의 비율입니다. "
        "표본 수가 적은 구간의 부상률은 크게 달라질 수 있으므로 "
        "전체 선수 수를 함께 확인해야 합니다."
    )

else:
    st.info("부상률을 계산할 수 있는 데이터가 없습니다.")


# --------------------------------------------------
# 데이터 처리 안내
# --------------------------------------------------
st.divider()

st.caption(
    "이 분석은 선수별 팔 각도와 부상 기록의 관계를 살펴보는 자료이며, "
    "팔 각도가 부상의 원인이라는 것을 증명하지는 않습니다."
)



import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

# ==========================================
# 1. 페이지 설정
# ==========================================

st.set_page_config(
    page_title="팔 각도와 부상 데이터 분석",
    page_icon="📊",
    layout="wide"
)

st.title("📊 팔 각도와 부상 데이터 분석")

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

    # 필요한 열 선택
    df = df[
        [
            "Unnamed:1",
            "Unnamed:6",
            "Unnamed:9",
            "Unnamed:10"
        ]
    ].copy()

    df.columns = [
        "선수명",
        "팔각도",
        "부상횟수",
        "부상일수"
    ]

    # 숫자형으로 변환
    for col in ["팔각도", "부상횟수", "부상일수"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # 선수 이름이 없는 행 제거
    df["선수명"] = df["선수명"].astype(str).str.strip()
    df = df[
        (df["선수명"] != "") &
        (df["선수명"] != "nan")
    ]

    # 팔 각도는 -180~180도 범위 유지
    df = df[
        df["팔각도"].between(-180, 180)
    ]

    # 선수별 데이터 집계
    # 팔 각도: 평균
    # 부상 횟수: 선수별 최댓값
    # 부상 일수: 선수별 합계
    df = df.groupby("선수명", as_index=False).agg({
        "팔각도": "mean",
        "부상횟수": "max",
        "부상일수": "sum"
    })

    return df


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
# 4. 기본 데이터 정보
# ==========================================

st.subheader("📋 데이터 요약")

col1, col2, col3 = st.columns(3)

col1.metric("분석 선수 수", f"{len(df):,}명")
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
# 5. 첫 번째 그래프
# 팔 각도와 부상 횟수
# 원본 데이터 + 지터
# ==========================================

st.subheader("📊 팔 각도와 부상 횟수의 관계")

st.caption(
    "각 점은 선수 한 명을 의미합니다. "
    "점의 세로 위치는 겹침을 줄이기 위해 조금씩 조정되며, "
    "마우스를 올리면 실제 부상 횟수를 확인할 수 있습니다."
)

# 원본 부상 횟수
x = count_df["팔각도"].to_numpy()
y = count_df["부상횟수"].to_numpy()

# 일정한 난수 시드로 지터 생성
rng = np.random.default_rng(42)

jitter = rng.uniform(
    low=-0.10,
    high=0.10,
    size=len(count_df)
)

y_jitter = y + jitter

fig1 = go.Figure()

# 산점도
fig1.add_trace(go.Scatter(
    x=x,
    y=y_jitter,
    mode="markers",
    name="선수",
    text=count_df["선수명"],
    customdata=np.column_stack([
        count_df["부상횟수"]
    ]),
    marker=dict(
        size=8,
        color="#2583D8",
        opacity=0.55
    ),
    hovertemplate=
        "<b>%{text}</b><br>" +
        "팔 각도: %{x:.1f}°<br>" +
        "실제 부상 횟수: %{customdata[0]:.0f}회" +
        "<extra></extra>"
))

# 선형 추세선 (원본 부상 횟수 기준)
if len(count_df) >= 2 and count_df["팔각도"].nunique() >= 2:
    coefficients = np.polyfit(x, y, 1)

    line_x = np.linspace(x.min(), x.max(), 100)
    line_y = np.polyval(coefficients, line_x)

    fig1.add_trace(go.Scatter(
        x=line_x,
        y=line_y,
        mode="lines",
        name="선형 추세선",
        line=dict(
            color="red",
            width=2
        ),
        hoverinfo="skip"
    ))

# Y축은 정수 단위로 표시
max_count = int(count_df["부상횟수"].max())

fig1.update_layout(
    xaxis_title="팔 각도(도)",
    yaxis_title="부상 횟수(회)",
    yaxis=dict(
        tickmode="linear",
        tick0=0,
        dtick=1,
        range=[-0.3, max_count + 0.4]
    ),
    template="plotly_white",
    height=550,
    hovermode="closest",
    legend=dict(
        orientation="h",
        y=1.12
    )
)

st.plotly_chart(fig1, use_container_width=True)


# ==========================================
# 6. 두 번째 그래프
# 팔 각도와 부상 일수
# 로그 변환 적용
# ==========================================

st.divider()

st.subheader("📊 팔 각도와 부상 일수의 관계")

st.caption(
    "부상 일수에 log1p 로그 변환을 적용했습니다. "
    "큰 부상 일수의 영향을 줄여 작은 값들의 분포도 "
    "확인하기 쉽게 만들었습니다."
)

# 원본 부상 일수
x2 = days_df["팔각도"].to_numpy()
original_days = days_df["부상일수"].to_numpy()

# 로그 변환
log_days = np.log1p(original_days)

fig2 = go.Figure()

# 산점도
fig2.add_trace(go.Scatter(
    x=x2,
    y=log_days,
    mode="markers",
    name="선수",
    text=days_df["선수명"],
    customdata=np.column_stack([
        original_days,
        log_days
    ]),
    marker=dict(
        size=8,
        color="#2583D8",
        opacity=0.55
    ),
    hovertemplate=
        "<b>%{text}</b><br>" +
        "팔 각도: %{x:.1f}°<br>" +
        "실제 부상 일수: %{customdata[0]:.0f}일<br>" +
        "로그 변환값: %{customdata[1]:.3f}" +
        "<extra></extra>"
))

# 로그 변환 데이터 기준 선형 추세선
if len(days_df) >= 2 and days_df["팔각도"].nunique() >= 2:
    coefficients2 = np.polyfit(x2, log_days, 1)

    line_x2 = np.linspace(x2.min(), x2.max(), 100)
    line_y2 = np.polyval(coefficients2, line_x2)

    fig2.add_trace(go.Scatter(
        x=line_x2,
        y=line_y2,
        mode="lines",
        name="선형 추세선",
        line=dict(
            color="red",
            width=2
        ),
        hoverinfo="skip"
    ))

fig2.update_layout(
    xaxis_title="팔 각도(도)",
    yaxis_title="로그 변환된 부상 일수 (ln(1+일수))",
    template="plotly_white",
    height=550,
    hovermode="closest",
    legend=dict(
        orientation="h",
        y=1.12
    )
)

st.plotly_chart(fig2, use_container_width=True)


# ==========================================
# 7. 정규화 설명
# ==========================================

st.divider()

st.subheader("📖 데이터 변환 방법")

st.markdown("""
**첫 번째 그래프: 지터(Jitter)**

- 실제 부상 횟수는 변경하지 않습니다.
- 점이 겹치는 현상을 줄이기 위해 세로 위치에 작은 오차를 추가했습니다.
- 마우스를 올리면 원래 부상 횟수가 표시됩니다.

**두 번째 그래프: 로그 변환(Log Transformation)**

- 변환 공식: `log1p(부상 일수)`
- 0일인 선수도 그대로 표시할 수 있습니다.
- 큰 부상 일수의 차이를 압축하여 전체적인 분포를 확인하기 쉽습니다.
- 마우스를 올리면 변환 전 실제 부상 일수가 표시됩니다.
""")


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

    if df.shape[1] <= 10:
        raise ValueError(
            f"데이터 열이 부족합니다. 현재 {df.shape[1]}개 열입니다."
        )

    # 열 위치로 데이터 가져오기
    result = pd.DataFrame({
        "선수명": df.iloc[:, 1],
        "팔각도": df.iloc[:, 6],
        "부상횟수": df.iloc[:, 9],
        "부상일수": df.iloc[:, 10]
    })

    # 숫자형 변환
    for col in ["팔각도", "부상횟수", "부상일수"]:
        result[col] = pd.to_numeric(
            result[col],
            errors="coerce"
        )

    # 선수 이름 정리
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
# 3. 그래프용 데이터 정리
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
# 4. 데이터 요약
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
# 5. 첫 번째 그래프
# 팔 각도와 부상 횟수
# 2차원 지터 적용
# ==========================================

st.subheader("📊 팔 각도와 부상 횟수의 관계")

st.caption(
    "각 점은 선수 한 명입니다. "
    "점들이 겹치는 현상을 줄이기 위해 "
    "가로와 세로 방향으로 조금씩 분산했습니다."
)

# 원본 데이터
x = count_df["팔각도"].to_numpy()
y = count_df["부상횟수"].to_numpy()

# 2차원 지터
rng1 = np.random.default_rng(42)

x_jitter = rng1.uniform(
    -0.7, 0.7, len(count_df)
)

y_jitter = rng1.uniform(
    -0.15, 0.15, len(count_df)
)

x_plot = x + x_jitter
y_plot = y + y_jitter

fig1 = go.Figure()

# 산점도
fig1.add_trace(go.Scatter(
    x=x_plot,
    y=y_plot,
    mode="markers",
    name="선수",
    text=count_df["선수명"],
    customdata=np.column_stack([
        x,
        y
    ]),
    marker=dict(
        size=8,
        color="#2583D8",
        opacity=0.55
    ),
    hovertemplate=
        "<b>%{text}</b><br>" +
        "실제 팔 각도: %{customdata[0]:.1f}°<br>" +
        "실제 부상 횟수: %{customdata[1]:.0f}회" +
        "<extra></extra>"
))

# 원본 데이터 기준 추세선
if len(count_df) >= 2 and count_df["팔각도"].nunique() >= 2:

    coefficients = np.polyfit(x, y, 1)

    line_x = np.linspace(
        x.min(), x.max(), 100
    )

    line_y = np.polyval(
        coefficients, line_x
    )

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

max_count = int(count_df["부상횟수"].max())

fig1.update_layout(
    xaxis_title="팔 각도(도)",
    yaxis_title="부상 횟수(회)",

    xaxis=dict(
        range=[
            min(-180, x.min() - 2),
            max(180, x.max() + 2)
        ]
    ),

    yaxis=dict(
        tickmode="linear",
        tick0=0,
        dtick=1,
        range=[
            -0.3,
            max_count + 0.4
        ]
    ),

    template="plotly_white",
    height=550,
    hovermode="closest",

    legend=dict(
        orientation="h",
        y=1.12
    )
)

st.plotly_chart(
    fig1,
    use_container_width=True
)


# ==========================================
# 6. 두 번째 그래프
# 팔 각도와 부상 일수
# 로그 변환 + 2차원 지터
# ==========================================

st.divider()

st.subheader("📊 팔 각도와 부상 일수의 관계")

st.caption(
    "부상 일수에 로그 변환을 적용하고 "
    "가로와 세로 방향으로 점을 분산했습니다."
)

# 원본 데이터
x2 = days_df["팔각도"].to_numpy()

original_days = days_df[
    "부상일수"
].to_numpy()

# 로그 변환
log_days = np.log1p(original_days)

# 2차원 지터
rng2 = np.random.default_rng(42)

x2_jitter = rng2.uniform(
    -0.7, 0.7, len(days_df)
)

y2_jitter = rng2.uniform(
    -0.04, 0.04, len(days_df)
)

x2_plot = x2 + x2_jitter
y2_plot = log_days + y2_jitter

fig2 = go.Figure()

# 산점도
fig2.add_trace(go.Scatter(
    x=x2_plot,
    y=y2_plot,
    mode="markers",
    name="선수",
    text=days_df["선수명"],

    customdata=np.column_stack([
        x2,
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
        "실제 팔 각도: %{customdata[0]:.1f}°<br>" +
        "실제 부상 일수: %{customdata[1]:.0f}일<br>" +
        "로그 변환값: %{customdata[2]:.3f}" +
        "<extra></extra>"
))

# 원본 팔 각도와 로그 변환 데이터 기준 추세선
if len(days_df) >= 2 and days_df["팔각도"].nunique() >= 2:

    coefficients2 = np.polyfit(
        x2,
        log_days,
        1
    )

    line_x2 = np.linspace(
        x2.min(), x2.max(), 100
    )

    line_y2 = np.polyval(
        coefficients2,
        line_x2
    )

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

    xaxis=dict(
        range=[
            min(-180, x2.min() - 2),
            max(180, x2.max() + 2)
        ]
    ),

    template="plotly_white",
    height=550,
    hovermode="closest",

    legend=dict(
        orientation="h",
        y=1.12
    )
)

st.plotly_chart(
    fig2,
    use_container_width=True
)


# ==========================================
# 7. 데이터 변환 설명
# ==========================================

st.divider()

st.subheader("📖 데이터 변환 방법")

st.markdown("""
### 첫 번째 그래프: 2차원 지터(Jitter)

- 실제 팔 각도와 부상 횟수는 변경하지 않습니다.
- 가로 방향으로 ±0.7도 분산합니다.
- 세로 방향으로 ±0.15 분산합니다.
- 마우스를 올리면 원래 데이터가 표시됩니다.

### 두 번째 그래프: 로그 변환(Log Transformation)

- 변환 공식: `log1p(부상 일수)`
- 0일인 선수도 그대로 표시됩니다.
- 큰 부상 일수의 영향을 줄여줍니다.
- 추가로 가로 ±0.7, 세로 ±0.04 지터를 적용합니다.
- 마우스를 올리면 실제 부상 일수가 표시됩니다.

※ 점의 위치는 시각화를 위한 것이며,
실제 선수의 측정값이나 부상 기록을 변경하지 않습니다.
""")



import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np

# ---------------------------------------
# 페이지 설정
# ---------------------------------------
st.set_page_config(
    page_title="팔각도와 부상기간, 부상 일수",
    page_icon="⚾",
    layout="wide"
)

st.title("⚾ 팔각도와 부상기간, 부상 일수")
st.write("선수별 팔 각도와 부상 횟수 및 부상 일수의 관계를 알아봅니다.")

# ---------------------------------------
# 구글 스프레드시트 주소
# ---------------------------------------
GOOGLE_SHEET_ID = "1I0jc_dkPFAqInxhxaKKccfLjQ8na9TKx"
GID = "1503298569"

GOOGLE_CSV_URL = (
    f"https://docs.google.com/spreadsheets/d/{GOOGLE_SHEET_ID}"
    f"/export?format=csv&gid={GID}"
)

# ---------------------------------------
# 데이터 불러오기
# ---------------------------------------
@st.cache_data(ttl=600)
def load_data():
    df = pd.read_csv(
        GOOGLE_CSV_URL,
        encoding="utf-8-sig",
        engine="python",
        on_bad_lines="warn"
    )

    df.columns = [str(col).strip() for col in df.columns]
    return df


try:
    df = load_data()

except Exception as e:
    st.error("데이터를 불러오지 못했습니다.")
    st.write("구글 스프레드시트 공유 설정을 확인해 주세요.")
    st.code(str(e))
    st.stop()


# ---------------------------------------
# 필요한 열 지정
# ---------------------------------------
PLAYER_COL = "Unnamed: 1"
ANGLE_COL = "Unnamed: 6"
COUNT_COL = "Unnamed: 9"
DAYS_COL = "Unnamed: 10"

required_columns = [
    PLAYER_COL,
    ANGLE_COL,
    COUNT_COL,
    DAYS_COL
]

missing_columns = [
    col for col in required_columns
    if col not in df.columns
]

if missing_columns:
    st.error("필요한 데이터 열을 찾을 수 없습니다.")
    st.write("찾지 못한 열:", missing_columns)
    st.write("현재 데이터의 열 이름:")
    st.write(list(df.columns))
    st.stop()


# ---------------------------------------
# 숫자 데이터 변환
# ---------------------------------------
def to_number(series):
    cleaned = (
        series.astype(str)
        .str.replace(",", "", regex=False)
        .str.replace("°", "", regex=False)
        .str.replace("일", "", regex=False)
        .str.strip()
    )

    cleaned = cleaned.replace(
        ["", "nan", "None", "-", "없음"],
        pd.NA
    )

    return pd.to_numeric(cleaned, errors="coerce")


# ---------------------------------------
# 분석용 데이터 구성
# ---------------------------------------
data = pd.DataFrame()

data["선수"] = df[PLAYER_COL].astype("string").str.strip()
data["팔각도"] = to_number(df[ANGLE_COL])
data["부상횟수"] = to_number(df[COUNT_COL])
data["부상일수"] = to_number(df[DAYS_COL])

# 선수 이름이 없는 행 제거
data = data.dropna(subset=["선수", "팔각도"])

data = data[
    (data["선수"] != "")
    & (data["선수"].str.lower() != "nan")
]

# ---------------------------------------
# 팔 각도 -180도 ~ 180도 범위 적용
# ---------------------------------------
invalid_angle = ~data["팔각도"].between(-180, 180)
invalid_count = int(invalid_angle.sum())

data = data[
    data["팔각도"].between(-180, 180)
].copy()

if invalid_count > 0:
    st.warning(
        f"팔 각도가 -180~180도 범위를 벗어난 "
        f"{invalid_count}개 행은 제외했습니다."
    )

# ---------------------------------------
# 부상 횟수와 부상 일수 결측값 처리
# ---------------------------------------
data["부상횟수"] = data["부상횟수"].fillna(0)
data["부상일수"] = data["부상일수"].fillna(0)

# 음수 부상 데이터 제거
data.loc[data["부상횟수"] < 0, "부상횟수"] = 0
data.loc[data["부상일수"] < 0, "부상일수"] = 0

if data.empty:
    st.error("분석할 수 있는 데이터가 없습니다.")
    st.stop()


# ---------------------------------------
# 선수별 데이터 집계
# ---------------------------------------
result = (
    data.groupby("선수")
    .agg(
        팔각도=("팔각도", "mean"),
        부상횟수=("부상횟수", "sum"),
        부상일수=("부상일수", "sum")
    )
    .reset_index()
)

if result.empty:
    st.error("집계 후 분석할 데이터가 없습니다.")
    st.stop()


# ---------------------------------------
# 선형회귀 분석 함수
# ---------------------------------------
def linear_regression(df, y_column):

    x = df["팔각도"].to_numpy(dtype=float)
    y = df[y_column].to_numpy(dtype=float)

    # 회귀분석을 위한 데이터 개수 확인
    if len(x) < 2 or len(np.unique(x)) < 2:
        return None

    # 1차 선형회귀 계산
    slope, intercept = np.polyfit(x, y, 1)

    # 예측값 계산
    predicted = slope * x + intercept

    # 결정계수 R² 계산
    ss_res = np.sum((y - predicted) ** 2)
    ss_tot = np.sum((y - np.mean(y)) ** 2)

    if ss_tot == 0:
        r_squared = np.nan
    else:
        r_squared = 1 - (ss_res / ss_tot)

    return {
        "slope": slope,
        "intercept": intercept,
        "r_squared": r_squared,
        "predicted": predicted
    }


# ---------------------------------------
# 회귀분석 결과 표시 함수
# ---------------------------------------
def show_regression_result(df, y_column, unit):

    regression = linear_regression(df, y_column)

    if regression is None:
        st.warning("선형회귀 분석을 진행하기에 데이터가 부족합니다.")
        return

    slope = regression["slope"]
    intercept = regression["intercept"]
    r_squared = regression["r_squared"]

    st.markdown("### 📈 선형회귀 분석 결과")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "회귀계수(기울기)",
            f"{slope:.4f}"
        )

    with col2:
        st.metric(
            "결정계수 R²",
            f"{r_squared:.4f}" if np.isfinite(r_squared) else "계산 불가"
        )

    with col3:
        st.metric(
            "절편",
            f"{intercept:.4f}"
        )

    # 회귀식
    sign = "+" if intercept >= 0 else "-"

    st.markdown("#### 회귀식")

    st.latex(
        rf"y = {slope:.4f}x {sign} {abs(intercept):.4f}"
    )

    # 결과 해석
    st.markdown("#### 결과 해석")

    if slope > 0:
        st.write(
            f"팔각도가 1도 증가할 때 예측되는 {y_column}은 "
            f"평균적으로 약 {slope:.4f}{unit} 증가합니다."
        )

    elif slope < 0:
        st.write(
            f"팔각도가 1도 증가할 때 예측되는 {y_column}은 "
            f"평균적으로 약 {abs(slope):.4f}{unit} 감소합니다."
        )

    else:
        st.write(
            f"팔각도에 따른 {y_column}의 선형적인 변화가 거의 없습니다."
        )

    if np.isfinite(r_squared):
        st.write(
            f"결정계수 R²은 {r_squared:.4f}입니다. "
            f"이는 회귀모형이 {y_column}의 데이터 변동을 "
            f"{r_squared * 100:.2f}% 설명한다는 의미입니다."
        )
    else:
        st.write(
            "종속변수의 값이 모두 같아 결정계수를 계산할 수 없습니다."
        )

    st.caption(
        "주의: 회귀분석은 두 변수 사이의 선형적인 관계를 나타내며, "
        "팔각도가 부상을 직접 일으킨다는 인과관계를 증명하지는 않습니다."
    )


# ---------------------------------------
# 데이터 요약
# ---------------------------------------
st.subheader("📋 선수별 데이터")

st.write(f"분석 대상 선수 수: **{len(result)}명**")

st.dataframe(
    result.rename(
        columns={
            "선수": "선수 이름",
            "팔각도": "팔 각도(도)",
            "부상횟수": "부상 횟수",
            "부상일수": "부상 일수"
        }
    ).round(2),
    use_container_width=True,
    hide_index=True
)


# ---------------------------------------
# 그래프 1: 팔 각도와 부상 횟수
# ---------------------------------------
st.divider()
st.subheader("📊 팔 각도와 부상 횟수의 관계")

fig1 = px.scatter(
    result,
    x="팔각도",
    y="부상횟수",
    hover_name="선수",
    hover_data={
        "팔각도": ":.2f",
        "부상횟수": True,
        "부상일수": True
    },
    labels={
        "팔각도": "팔 각도(도)",
        "부상횟수": "부상 횟수"
    },
    title="선수별 팔 각도와 부상 횟수"
)

fig1.update_traces(
    marker=dict(size=11, opacity=0.8)
)

# 선형회귀 직선 추가
reg1 = linear_regression(result, "부상횟수")

if reg1 is not None:

    x_line = np.linspace(
        result["팔각도"].min(),
        result["팔각도"].max(),
        200
    )

    y_line = (
        reg1["slope"] * x_line
        + reg1["intercept"]
    )

    fig1.add_scatter(
        x=x_line,
        y=y_line,
        mode="lines",
        name="선형회귀 직선",
        line=dict(color="red", width=3)
    )

fig1.update_layout(
    height=550,
    xaxis_title="팔 각도(도)",
    yaxis_title="부상 횟수"
)

st.plotly_chart(
    fig1,
    use_container_width=True
)

# 부상 횟수 회귀분석 결과
show_regression_result(
    result,
    "부상횟수",
    "회"
)


# ---------------------------------------
# 그래프 2: 팔 각도와 부상 일수
# ---------------------------------------
st.divider()
st.subheader("📊 팔 각도와 부상 일수의 관계")

fig2 = px.scatter(
    result,
    x="팔각도",
    y="부상일수",
    hover_name="선수",
    hover_data={
        "팔각도": ":.2f",
        "부상횟수": True,
        "부상일수": True
    },
    labels={
        "팔각도": "팔 각도(도)",
        "부상일수": "부상 일수"
    },
    title="선수별 팔 각도와 부상 일수"
)

fig2.update_traces(
    marker=dict(size=11, opacity=0.8)
)

# 선형회귀 직선 추가
reg2 = linear_regression(result, "부상일수")

if reg2 is not None:

    x_line = np.linspace(
        result["팔각도"].min(),
        result["팔각도"].max(),
        200
    )

    y_line = (
        reg2["slope"] * x_line
        + reg2["intercept"]
    )

    fig2.add_scatter(
        x=x_line,
        y=y_line,
        mode="lines",
        name="선형회귀 직선",
        line=dict(color="red", width=3)
    )

fig2.update_layout(
    height=550,
    xaxis_title="팔 각도(도)",
    yaxis_title="부상 일수"
)

st.plotly_chart(
    fig2,
    use_container_width=True
)

# 부상 일수 회귀분석 결과
show_regression_result(
    result,
    "부상일수",
    "일"
)


# ---------------------------------------
# 분석 마무리
# ---------------------------------------
st.divider()
st.subheader("📝 선형회귀 분석 종합")

if reg1 is not None and reg2 is not None:

    st.write("두 가지 선형회귀 분석 결과를 비교합니다.")

    comparison = pd.DataFrame({
        "분석 항목": ["부상 횟수", "부상 일수"],
        "회귀계수": [
            reg1["slope"],
            reg2["slope"]
        ],
        "절편": [
            reg1["intercept"],
            reg2["intercept"]
        ],
        "결정계수 R²": [
            reg1["r_squared"],
            reg2["r_squared"]
        ]
    })

    st.dataframe(
        comparison.round(4),
        use_container_width=True,
        hide_index=True
    )

    if (
        np.isfinite(reg1["r_squared"])
        and np.isfinite(reg2["r_squared"])
    ):
        if reg1["r_squared"] > reg2["r_squared"]:
            st.write(
                "부상 횟수가 부상 일수보다 "
                "현재 선형회귀모형에서 설명력이 높게 나타났습니다."
            )
        elif reg1["r_squared"] < reg2["r_squared"]:
            st.write(
                "부상 일수가 부상 횟수보다 "
                "현재 선형회귀모형에서 설명력이 높게 나타났습니다."
            )
        else:
            st.write("두 회귀모형의 결정계수가 같습니다.")

st.caption(
    "본 분석은 제공된 선수별 데이터를 이용한 통계적 분석이며, "
    "실제 부상 발생의 원인을 확정하는 것은 아닙니다."
)

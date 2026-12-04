
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score


# --------------------------------------------------
# 기본 설정
# --------------------------------------------------

st.set_page_config(
    page_title="투수 팔 각도와 부상 분석",
    page_icon="⚾",
    layout="wide"
)

st.title("⚾ 투수 팔 각도와 부상 분석")
st.markdown(
    "투수의 팔 각도, 구속, 부상 횟수 및 부상 기간 사이의 관계를 분석합니다."
)


# --------------------------------------------------
# 데이터 파일
# --------------------------------------------------

DATA_FILE = "MLB_%ED%8C%94%EA%B0%81%EB%8F%84_%EB%B6%80%EC%83%81%EC%9D%B4%EB%A0%A5_%EA%B5%AC%EC%86%8D_%ED%86%B5%ED%95%A9%EB%8D%B0%EC%9D%B4%ED%84%B0.csv"


# --------------------------------------------------
# 데이터 불러오기
# --------------------------------------------------

@st.cache_data
def load_data():
    df = pd.read_csv(DATA_FILE, encoding="utf-8-sig")

    required_columns = [
        "선수명 (Name)",
        "팔 각도 (°)",
        "부상 횟수",
        "총 부상 기간 (일)",
        "구속 (km/h)"
    ]

    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            "필요한 열이 없습니다: " + ", ".join(missing_columns)
        )

    numeric_columns = [
        "팔 각도 (°)",
        "부상 횟수",
        "총 부상 기간 (일)",
        "구속 (km/h)"
    ]

    for col in numeric_columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["선수명 (Name)"] = (
        df["선수명 (Name)"]
        .fillna("이름 없음")
        .astype(str)
    )

    return df


try:
    df = load_data()

except FileNotFoundError:
    st.error(
        "CSV 파일을 찾을 수 없습니다. "
        "GitHub 저장소에서 main.py와 CSV 파일이 "
        "같은 폴더에 있는지 확인해 주세요."
    )
    st.stop()

except Exception as e:
    st.error(f"데이터를 불러오는 중 오류가 발생했습니다: {e}")
    st.stop()


# --------------------------------------------------
# 데이터 정리
# --------------------------------------------------

# 팔 각도는 -180°부터 180°까지 유지
# 음수 각도 선수도 삭제하지 않음
df = df[
    df["팔 각도 (°)"].between(-180, 180, inclusive="both")
].copy()

angle_df = df.dropna(
    subset=["팔 각도 (°)", "부상 횟수"]
).copy()

duration_df = df.dropna(
    subset=["팔 각도 (°)", "총 부상 기간 (일)"]
).copy()

velocity_df = df.dropna(
    subset=["팔 각도 (°)", "구속 (km/h)"]
).copy()

velocity_injury_df = df.dropna(
    subset=["구속 (km/h)", "부상 횟수"]
).copy()

velocity_duration_df = df.dropna(
    subset=["구속 (km/h)", "총 부상 기간 (일)"]
).copy()


# --------------------------------------------------
# 데이터 요약
# --------------------------------------------------

st.subheader("📊 분석 데이터")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "전체 선수 수",
    f"{len(df):,}명"
)

col2.metric(
    "평균 팔 각도",
    f"{df['팔 각도 (°)'].mean():.1f}°"
    if df["팔 각도 (°)"].notna().any()
    else "-"
)

col3.metric(
    "평균 구속",
    f"{df['구속 (km/h)'].mean():.1f} km/h"
    if df["구속 (km/h)"].notna().any()
    else "-"
)

col4.metric(
    "부상 경험 선수",
    f"{(df['부상 횟수'].fillna(0) >= 1).sum():,}명"
)

st.divider()


# --------------------------------------------------
# 그래프 1. 팔 각도와 부상 횟수
# --------------------------------------------------

st.subheader("1. 팔 각도와 부상 횟수")

st.write(
    "팔 각도에 따라 선수들의 부상 횟수가 "
    "어떻게 분포하는지 보여줍니다."
)

fig1 = px.scatter(
    angle_df,
    x="팔 각도 (°)",
    y="부상 횟수",
    hover_name="선수명 (Name)",
    hover_data={
        "팔 각도 (°)": ":.1f",
        "부상 횟수": True,
        "총 부상 기간 (일)": True,
        "구속 (km/h)": ":.1f"
    },
    labels={
        "팔 각도 (°)": "팔 각도 (°)",
        "부상 횟수": "부상 횟수"
    }
)

fig1.update_traces(
    marker=dict(size=9, opacity=0.7)
)

fig1.update_layout(
    xaxis=dict(range=[-180, 180]),
    height=500
)

st.plotly_chart(fig1, use_container_width=True)


# --------------------------------------------------
# 그래프 2. 팔 각도와 총 부상 기간
# --------------------------------------------------

st.subheader("2. 팔 각도와 총 부상 기간")

st.write(
    "부상 기간의 차이가 크기 때문에 로그 눈금을 사용합니다. "
    "마우스를 올리면 실제 부상 일수를 확인할 수 있습니다."
)

duration_df = duration_df[
    duration_df["총 부상 기간 (일)"] >= 0
].copy()

duration_df["로그 부상 기간"] = np.log1p(
    duration_df["총 부상 기간 (일)"]
)

duration_ticks = [
    0, 1, 3, 7, 14, 30, 60, 100, 180, 365, 730
]

fig2 = px.scatter(
    duration_df,
    x="팔 각도 (°)",
    y="로그 부상 기간",
    hover_name="선수명 (Name)",
    hover_data={
        "팔 각도 (°)": ":.1f",
        "총 부상 기간 (일)": True,
        "부상 횟수": True,
        "로그 부상 기간": False
    },
    labels={
        "팔 각도 (°)": "팔 각도 (°)",
        "로그 부상 기간": "총 부상 기간 (일)"
    }
)

fig2.update_yaxes(
    tickmode="array",
    tickvals=np.log1p(duration_ticks),
    ticktext=[str(x) for x in duration_ticks],
    title="총 부상 기간 (일, 로그 눈금)"
)

fig2.update_traces(
    marker=dict(size=9, opacity=0.7)
)

fig2.update_layout(
    xaxis=dict(range=[-180, 180]),
    height=500
)

st.plotly_chart(fig2, use_container_width=True)


# --------------------------------------------------
# 그래프 3. 팔 각도 구간별 부상률
# --------------------------------------------------

st.subheader("3. 팔 각도 구간별 부상률")

st.write(
    "팔 각도를 10도 간격으로 나누고, "
    "각 구간에서 부상을 한 번 이상 경험한 선수의 비율을 계산합니다."
)

rate_df = df.dropna(
    subset=["팔 각도 (°)", "부상 횟수"]
).copy()

rate_df["팔 각도 계산용"] = rate_df["팔 각도 (°)"].clip(
    upper=179.999
)

bins = np.arange(-180, 181, 10)

labels = [
    f"{bins[i]}° ~ {bins[i + 1]}°"
    for i in range(len(bins) - 1)
]

rate_df["팔 각도 구간"] = pd.cut(
    rate_df["팔 각도 계산용"],
    bins=bins,
    labels=labels,
    right=False,
    include_lowest=True
)

angle_injury_rate = (
    rate_df.groupby("팔 각도 구간", observed=False)
    .agg(
        선수수=("선수명 (Name)", "count"),
        부상선수수=("부상 횟수", lambda x: (x >= 1).sum())
    )
    .reset_index()
    .rename(columns={
        "선수수": "선수 수",
        "부상선수수": "부상 선수 수"
    })
)

angle_injury_rate = angle_injury_rate[
    angle_injury_rate["선수 수"] > 0
].copy()

angle_injury_rate["부상률 (%)"] = (
    angle_injury_rate["부상 선수 수"]
    / angle_injury_rate["선수 수"] * 100
)

fig3 = px.bar(
    angle_injury_rate,
    x="팔 각도 구간",
    y="부상률 (%)",
    hover_data={
        "선수 수": True,
        "부상 선수 수": True,
        "부상률 (%)": ":.1f"
    },
    labels={
        "팔 각도 구간": "팔 각도 구간",
        "부상률 (%)": "부상률 (%)"
    }
)

fig3.update_layout(
    height=500,
    xaxis_tickangle=-45
)

st.plotly_chart(fig3, use_container_width=True)

st.caption(
    "참고: 구간별 선수 수가 적으면 부상률이 크게 달라질 수 있습니다."
)

with st.expander("팔 각도 구간별 부상률 표 보기"):
    st.dataframe(
        angle_injury_rate,
        use_container_width=True,
        hide_index=True
    )


# --------------------------------------------------
# 그래프 4. 팔 각도와 구속
# --------------------------------------------------

st.divider()

st.subheader("4. 팔 각도와 구속")

st.write(
    "투수의 팔 각도와 구속 사이의 분포를 보여줍니다. "
    "각 점은 선수 한 명입니다."
)

fig4 = px.scatter(
    velocity_df,
    x="팔 각도 (°)",
    y="구속 (km/h)",
    hover_name="선수명 (Name)",
    hover_data={
        "팔 각도 (°)": ":.1f",
        "구속 (km/h)": ":.1f",
        "부상 횟수": True,
        "총 부상 기간 (일)": True
    },
    labels={
        "팔 각도 (°)": "팔 각도 (°)",
        "구속 (km/h)": "구속 (km/h)"
    }
)

fig4.update_traces(
    marker=dict(size=9, opacity=0.7)
)

fig4.update_layout(
    xaxis=dict(range=[-180, 180]),
    height=500
)

st.plotly_chart(fig4, use_container_width=True)


# --------------------------------------------------
# 그래프 5. 구속과 부상 횟수
# --------------------------------------------------

st.subheader("5. 구속과 부상 횟수")

st.write(
    "구속에 따라 선수들의 부상 횟수가 "
    "어떻게 분포하는지 보여줍니다."
)

fig5 = px.scatter(
    velocity_injury_df,
    x="구속 (km/h)",
    y="부상 횟수",
    hover_name="선수명 (Name)",
    hover_data={
        "구속 (km/h)": ":.1f",
        "부상 횟수": True,
        "총 부상 기간 (일)": True,
        "팔 각도 (°)": ":.1f"
    },
    labels={
        "구속 (km/h)": "구속 (km/h)",
        "부상 횟수": "부상 횟수"
    }
)

fig5.update_traces(
    marker=dict(size=9, opacity=0.7)
)

fig5.update_layout(height=500)

st.plotly_chart(fig5, use_container_width=True)


# --------------------------------------------------
# 그래프 6. 구속과 총 부상 기간
# --------------------------------------------------

st.subheader("6. 구속과 총 부상 기간")

st.write(
    "구속과 총 부상 기간의 분포를 보여줍니다. "
    "부상 기간은 로그 눈금으로 표시합니다."
)

velocity_duration_df = velocity_duration_df[
    velocity_duration_df["총 부상 기간 (일)"] >= 0
].copy()

velocity_duration_df["로그 부상 기간"] = np.log1p(
    velocity_duration_df["총 부상 기간 (일)"]
)

fig6 = px.scatter(
    velocity_duration_df,
    x="구속 (km/h)",
    y="로그 부상 기간",
    hover_name="선수명 (Name)",
    hover_data={
        "구속 (km/h)": ":.1f",
        "총 부상 기간 (일)": True,
        "부상 횟수": True,
        "팔 각도 (°)": ":.1f",
        "로그 부상 기간": False
    },
    labels={
        "구속 (km/h)": "구속 (km/h)",
        "로그 부상 기간": "총 부상 기간 (일)"
    }
)

fig6.update_yaxes(
    tickmode="array",
    tickvals=np.log1p(duration_ticks),
    ticktext=[str(x) for x in duration_ticks],
    title="총 부상 기간 (일, 로그 눈금)"
)

fig6.update_traces(
    marker=dict(size=9, opacity=0.7)
)

fig6.update_layout(height=500)

st.plotly_chart(fig6, use_container_width=True)


# --------------------------------------------------
# 회귀분석 공통 함수
# --------------------------------------------------

def regression_analysis(data, feature):

    target = "총 부상 기간 (일)"

    model_df = data[
        [feature, target, "선수명 (Name)"]
    ].dropna().copy()

    model_df = model_df[
        model_df[target] >= 0
    ].copy()

    if len(model_df) < 5:
        st.warning("회귀분석을 진행하기에 데이터가 부족합니다.")
        return

    X = model_df[[feature]]
    y = model_df[target]

    # 학습용 80%, 평가용 20%
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42
    )

    model = LinearRegression()
    model.fit(X_train, y_train)

    # 평가용 데이터 예측
    predictions = model.predict(X_test)

    # 성능 지표
    mse = mean_squared_error(y_test, predictions)
    mae = mean_absolute_error(y_test, predictions)
    r2 = r2_score(y_test, predictions)

    # 회귀식 계수
    a = model.coef_[0]
    b = model.intercept_

    st.write("#### 회귀식")

    st.latex(
        rf"\text{{총 부상 기간}} = {a:.4f}\times x + {b:.4f}"
    )

    st.caption(
        f"a = {a:.4f}, b = {b:.4f}"
    )

    # 성능 지표 표시
    st.write("#### 모델 성능 평가")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("MSE", f"{mse:.3f}")
    col2.metric("MAE", f"{mae:.3f}일")
    col3.metric("R²", f"{r2:.3f}")
    col4.metric("평가 데이터", f"{len(y_test)}명")

    st.caption(
        "MSE는 오차 제곱의 평균(일²), MAE는 평균 절대 오차(일)입니다. "
        "두 값은 낮을수록 좋습니다. R²는 1에 가까울수록 "
        "평가 데이터의 변동을 잘 설명합니다. 음수도 나올 수 있습니다."
    )

    # 실제값과 예측값 비교
    result_df = pd.DataFrame({
        "실제 총 부상 기간 (일)": y_test.to_numpy(),
        "예측 총 부상 기간 (일)": predictions
    })

    fig = px.scatter(
        result_df,
        x="실제 총 부상 기간 (일)",
        y="예측 총 부상 기간 (일)",
        labels={
            "실제 총 부상 기간 (일)": "실제 총 부상 기간 (일)",
            "예측 총 부상 기간 (일)": "예측 총 부상 기간 (일)"
        },
        title="실제 부상 기간과 예측 부상 기간 비교"
    )

    # 이상적인 예측선
    min_value = min(
        result_df["실제 총 부상 기간 (일)"].min(),
        result_df["예측 총 부상 기간 (일)"].min()
    )

    max_value = max(
        result_df["실제 총 부상 기간 (일)"].max(),
        result_df["예측 총 부상 기간 (일)"].max()
    )

    fig.add_trace(
        go.Scatter(
            x=[min_value, max_value],
            y=[min_value, max_value],
            mode="lines",
            name="이상적인 예측선",
            line=dict(dash="dash")
        )
    )

    fig.update_traces(
        marker=dict(size=9, opacity=0.7),
        selector=dict(mode="markers")
    )

    fig.update_layout(height=450)

    st.plotly_chart(fig, use_container_width=True)

    # 예측 결과 표
    with st.expander("실제 부상 기간과 예측 부상 기간 확인"):

        result_display = model_df.loc[
            X_test.index,
            ["선수명 (Name)", feature]
        ].copy()

        result_display["실제 총 부상 기간 (일)"] = y_test
        result_display["예측 총 부상 기간 (일)"] = predictions

        result_display["예측 오차 (일)"] = (
            result_display["실제 총 부상 기간 (일)"]
            - result_display["예측 총 부상 기간 (일)"]
        )

        st.dataframe(
            result_display.reset_index(drop=True),
            use_container_width=True,
            hide_index=True
        )


# --------------------------------------------------
# 그래프 7. 팔 각도로 총 부상 기간 예측
# --------------------------------------------------

st.divider()

st.header("📈 회귀분석")

st.subheader("7. 팔 각도로 총 부상 기간 예측")

st.write(
    "팔 각도를 독립변수로 사용하여 "
    "총 부상 기간을 예측하는 단순 선형회귀 모델입니다."
)

st.latex(
    r"\text{총 부상 기간}=a\times\text{팔 각도}+b"
)

angle_model_df = df.dropna(
    subset=["팔 각도 (°)", "총 부상 기간 (일)"]
).copy()

regression_analysis(
    angle_model_df,
    "팔 각도 (°)"
)


# --------------------------------------------------
# 그래프 8. 구속으로 총 부상 기간 예측
# --------------------------------------------------

st.divider()

st.subheader("8. 구속으로 총 부상 기간 예측")

st.write(
    "구속을 독립변수로 사용하여 "
    "총 부상 기간을 예측하는 단순 선형회귀 모델입니다."
)

st.latex(
    r"\text{총 부상 기간}=a\times\text{구속}+b"
)

velocity_model_df = df.dropna(
    subset=["구속 (km/h)", "총 부상 기간 (일)"]
).copy()

regression_analysis(
    velocity_model_df,
    "구속 (km/h)"
)


# --------------------------------------------------
# 전체 데이터 확인
# --------------------------------------------------

st.divider()

with st.expander("전체 분석 데이터 확인"):
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

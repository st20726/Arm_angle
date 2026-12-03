
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from pathlib import Path

# --------------------------------------------------
# 기본 설정
# --------------------------------------------------
st.set_page_config(
    page_title="투수 팔 각도와 부상 분석",
    page_icon="⚾",
    layout="wide"
)

st.title("⚾ 투수 팔 각도와 부상 분석")

# main.py와 같은 폴더에 CSV 파일을 저장
DATA_FILE = "MLB_팔각도_부상이력_구속_통합데이터.csv"
DATA_PATH = Path(__file__).parent / DATA_FILE

# --------------------------------------------------
# 데이터 불러오기
# --------------------------------------------------
@st.cache_data
def load_data():
    df = pd.read_csv(DATA_PATH, encoding="utf-8-sig")

    # 분석에 필요한 열
    required_columns = [
        "선수명 (Name)",
        "팔 각도 (°)",
        "부상 횟수",
        "총 부상 기간 (일)",
        "구속 (km/h)"
    ]

    missing = [col for col in required_columns if col not in df.columns]

    if missing:
        raise ValueError(
            "CSV 파일에 필요한 열이 없습니다: " + ", ".join(missing)
        )

    # 숫자형 데이터 변환
    numeric_columns = [
        "팔 각도 (°)",
        "부상 횟수",
        "총 부상 기간 (일)",
        "구속 (km/h)"
    ]

    for col in numeric_columns:
        df[col] = pd.to_numeric(
            df[col].astype(str).str.replace(",", "", regex=False),
            errors="coerce"
        )

    # 분석에 필요한 값이 없는 행만 제외
    df = df.dropna(subset=required_columns).copy()

    # 선수명 정리
    df["선수명 (Name)"] = (
        df["선수명 (Name)"].astype(str).str.strip()
    )

    # 음수 팔 각도는 삭제하지 않음
    return df


try:
    df = load_data()

except FileNotFoundError:
    st.error(
        f"'{DATA_FILE}' 파일을 찾을 수 없습니다. "
        "main.py와 같은 폴더에 CSV 파일을 업로드해 주세요."
    )
    st.stop()

except Exception as e:
    st.error(f"데이터를 불러오는 중 오류가 발생했습니다: {e}")
    st.stop()


# --------------------------------------------------
# 공통 그래프 함수
# --------------------------------------------------
def make_scatter(
    data,
    x,
    y,
    title,
    x_title,
    y_title,
    hover_columns=None
):
    if hover_columns is None:
        hover_columns = []

    hover_data = {}

    for col in hover_columns:
        if col in data.columns:
            hover_data[col] = True

    fig = px.scatter(
        data,
        x=x,
        y=y,
        hover_name="선수명 (Name)",
        hover_data=hover_data,
        title=title,
        labels={
            x: x_title,
            y: y_title
        }
    )

    fig.update_traces(
        marker=dict(
            size=9,
            opacity=0.75
        )
    )

    fig.update_layout(
        height=500,
        title_x=0.02,
        xaxis_title=x_title,
        yaxis_title=y_title,
        hoverlabel=dict(
            font_size=13
        )
    )

    return fig


# --------------------------------------------------
# 부상 기간 로그 그래프 함수
# --------------------------------------------------
def make_log_duration_scatter(data, x, title, x_title):
    plot_data = data.copy()

    # 0일을 포함하기 위해 log(1 + 부상 기간) 사용
    plot_data["_부상기간_로그"] = np.log1p(
        plot_data["총 부상 기간 (일)"]
    )

    fig = px.scatter(
        plot_data,
        x=x,
        y="_부상기간_로그",
        hover_name="선수명 (Name)",
        hover_data={
            "총 부상 기간 (일)": True,
            "부상 횟수": True,
            "구속 (km/h)": ":.1f",
            "팔 각도 (°)": ":.1f",
            "_부상기간_로그": False
        },
        title=title,
        labels={
            x: x_title,
            "_부상기간_로그": "총 부상 기간 (일, 로그 눈금)"
        }
    )

    # 실제 부상 일수를 눈금에 표시
    tick_days = [
        0, 1, 3, 7, 14, 30, 60, 90, 180, 365, 730
    ]

    max_days = max(
        1,
        int(plot_data["총 부상 기간 (일)"].max())
    )

    tick_days = [
        day for day in tick_days if day <= max_days
    ]

    if max_days not in tick_days:
        tick_days.append(max_days)

    tick_days = sorted(set(tick_days))

    fig.update_yaxes(
        tickmode="array",
        tickvals=[np.log1p(day) for day in tick_days],
        ticktext=[str(day) for day in tick_days]
    )

    fig.update_traces(
        marker=dict(
            size=9,
            opacity=0.75
        )
    )

    fig.update_layout(
        height=500,
        title_x=0.02,
        xaxis_title=x_title,
        yaxis_title="총 부상 기간 (일, 로그 눈금)",
        hoverlabel=dict(font_size=13)
    )

    return fig


# --------------------------------------------------
# 데이터 요약
# --------------------------------------------------
st.subheader("📊 분석 데이터")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("분석 선수 수", f"{len(df):,}명")

with col2:
    st.metric(
        "부상 이력이 있는 선수",
        f"{(df['부상 횟수'] >= 1).sum():,}명"
    )

with col3:
    st.metric(
        "평균 구속",
        f"{df['구속 (km/h)'].mean():.1f} km/h"
    )


# --------------------------------------------------
# 그래프 1. 팔 각도 - 부상 횟수
# --------------------------------------------------
st.divider()
st.subheader("1. 팔 각도와 부상 횟수")

fig1 = make_scatter(
    data=df,
    x="팔 각도 (°)",
    y="부상 횟수",
    title="팔 각도와 부상 횟수의 관계",
    x_title="팔 각도 (°)",
    y_title="부상 횟수",
    hover_columns=[
        "팔 각도 구간",
        "부상 횟수",
        "총 부상 기간 (일)",
        "구속 (km/h)"
    ]
)

st.plotly_chart(fig1, use_container_width=True)


# --------------------------------------------------
# 그래프 2. 팔 각도 - 부상 기간
# --------------------------------------------------
st.subheader("2. 팔 각도와 총 부상 기간")

fig2 = make_log_duration_scatter(
    data=df,
    x="팔 각도 (°)",
    title="팔 각도와 총 부상 기간의 관계",
    x_title="팔 각도 (°)"
)

st.plotly_chart(fig2, use_container_width=True)


# --------------------------------------------------
# 그래프 3. 팔 각도 구간별 부상 비율
# --------------------------------------------------
st.subheader("3. 팔 각도 구간별 부상 비율")

# 10도 단위로 구간 나누기
bins = np.arange(-180, 181, 10)

# 180도인 선수도 마지막 구간에 포함
angle_for_bins = df["팔 각도 (°)"].clip(upper=179.999)

df["팔 각도 구간_10도"] = pd.cut(
    angle_for_bins,
    bins=bins,
    right=False,
    include_lowest=True
)

rate_data = (
    df.groupby("팔 각도 구간_10도", observed=True)
    .agg(
        선수 수=("선수명 (Name)", "count"),
        부상 선수 수=("부상 횟수", lambda x: (x >= 1).sum())
    )
    .reset_index()
)

rate_data["부상 비율 (%)"] = (
    rate_data["부상 선수 수"] /
    rate_data["선수 수"] * 100
)

rate_data["팔 각도 구간"] = rate_data[
    "팔 각도 구간_10도"
].apply(
    lambda x: f"{int(x.left)}° ~ {int(x.right)}°"
)

fig3 = px.bar(
    rate_data,
    x="팔 각도 구간",
    y="부상 비율 (%)",
    hover_data={
        "선수 수": True,
        "부상 선수 수": True,
        "부상 비율 (%)": ":.1f"
    },
    title="팔 각도 10도 구간별 부상 선수 비율",
    labels={
        "팔 각도 구간": "팔 각도 구간",
        "부상 비율 (%)": "부상 선수 비율 (%)"
    }
)

fig3.update_layout(
    height=500,
    title_x=0.02,
    xaxis_title="팔 각도 구간",
    yaxis_title="부상 선수 비율 (%)",
    xaxis_tickangle=-45
)

st.plotly_chart(fig3, use_container_width=True)


# --------------------------------------------------
# 그래프 4. 팔 각도 - 구속
# --------------------------------------------------
st.divider()
st.subheader("4. 팔 각도와 구속")

fig4 = make_scatter(
    data=df,
    x="팔 각도 (°)",
    y="구속 (km/h)",
    title="팔 각도와 구속의 관계",
    x_title="팔 각도 (°)",
    y_title="구속 (km/h)",
    hover_columns=[
        "팔 각도 구간",
        "구속 (mph)",
        "구속 (km/h)",
        "부상 횟수",
        "총 부상 기간 (일)"
    ]
)

st.plotly_chart(fig4, use_container_width=True)


# --------------------------------------------------
# 그래프 5. 구속 - 부상 횟수
# --------------------------------------------------
st.subheader("5. 구속과 부상 횟수")

fig5 = make_scatter(
    data=df,
    x="구속 (km/h)",
    y="부상 횟수",
    title="구속과 부상 횟수의 관계",
    x_title="구속 (km/h)",
    y_title="부상 횟수",
    hover_columns=[
        "팔 각도 (°)",
        "부상 횟수",
        "총 부상 기간 (일)",
        "구속 (mph)"
    ]
)

st.plotly_chart(fig5, use_container_width=True)


# --------------------------------------------------
# 그래프 6. 구속 - 부상 기간
# --------------------------------------------------
st.subheader("6. 구속과 총 부상 기간")

fig6 = make_log_duration_scatter(
    data=df,
    x="구속 (km/h)",
    title="구속과 총 부상 기간의 관계",
    x_title="구속 (km/h)"
)

st.plotly_chart(fig6, use_container_width=True)


# --------------------------------------------------
# 원본 데이터 표
# --------------------------------------------------
st.divider()
st.subheader("📋 선수별 데이터")

show_columns = [
    "선수명 (Name)",
    "소속팀",
    "투구손",
    "팔 각도 (°)",
    "구속 (km/h)",
    "부상 횟수",
    "총 부상 기간 (일)"
]

st.dataframe(
    df[show_columns].sort_values(
        "팔 각도 (°)"
    ),
    use_container_width=True,
    hide_index=True
)


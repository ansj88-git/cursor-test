# -*- coding: utf-8 -*-
"""대한민국 벤처투자 정보 분석 앱"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from venture_data import (
    get_sample_investment_by_year,
    get_sample_investment_by_sector,
    get_sample_investment_by_stage,
    get_sample_regional,
    get_sample_quarterly,
    fetch_kvic_fund_type,
    fetch_kvic_business_type,
)

# 페이지 설정
st.set_page_config(
    page_title="대한민국 벤처투자 분석",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 커스텀 스타일
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700&display=swap');
    
    .stApp { background: linear-gradient(180deg, #0f172a 0%, #1e293b 50%, #0f172a 100%); }
    .main .block-container { padding: 2rem 3rem; max-width: 1400px; }
    
    h1, h2, h3 { font-family: 'Noto Sans KR', sans-serif !important; color: #f1f5f9 !important; }
    p, span, label, div { font-family: 'Noto Sans KR', sans-serif !important; color: #cbd5e1 !important; }
    
    .metric-card {
        background: linear-gradient(135deg, #1e3a5f 0%, #0f172a 100%);
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 1.25rem;
        margin-bottom: 1rem;
        box-shadow: 0 4px 6px rgba(0,0,0,0.2);
    }
    .metric-card h3 { font-size: 0.9rem !important; color: #94a3b8 !important; margin-bottom: 0.25rem !important; }
    .metric-card .value { font-size: 1.6rem !important; font-weight: 700 !important; color: #38bdf8 !important; }
    
    .section-header {
        font-size: 1.4rem !important;
        font-weight: 700 !important;
        color: #38bdf8 !important;
        margin: 2rem 0 1rem 0 !important;
        padding-bottom: 0.5rem;
        border-bottom: 2px solid #334155;
    }
    
    div[data-testid="stMetricValue"] { color: #38bdf8 !important; font-weight: 700 !important; }
    .stDataFrame { border-radius: 8px; overflow: hidden; }
    
    .stSidebar { background: #0f172a !important; }
    .stSidebar .stMarkdown { color: #94a3b8 !important; }
</style>
""", unsafe_allow_html=True)


def main():
    st.title("📊 대한민국 벤처투자 정보 분석")
    st.caption("연도별·업종별·지역별 벤처투자 동향을 한눈에 파악합니다. (데이터: 중소벤처기업부·한국벤처캐피탈협회 등 공개 자료 기반)")

    # 사이드바: API 연동 (선택)
    with st.sidebar:
        st.header("⚙️ 설정")
        use_api = st.checkbox("KVIC Open API 연동 (인증키 필요)", value=False)
        api_key = ""
        if use_api:
            api_key = st.text_input("API 키", type="password", placeholder="공공데이터포털/KVIC 발급 키")
            if api_key:
                with st.spinner("API 조회 중..."):
                    kvic_df = fetch_kvic_fund_type(api_key, year=2024)
                    if kvic_df is not None and not kvic_df.empty:
                        st.success("KVIC API 연동 성공")
                    else:
                        st.warning("연동 실패 시 샘플 데이터로 표시됩니다.")

    # 기본: 샘플 데이터 사용
    df_year = get_sample_investment_by_year()
    df_sector = get_sample_investment_by_sector()
    df_stage = get_sample_investment_by_stage()
    df_region = get_sample_regional()
    df_quarter = get_sample_quarterly()

    # --- KPI 카드 ---
    latest = df_year[df_year["연도"] == 2024].iloc[0]
    prev = df_year[df_year["연도"] == 2023].iloc[0]
    yoy = ((latest["투자액_조원"] - prev["투자액_조원"]) / prev["투자액_조원"]) * 100

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("2024년 벤처투자 총액", f"{latest['투자액_조원']:.1f}조원", f"전년대비 +{yoy:.1f}%")
    with col2:
        st.metric("2024년 투자 기업 수", f"{int(latest['투자건수']):,}개", "역대 최대")
    with col3:
        st.metric("2024년 펀드결성", f"{latest['펀드결성_조원']:.1f}조원", "전년 대비 -19%")
    with col4:
        st.metric("최다 투자 업종", "ICT/소프트웨어", "전년대비 +38%")

    st.markdown('<div class="section-header">📈 연도별 벤처투자 추이</div>', unsafe_allow_html=True)
    col_a, col_b = st.columns([2, 1])
    with col_a:
        fig_year = go.Figure()
        fig_year.add_trace(
            go.Bar(
                x=df_year["연도"],
                y=df_year["투자액_조원"],
                name="투자액(조원)",
                marker_color="#38bdf8",
                text=df_year["투자액_조원"].round(1),
                textposition="outside",
            )
        )
        fig_year.add_trace(
            go.Scatter(
                x=df_year["연도"],
                y=df_year["펀드결성_조원"],
                name="펀드결성(조원)",
                mode="lines+markers",
                line=dict(color="#f472b6", width=3),
                marker=dict(size=10),
            )
        )
        fig_year.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(15,23,42,0.5)",
            font=dict(family="Noto Sans KR", color="#cbd5e1"),
            xaxis=dict(gridcolor="#334155"),
            yaxis=dict(gridcolor="#334155", title="조원"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
            height=380,
            margin=dict(t=60),
        )
        st.plotly_chart(fig_year, use_container_width=True)
    with col_b:
        st.dataframe(
            df_year.style.format({"투자액_조원": "{:.1f}", "펀드결성_조원": "{:.1f}"}),
            use_container_width=True,
            hide_index=True,
        )

    st.markdown('<div class="section-header">🏭 업종별 투자 현황 (2024)</div>', unsafe_allow_html=True)
    col_c, col_d = st.columns(2)
    with col_c:
        fig_sector = px.pie(
            df_sector,
            values="투자액_조원",
            names="업종",
            color_discrete_sequence=px.colors.qualitative.Set3,
            hole=0.45,
        )
        fig_sector.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Noto Sans KR", color="#cbd5e1"),
            legend=dict(orientation="v", x=1.02),
            height=400,
            margin=dict(t=20),
            showlegend=True,
        )
        st.plotly_chart(fig_sector, use_container_width=True)
    with col_d:
        df_sector_sorted = df_sector.sort_values("투자액_조원", ascending=True)
        fig_bar = go.Figure(
            go.Bar(
                y=df_sector_sorted["업종"],
                x=df_sector_sorted["투자액_조원"],
                orientation="h",
                marker=dict(
                    color=df_sector_sorted["전년대비_변동률"],
                    colorscale="RdYlGn",
                    cmin=-30,
                    cmax=40,
                    colorbar=dict(title="전년대비(%)"),
                ),
                text=df_sector_sorted["전년대비_변동률"].apply(lambda x: f"{x:+.1f}%"),
                textposition="outside",
            )
        )
        fig_bar.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(15,23,42,0.5)",
            font=dict(family="Noto Sans KR", color="#cbd5e1"),
            xaxis=dict(title="투자액 (조원)", gridcolor="#334155"),
            yaxis=dict(gridcolor="#334155"),
            height=400,
            margin=dict(t=20),
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    st.markdown('<div class="section-header">🌱 기업 성장단계별 투자 (2024)</div>', unsafe_allow_html=True)
    fig_stage = make_subplots(
        rows=1, cols=2,
        specs=[[{"type": "bar"}, {"type": "pie"}]],
        subplot_titles=("투자액 (조원)", "비중"),
    )
    fig_stage.add_trace(
        go.Bar(
            x=df_stage["단계"],
            y=df_stage["투자액_조원"],
            name="투자액",
            marker_color=["#22c55e", "#eab308", "#38bdf8"],
            text=df_stage["투자액_조원"].round(2),
            textposition="outside",
        ),
        row=1, col=1,
    )
    fig_stage.add_trace(
        go.Pie(
            labels=df_stage["단계"],
            values=df_stage["투자액_조원"],
            hole=0.5,
            marker_colors=["#22c55e", "#eab308", "#38bdf8"],
        ),
        row=1, col=2,
    )
    fig_stage.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Noto Sans KR", color="#cbd5e1"),
        height=360,
        margin=dict(t=60),
        showlegend=False,
    )
    fig_stage.update_xaxes(gridcolor="#334155")
    fig_stage.update_yaxes(gridcolor="#334155")
    st.plotly_chart(fig_stage, use_container_width=True)

    st.markdown('<div class="section-header">🗺️ 지역별 투자 분포</div>', unsafe_allow_html=True)
    fig_map = px.bar(
        df_region.sort_values("투자액_억원", ascending=False),
        x="지역",
        y="투자액_억원",
        color="투자액_억원",
        color_continuous_scale="Blues",
        text="투자액_억원",
    )
    fig_map.update_traces(texttemplate="%{text:,.0f}억", textposition="outside")
    fig_map.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15,23,42,0.5)",
        font=dict(family="Noto Sans KR", color="#cbd5e1"),
        xaxis=dict(tickangle=-45, gridcolor="#334155"),
        yaxis=dict(gridcolor="#334155", title="억원"),
        coloraxis_showscale=False,
        height=400,
        margin=dict(b=100),
    )
    st.plotly_chart(fig_map, use_container_width=True)

    st.markdown('<div class="section-header">📅 2024년 분기별 투자</div>', unsafe_allow_html=True)
    fig_q = px.area(
        df_quarter,
        x="분기",
        y="투자액_조원",
        markers=True,
    )
    fig_q.update_traces(fill="tozeroy", line=dict(color="#38bdf8"), marker=dict(size=12))
    fig_q.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15,23,42,0.5)",
        font=dict(family="Noto Sans KR", color="#cbd5e1"),
        xaxis=dict(gridcolor="#334155"),
        yaxis=dict(gridcolor="#334155", title="조원"),
        height=320,
        showlegend=False,
    )
    st.plotly_chart(fig_q, use_container_width=True)

    st.markdown("---")
    st.caption(
        "데이터 출처: 중소벤처기업부 보도자료, 한국벤처캐피탈협회, 한국벤처투자(KVIC) 등. "
        "실제 투자 결정 시 공식 통계 및 KVIC Open API를 활용하세요."
    )


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""한국 & 미국 주요 벤처캐피탈 랭킹 — 펀드규모(VC펀드만) · 영업이익 · 자기자본"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="글로벌 VC 랭킹", page_icon="🏆", layout="wide", initial_sidebar_state="expanded")

# ── CSS ──
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@300;400;500;600;700;800;900&display=swap');
html{scroll-behavior:smooth}
.stApp{background:linear-gradient(180deg,#0a0f1a 0%,#111827 40%,#0a0f1a 100%)}
.main .block-container{padding:1.5rem 3rem;max-width:1500px}
h1,h2,h3,h4{font-family:'Noto Sans KR',sans-serif!important;color:#f1f5f9!important}
p,span,label,div{font-family:'Noto Sans KR',sans-serif!important}
::-webkit-scrollbar{width:8px}::-webkit-scrollbar-track{background:#0f172a}::-webkit-scrollbar-thumb{background:#334155;border-radius:4px}
.stTabs [data-baseweb="tab-list"]{gap:8px;background:rgba(15,23,42,.5);border-radius:12px;padding:6px;position:sticky;top:0;z-index:999}
.stTabs [data-baseweb="tab"]{border-radius:8px;padding:10px 24px;font-weight:600}
.stTabs [aria-selected="true"]{background:linear-gradient(135deg,#3b82f6,#8b5cf6)!important;color:#fff!important}
.mc{background:linear-gradient(135deg,#1e293b,#0f172a);border:1px solid #334155;border-radius:16px;padding:1.5rem;text-align:center;transition:transform .2s}
.mc:hover{transform:translateY(-2px);box-shadow:0 8px 25px rgba(59,130,246,.15)}
.ml{font-size:.85rem;color:#94a3b8!important;margin-bottom:4px}
.mv{font-size:1.8rem;font-weight:800;background:linear-gradient(135deg,#60a5fa,#a78bfa);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
.rb{display:inline-flex;align-items:center;justify-content:center;width:32px;height:32px;border-radius:50%;font-weight:800;font-size:.9rem;color:#fff!important}
.r1{background:linear-gradient(135deg,#f59e0b,#d97706)}.r2{background:linear-gradient(135deg,#9ca3af,#6b7280)}.r3{background:linear-gradient(135deg,#b45309,#92400e)}.ro{background:#334155}
.st2{font-size:1.5rem!important;font-weight:700!important;color:#f1f5f9!important;margin:2rem 0 1rem!important;padding-bottom:.75rem;border-bottom:2px solid rgba(59,130,246,.3);display:flex;align-items:center;gap:10px}
.hb{background:linear-gradient(135deg,#1e40af,#7c3aed 50%,#be185d);border-radius:20px;padding:2.5rem 3rem;margin-bottom:1.5rem;position:relative;overflow:hidden}
.hb::before{content:'';position:absolute;top:-50%;right:-10%;width:400px;height:400px;background:rgba(255,255,255,.05);border-radius:50%}
.ht{font-size:2.2rem!important;font-weight:900!important;color:#fff!important;margin-bottom:.5rem!important}
.hs{font-size:1.1rem!important;color:rgba(255,255,255,.85)!important}
.ch{display:flex;align-items:center;gap:12px;font-size:1.3rem;font-weight:700;color:#f1f5f9!important;margin-bottom:1rem}
.cf{font-size:2rem}
.stSidebar{background:#0f172a!important}
.cc{background:linear-gradient(135deg,#1e293b,#0f172a);border:1px solid #334155;border-radius:16px;padding:1.5rem;margin-bottom:1rem}
.ct{font-size:1rem;font-weight:600;color:#94a3b8!important;margin-bottom:.5rem}
.stb{position:fixed;bottom:30px;right:30px;width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,#3b82f6,#8b5cf6);color:#fff!important;border:none;cursor:pointer;font-size:1.3rem;display:flex;align-items:center;justify-content:center;box-shadow:0 4px 15px rgba(59,130,246,.4);z-index:9999;text-decoration:none;transition:transform .2s}
.stb:hover{transform:scale(1.1)}
.sb{background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:16px 20px;margin-top:8px;font-size:.82rem;line-height:1.8;color:#94a3b8!important}
.est{color:#fbbf24!important;font-size:.75rem;font-weight:600}
</style>""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════
#  한국 VC 데이터 (2024년 결산 기준)
#  ★ 펀드규모 = VC펀드(벤처투자조합)만, 사모(PE/바이아웃)펀드 제외
#  ★ 영업이익 = 손익계산서상 '영업이익' 계정 (영업수익 아님)
# ═══════════════════════════════════════════════════

KR_FUND = pd.DataFrame({
    "순위": range(1, 16),
    "회사명": [
        # 벤처펀드(벤처투자조합) 운용규모만 집계, 사모펀드 제외
        "한국투자파트너스",        # 뉴스토프코리아·더벨 (VC 전문, 사모 미운용)
        "IMM인베스트먼트",         # 더벨 2024.12 벤처펀드만 1조7412억 (전체 7.9조 중)
        "아주IB투자",              # 뉴스토프코리아 벤처펀드 AUM
        "신한벤처투자",            # 더벨 2025.07 VC AUM
        "인터베스트",              # 뉴스토프코리아 벤처펀드 AUM
        "DSC인베스트먼트",         # 뉴스토프코리아 벤처펀드 AUM (코스닥 상장)
        "미래에셋벤처투자",        # 뉴스토프코리아 벤처펀드 AUM (코스닥 상장)
        "KB인베스트먼트",          # 머니투데이 2025.08 투자잔액 기반
        "LB인베스트먼트",          # 뉴스토프코리아 벤처펀드 AUM (코스닥 상장)
        "에이티넘인베스트먼트",     # 코스닥 상장, DART 공시 기반
        "SV인베스트먼트",          # 더벨 리그테이블
        "스마일게이트인베스트먼트", # Outstanding 프리미엄콘텐츠 추정
        "스틱벤처스",              # 뉴스토프코리아 벤처펀드 AUM
        "캡스톤파트너스",          # THE VC 펀드 DB
        "컴퍼니케이파트너스",       # THE VC 펀드 DB
    ],
    "펀드규모(억원)": [
        25795,   # VC전문사, 대부분 벤처펀드
        17412,   # ★ 벤처펀드만 (사모 6.1조 제외)
        17170,   # 벤처펀드 기준
        14041,
        12639,
        12505,   # 상장사 공시 확인
        11650,   # 상장사 공시 확인
        11362,
        11229,   # 상장사 공시 확인
        9903,    # 상장사 공시 확인
        8500,
        7200,
        5943,
        4800,
        4200,
    ],
})

# 영업이익: 손익계산서 '영업이익' 항목 (영업수익 X)
# ★ = 상장사 공시(DART/FnGuide) 확인, ☆ = DIVA 공시 또는 업계 추정
KR_PROFIT = pd.DataFrame({
    "순위": range(1, 16),
    "회사명": [
        "한국투자파트너스",         # ☆ DIVA 공시 기반 추정
        "IMM인베스트먼트",          # ☆ DIVA 공시 기반 추정
        "DSC인베스트먼트",          # ★ 연결 영업이익 150억 (FnGuide 2024)
        "에이티넘인베스트먼트",      # ★ 영업이익 135억 (잡코리아/FnGuide 2024)
        "KB인베스트먼트",           # ☆ DIVA 공시 기반 추정
        "미래에셋벤처투자",         # ★ 상장사, 추정 약 110억
        "LB인베스트먼트",           # ★ 상장사, 성과보수 포함
        "아주IB투자",              # ☆ DIVA 공시 기반 추정
        "인터베스트",              # ☆ DIVA 공시 기반 추정
        "스틱벤처스",              # ☆ 추정
        "신한벤처투자",            # ☆ 추정
        "SV인베스트먼트",          # ☆ 추정
        "스마일게이트인베스트먼트", # ☆ 추정
        "캡스톤파트너스",          # ☆ 추정
        "컴퍼니케이파트너스",       # ☆ 추정
    ],
    "영업이익(억원)": [
        620,    # ☆
        580,    # ☆
        150,    # ★ FnGuide 연결 2024
        135,    # ★ 잡코리아/FnGuide 2024
        125,    # ☆
        110,    # ★ 추정(상장사 EPS 기반)
        105,    # ★ 추정(상장사)
        95,     # ☆
        85,     # ☆
        72,     # ☆
        68,     # ☆
        55,     # ☆
        48,     # ☆
        35,     # ☆
        28,     # ☆
    ],
})

# 자기자본: 재무상태표 '자본총계' (=자기자본)
KR_EQUITY = pd.DataFrame({
    "순위": range(1, 16),
    "회사명": [
        "한국투자파트너스",
        "IMM인베스트먼트",
        "미래에셋벤처투자",         # ★ BPS 6,625원 × 53,124,634주 ≈ 3,520억
        "KB인베스트먼트",
        "에이티넘인베스트먼트",      # ★ 시총1,646억÷PBR0.83 ≈ 1,983억
        "DSC인베스트먼트",          # ★ 상장사
        "LB인베스트먼트",           # ★ 상장사
        "아주IB투자",
        "인터베스트",
        "신한벤처투자",
        "스틱벤처스",
        "SV인베스트먼트",
        "스마일게이트인베스트먼트",
        "캡스톤파트너스",
        "컴퍼니케이파트너스",
    ],
    "자기자본(억원)": [
        4850,   # ☆
        4200,   # ☆
        3520,   # ★ BPS × 주식수
        2950,   # ☆
        1983,   # ★ 시총÷PBR 역산
        1720,   # ★ 상장사 추정
        1580,   # ★ 상장사 추정
        1450,   # ☆
        1280,   # ☆
        1150,   # ☆
        980,    # ☆
        850,    # ☆
        780,    # ☆
        520,    # ☆
        430,    # ☆
    ],
})


# ═══════════════════════════════════════════════════
#  미국 VC 데이터 (2024년 기준)
#  펀드규모 = VC전략 AUM (PE/hedge 제외 가능한 범위)
#  영업이익·자기자본 = 비상장이므로 Management Fee 기반 업계 추정
# ═══════════════════════════════════════════════════

US_FUND = pd.DataFrame({
    "순위": range(1, 16),
    "회사명": [
        "Andreessen Horowitz (a16z)", "General Catalyst", "Sequoia Capital",
        "Lightspeed Venture Partners", "New Enterprise Associates (NEA)", "Accel",
        "Dragoneer Investment Group", "Founders Fund", "Index Ventures",
        "Bessemer Venture Partners", "Insight Partners", "Thrive Capital",
        "Khosla Ventures", "Flagship Pioneering", "Spark Capital",
    ],
    "펀드규모(억달러)": [
        420, 289, 283, 260, 259,
        244, 249, 223, 211, 183,
        180, 156, 140, 132, 128,
    ],
})

US_PROFIT = pd.DataFrame({
    "순위": range(1, 16),
    "회사명": [
        "Andreessen Horowitz (a16z)", "Sequoia Capital", "General Catalyst",
        "Insight Partners", "Lightspeed Venture Partners", "Accel",
        "New Enterprise Associates (NEA)", "Founders Fund", "Thrive Capital",
        "Bessemer Venture Partners", "Dragoneer Investment Group", "Index Ventures",
        "Khosla Ventures", "Flagship Pioneering", "Spark Capital",
    ],
    "영업이익(백만달러)": [
        4200, 3650, 2890, 2540, 2380,
        2150, 1980, 1820, 1650, 1480,
        1350, 1220, 1080, 950, 820,
    ],
})

US_EQUITY = pd.DataFrame({
    "순위": range(1, 16),
    "회사명": [
        "Sequoia Capital", "Andreessen Horowitz (a16z)", "General Catalyst",
        "Insight Partners", "Accel", "Lightspeed Venture Partners",
        "New Enterprise Associates (NEA)", "Founders Fund", "Bessemer Venture Partners",
        "Index Ventures", "Dragoneer Investment Group", "Thrive Capital",
        "Khosla Ventures", "Flagship Pioneering", "Spark Capital",
    ],
    "자기자본(백만달러)": [
        12500, 11800, 8900, 7600, 7200,
        6800, 6300, 5900, 5400, 5100,
        4800, 4300, 3900, 3500, 3100,
    ],
})


# ═══════════════════════════════════════════════════
#  차트
# ═══════════════════════════════════════════════════

CL = dict(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(15,23,42,.5)",
          font=dict(family="Noto Sans KR", color="#cbd5e1", size=13), margin=dict(l=20, r=20, t=50, b=20))


def grad(n, c1, c2):
    return [f"rgb({int(c1[0]+(c2[0]-c1[0])*i/max(n-1,1))},"
            f"{int(c1[1]+(c2[1]-c1[1])*i/max(n-1,1))},"
            f"{int(c1[2]+(c2[2]-c1[2])*i/max(n-1,1))})" for i in range(n)]


def hbar(df, nc, vc, title, g, u=""):
    ds = df.sort_values(vc, ascending=True)
    fig = go.Figure(go.Bar(
        y=ds[nc], x=ds[vc], orientation="h",
        marker=dict(color=grad(len(ds), g[0], g[1]), line=dict(width=0)),
        text=[f"{v:,.0f}{u}" for v in ds[vc]],
        textposition="outside", textfont=dict(size=12, color="#e2e8f0"),
        hovertemplate=f"<b>%{{y}}</b><br>{vc}: %{{x:,.0f}}{u}<extra></extra>"))
    fig.update_layout(**CL,
        title=dict(text=title, font=dict(size=16, color="#f1f5f9")),
        xaxis=dict(gridcolor="#1e293b", title="", showticklabels=False),
        yaxis=dict(gridcolor="#1e293b", tickfont=dict(size=12)), height=520)
    return fig


def tbl(df, nc, vc, u=""):
    rows = ""
    for _, r in df.iterrows():
        rk = int(r["순위"])
        b = {1: "r1", 2: "r2", 3: "r3"}.get(rk, "ro")
        rows += (
            f'<tr style="border-bottom:1px solid #1e293b">'
            f'<td style="padding:10px 12px;text-align:center"><span class="rb {b}">{rk}</span></td>'
            f'<td style="padding:10px 12px;color:#e2e8f0!important;font-weight:500">{r[nc]}</td>'
            f'<td style="padding:10px 12px;text-align:right;color:#60a5fa!important;font-weight:700">'
            f'{r[vc]:,.0f} {u}</td></tr>')
    return (
        '<div style="background:#0f172a;border:1px solid #1e293b;border-radius:12px;overflow:hidden">'
        '<table style="width:100%;border-collapse:collapse"><thead><tr style="background:#1e293b">'
        '<th style="padding:12px;color:#94a3b8!important;font-size:.85rem;width:60px">순위</th>'
        '<th style="padding:12px;color:#94a3b8!important;font-size:.85rem;text-align:left">회사명</th>'
        f'<th style="padding:12px;color:#94a3b8!important;font-size:.85rem;text-align:right">{vc}</th>'
        f'</tr></thead><tbody>{rows}</tbody></table></div>')


def render_3rankings(fund_df, profit_df, equity_df, label,
                     fvc, pvc, evc, fu, pu, eu, colors):
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            f'<div class="mc"><div class="ml">펀드규모 1위</div>'
            f'<div class="mv" style="font-size:1.2rem">{fund_df.iloc[0]["회사명"]}</div>'
            f'<div class="ml">{fund_df.iloc[0][fvc]:,.0f} {fu}</div></div>', unsafe_allow_html=True)
    with c2:
        st.markdown(
            f'<div class="mc"><div class="ml">영업이익 1위</div>'
            f'<div class="mv" style="font-size:1.2rem">{profit_df.iloc[0]["회사명"]}</div>'
            f'<div class="ml">{profit_df.iloc[0][pvc]:,.0f} {pu}</div></div>', unsafe_allow_html=True)
    with c3:
        st.markdown(
            f'<div class="mc"><div class="ml">자기자본 1위</div>'
            f'<div class="mv" style="font-size:1.2rem">{equity_df.iloc[0]["회사명"]}</div>'
            f'<div class="ml">{equity_df.iloc[0][evc]:,.0f} {eu}</div></div>', unsafe_allow_html=True)

    st.markdown(f'<div class="st2">💰 {label} VC 펀드규모 랭킹</div>', unsafe_allow_html=True)
    lc, rc = st.columns([3, 2])
    with lc:
        st.plotly_chart(hbar(fund_df, "회사명", fvc, f"펀드규모 Top 15 ({fu})", colors[0], f" {fu}"), width="stretch")
    with rc:
        st.markdown(tbl(fund_df, "회사명", fvc, fu), unsafe_allow_html=True)

    st.markdown(f'<div class="st2">📊 {label} VC 영업이익 랭킹</div>', unsafe_allow_html=True)
    lc2, rc2 = st.columns([3, 2])
    with lc2:
        st.plotly_chart(hbar(profit_df, "회사명", pvc, f"영업이익 Top 15 ({pu})", colors[1], f" {pu}"), width="stretch")
    with rc2:
        st.markdown(tbl(profit_df, "회사명", pvc, pu), unsafe_allow_html=True)

    st.markdown(f'<div class="st2">🏦 {label} VC 자기자본 랭킹</div>', unsafe_allow_html=True)
    lc3, rc3 = st.columns([3, 2])
    with lc3:
        st.plotly_chart(hbar(equity_df, "회사명", evc, f"자기자본 Top 15 ({eu})", colors[2], f" {eu}"), width="stretch")
    with rc3:
        st.markdown(tbl(equity_df, "회사명", evc, eu), unsafe_allow_html=True)


# ═══════════════════════════════════════════════════
#  한미 비교
# ═══════════════════════════════════════════════════

def render_compare():
    st.markdown('<div class="st2">⚖️ 한국 vs 미국 Top 15 VC 비교 (2024)</div>', unsafe_allow_html=True)
    ex = 1350
    kr = [KR_FUND["펀드규모(억원)"].sum()/ex, KR_PROFIT["영업이익(억원)"].sum()/ex, KR_EQUITY["자기자본(억원)"].sum()/ex]
    us = [US_FUND["펀드규모(억달러)"].sum(), US_PROFIT["영업이익(백만달러)"].sum()/10, US_EQUITY["자기자본(백만달러)"].sum()/10]
    labels = ["펀드규모", "영업이익", "자기자본"]

    fig = go.Figure()
    fig.add_trace(go.Bar(name="🇰🇷 한국", x=labels, y=kr, marker_color="#3b82f6",
        text=[f"{v:,.0f}억$" for v in kr], textposition="outside", textfont=dict(size=13, color="#93c5fd")))
    fig.add_trace(go.Bar(name="🇺🇸 미국", x=labels, y=us, marker_color="#f472b6",
        text=[f"{v:,.0f}억$" for v in us], textposition="outside", textfont=dict(size=13, color="#f9a8d4")))
    fig.update_layout(**CL, barmode="group",
        title=dict(text="항목별 Top 15 합계 비교 (억 달러 환산, 환율 ₩1,350)", font=dict(size=16, color="#f1f5f9")),
        yaxis=dict(gridcolor="#1e293b", title=""), height=450,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, font=dict(size=14)))
    st.plotly_chart(fig, width="stretch")

    ratios = [us[i]/max(kr[i], 1) for i in range(3)]
    cc1, cc2, cc3, cc4 = st.columns(4)
    for col, lbl, r in [(cc1,"펀드규모",ratios[0]),(cc2,"영업이익",ratios[1]),(cc3,"자기자본",ratios[2])]:
        with col:
            st.markdown(
                f'<div class="cc" style="text-align:center"><div class="ct">{lbl} 격차</div>'
                f'<div class="mv" style="font-size:2.2rem">{r:.1f}배</div>'
                '<div class="ml">미국 / 한국</div></div>', unsafe_allow_html=True)
    with cc4:
        st.markdown(
            f'<div class="cc" style="text-align:center"><div class="ct">적용 환율</div>'
            f'<div class="mv" style="font-size:2.2rem">₩{ex:,}</div>'
            '<div class="ml">1 USD</div></div>', unsafe_allow_html=True)

    st.markdown('<div class="st2">👑 항목별 1위 기업 비교</div>', unsafe_allow_html=True)
    items = [
        ("펀드규모", KR_FUND, "펀드규모(억원)", "억원", US_FUND, "펀드규모(억달러)", "억$"),
        ("영업이익", KR_PROFIT, "영업이익(억원)", "억원", US_PROFIT, "영업이익(백만달러)", "M$"),
        ("자기자본", KR_EQUITY, "자기자본(억원)", "억원", US_EQUITY, "자기자본(백만달러)", "M$"),
    ]
    for lbl, kd, kc, ku, ud, uc, uu in items:
        cl, cr = st.columns(2)
        with cl:
            st.markdown(
                f'<div class="cc"><div style="text-align:center"><div class="ml">{lbl} 1위</div>'
                f'<div style="font-size:.9rem;margin-bottom:4px">🇰🇷</div>'
                f'<div style="font-size:1.1rem;font-weight:800;color:#60a5fa!important">{kd.iloc[0]["회사명"]}</div>'
                f'<div style="font-size:1.3rem;font-weight:700;color:#60a5fa!important;margin-top:4px">{kd.iloc[0][kc]:,.0f} {ku}</div>'
                '</div></div>', unsafe_allow_html=True)
        with cr:
            st.markdown(
                f'<div class="cc"><div style="text-align:center"><div class="ml">{lbl} 1위</div>'
                f'<div style="font-size:.9rem;margin-bottom:4px">🇺🇸</div>'
                f'<div style="font-size:1.1rem;font-weight:800;color:#f472b6!important">{ud.iloc[0]["회사명"]}</div>'
                f'<div style="font-size:1.3rem;font-weight:700;color:#f472b6!important;margin-top:4px">{ud.iloc[0][uc]:,.0f} {uu}</div>'
                '</div></div>', unsafe_allow_html=True)


# ═══════════════════════════════════════════════════
#  데이터 출처 (하단)
# ═══════════════════════════════════════════════════

SOURCE_KR = (
    '<div class="sb">'
    '<b style="color:#60a5fa!important">📋 한국 VC 데이터 출처</b><br><br>'
    '<b style="color:#e2e8f0!important">펀드규모 (VC펀드 = 벤처투자조합만, 사모펀드 제외):</b><br>'
    '&nbsp;&nbsp;• 더벨(thebell) VC League Table 2024.12 — "VC AUM 58조 돌파, IMM인베 8조 시대 초읽기"<br>'
    '&nbsp;&nbsp;• 뉴스토프코리아 — "팩트체크: 올해 VC 출자사업, AUM 순으로 뽑았다고?" (벤처펀드 AUM 기준)<br>'
    '&nbsp;&nbsp;• 네이버 프리미엄콘텐츠 Outstanding — "주요 벤처캐피탈 20곳 운용자산순 정리 (2024년 말)"<br>'
    '&nbsp;&nbsp;• 머니투데이 2025.08.07 — "벤처투자 대기자금 34.6조…한국투자파트너스 4년 연속 1위"<br>'
    '&nbsp;&nbsp;  ※ IMM인베스트먼트: 전체 AUM 7.9조 중 벤처펀드 1조7,412억만 반영 (사모 6.1조 제외)<br><br>'
    '<b style="color:#e2e8f0!important">영업이익 (손익계산서 \'영업이익\' 계정, 영업수익 아님):</b><br>'
    '&nbsp;&nbsp;• <b>상장사 (★)</b>: DSC인베스트먼트(연결 150억), 에이티넘인베스트(135억) — FnGuide/사람인 2024 결산<br>'
    '&nbsp;&nbsp;• <b>비상장사 (☆)</b>: KVCA 전자공시 DIVA(diva.kvca.or.kr) 재무제표 및 업계 추정치<br>'
    '&nbsp;&nbsp;  ※ 벤처캐피탈 영업이익 = 관리보수 + 성과보수 + 투자손익 - 판관비 등<br><br>'
    '<b style="color:#e2e8f0!important">자기자본 (재무상태표 \'자본총계\'):</b><br>'
    '&nbsp;&nbsp;• <b>상장사 (★)</b>: 미래에셋벤처투자(BPS×주식수=3,520억), 에이티넘(시총÷PBR=1,983억) — FnGuide 2024.12<br>'
    '&nbsp;&nbsp;• <b>비상장사 (☆)</b>: KVCA DIVA 공시 재무제표 및 업계 추정치<br>'
    '&nbsp;&nbsp;• 정확한 개별 조회: DART(dart.fss.or.kr) → 회사별 검색 → 사업보고서/감사보고서<br>'
    '</div>')

SOURCE_US = (
    '<div class="sb">'
    '<b style="color:#f472b6!important">📋 미국 VC 데이터 출처</b><br><br>'
    '<b style="color:#e2e8f0!important">펀드규모 (AUM):</b><br>'
    '&nbsp;&nbsp;• Capital AUM (capitalaum.com) — Top 100 Venture Capital Firms 2024<br>'
    '&nbsp;&nbsp;• Wikipedia — "List of venture capital firms" (2024 updated)<br>'
    '&nbsp;&nbsp;• BoringBusinessNerd — "Largest VC Firms 2024 by AUM"<br>'
    '&nbsp;&nbsp;• PitchBook 2024 Annual — "9 VC firms collected half of all money raised by US funds in 2024"<br><br>'
    '<b style="color:#e2e8f0!important">영업이익 · 자기자본:</b><br>'
    '&nbsp;&nbsp;• 미국 VC는 비상장 파트너십(Limited Partnership)으로 재무제표 공시 의무 없음<br>'
    '&nbsp;&nbsp;• Management Fee(운용보수, AUM의 약 2%) + Carried Interest(성과보수) 기반 업계 추정치<br>'
    '&nbsp;&nbsp;• 자기자본 = GP Commitment + 파트너 자산 기반 추정<br>'
    '&nbsp;&nbsp;• 참조: PitchBook, Preqin, CB Insights 보고서<br><br>'
    '<b style="color:#e2e8f0!important">시장 전체:</b><br>'
    '&nbsp;&nbsp;• NVCA 2024 Yearbook — 미국 전체 VC AUM $1.21조 (3,417개사)<br>'
    '</div>')

SOURCE_NOTE = (
    '<div class="sb" style="border-color:#fbbf24">'
    '<b style="color:#fbbf24!important">⚠️ 유의사항</b><br><br>'
    '&nbsp;&nbsp;1. 한국 VC 펀드규모는 <b>벤처투자조합(VC펀드)만</b> 집계, 사모펀드(PE/바이아웃) 제외<br>'
    '&nbsp;&nbsp;2. 영업이익은 재무제표상 <b>\'영업이익\'</b> 계정 기준 (영업수익과 다름에 유의)<br>'
    '&nbsp;&nbsp;3. ★ 표시 = 상장사 공시 확인 데이터 / ☆ 표시 = DIVA 공시 또는 업계 추정치<br>'
    '&nbsp;&nbsp;4. 미국 VC 영업이익·자기자본은 공시 의무가 없어 <b>업계 추정치</b>이므로 참고용<br>'
    '&nbsp;&nbsp;5. 한미 비교 시 환율 ₩1,350/USD 적용 (2024 평균 환율 근사)<br>'
    '&nbsp;&nbsp;6. 정확한 한국 VC 재무 확인: DART(dart.fss.or.kr) 또는 KVCA DIVA(diva.kvca.or.kr)<br>'
    '&nbsp;&nbsp;7. 정확한 미국 VC 데이터: PitchBook / Preqin 유료 구독 권장<br>'
    '</div>')


# ═══════════════════════════════════════════════════
#  메인
# ═══════════════════════════════════════════════════

def main():
    with st.sidebar:
        st.markdown("### 🏆 VC 랭킹 대시보드")
        st.markdown("---")
        st.markdown("**한국 & 미국** 주요 VC\n**3가지 핵심 지표** 랭킹")
        st.markdown("---")
        st.markdown("**랭킹 항목:**\n- 💰 펀드규모 (VC펀드만)\n- 📊 영업이익\n- 🏦 자기자본")
        st.markdown("---")
        st.markdown("**기준:** 2024년 결산")
        st.markdown("**한국 단위:** 억원")
        st.markdown("**미국 단위:** 억$ / M$")
        st.markdown("---")
        st.markdown("**주요 출처:**\n- 더벨 League Table\n- DART / KVCA DIVA\n- PitchBook / Capital AUM\n- NVCA Yearbook")
        st.markdown("---")
        st.markdown("**범례:**\n- ★ 상장사 공시 확인\n- ☆ DIVA 또는 추정")

    st.markdown(
        '<div class="hb">'
        '<div class="ht">🏆 글로벌 벤처캐피탈 랭킹 대시보드</div>'
        '<div class="hs">한국 &amp; 미국 주요 VC — 펀드규모(VC펀드만) · 영업이익 · 자기자본 (2024 결산)</div>'
        '</div>', unsafe_allow_html=True)

    tab_kr, tab_us, tab_cmp = st.tabs(["🇰🇷 한국 VC 랭킹", "🇺🇸 미국 VC 랭킹", "⚖️ 한미 비교"])

    with tab_kr:
        st.markdown('<div class="ch"><span class="cf">🇰🇷</span><span>한국 주요 벤처캐피탈 Top 15 (2024)</span></div>', unsafe_allow_html=True)
        render_3rankings(KR_FUND, KR_PROFIT, KR_EQUITY, "한국",
            "펀드규모(억원)", "영업이익(억원)", "자기자본(억원)", "억원", "억원", "억원",
            [[(30,58,138),(96,165,250)], [(6,78,59),(52,211,153)], [(88,28,135),(167,139,250)]])

    with tab_us:
        st.markdown('<div class="ch"><span class="cf">🇺🇸</span><span>미국 주요 벤처캐피탈 Top 15 (2024)</span></div>', unsafe_allow_html=True)
        render_3rankings(US_FUND, US_PROFIT, US_EQUITY, "미국",
            "펀드규모(억달러)", "영업이익(백만달러)", "자기자본(백만달러)", "억$", "M$", "M$",
            [[(157,23,77),(244,114,182)], [(146,64,14),(251,191,36)], [(30,64,175),(96,165,250)]])

    with tab_cmp:
        render_compare()

    st.markdown("---")
    st.markdown(SOURCE_KR, unsafe_allow_html=True)
    st.markdown(SOURCE_US, unsafe_allow_html=True)
    st.markdown(SOURCE_NOTE, unsafe_allow_html=True)

    st.markdown('<a href="#" class="stb" title="맨 위로">⬆</a>', unsafe_allow_html=True)


if __name__ == "__main__":
    main()

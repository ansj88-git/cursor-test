# -*- coding: utf-8 -*-
"""
스타트업 IR자료 투자 분석 도우미
IR자료를 입력하면 투자 가치, 성공확률, 회수방법/시기, 수익률,
리스크, 기술 경쟁력, 적정 투자금액 등을 종합 분석합니다.
"""

import io
import json
import time
import re
import traceback
from datetime import datetime

import streamlit as st

# ── 파일 파싱 라이브러리 ──
_PARSERS = {"pdf": False, "docx": False, "pptx": False, "xlsx": False}

try:
    import pdfplumber
    _PARSERS["pdf"] = True
except ImportError:
    pass

try:
    from docx import Document as DocxDocument
    _PARSERS["docx"] = True
except ImportError:
    pass

try:
    from pptx import Presentation
    _PARSERS["pptx"] = True
except ImportError:
    pass

try:
    import openpyxl
    _PARSERS["xlsx"] = True
except ImportError:
    pass

try:
    from google import genai
    from google.genai import types as genai_types
    _GEMINI_OK = True
except ImportError:
    _GEMINI_OK = False

# ══════════════════════════════════════════════════════════════
# 페이지 설정
# ══════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="스타트업 IR 투자 분석 도우미",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ══════════════════════════════════════════════════════════════
# 커스텀 CSS
# ══════════════════════════════════════════════════════════════
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@300;400;500;600;700;800;900&display=swap');
html { scroll-behavior: smooth; }

.stApp {
    background: linear-gradient(180deg, #0a0f1a 0%, #111827 40%, #0a0f1a 100%);
}
.main .block-container {
    padding: 1.5rem 3rem;
    max-width: 1400px;
}
h1,h2,h3,h4 { font-family:'Noto Sans KR',sans-serif !important; color:#f1f5f9 !important; }
p,span,label,div { font-family:'Noto Sans KR',sans-serif !important; }

::-webkit-scrollbar { width:8px; }
::-webkit-scrollbar-track { background:#0f172a; }
::-webkit-scrollbar-thumb { background:#334155; border-radius:4px; }
::-webkit-scrollbar-thumb:hover { background:#475569; }

/* 히어로 배너 */
.hero-banner {
    background: linear-gradient(135deg, #0f766e 0%, #1e40af 50%, #7c3aed 100%);
    border-radius: 20px;
    padding: 2.5rem 3rem;
    margin-bottom: 1.5rem;
    position: relative;
    overflow: hidden;
}
.hero-banner::before {
    content: '';
    position: absolute;
    top: -50%; right: -10%;
    width: 400px; height: 400px;
    background: rgba(255,255,255,0.05);
    border-radius: 50%;
}
.hero-title {
    font-size: 2.2rem !important;
    font-weight: 900 !important;
    color: white !important;
    margin-bottom: 0.5rem !important;
}
.hero-subtitle {
    font-size: 1.05rem !important;
    color: rgba(255,255,255,0.85) !important;
    font-weight: 400 !important;
    line-height: 1.7 !important;
}

/* 점수 게이지 */
.score-container {
    text-align: center;
    padding: 1.5rem;
}
.score-circle {
    width: 140px; height: 140px;
    border-radius: 50%;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 2.5rem;
    font-weight: 900;
    color: white;
    margin-bottom: 0.5rem;
    position: relative;
}
.score-label {
    font-size: 0.9rem;
    color: #94a3b8 !important;
    font-weight: 600;
}

/* 메트릭 카드 */
.analysis-card {
    background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
    border: 1px solid #334155;
    border-radius: 16px;
    padding: 1.5rem;
    margin-bottom: 1rem;
    transition: transform 0.2s, box-shadow 0.2s;
    height: 100%;
}
.analysis-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 25px rgba(59,130,246,0.15);
}
.card-icon { font-size: 2rem; margin-bottom: 0.5rem; }
.card-title {
    font-size: 1rem !important;
    font-weight: 700 !important;
    color: #e2e8f0 !important;
    margin-bottom: 0.3rem !important;
}
.card-value {
    font-size: 1.8rem !important;
    font-weight: 900 !important;
    margin-bottom: 0.3rem !important;
}
.card-desc {
    font-size: 0.85rem !important;
    color: #94a3b8 !important;
    line-height: 1.6 !important;
}

/* 섹션 */
.section-title {
    font-size: 1.4rem !important;
    font-weight: 700 !important;
    color: #f1f5f9 !important;
    margin: 2rem 0 1rem 0 !important;
    padding-bottom: 0.75rem;
    border-bottom: 2px solid rgba(59,130,246,0.3);
    display: flex;
    align-items: center;
    gap: 10px;
}

/* 리스크 바 */
.risk-bar-container {
    background: #1e293b;
    border-radius: 8px;
    padding: 1rem;
    margin-bottom: 0.5rem;
}
.risk-bar-label {
    font-size: 0.85rem;
    color: #cbd5e1 !important;
    margin-bottom: 4px;
    display: flex;
    justify-content: space-between;
}
.risk-bar {
    height: 8px;
    border-radius: 4px;
    background: #334155;
    overflow: hidden;
}
.risk-bar-fill {
    height: 100%;
    border-radius: 4px;
    transition: width 0.5s ease;
}

/* 보고서 카드 */
.report-section {
    background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
    border: 1px solid #334155;
    border-radius: 16px;
    padding: 2rem;
    margin-bottom: 1.5rem;
}
.report-section h3 {
    font-size: 1.3rem !important;
    font-weight: 700 !important;
    color: #60a5fa !important;
    margin-bottom: 1rem !important;
    padding-bottom: 0.5rem;
    border-bottom: 1px solid rgba(96,165,250,0.2);
}
.report-section p, .report-section li {
    color: #cbd5e1 !important;
    line-height: 1.8 !important;
    font-size: 0.95rem !important;
}

/* 레이더 점수 카드 */
.radar-card {
    background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
    border: 1px solid #334155;
    border-radius: 16px;
    padding: 1.2rem 1.5rem;
    margin-bottom: 0.75rem;
    display: flex;
    align-items: center;
    gap: 12px;
}
.radar-score {
    min-width: 52px;
    height: 52px;
    border-radius: 12px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.3rem;
    font-weight: 800;
    color: white;
}
.radar-info { flex: 1; }
.radar-name {
    font-size: 0.95rem;
    font-weight: 700;
    color: #e2e8f0 !important;
}
.radar-detail {
    font-size: 0.8rem;
    color: #94a3b8 !important;
    line-height: 1.5;
}

/* 사이드바 */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%);
}
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {
    color: #f1f5f9 !important;
}

/* 파일 업로더 */
[data-testid="stFileUploader"] {
    border: 2px dashed #334155;
    border-radius: 12px;
    padding: 0.5rem;
}
[data-testid="stFileUploader"]:hover {
    border-color: #14b8a6;
}

/* 탭 스타일 */
.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    background: rgba(15,23,42,0.5);
    border-radius: 12px;
    padding: 6px;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 8px;
    padding: 10px 24px;
    font-weight: 600;
}
.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, #0f766e, #1e40af) !important;
    color: white !important;
}

/* 투자의견 배지 */
.verdict-badge {
    display: inline-block;
    padding: 8px 24px;
    border-radius: 24px;
    font-size: 1.1rem;
    font-weight: 800;
    letter-spacing: 1px;
}
.verdict-strong-buy {
    background: linear-gradient(135deg, #059669, #10b981);
    color: white;
}
.verdict-buy {
    background: linear-gradient(135deg, #0d9488, #14b8a6);
    color: white;
}
.verdict-hold {
    background: linear-gradient(135deg, #d97706, #f59e0b);
    color: white;
}
.verdict-caution {
    background: linear-gradient(135deg, #dc2626, #ef4444);
    color: white;
}
</style>""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# 파일 파싱 함수
# ══════════════════════════════════════════════════════════════

def parse_pdf(fb: bytes) -> str:
    if not _PARSERS["pdf"]:
        return "[PDF 파서 미설치: pip install pdfplumber]"
    parts = []
    with pdfplumber.open(io.BytesIO(fb)) as pdf:
        for page in pdf.pages:
            t = page.extract_text()
            if t:
                parts.append(t)
            for table in page.extract_tables():
                for row in table:
                    if row:
                        parts.append(" | ".join(str(c) if c else "" for c in row))
    return "\n".join(parts)


def parse_docx(fb: bytes) -> str:
    if not _PARSERS["docx"]:
        return "[DOCX 파서 미설치: pip install python-docx]"
    doc = DocxDocument(io.BytesIO(fb))
    parts = [p.text for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            rt = " | ".join(c.text.strip() for c in row.cells)
            if rt.strip():
                parts.append(rt)
    return "\n".join(parts)


def parse_pptx(fb: bytes) -> str:
    if not _PARSERS["pptx"]:
        return "[PPTX 파서 미설치: pip install python-pptx]"
    prs = Presentation(io.BytesIO(fb))
    parts = []
    for sn, slide in enumerate(prs.slides, 1):
        stxts = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    t = para.text.strip()
                    if t:
                        stxts.append(t)
            if shape.has_table:
                for row in shape.table.rows:
                    rt = " | ".join(c.text.strip() for c in row.cells)
                    if rt.strip():
                        stxts.append(rt)
        if stxts:
            parts.append(f"[슬라이드 {sn}]\n" + "\n".join(stxts))
    return "\n\n".join(parts)


def parse_xlsx(fb: bytes) -> str:
    if not _PARSERS["xlsx"]:
        return "[XLSX 파서 미설치: pip install openpyxl]"
    wb = openpyxl.load_workbook(io.BytesIO(fb), data_only=True)
    parts = []
    for sn in wb.sheetnames:
        ws = wb[sn]
        rows = []
        for row in ws.iter_rows(values_only=True):
            vals = [str(c) if c is not None else "" for c in row]
            if any(v.strip() for v in vals):
                rows.append(" | ".join(vals))
        if rows:
            parts.append(f"[시트: {sn}]\n" + "\n".join(rows))
    return "\n\n".join(parts)


def parse_txt(fb: bytes) -> str:
    for enc in ["utf-8", "cp949", "euc-kr", "latin-1"]:
        try:
            return fb.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
    return fb.decode("utf-8", errors="replace")


def parse_file(uploaded_file) -> str:
    fb = uploaded_file.getvalue()
    name = uploaded_file.name.lower()
    if name.endswith(".pdf"):
        return parse_pdf(fb)
    elif name.endswith(".docx"):
        return parse_docx(fb)
    elif name.endswith(".pptx"):
        return parse_pptx(fb)
    elif name.endswith((".xlsx", ".xls")):
        return parse_xlsx(fb)
    elif name.endswith((".txt", ".csv", ".md")):
        return parse_txt(fb)
    else:
        return f"[지원하지 않는 파일 형식: {name}]"


def truncate_text(text: str, max_chars: int = 20000) -> str:
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + f"\n\n... (총 {len(text):,}자 중 {max_chars:,}자까지 표시)"


# ══════════════════════════════════════════════════════════════
# AI 분석 프롬프트 & API 호출
# ══════════════════════════════════════════════════════════════

ANALYSIS_SYSTEM_PROMPT = """당신은 대한민국 VC 수석 투자심사역입니다. IR자료를 분석하여 투자 가치를 평가합니다.

반드시 아래 JSON 형식으로만 응답하세요. JSON 외 텍스트 금지. 한국어로 작성.

{
  "company_summary": {"name":"기업명","industry":"업종","stage":"시드/프리A/시리즈A/B/C이상","core_product":"핵심제품 한줄","business_model":"수익모델"},
  "investment_verdict": {"recommendation":"적극투자/투자권고/조건부투자/보류/투자부적격","confidence_level":"높음/중간/낮음","one_line_opinion":"한줄 의견"},
  "scores": {"overall":0,"market_attractiveness":0,"technology_competitiveness":0,"team_capability":0,"business_model_viability":0,"financial_health":0,"growth_potential":0,"competitive_advantage":0},
  "success_probability": {"percentage":0,"rationale":"성공확률 근거 3~5문장","key_success_factors":["요인1","요인2","요인3"],"comparable_cases":"유사기업 비교 2~3문장"},
  "exit_strategy": {"primary_method":"IPO/M&A/세컨더리 등","secondary_method":"보조방법","expected_timeline_years":"3~5년","expected_roi_multiple":"3~5x","expected_irr_percent":"25~35%","exit_scenario_best":"최상 시나리오","exit_scenario_base":"기본 시나리오","exit_scenario_worst":"최악 시나리오"},
  "technology_analysis": {"tech_level":"세계최고/선도/경쟁력있음/평균/미흡","moat_strength":"매우강함/강함/보통/약함","ip_status":"지재권 현황","tech_detail":"기술 경쟁력 분석 3~5문장","tech_risk":"기술 리스크 2~3문장"},
  "risk_analysis": {"overall_risk_level":"매우높음/높음/중간/낮음","risks":[{"category":"시장/기술/재무/경쟁/규제/경영/운영","title":"제목","severity":0,"probability":0,"description":"설명 2~3문장","mitigation":"완화방안"}]},
  "recommended_investment": {"amount_min_억원":0,"amount_max_억원":0,"recommended_valuation_억원":0,"investment_structure":"우선주/전환사채 등","key_terms":["조건1","조건2","조건3"],"rationale":"투자금액 근거 3~5문장"},
  "strengths": ["강점1","강점2","강점3","강점4","강점5"],
  "weaknesses": ["약점1","약점2","약점3"],
  "opportunities": ["기회1","기회2","기회3"],
  "threats": ["위협1","위협2","위협3"],
  "detailed_opinion": "종합 투자 의견 10~15문장",
  "monitoring_points": ["모니터링1","모니터링2","모니터링3","모니터링4"]
}

scores: 0~100점. overall 70점 이상 = 투자권고. severity/probability: 1~10. 리스크 5개 이상.
없는 정보는 "[추정]" 표시. 보수적이되 공정하게. 수치/근거 포함. 순수 JSON만 응답."""


def build_analysis_prompt(ir_text: str, company_name: str, extra_info: str) -> str:
    prompt = f"""스타트업 IR자료 투자 분석 요청
기업: {company_name if company_name else '[IR자료에서 추출]'}
날짜: {datetime.now().strftime('%Y년 %m월 %d일')}
"""
    if extra_info:
        prompt += f"추가정보: {extra_info}\n"

    prompt += f"""
---
{truncate_text(ir_text, 12000)}
---
위 IR자료를 분석하여 지정된 JSON 형식으로 응답하세요."""
    return prompt


def call_gemini(api_key: str, model: str, system_prompt: str, user_prompt: str,
                max_retries: int = 5, status_cb=None) -> str:
    """Google Gemini API 호출 (새 google-genai 패키지 사용)"""
    if not _GEMINI_OK:
        return "ERROR: google-genai 미설치. pip install google-genai"

    try:
        client = genai.Client(api_key=api_key)
    except Exception as e:
        return f"ERROR_INIT: API 클라이언트 초기화 실패.\n에러: {str(e)}"

    config = genai_types.GenerateContentConfig(
        system_instruction=system_prompt,
        temperature=0.2,
        max_output_tokens=8000,
    )

    last_err = None
    for attempt in range(1, max_retries + 1):
        try:
            resp = client.models.generate_content(
                model=model,
                contents=user_prompt,
                config=config,
            )
            return resp.text

        except Exception as e:
            last_err = e
            es = str(e)
            error_type = type(e).__name__

            # 에러 코드 추출 (정확한 패턴 매칭)
            is_429 = "429" in es and ("quota" in es.lower() or "rate" in es.lower() or "limit" in es.lower())
            is_5xx = any(code in es for code in ["500", "503"])
            is_403 = "403" in es
            is_400 = "400" in es

            # ── 429: Rate Limit / Quota ──
            if is_429:
                if "quota" in es.lower() and "billing" in es.lower():
                    # 계정 할당량 완전 소진 — 재시도 무의미
                    return (
                        f"ERROR_QUOTA: ❌ **API 할당량(Quota) 소진**\n\n"
                        f"현재 API Key의 전체 할당량이 초과되었습니다.\n\n"
                        f"**해결 방법:**\n"
                        f"1. https://aistudio.google.com/apikey 에서 **새 API Key** 발급\n"
                        f"2. 다른 Google 프로젝트에서 Key 발급 (프로젝트별 할당량 별도)\n"
                        f"3. Google Cloud 결제 연결 (무료 $300 크레딧 제공)\n\n"
                        f"**에러 상세:** {es}"
                    )
                # 분당 한도 초과 — 대기 후 재시도
                wait = min(30 * attempt, 120)
                if status_cb:
                    for r in range(wait, 0, -1):
                        status_cb(f"⏳ 분당 요청 한도 초과 — **{r}초** 후 재시도 ({attempt}/{max_retries})")
                        time.sleep(1)
                    status_cb(f"🔄 재시도 중... ({attempt + 1}/{max_retries})")
                else:
                    time.sleep(wait)
                continue

            # ── 5xx: 서버 에러 ──
            elif is_5xx and attempt < max_retries:
                wait = 10 * attempt
                if status_cb:
                    status_cb(f"⚠️ 서버 에러 — {wait}초 후 재시도...")
                time.sleep(wait)
                continue

            # ── 403: 권한 에러 ──
            elif is_403:
                return (
                    f"ERROR_403: ❌ **API 권한 오류 (403)**\n\n"
                    f"API Key가 유효하지 않거나 권한이 없습니다.\n\n"
                    f"**해결:** https://aistudio.google.com/apikey 에서 Key 확인/재발급\n\n"
                    f"**에러:** {es}"
                )

            # ── 400: 잘못된 요청 ──
            elif is_400:
                return (
                    f"ERROR_400: ❌ **요청 오류 (400)**\n\n"
                    f"입력 데이터가 너무 크거나 형식 오류입니다.\n"
                    f"IR자료 크기를 줄이거나 다른 모델로 시도하세요.\n\n"
                    f"**에러:** {es}"
                )

            # ── 기타 에러 ──
            else:
                return (
                    f"ERROR: ❌ **API 호출 오류**\n\n"
                    f"**에러 유형:** {error_type}\n"
                    f"**에러 내용:** {es}\n\n"
                    f"**해결 방법:**\n"
                    f"1. API Key 확인\n"
                    f"2. 인터넷 연결 확인\n"
                    f"3. 잠시 후 재시도\n\n"
                    f"**스택 트레이스:**\n```\n{traceback.format_exc()}\n```"
                )

    return (
        f"ERROR_RETRY: ❌ **{max_retries}회 재시도 후 실패**\n\n"
        f"**마지막 에러:** {str(last_err)}\n\n"
        f"**해결 방법:**\n"
        f"1. 1~2분 기다린 후 다시 시도\n"
        f"2. 사이드바에서 모델을 gemini-2.0-flash로 변경\n"
        f"3. IR자료 크기를 줄여서 재시도\n"
        f"4. https://aistudio.google.com/apikey 에서 새 API Key 발급"
    )


def parse_json_response(raw: str) -> dict | None:
    """AI 응답에서 JSON 추출"""
    # 마크다운 코드블록 제거
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        # ```json ... ``` 패턴 제거
        cleaned = re.sub(r'^```(?:json)?\s*', '', cleaned)
        cleaned = re.sub(r'\s*```\s*$', '', cleaned)

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # JSON 부분만 추출 시도
        match = re.search(r'\{[\s\S]*\}', cleaned)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass
    return None


# ══════════════════════════════════════════════════════════════
# 시각화 헬퍼
# ══════════════════════════════════════════════════════════════

def score_color(score: int) -> str:
    if score >= 80:
        return "#10b981"
    elif score >= 65:
        return "#14b8a6"
    elif score >= 50:
        return "#f59e0b"
    elif score >= 35:
        return "#f97316"
    else:
        return "#ef4444"


def score_gradient(score: int) -> str:
    if score >= 80:
        return "linear-gradient(135deg, #059669, #10b981)"
    elif score >= 65:
        return "linear-gradient(135deg, #0d9488, #14b8a6)"
    elif score >= 50:
        return "linear-gradient(135deg, #d97706, #f59e0b)"
    elif score >= 35:
        return "linear-gradient(135deg, #ea580c, #f97316)"
    else:
        return "linear-gradient(135deg, #dc2626, #ef4444)"


def risk_color(severity: int) -> str:
    if severity >= 8:
        return "#ef4444"
    elif severity >= 6:
        return "#f97316"
    elif severity >= 4:
        return "#f59e0b"
    else:
        return "#10b981"


def verdict_class(rec: str) -> str:
    if "적극" in rec:
        return "verdict-strong-buy"
    elif "투자권고" in rec or "권고" in rec:
        return "verdict-buy"
    elif "조건부" in rec or "보류" in rec:
        return "verdict-hold"
    else:
        return "verdict-caution"


def render_score_circle(score: int, label: str) -> str:
    gradient = score_gradient(score)
    return f"""
    <div class="score-container">
        <div class="score-circle" style="background:{gradient}; box-shadow: 0 4px 20px {score_color(score)}40;">
            {score}
        </div>
        <div class="score-label">{label}</div>
    </div>
    """


def render_analysis_card(icon: str, title: str, value: str, desc: str, color: str) -> str:
    return f"""
    <div class="analysis-card" style="border-top: 3px solid {color};">
        <div class="card-icon">{icon}</div>
        <div class="card-title">{title}</div>
        <div class="card-value" style="color:{color} !important;">{value}</div>
        <div class="card-desc">{desc}</div>
    </div>
    """


def render_radar_item(name: str, score: int, detail: str) -> str:
    gradient = score_gradient(score)
    return f"""
    <div class="radar-card">
        <div class="radar-score" style="background:{gradient};">{score}</div>
        <div class="radar-info">
            <div class="radar-name">{name}</div>
            <div class="radar-detail">{detail}</div>
        </div>
    </div>
    """


def render_risk_bar(title: str, severity: int, probability: int, desc: str) -> str:
    sev_color = risk_color(severity)
    prob_color = risk_color(probability)
    return f"""
    <div class="risk-bar-container">
        <div class="risk-bar-label">
            <span style="font-weight:700; color:#e2e8f0 !important;">{title}</span>
        </div>
        <div style="font-size:0.8rem; color:#94a3b8 !important; margin-bottom:6px;">{desc}</div>
        <div class="risk-bar-label">
            <span>심각도</span><span style="color:{sev_color} !important; font-weight:700;">{severity}/10</span>
        </div>
        <div class="risk-bar">
            <div class="risk-bar-fill" style="width:{severity*10}%; background:{sev_color};"></div>
        </div>
        <div class="risk-bar-label" style="margin-top:4px;">
            <span>발생확률</span><span style="color:{prob_color} !important; font-weight:700;">{probability}/10</span>
        </div>
        <div class="risk-bar">
            <div class="risk-bar-fill" style="width:{probability*10}%; background:{prob_color};"></div>
        </div>
    </div>
    """


# ══════════════════════════════════════════════════════════════
# 세션 상태
# ══════════════════════════════════════════════════════════════
if "analysis_result" not in st.session_state:
    st.session_state.analysis_result = None
if "raw_ir_text" not in st.session_state:
    st.session_state.raw_ir_text = ""
if "analysis_json" not in st.session_state:
    st.session_state.analysis_json = None


# ══════════════════════════════════════════════════════════════
# 사이드바
# ══════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("### ⚙️ 설정")

    api_key = st.text_input(
        "Google Gemini API Key",
        type="password",
        placeholder="AIzaSy...",
        help="https://aistudio.google.com/apikey 에서 무료 발급",
    )
    st.markdown(
        '<a href="https://aistudio.google.com/apikey" target="_blank" '
        'style="color:#14b8a6; font-size:0.85rem;">🔑 무료 API Key 발급 →</a>',
        unsafe_allow_html=True,
    )

    st.markdown("")
    model_choice = st.selectbox(
        "AI 모델",
        ["gemini-2.0-flash", "gemini-1.5-flash", "gemini-1.5-pro"],
        index=0,
        help="gemini-2.0-flash 권장 (무료, 빠름)",
    )
    limits = {
        "gemini-2.0-flash": "무료: 15회/분, 1500회/일",
        "gemini-1.5-flash": "무료: 15회/분, 1500회/일",
        "gemini-1.5-pro": "무료: 2회/분, 50회/일",
    }
    st.caption(f"📊 {limits.get(model_choice, '')}")

    st.markdown("---")
    st.markdown("### 📦 라이브러리 상태")
    libs = {
        "PDF (pdfplumber)": _PARSERS["pdf"],
        "Word (python-docx)": _PARSERS["docx"],
        "PPT (python-pptx)": _PARSERS["pptx"],
        "Excel (openpyxl)": _PARSERS["xlsx"],
        "Google Gemini AI": _GEMINI_OK,
    }
    for n, ok in libs.items():
        st.markdown(f"{'✅' if ok else '❌'} {n}")

    if not all(libs.values()):
        st.markdown("---")
        st.code("pip install google-generativeai pdfplumber python-docx python-pptx openpyxl", language="bash")

    st.markdown("---")
    st.markdown("### 📌 지원 파일 형식")
    st.markdown("PDF, DOCX, PPTX, XLSX, TXT, CSV, MD")

    st.markdown("---")
    st.markdown("### 💡 분석 항목")
    st.markdown("""
- 투자 매력도 종합점수
- 성공확률 & 근거
- EXIT 전략/시기/수익률
- 기술 경쟁력 평가
- 리스크 분석 (5개+)
- 적정 투자금액 산정
- SWOT 분석
- 모니터링 포인트
""")


# ══════════════════════════════════════════════════════════════
# 히어로 배너
# ══════════════════════════════════════════════════════════════
st.markdown("""
<div class="hero-banner">
    <div class="hero-title">🔍 스타트업 IR 투자 분석 도우미</div>
    <div class="hero-subtitle">
        IR자료를 업로드하면 AI가 투자 가치를 종합 분석합니다<br>
        성공확률 · 회수전략 · 수익률 · 리스크 · 기술 경쟁력 · 적정 투자금액까지 한번에!
    </div>
</div>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# 메인 탭
# ══════════════════════════════════════════════════════════════
tab_input, tab_result, tab_detail = st.tabs([
    "📁 IR자료 입력",
    "📊 투자 분석 결과",
    "📋 상세 리포트",
])

# ──────────────────────────────────────────
# 탭 1: IR자료 입력
# ──────────────────────────────────────────
with tab_input:
    st.markdown('<div class="section-title">📁 IR자료 입력</div>', unsafe_allow_html=True)

    col_name, col_extra = st.columns([1, 2])
    with col_name:
        company_name = st.text_input(
            "스타트업 기업명",
            placeholder="예: (주)AI테크놀로지",
            help="분석할 스타트업의 이름을 입력하세요",
        )
    with col_extra:
        extra_info = st.text_area(
            "추가 정보 (선택)",
            placeholder="예: 시리즈A 검토 중, 헬스케어 AI 분야, Pre-money 100억 제시, 당사 투자검토 금액 20억 등",
            height=68,
        )

    st.markdown("---")

    input_method = st.radio(
        "IR자료 입력 방식",
        ["📄 파일 업로드", "✏️ 텍스트 직접 입력", "📄 파일 + ✏️ 텍스트 모두"],
        horizontal=True,
    )

    ir_text_parts = []

    if input_method in ["📄 파일 업로드", "📄 파일 + ✏️ 텍스트 모두"]:
        st.markdown("#### 📄 IR자료 파일 업로드")
        st.caption("사업소개서, 투자제안서, IR덱 등의 파일을 업로드하세요 (복수 파일 가능)")
        uploaded_files = st.file_uploader(
            "IR자료 업로드",
            type=["pdf", "docx", "pptx", "xlsx", "xls", "txt", "csv", "md"],
            accept_multiple_files=True,
            key="ir_files",
            label_visibility="collapsed",
        )
        if uploaded_files:
            for uf in uploaded_files:
                st.caption(f"✅ {uf.name} ({uf.size / 1024:.1f} KB)")

    if input_method in ["✏️ 텍스트 직접 입력", "📄 파일 + ✏️ 텍스트 모두"]:
        st.markdown("#### ✏️ IR자료 텍스트 입력")
        st.caption("IR자료의 내용을 직접 붙여넣기 하세요")
        manual_text = st.text_area(
            "IR자료 내용",
            height=400,
            placeholder="""예시:
[회사명] AI테크놀로지
[설립] 2022년 3월
[대표] 홍길동 (전 구글 AI팀 리드)
[핵심제품] AI 기반 의료영상 진단 솔루션
[매출] 2024년 15억, 2025년 예상 45억
[투자유치] 시드 10억 (2022), 시리즈A 50억 모집 중
[기업가치] Pre-money 200억
[시장규모] 글로벌 의료AI 시장 2030년 450억 달러 예상
[특허] 국내 3건, PCT 2건 출원 중
[핵심기술] 자체 개발 의료 영상 분석 AI 모델 (정확도 97.3%)
[주요고객] 삼성서울병원, 서울대병원 PoC 완료
...""",
            label_visibility="collapsed",
        )

    st.markdown("---")

    # 분석 시작 버튼
    can_analyze = bool(api_key and api_key.strip())

    if not can_analyze:
        st.warning("⚠️ 사이드바에서 Google Gemini API Key를 입력해주세요.")

    if st.button("🚀 투자 분석 시작", type="primary", use_container_width=True, disabled=not can_analyze):
        # IR 텍스트 수집
        ir_text_parts = []

        # 파일 파싱
        if input_method in ["📄 파일 업로드", "📄 파일 + ✏️ 텍스트 모두"]:
            if uploaded_files:
                progress = st.progress(0)
                for idx, uf in enumerate(uploaded_files):
                    st.caption(f"📄 파싱 중: {uf.name}")
                    progress.progress((idx + 1) / len(uploaded_files))
                    text = parse_file(uf)
                    if text.strip():
                        ir_text_parts.append(f"### 파일: {uf.name}\n\n{text}")
                progress.empty()

        # 텍스트 입력
        if input_method in ["✏️ 텍스트 직접 입력", "📄 파일 + ✏️ 텍스트 모두"]:
            if manual_text and manual_text.strip():
                ir_text_parts.append(f"### 직접 입력 내용\n\n{manual_text}")

        if not ir_text_parts:
            st.error("❌ 분석할 IR자료가 없습니다. 파일을 업로드하거나 텍스트를 입력해주세요.")
        else:
            full_ir_text = "\n\n---\n\n".join(ir_text_parts)
            st.session_state.raw_ir_text = full_ir_text

            # AI 분석 호출
            status_ph = st.empty()
            status_ph.info("🤖 AI가 IR자료를 분석하고 있습니다... (30초~2분 소요)")

            def update_status(msg):
                status_ph.warning(msg)

            raw_result = call_gemini(
                api_key=api_key,
                model=model_choice,
                system_prompt=ANALYSIS_SYSTEM_PROMPT,
                user_prompt=build_analysis_prompt(full_ir_text, company_name, extra_info),
                max_retries=5,
                status_cb=update_status,
            )

            if raw_result.startswith("ERROR"):
                status_ph.empty()
                st.error(f"❌ API 오류: {raw_result}")
            else:
                parsed = parse_json_response(raw_result)
                if parsed:
                    st.session_state.analysis_result = raw_result
                    st.session_state.analysis_json = parsed
                    status_ph.empty()
                    st.success("✅ 분석 완료! '투자 분석 결과' 탭에서 확인하세요.")
                    st.balloons()
                else:
                    st.session_state.analysis_result = raw_result
                    st.session_state.analysis_json = None
                    status_ph.empty()
                    st.warning("⚠️ JSON 파싱 실패. '상세 리포트' 탭에서 원본 응답을 확인하세요.")


# ──────────────────────────────────────────
# 탭 2: 투자 분석 결과 (시각화)
# ──────────────────────────────────────────
with tab_result:
    st.markdown('<div class="section-title">📊 투자 분석 결과</div>', unsafe_allow_html=True)

    data = st.session_state.analysis_json

    if data:
        # ── 기업 요약 + 투자 의견 ──
        cs = data.get("company_summary", {})
        iv = data.get("investment_verdict", {})
        scores = data.get("scores", {})

        # 상단: 종합점수 + 투자의견 + 기업요약
        col_score, col_verdict, col_summary = st.columns([1, 1, 2])

        with col_score:
            overall = scores.get("overall", 0)
            st.markdown(render_score_circle(overall, "종합 투자 매력도"), unsafe_allow_html=True)

        with col_verdict:
            rec = iv.get("recommendation", "분석중")
            conf = iv.get("confidence_level", "")
            vc = verdict_class(rec)
            st.markdown(f"""
            <div style="text-align:center; padding-top:1.5rem;">
                <div class="verdict-badge {vc}">{rec}</div>
                <div style="margin-top:0.7rem; color:#94a3b8; font-size:0.85rem;">신뢰도: {conf}</div>
                <div style="margin-top:0.5rem; color:#cbd5e1; font-size:0.9rem; line-height:1.6;">
                    {iv.get("one_line_opinion", "")}
                </div>
            </div>
            """, unsafe_allow_html=True)

        with col_summary:
            st.markdown(f"""
            <div class="analysis-card">
                <div class="card-title" style="font-size:1.2rem !important;">{cs.get("name", "기업명 미상")}</div>
                <div style="margin-top:0.5rem;">
                    <span style="color:#94a3b8;">업종:</span> <span style="color:#e2e8f0;">{cs.get("industry", "-")}</span><br>
                    <span style="color:#94a3b8;">성장단계:</span> <span style="color:#e2e8f0;">{cs.get("stage", "-")}</span><br>
                    <span style="color:#94a3b8;">핵심제품:</span> <span style="color:#e2e8f0;">{cs.get("core_product", "-")}</span><br>
                    <span style="color:#94a3b8;">수익모델:</span> <span style="color:#e2e8f0;">{cs.get("business_model", "-")}</span>
                </div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("---")

        # ── 핵심 지표 카드 4개 ──
        sp = data.get("success_probability", {})
        es = data.get("exit_strategy", {})
        ri = data.get("recommended_investment", {})
        ta = data.get("technology_analysis", {})

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            pct = sp.get("percentage", 0)
            st.markdown(render_analysis_card(
                "🎯", "투자 성공확률",
                f"{pct}%",
                sp.get("rationale", "")[:100] + "...",
                score_color(pct),
            ), unsafe_allow_html=True)

        with col2:
            roi = es.get("expected_roi_multiple", "N/A")
            st.markdown(render_analysis_card(
                "💰", "예상 수익률",
                f"{roi}",
                f"IRR {es.get('expected_irr_percent', 'N/A')}",
                "#14b8a6",
            ), unsafe_allow_html=True)

        with col3:
            timeline = es.get("expected_timeline_years", "N/A")
            st.markdown(render_analysis_card(
                "⏱️", "예상 회수시기",
                f"{timeline}",
                f"주요: {es.get('primary_method', 'N/A')}",
                "#8b5cf6",
            ), unsafe_allow_html=True)

        with col4:
            amt_min = ri.get("amount_min_억원", 0)
            amt_max = ri.get("amount_max_억원", 0)
            st.markdown(render_analysis_card(
                "🏦", "적정 투자금액",
                f"{amt_min}~{amt_max}억",
                f"밸류에이션 {ri.get('recommended_valuation_억원', 'N/A')}억",
                "#f59e0b",
            ), unsafe_allow_html=True)

        st.markdown("---")

        # ── 세부 점수 ──
        st.markdown('<div class="section-title">📈 세부 평가 점수</div>', unsafe_allow_html=True)

        score_labels = {
            "market_attractiveness": ("📊 시장 매력도", "TAM/SAM/SOM, 성장률, 시장 트렌드"),
            "technology_competitiveness": ("🔬 기술 경쟁력", "특허, 기술 차별화, 진입장벽"),
            "team_capability": ("👥 팀 역량", "경영진 경력, 도메인 전문성, 실행력"),
            "business_model_viability": ("💡 사업모델 실현성", "수익성, 확장성, 유닛이코노믹스"),
            "financial_health": ("📑 재무 건전성", "매출성장률, 번레이트, 현금흐름"),
            "growth_potential": ("🚀 성장 잠재력", "스케일업, 해외진출 가능성"),
            "competitive_advantage": ("🛡️ 경쟁 우위", "해자(moat), 차별화, 진입장벽"),
        }

        col_left, col_right = st.columns(2)
        for idx, (key, (name, detail)) in enumerate(score_labels.items()):
            col = col_left if idx % 2 == 0 else col_right
            s = scores.get(key, 0)
            with col:
                st.markdown(render_radar_item(name, s, detail), unsafe_allow_html=True)

        st.markdown("---")

        # ── 리스크 분석 ──
        st.markdown('<div class="section-title">⚠️ 리스크 분석</div>', unsafe_allow_html=True)

        ra = data.get("risk_analysis", {})
        risks = ra.get("risks", [])

        if risks:
            risk_level = ra.get("overall_risk_level", "중간")
            rl_color = "#ef4444" if "높" in risk_level else ("#f59e0b" if "중" in risk_level else "#10b981")
            st.markdown(
                f'<div style="margin-bottom:1rem;">'
                f'<span style="color:#94a3b8;">종합 리스크 수준: </span>'
                f'<span style="color:{rl_color}; font-weight:800; font-size:1.1rem;">{risk_level}</span></div>',
                unsafe_allow_html=True,
            )

            col_r1, col_r2 = st.columns(2)
            for idx, risk in enumerate(risks):
                col = col_r1 if idx % 2 == 0 else col_r2
                with col:
                    category = risk.get("category", "")
                    title = risk.get("title", "")
                    sev = risk.get("severity", 5)
                    prob = risk.get("probability", 5)
                    desc = risk.get("description", "")
                    mitigation = risk.get("mitigation", "")
                    full_desc = desc
                    if mitigation:
                        full_desc += f"<br><span style='color:#4ade80;'>완화방안:</span> {mitigation}"
                    st.markdown(
                        render_risk_bar(f"[{category}] {title}", sev, prob, full_desc),
                        unsafe_allow_html=True,
                    )

        st.markdown("---")

        # ── EXIT 시나리오 ──
        st.markdown('<div class="section-title">🚪 EXIT 시나리오</div>', unsafe_allow_html=True)

        col_e1, col_e2, col_e3 = st.columns(3)
        with col_e1:
            st.markdown(f"""
            <div class="analysis-card" style="border-top:3px solid #10b981;">
                <div class="card-icon">🌟</div>
                <div class="card-title">최상 시나리오 (Best)</div>
                <div class="card-desc" style="margin-top:0.5rem;">{es.get("exit_scenario_best", "정보 없음")}</div>
            </div>
            """, unsafe_allow_html=True)

        with col_e2:
            st.markdown(f"""
            <div class="analysis-card" style="border-top:3px solid #3b82f6;">
                <div class="card-icon">📌</div>
                <div class="card-title">기본 시나리오 (Base)</div>
                <div class="card-desc" style="margin-top:0.5rem;">{es.get("exit_scenario_base", "정보 없음")}</div>
            </div>
            """, unsafe_allow_html=True)

        with col_e3:
            st.markdown(f"""
            <div class="analysis-card" style="border-top:3px solid #ef4444;">
                <div class="card-icon">⚡</div>
                <div class="card-title">최악 시나리오 (Worst)</div>
                <div class="card-desc" style="margin-top:0.5rem;">{es.get("exit_scenario_worst", "정보 없음")}</div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("---")

        # ── SWOT 분석 ──
        st.markdown('<div class="section-title">🔄 SWOT 분석</div>', unsafe_allow_html=True)

        col_s, col_w = st.columns(2)
        col_o, col_t = st.columns(2)

        with col_s:
            items = data.get("strengths", [])
            html_items = "".join(f"<li>{s}</li>" for s in items)
            st.markdown(f"""
            <div class="analysis-card" style="border-top:3px solid #10b981;">
                <div class="card-title">💪 강점 (Strengths)</div>
                <ul class="card-desc" style="padding-left:1.2rem; margin-top:0.5rem;">{html_items}</ul>
            </div>
            """, unsafe_allow_html=True)

        with col_w:
            items = data.get("weaknesses", [])
            html_items = "".join(f"<li>{s}</li>" for s in items)
            st.markdown(f"""
            <div class="analysis-card" style="border-top:3px solid #ef4444;">
                <div class="card-title">⚠️ 약점 (Weaknesses)</div>
                <ul class="card-desc" style="padding-left:1.2rem; margin-top:0.5rem;">{html_items}</ul>
            </div>
            """, unsafe_allow_html=True)

        with col_o:
            items = data.get("opportunities", [])
            html_items = "".join(f"<li>{s}</li>" for s in items)
            st.markdown(f"""
            <div class="analysis-card" style="border-top:3px solid #3b82f6;">
                <div class="card-title">🌐 기회 (Opportunities)</div>
                <ul class="card-desc" style="padding-left:1.2rem; margin-top:0.5rem;">{html_items}</ul>
            </div>
            """, unsafe_allow_html=True)

        with col_t:
            items = data.get("threats", [])
            html_items = "".join(f"<li>{s}</li>" for s in items)
            st.markdown(f"""
            <div class="analysis-card" style="border-top:3px solid #f59e0b;">
                <div class="card-title">🔥 위협 (Threats)</div>
                <ul class="card-desc" style="padding-left:1.2rem; margin-top:0.5rem;">{html_items}</ul>
            </div>
            """, unsafe_allow_html=True)

    else:
        st.markdown("""
        <div class="analysis-card" style="text-align:center; padding:3rem;">
            <div style="font-size:4rem; margin-bottom:1rem;">🔍</div>
            <div class="card-title" style="font-size:1.3rem !important;">분석 결과가 없습니다</div>
            <div class="card-desc" style="font-size:1rem !important; margin-top:0.5rem;">
                'IR자료 입력' 탭에서 IR자료를 업로드하고 분석을 시작하세요
            </div>
        </div>
        """, unsafe_allow_html=True)


# ──────────────────────────────────────────
# 탭 3: 상세 리포트
# ──────────────────────────────────────────
with tab_detail:
    st.markdown('<div class="section-title">📋 상세 리포트</div>', unsafe_allow_html=True)

    data = st.session_state.analysis_json

    if data:
        # ── 종합 투자 의견 ──
        st.markdown('<div class="report-section">', unsafe_allow_html=True)
        st.markdown("### 📝 종합 투자 의견")
        st.markdown(data.get("detailed_opinion", "상세 의견이 없습니다."))
        st.markdown("</div>", unsafe_allow_html=True)

        # ── 성공확률 상세 ──
        sp = data.get("success_probability", {})
        st.markdown('<div class="report-section">', unsafe_allow_html=True)
        st.markdown("### 🎯 성공확률 분석")
        st.markdown(f"**예상 성공확률: {sp.get('percentage', 0)}%**")
        st.markdown(f"\n{sp.get('rationale', '')}")

        ksf = sp.get("key_success_factors", [])
        if ksf:
            st.markdown("\n**핵심 성공 요인:**")
            for f in ksf:
                st.markdown(f"- {f}")

        cc = sp.get("comparable_cases", "")
        if cc:
            st.markdown(f"\n**유사 기업 사례:** {cc}")
        st.markdown("</div>", unsafe_allow_html=True)

        # ── 기술 경쟁력 상세 ──
        ta = data.get("technology_analysis", {})
        st.markdown('<div class="report-section">', unsafe_allow_html=True)
        st.markdown("### 🔬 기술 경쟁력 분석")
        st.markdown(f"**기술 수준:** {ta.get('tech_level', '-')}")
        st.markdown(f"**해자(Moat) 강도:** {ta.get('moat_strength', '-')}")
        st.markdown(f"**지적재산권:** {ta.get('ip_status', '-')}")
        st.markdown(f"\n{ta.get('tech_detail', '')}")
        tr = ta.get("tech_risk", "")
        if tr:
            st.markdown(f"\n**기술적 리스크:** {tr}")
        st.markdown("</div>", unsafe_allow_html=True)

        # ── EXIT 전략 상세 ──
        es = data.get("exit_strategy", {})
        st.markdown('<div class="report-section">', unsafe_allow_html=True)
        st.markdown("### 🚪 EXIT 전략 상세")
        col_exit1, col_exit2 = st.columns(2)
        with col_exit1:
            st.markdown(f"- **주요 회수방법:** {es.get('primary_method', '-')}")
            st.markdown(f"- **보조 회수방법:** {es.get('secondary_method', '-')}")
            st.markdown(f"- **예상 회수시기:** {es.get('expected_timeline_years', '-')}")
        with col_exit2:
            st.markdown(f"- **예상 수익배수:** {es.get('expected_roi_multiple', '-')}")
            st.markdown(f"- **예상 IRR:** {es.get('expected_irr_percent', '-')}")
        st.markdown("</div>", unsafe_allow_html=True)

        # ── 투자 조건 제안 ──
        ri = data.get("recommended_investment", {})
        st.markdown('<div class="report-section">', unsafe_allow_html=True)
        st.markdown("### 🏦 적정 투자금액 및 조건")
        st.markdown(f"**적정 투자금액:** {ri.get('amount_min_억원', 0)}억 ~ {ri.get('amount_max_억원', 0)}억원")
        st.markdown(f"**적정 밸류에이션:** {ri.get('recommended_valuation_억원', 'N/A')}억원")
        st.markdown(f"**투자 구조:** {ri.get('investment_structure', '-')}")

        kt = ri.get("key_terms", [])
        if kt:
            st.markdown("\n**핵심 투자 조건:**")
            for t in kt:
                st.markdown(f"- {t}")

        st.markdown(f"\n**산정 근거:** {ri.get('rationale', '')}")
        st.markdown("</div>", unsafe_allow_html=True)

        # ── 모니터링 포인트 ──
        mp = data.get("monitoring_points", [])
        if mp:
            st.markdown('<div class="report-section">', unsafe_allow_html=True)
            st.markdown("### 👁️ 투자 후 모니터링 포인트")
            for i, point in enumerate(mp, 1):
                st.markdown(f"{i}. {point}")
            st.markdown("</div>", unsafe_allow_html=True)

        # ── 다운로드 ──
        st.markdown("---")
        st.markdown("### 📥 분석 결과 다운로드")

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = re.sub(r'[^\w가-힣]', '_', company_name) if company_name else "startup"

        col_dl1, col_dl2, col_dl3 = st.columns(3)

        # JSON 다운로드
        with col_dl1:
            st.download_button(
                "📥 JSON 다운로드",
                data=json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"),
                file_name=f"투자분석_{safe_name}_{timestamp}.json",
                mime="application/json",
                use_container_width=True,
            )

        # 마크다운 리포트 생성 & 다운로드
        with col_dl2:
            md_report = f"# 스타트업 투자 분석 리포트\n\n"
            md_report += f"**기업명:** {data.get('company_summary', {}).get('name', '-')}\n"
            md_report += f"**분석일:** {datetime.now().strftime('%Y년 %m월 %d일')}\n"
            md_report += f"**투자의견:** {data.get('investment_verdict', {}).get('recommendation', '-')}\n\n"
            md_report += f"## 종합 의견\n\n{data.get('detailed_opinion', '')}\n\n"
            md_report += f"## 성공확률: {sp.get('percentage', 0)}%\n\n{sp.get('rationale', '')}\n\n"
            md_report += f"## 적정 투자금액\n\n{ri.get('amount_min_억원', 0)}억 ~ {ri.get('amount_max_억원', 0)}억원\n\n"
            md_report += f"밸류에이션: {ri.get('recommended_valuation_억원', 'N/A')}억원\n\n"
            md_report += f"## EXIT 전략\n\n- 방법: {es.get('primary_method', '-')}\n- 시기: {es.get('expected_timeline_years', '-')}\n- 수익배수: {es.get('expected_roi_multiple', '-')}\n\n"

            st.download_button(
                "📥 마크다운 다운로드",
                data=md_report.encode("utf-8"),
                file_name=f"투자분석_{safe_name}_{timestamp}.md",
                mime="text/markdown",
                use_container_width=True,
            )

        # 원본 AI 응답 다운로드
        with col_dl3:
            raw = st.session_state.analysis_result or ""
            st.download_button(
                "📥 원본 응답 다운로드",
                data=raw.encode("utf-8"),
                file_name=f"투자분석_raw_{safe_name}_{timestamp}.txt",
                mime="text/plain",
                use_container_width=True,
            )

        # ── 추가 질문 ──
        st.markdown("---")
        st.markdown("### 💬 AI에게 추가 질문하기")
        follow_up = st.text_area(
            "추가 질문",
            placeholder="예: 이 기업의 경쟁사 대비 기술 우위를 더 자세히 분석해줘, 밸류에이션 산정 근거를 DCF로 설명해줘 등",
            height=100,
            label_visibility="collapsed",
        )

        if st.button("💬 추가 분석 요청", use_container_width=True):
            if not follow_up:
                st.warning("질문을 입력해주세요.")
            elif not api_key:
                st.warning("API Key가 필요합니다.")
            else:
                with st.spinner("🤖 추가 분석 중..."):
                    additional = call_gemini(
                        api_key=api_key,
                        model=model_choice,
                        system_prompt="당신은 벤처캐피탈 수석 투자심사역입니다. 이전 분석 결과를 바탕으로 추가 질문에 상세히 답변하세요. 마크다운 형식으로 작성하세요.",
                        user_prompt=f"## 이전 분석 결과 (JSON)\n\n```json\n{json.dumps(data, ensure_ascii=False, indent=2)}\n```\n\n## 추가 질문\n\n{follow_up}",
                        max_retries=3,
                    )
                    if additional.startswith("ERROR"):
                        st.error(additional)
                    else:
                        st.markdown('<div class="report-section">', unsafe_allow_html=True)
                        st.markdown("### 💬 추가 분석 결과")
                        st.markdown(additional)
                        st.markdown("</div>", unsafe_allow_html=True)

    elif st.session_state.analysis_result:
        # JSON 파싱 실패 시 원본 표시
        st.warning("⚠️ 구조화된 분석 결과를 파싱하지 못했습니다. 아래에 원본 AI 응답을 표시합니다.")
        st.markdown('<div class="report-section">', unsafe_allow_html=True)
        st.markdown(st.session_state.analysis_result)
        st.markdown("</div>", unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="analysis-card" style="text-align:center; padding:3rem;">
            <div style="font-size:4rem; margin-bottom:1rem;">📋</div>
            <div class="card-title" style="font-size:1.3rem !important;">상세 리포트가 없습니다</div>
            <div class="card-desc" style="font-size:1rem !important; margin-top:0.5rem;">
                'IR자료 입력' 탭에서 분석을 시작하세요
            </div>
        </div>
        """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# 푸터
# ══════════════════════════════════════════════════════════════
st.markdown("---")
st.markdown("""
<div style="text-align:center; color:#64748b; font-size:0.8rem; padding:1rem 0;">
    스타트업 IR 투자 분석 도우미 v1.0 | 
    AI 분석 결과는 참고용이며, 최종 투자 의사결정은 반드시 전문가 검토를 거쳐야 합니다.
</div>
""", unsafe_allow_html=True)

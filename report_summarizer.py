# -*- coding: utf-8 -*-
"""
심사보고서 요약 도우미
심사보고서를 입력하면 AI가 핵심 내용을 구조화하여 요약합니다.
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
    page_title="심사보고서 요약 도우미",
    page_icon="📑",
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
    background: linear-gradient(135deg, #1e40af 0%, #7c3aed 50%, #be185d 100%);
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

/* 요약 카드 */
.summary-card {
    background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
    border: 1px solid #334155;
    border-radius: 16px;
    padding: 1.5rem;
    margin-bottom: 1rem;
    transition: transform 0.2s, box-shadow 0.2s;
    height: 100%;
}
.summary-card:hover {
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
    font-size: 1.5rem !important;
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

/* 보고서 섹션 */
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

/* 등급 배지 */
.grade-badge {
    display: inline-block;
    padding: 8px 24px;
    border-radius: 24px;
    font-size: 1.3rem;
    font-weight: 800;
    letter-spacing: 1px;
}
.grade-pass {
    background: linear-gradient(135deg, #059669, #10b981);
    color: white;
}
.grade-conditional {
    background: linear-gradient(135deg, #d97706, #f59e0b);
    color: white;
}
.grade-reject {
    background: linear-gradient(135deg, #dc2626, #ef4444);
    color: white;
}
.grade-review {
    background: linear-gradient(135deg, #2563eb, #3b82f6);
    color: white;
}

/* 점수 게이지 */
.score-container {
    text-align: center;
    padding: 1.5rem;
}
.score-circle {
    width: 130px; height: 130px;
    border-radius: 50%;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 2.2rem;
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

/* 키워드 태그 */
.keyword-tag {
    display: inline-block;
    background: linear-gradient(135deg, #1e3a5f, #1e293b);
    border: 1px solid #334155;
    border-radius: 20px;
    padding: 6px 16px;
    margin: 4px;
    font-size: 0.85rem;
    color: #38bdf8 !important;
    font-weight: 600;
}

/* 타임라인 항목 */
.timeline-item {
    background: #1e293b;
    border-left: 3px solid #3b82f6;
    border-radius: 0 12px 12px 0;
    padding: 1rem 1.5rem;
    margin-bottom: 0.75rem;
}
.timeline-item .tl-title {
    font-weight: 700;
    color: #e2e8f0 !important;
    font-size: 0.95rem;
}
.timeline-item .tl-desc {
    color: #94a3b8 !important;
    font-size: 0.85rem;
    line-height: 1.6;
    margin-top: 4px;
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
    border-color: #7c3aed;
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
    background: linear-gradient(135deg, #1e40af, #7c3aed) !important;
    color: white !important;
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


def truncate_text(text: str, max_chars: int = 25000) -> str:
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + f"\n\n... (총 {len(text):,}자 중 {max_chars:,}자까지 표시)"


# ══════════════════════════════════════════════════════════════
# AI 분석 프롬프트 & API 호출
# ══════════════════════════════════════════════════════════════

SUMMARY_SYSTEM_PROMPT = """당신은 벤처캐피탈/금융기관의 투자심사 전문 분석가입니다.
심사보고서를 읽고 핵심 내용을 구조화하여 요약합니다.

반드시 아래 JSON 형식으로만 응답하세요. JSON 외 텍스트 금지. 한국어로 작성.

{
  "report_overview": {
    "report_title": "보고서 제목",
    "report_date": "작성일 (보고서에 표시된 날짜)",
    "report_type": "심사보고서/투자심사보고서/사후관리보고서/기업실사보고서 등",
    "author_department": "작성 부서/담당자",
    "review_result": "승인/조건부승인/보류/부결 (보고서에 명시된 결과)"
  },
  "company_info": {
    "name": "기업명",
    "representative": "대표자명",
    "established": "설립일",
    "industry": "업종",
    "employees": "임직원 수",
    "location": "소재지",
    "main_business": "주요 사업내용 2~3문장"
  },
  "executive_summary": "경영진 요약 (전체 보고서 핵심을 5~7문장으로 요약)",
  "business_summary": {
    "products_services": "주요 제품/서비스 설명 3~5문장",
    "business_model": "수익 모델 및 비즈니스 구조 2~3문장",
    "market_position": "시장 내 위치 및 경쟁 현황 2~3문장",
    "competitive_advantage": "핵심 경쟁력/차별화 요소 2~3문장",
    "growth_strategy": "성장 전략 2~3문장"
  },
  "financial_summary": {
    "revenue_recent": "최근 매출액 (연도 포함)",
    "profit_recent": "최근 영업이익/순이익 (연도 포함)",
    "growth_rate": "매출 성장률",
    "key_financial_metrics": "핵심 재무지표 요약 2~3문장",
    "financial_opinion": "재무 상태에 대한 심사 의견 2~3문장"
  },
  "investment_terms": {
    "investment_amount": "투자 금액",
    "investment_type": "투자 유형 (보통주/우선주/전환사채/SAFE 등)",
    "valuation": "기업가치 (Pre-money/Post-money)",
    "equity_stake": "지분율",
    "key_conditions": ["핵심 투자 조건1", "핵심 투자 조건2", "핵심 투자 조건3"],
    "terms_summary": "투자 조건 종합 요약 2~3문장"
  },
  "risk_assessment": {
    "overall_risk_level": "높음/중간/낮음",
    "risks": [
      {
        "category": "시장/기술/재무/경쟁/규제/경영/운영",
        "title": "리스크 제목",
        "severity": 0,
        "description": "설명 1~2문장",
        "mitigation": "대응방안 1~2문장"
      }
    ]
  },
  "review_opinion": {
    "recommendation": "승인권고/조건부승인/보류/부결권고",
    "opinion_summary": "심사 의견 종합 5~8문장",
    "strengths": ["강점1", "강점2", "강점3"],
    "concerns": ["우려사항1", "우려사항2", "우려사항3"],
    "conditions": ["승인 조건1 (있는 경우)", "승인 조건2"]
  },
  "key_highlights": ["핵심 포인트 1", "핵심 포인트 2", "핵심 포인트 3", "핵심 포인트 4", "핵심 포인트 5"],
  "keywords": ["키워드1", "키워드2", "키워드3", "키워드4", "키워드5"],
  "follow_up_items": ["후속조치/모니터링 사항1", "후속조치/모니터링 사항2", "후속조치/모니터링 사항3"]
}

severity: 1~10 (10이 가장 심각). 리스크 최소 3개 이상.
보고서에 없는 정보는 "정보 없음" 또는 "[추정]" 표시.
보고서 원문의 의견과 수치를 최대한 충실히 반영.
순수 JSON만 응답."""


def build_summary_prompt(report_text: str, report_title: str, extra_context: str) -> str:
    prompt = f"""심사보고서 요약 분석 요청
보고서 제목: {report_title if report_title else '[보고서에서 추출]'}
분석 요청일: {datetime.now().strftime('%Y년 %m월 %d일')}
"""
    if extra_context:
        prompt += f"추가 맥락: {extra_context}\n"

    prompt += f"""
---
{truncate_text(report_text, 15000)}
---
위 심사보고서를 분석하여 지정된 JSON 형식으로 핵심 내용을 요약하세요."""
    return prompt


def call_gemini(api_key: str, model: str, system_prompt: str, user_prompt: str,
                max_retries: int = 5, status_cb=None) -> str:
    """Google Gemini API 호출"""
    if not _GEMINI_OK:
        return "ERROR: google-genai 미설치. pip install google-genai"

    try:
        client = genai.Client(api_key=api_key)
    except Exception as e:
        return f"ERROR_INIT: API 클라이언트 초기화 실패.\n에러: {str(e)}"

    config = genai_types.GenerateContentConfig(
        system_instruction=system_prompt,
        temperature=0.15,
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

            is_429 = "429" in es and ("quota" in es.lower() or "rate" in es.lower() or "limit" in es.lower())
            is_5xx = any(code in es for code in ["500", "503"])
            is_403 = "403" in es
            is_400 = "400" in es

            if is_429:
                if "quota" in es.lower() and "billing" in es.lower():
                    return (
                        f"ERROR_QUOTA: API 할당량(Quota) 소진\n\n"
                        f"현재 API Key의 전체 할당량이 초과되었습니다.\n\n"
                        f"해결 방법:\n"
                        f"1. https://aistudio.google.com/apikey 에서 새 API Key 발급\n"
                        f"2. 다른 Google 프로젝트에서 Key 발급\n"
                        f"3. Google Cloud 결제 연결\n\n"
                        f"에러 상세: {es}"
                    )
                wait = min(30 * attempt, 120)
                if status_cb:
                    for r in range(wait, 0, -1):
                        status_cb(f"분당 요청 한도 초과 — {r}초 후 재시도 ({attempt}/{max_retries})")
                        time.sleep(1)
                    status_cb(f"재시도 중... ({attempt + 1}/{max_retries})")
                else:
                    time.sleep(wait)
                continue

            elif is_5xx and attempt < max_retries:
                wait = 10 * attempt
                if status_cb:
                    status_cb(f"서버 에러 — {wait}초 후 재시도...")
                time.sleep(wait)
                continue

            elif is_403:
                return (
                    f"ERROR_403: API 권한 오류 (403)\n\n"
                    f"API Key가 유효하지 않거나 권한이 없습니다.\n\n"
                    f"해결: https://aistudio.google.com/apikey 에서 Key 확인/재발급\n\n"
                    f"에러: {es}"
                )

            elif is_400:
                return (
                    f"ERROR_400: 요청 오류 (400)\n\n"
                    f"입력 데이터가 너무 크거나 형식 오류입니다.\n"
                    f"보고서 크기를 줄이거나 다른 모델로 시도하세요.\n\n"
                    f"에러: {es}"
                )

            else:
                return (
                    f"ERROR: API 호출 오류\n\n"
                    f"에러 유형: {error_type}\n"
                    f"에러 내용: {es}\n\n"
                    f"해결 방법:\n"
                    f"1. API Key 확인\n"
                    f"2. 인터넷 연결 확인\n"
                    f"3. 잠시 후 재시도\n\n"
                    f"스택 트레이스:\n{traceback.format_exc()}"
                )

    return (
        f"ERROR_RETRY: {max_retries}회 재시도 후 실패\n\n"
        f"마지막 에러: {str(last_err)}\n\n"
        f"해결 방법:\n"
        f"1. 1~2분 기다린 후 다시 시도\n"
        f"2. 사이드바에서 모델을 gemini-2.0-flash로 변경\n"
        f"3. 보고서 크기를 줄여서 재시도\n"
        f"4. https://aistudio.google.com/apikey 에서 새 API Key 발급"
    )


def parse_json_response(raw: str) -> dict | None:
    """AI 응답에서 JSON 추출"""
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r'^```(?:json)?\s*', '', cleaned)
        cleaned = re.sub(r'\s*```\s*$', '', cleaned)

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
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
    if score >= 8:
        return "#ef4444"
    elif score >= 6:
        return "#f97316"
    elif score >= 4:
        return "#f59e0b"
    else:
        return "#10b981"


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


def grade_class(recommendation: str) -> str:
    if "승인" in recommendation and "조건" not in recommendation and "부" not in recommendation:
        return "grade-pass"
    elif "조건부" in recommendation:
        return "grade-conditional"
    elif "부결" in recommendation or "거절" in recommendation:
        return "grade-reject"
    else:
        return "grade-review"


def render_summary_card(icon: str, title: str, value: str, desc: str, color: str) -> str:
    return f"""
    <div class="summary-card" style="border-top: 3px solid {color};">
        <div class="card-icon">{icon}</div>
        <div class="card-title">{title}</div>
        <div class="card-value" style="color:{color} !important;">{value}</div>
        <div class="card-desc">{desc}</div>
    </div>
    """


def render_risk_bar(title: str, severity: int, desc: str, mitigation: str) -> str:
    sev_color = score_color(severity)
    full_desc = desc
    if mitigation:
        full_desc += f"<br><span style='color:#4ade80;'>대응방안:</span> {mitigation}"
    return f"""
    <div class="risk-bar-container">
        <div class="risk-bar-label">
            <span style="font-weight:700; color:#e2e8f0 !important;">{title}</span>
            <span style="color:{sev_color} !important; font-weight:700;">{severity}/10</span>
        </div>
        <div style="font-size:0.8rem; color:#94a3b8 !important; margin-bottom:6px;">{full_desc}</div>
        <div class="risk-bar">
            <div class="risk-bar-fill" style="width:{severity*10}%; background:{sev_color};"></div>
        </div>
    </div>
    """


def render_timeline_item(title: str, desc: str) -> str:
    return f"""
    <div class="timeline-item">
        <div class="tl-title">{title}</div>
        <div class="tl-desc">{desc}</div>
    </div>
    """


# ══════════════════════════════════════════════════════════════
# 세션 상태
# ══════════════════════════════════════════════════════════════
if "summary_result" not in st.session_state:
    st.session_state.summary_result = None
if "raw_report_text" not in st.session_state:
    st.session_state.raw_report_text = ""
if "summary_json" not in st.session_state:
    st.session_state.summary_json = None


# ══════════════════════════════════════════════════════════════
# 사이드바
# ══════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("### 설정")

    api_key = st.text_input(
        "Google Gemini API Key",
        type="password",
        placeholder="AIzaSy...",
        help="https://aistudio.google.com/apikey 에서 무료 발급",
    )
    st.markdown(
        '<a href="https://aistudio.google.com/apikey" target="_blank" '
        'style="color:#a78bfa; font-size:0.85rem;">무료 API Key 발급하기</a>',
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
    st.caption(f"{limits.get(model_choice, '')}")

    st.markdown("---")
    st.markdown("### 라이브러리 상태")
    libs = {
        "PDF (pdfplumber)": _PARSERS["pdf"],
        "Word (python-docx)": _PARSERS["docx"],
        "PPT (python-pptx)": _PARSERS["pptx"],
        "Excel (openpyxl)": _PARSERS["xlsx"],
        "Google Gemini AI": _GEMINI_OK,
    }
    for n, ok in libs.items():
        icon = "OK" if ok else "X"
        st.markdown(f"{'[OK]' if ok else '[X]'} {n}")

    if not all(libs.values()):
        st.markdown("---")
        st.code("pip install google-genai pdfplumber python-docx python-pptx openpyxl", language="bash")

    st.markdown("---")
    st.markdown("### 지원 파일 형식")
    st.markdown("PDF, DOCX, PPTX, XLSX, TXT, CSV, MD")

    st.markdown("---")
    st.markdown("### 요약 항목")
    st.markdown("""
- 보고서 개요 및 심사 결과
- 기업 기본 정보
- 사업 내용 요약
- 재무 현황 요약
- 투자 조건 정리
- 리스크 평가
- 심사 의견 종합
- 핵심 키워드 추출
- 후속 조치 사항
""")


# ══════════════════════════════════════════════════════════════
# 히어로 배너
# ══════════════════════════════════════════════════════════════
st.markdown("""
<div class="hero-banner">
    <div class="hero-title">심사보고서 요약 도우미</div>
    <div class="hero-subtitle">
        심사보고서를 업로드하면 AI가 핵심 내용을 구조화하여 요약합니다<br>
        기업 개요 / 사업 내용 / 재무 현황 / 투자 조건 / 리스크 / 심사 의견을 한눈에!
    </div>
</div>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# 메인 탭
# ══════════════════════════════════════════════════════════════
tab_input, tab_summary, tab_detail = st.tabs([
    "보고서 입력",
    "요약 결과",
    "상세 리포트",
])

# ──────────────────────────────────────────
# 탭 1: 보고서 입력
# ──────────────────────────────────────────
with tab_input:
    st.markdown('<div class="section-title">보고서 입력</div>', unsafe_allow_html=True)

    col_title, col_extra = st.columns([1, 2])
    with col_title:
        report_title = st.text_input(
            "보고서 제목 (선택)",
            placeholder="예: (주)AI테크 투자심사보고서",
            help="보고서 제목을 입력하면 더 정확한 요약이 가능합니다",
        )
    with col_extra:
        extra_context = st.text_area(
            "추가 맥락 (선택)",
            placeholder="예: 시리즈A 심사, 바이오 분야, 기술심사 위주 등 요약 시 참고할 정보",
            height=68,
        )

    st.markdown("---")

    input_method = st.radio(
        "보고서 입력 방식",
        ["파일 업로드", "텍스트 직접 입력", "파일 + 텍스트 모두"],
        horizontal=True,
    )

    report_text_parts = []

    if input_method in ["파일 업로드", "파일 + 텍스트 모두"]:
        st.markdown("#### 보고서 파일 업로드")
        st.caption("심사보고서 파일을 업로드하세요 (복수 파일 가능)")
        uploaded_files = st.file_uploader(
            "보고서 업로드",
            type=["pdf", "docx", "pptx", "xlsx", "xls", "txt", "csv", "md"],
            accept_multiple_files=True,
            key="report_files",
            label_visibility="collapsed",
        )
        if uploaded_files:
            for uf in uploaded_files:
                st.caption(f"{uf.name} ({uf.size / 1024:.1f} KB)")

    if input_method in ["텍스트 직접 입력", "파일 + 텍스트 모두"]:
        st.markdown("#### 보고서 텍스트 입력")
        st.caption("심사보고서의 내용을 직접 붙여넣기 하세요")
        manual_text = st.text_area(
            "보고서 내용",
            height=400,
            placeholder="""예시:

[투자심사보고서]
작성일: 2025.12.15
작성자: 투자심사팀 홍길동

1. 기업 개요
  - 기업명: (주)AI테크놀로지
  - 대표: 김철수
  - 설립일: 2022.03.15
  - 업종: AI/소프트웨어
  - 주소: 서울 강남구

2. 사업 내용
  - AI 기반 의료영상 진단 솔루션 개발
  - 주요 고객: 대형병원, 중소병원
  ...

3. 재무 현황
  - 2024년 매출: 15억원
  - 영업이익: -3억원
  ...

4. 투자 조건
  - 투자금액: 30억원
  - 투자유형: 전환우선주
  ...

5. 심사 의견
  - 기술 경쟁력 우수
  - 시장 성장성 높음
  ...""",
            label_visibility="collapsed",
        )

    st.markdown("---")

    # 분석 시작 버튼
    can_analyze = bool(api_key and api_key.strip())

    if not can_analyze:
        st.warning("사이드바에서 Google Gemini API Key를 입력해주세요.")

    if st.button("요약 분석 시작", type="primary", use_container_width=True, disabled=not can_analyze):
        report_text_parts = []

        # 파일 파싱
        if input_method in ["파일 업로드", "파일 + 텍스트 모두"]:
            if uploaded_files:
                progress = st.progress(0)
                for idx, uf in enumerate(uploaded_files):
                    st.caption(f"파싱 중: {uf.name}")
                    progress.progress((idx + 1) / len(uploaded_files))
                    text = parse_file(uf)
                    if text.strip():
                        report_text_parts.append(f"### 파일: {uf.name}\n\n{text}")
                progress.empty()

        # 텍스트 입력
        if input_method in ["텍스트 직접 입력", "파일 + 텍스트 모두"]:
            if manual_text and manual_text.strip():
                report_text_parts.append(f"### 직접 입력 내용\n\n{manual_text}")

        if not report_text_parts:
            st.error("분석할 보고서가 없습니다. 파일을 업로드하거나 텍스트를 입력해주세요.")
        else:
            full_report_text = "\n\n---\n\n".join(report_text_parts)
            st.session_state.raw_report_text = full_report_text

            # AI 요약 호출
            status_ph = st.empty()
            status_ph.info("AI가 심사보고서를 분석하고 있습니다... (20초~1분 소요)")

            def update_status(msg):
                status_ph.warning(msg)

            raw_result = call_gemini(
                api_key=api_key,
                model=model_choice,
                system_prompt=SUMMARY_SYSTEM_PROMPT,
                user_prompt=build_summary_prompt(full_report_text, report_title, extra_context),
                max_retries=5,
                status_cb=update_status,
            )

            if raw_result.startswith("ERROR"):
                status_ph.empty()
                st.error(f"API 오류: {raw_result}")
            else:
                parsed = parse_json_response(raw_result)
                if parsed:
                    st.session_state.summary_result = raw_result
                    st.session_state.summary_json = parsed
                    status_ph.empty()
                    st.success("요약 완료! '요약 결과' 탭에서 확인하세요.")
                    st.balloons()
                else:
                    st.session_state.summary_result = raw_result
                    st.session_state.summary_json = None
                    status_ph.empty()
                    st.warning("JSON 파싱 실패. '상세 리포트' 탭에서 원본 응답을 확인하세요.")


# ──────────────────────────────────────────
# 탭 2: 요약 결과 (시각화)
# ──────────────────────────────────────────
with tab_summary:
    st.markdown('<div class="section-title">요약 결과</div>', unsafe_allow_html=True)

    data = st.session_state.summary_json

    if data:
        # ── 보고서 개요 + 심사 결과 ──
        ro = data.get("report_overview", {})
        ci = data.get("company_info", {})
        rv = data.get("review_opinion", {})

        # 상단: 심사결과 배지 + 기업 요약
        col_grade, col_info = st.columns([1, 3])

        with col_grade:
            rec = rv.get("recommendation", ro.get("review_result", "확인 필요"))
            gc = grade_class(rec)
            st.markdown(f"""
            <div class="score-container">
                <div class="grade-badge {gc}" style="font-size:1.5rem; padding:12px 32px;">{rec}</div>
                <div style="margin-top:1rem; color:#94a3b8; font-size:0.85rem;">
                    {ro.get("report_type", "심사보고서")}
                </div>
                <div style="color:#64748b; font-size:0.8rem; margin-top:4px;">
                    {ro.get("report_date", "")}
                </div>
            </div>
            """, unsafe_allow_html=True)

        with col_info:
            st.markdown(f"""
            <div class="summary-card">
                <div class="card-title" style="font-size:1.3rem !important;">{ci.get("name", ro.get("report_title", "기업명 미상"))}</div>
                <div style="margin-top:0.5rem; display:grid; grid-template-columns:1fr 1fr; gap:8px;">
                    <div><span style="color:#94a3b8;">대표:</span> <span style="color:#e2e8f0;">{ci.get("representative", "-")}</span></div>
                    <div><span style="color:#94a3b8;">업종:</span> <span style="color:#e2e8f0;">{ci.get("industry", "-")}</span></div>
                    <div><span style="color:#94a3b8;">설립:</span> <span style="color:#e2e8f0;">{ci.get("established", "-")}</span></div>
                    <div><span style="color:#94a3b8;">소재지:</span> <span style="color:#e2e8f0;">{ci.get("location", "-")}</span></div>
                    <div><span style="color:#94a3b8;">임직원:</span> <span style="color:#e2e8f0;">{ci.get("employees", "-")}</span></div>
                    <div><span style="color:#94a3b8;">작성부서:</span> <span style="color:#e2e8f0;">{ro.get("author_department", "-")}</span></div>
                </div>
                <div style="margin-top:0.7rem; padding-top:0.7rem; border-top:1px solid #334155;">
                    <span style="color:#94a3b8;">주요 사업:</span>
                    <span style="color:#cbd5e1; font-size:0.9rem;">{ci.get("main_business", "-")}</span>
                </div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("---")

        # ── 경영진 요약 (Executive Summary) ──
        exec_summary = data.get("executive_summary", "")
        if exec_summary:
            st.markdown(f"""
            <div class="summary-card" style="border-left: 4px solid #7c3aed; border-top:none;">
                <div class="card-title" style="color:#a78bfa !important; font-size:1.1rem !important;">Executive Summary</div>
                <div class="card-desc" style="font-size:0.95rem !important; color:#cbd5e1 !important; line-height:1.9 !important; margin-top:0.5rem;">
                    {exec_summary}
                </div>
            </div>
            """, unsafe_allow_html=True)

        # ── 핵심 지표 카드 4개 ──
        fs = data.get("financial_summary", {})
        it = data.get("investment_terms", {})

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.markdown(render_summary_card(
                "💰", "최근 매출",
                fs.get("revenue_recent", "정보 없음"),
                f"성장률: {fs.get('growth_rate', '-')}",
                "#3b82f6",
            ), unsafe_allow_html=True)

        with col2:
            st.markdown(render_summary_card(
                "📊", "최근 이익",
                fs.get("profit_recent", "정보 없음"),
                "",
                "#14b8a6",
            ), unsafe_allow_html=True)

        with col3:
            st.markdown(render_summary_card(
                "🏦", "투자 금액",
                it.get("investment_amount", "정보 없음"),
                f"유형: {it.get('investment_type', '-')}",
                "#8b5cf6",
            ), unsafe_allow_html=True)

        with col4:
            st.markdown(render_summary_card(
                "📈", "기업 가치",
                it.get("valuation", "정보 없음"),
                f"지분율: {it.get('equity_stake', '-')}",
                "#f59e0b",
            ), unsafe_allow_html=True)

        st.markdown("---")

        # ── 핵심 포인트 ──
        highlights = data.get("key_highlights", [])
        if highlights:
            st.markdown('<div class="section-title">핵심 포인트</div>', unsafe_allow_html=True)
            for i, h in enumerate(highlights, 1):
                st.markdown(f"""
                <div class="timeline-item">
                    <div class="tl-title">{i}. {h}</div>
                </div>
                """, unsafe_allow_html=True)

        st.markdown("---")

        # ── 사업 내용 요약 ──
        bs = data.get("business_summary", {})
        st.markdown('<div class="section-title">사업 내용 요약</div>', unsafe_allow_html=True)

        col_b1, col_b2 = st.columns(2)
        with col_b1:
            st.markdown(f"""
            <div class="summary-card" style="border-top:3px solid #3b82f6;">
                <div class="card-title">제품/서비스</div>
                <div class="card-desc" style="margin-top:0.5rem;">{bs.get("products_services", "정보 없음")}</div>
            </div>
            """, unsafe_allow_html=True)

            st.markdown(f"""
            <div class="summary-card" style="border-top:3px solid #14b8a6;">
                <div class="card-title">비즈니스 모델</div>
                <div class="card-desc" style="margin-top:0.5rem;">{bs.get("business_model", "정보 없음")}</div>
            </div>
            """, unsafe_allow_html=True)

        with col_b2:
            st.markdown(f"""
            <div class="summary-card" style="border-top:3px solid #8b5cf6;">
                <div class="card-title">시장 위치 및 경쟁</div>
                <div class="card-desc" style="margin-top:0.5rem;">{bs.get("market_position", "정보 없음")}</div>
            </div>
            """, unsafe_allow_html=True)

            st.markdown(f"""
            <div class="summary-card" style="border-top:3px solid #f59e0b;">
                <div class="card-title">경쟁 우위 / 성장 전략</div>
                <div class="card-desc" style="margin-top:0.5rem;">
                    {bs.get("competitive_advantage", "정보 없음")}<br><br>
                    {bs.get("growth_strategy", "")}
                </div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("---")

        # ── 리스크 분석 ──
        ra = data.get("risk_assessment", {})
        risks = ra.get("risks", [])

        if risks:
            st.markdown('<div class="section-title">리스크 평가</div>', unsafe_allow_html=True)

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
                    desc = risk.get("description", "")
                    mitigation = risk.get("mitigation", "")
                    st.markdown(
                        render_risk_bar(f"[{category}] {title}", sev, desc, mitigation),
                        unsafe_allow_html=True,
                    )

        st.markdown("---")

        # ── 심사 의견 (강점 / 우려사항) ──
        st.markdown('<div class="section-title">심사 의견</div>', unsafe_allow_html=True)

        col_s, col_c = st.columns(2)
        with col_s:
            strengths = rv.get("strengths", [])
            html_items = "".join(f"<li>{s}</li>" for s in strengths)
            st.markdown(f"""
            <div class="summary-card" style="border-top:3px solid #10b981;">
                <div class="card-title" style="color:#10b981 !important;">강점</div>
                <ul class="card-desc" style="padding-left:1.2rem; margin-top:0.5rem;">{html_items}</ul>
            </div>
            """, unsafe_allow_html=True)

        with col_c:
            concerns = rv.get("concerns", [])
            html_items = "".join(f"<li>{s}</li>" for s in concerns)
            st.markdown(f"""
            <div class="summary-card" style="border-top:3px solid #ef4444;">
                <div class="card-title" style="color:#ef4444 !important;">우려사항</div>
                <ul class="card-desc" style="padding-left:1.2rem; margin-top:0.5rem;">{html_items}</ul>
            </div>
            """, unsafe_allow_html=True)

        # ── 승인 조건 ──
        conditions = rv.get("conditions", [])
        if conditions and any(c and "없" not in c for c in conditions):
            st.markdown(f"""
            <div class="summary-card" style="border-left:4px solid #f59e0b; border-top:none;">
                <div class="card-title" style="color:#f59e0b !important;">승인 조건</div>
                <ul class="card-desc" style="padding-left:1.2rem; margin-top:0.5rem;">
                    {"".join(f"<li>{c}</li>" for c in conditions)}
                </ul>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("---")

        # ── 키워드 태그 ──
        keywords = data.get("keywords", [])
        if keywords:
            st.markdown('<div class="section-title">핵심 키워드</div>', unsafe_allow_html=True)
            tags_html = "".join(f'<span class="keyword-tag">{kw}</span>' for kw in keywords)
            st.markdown(f'<div style="margin-bottom:1rem;">{tags_html}</div>', unsafe_allow_html=True)

    else:
        st.markdown("""
        <div class="summary-card" style="text-align:center; padding:3rem;">
            <div style="font-size:4rem; margin-bottom:1rem;">📑</div>
            <div class="card-title" style="font-size:1.3rem !important;">요약 결과가 없습니다</div>
            <div class="card-desc" style="font-size:1rem !important; margin-top:0.5rem;">
                '보고서 입력' 탭에서 심사보고서를 업로드하고 분석을 시작하세요
            </div>
        </div>
        """, unsafe_allow_html=True)


# ──────────────────────────────────────────
# 탭 3: 상세 리포트
# ──────────────────────────────────────────
with tab_detail:
    st.markdown('<div class="section-title">상세 리포트</div>', unsafe_allow_html=True)

    data = st.session_state.summary_json

    if data:
        # ── 심사 의견 종합 ──
        rv = data.get("review_opinion", {})
        st.markdown('<div class="report-section">', unsafe_allow_html=True)
        st.markdown("### 심사 의견 종합")
        st.markdown(rv.get("opinion_summary", "상세 의견이 없습니다."))
        st.markdown("</div>", unsafe_allow_html=True)

        # ── 사업 내용 상세 ──
        bs = data.get("business_summary", {})
        st.markdown('<div class="report-section">', unsafe_allow_html=True)
        st.markdown("### 사업 내용 상세")
        st.markdown(f"**제품/서비스:** {bs.get('products_services', '-')}")
        st.markdown(f"\n**비즈니스 모델:** {bs.get('business_model', '-')}")
        st.markdown(f"\n**시장 위치:** {bs.get('market_position', '-')}")
        st.markdown(f"\n**경쟁 우위:** {bs.get('competitive_advantage', '-')}")
        st.markdown(f"\n**성장 전략:** {bs.get('growth_strategy', '-')}")
        st.markdown("</div>", unsafe_allow_html=True)

        # ── 재무 현황 상세 ──
        fs = data.get("financial_summary", {})
        st.markdown('<div class="report-section">', unsafe_allow_html=True)
        st.markdown("### 재무 현황 상세")
        col_f1, col_f2 = st.columns(2)
        with col_f1:
            st.markdown(f"- **최근 매출:** {fs.get('revenue_recent', '-')}")
            st.markdown(f"- **최근 이익:** {fs.get('profit_recent', '-')}")
            st.markdown(f"- **매출 성장률:** {fs.get('growth_rate', '-')}")
        with col_f2:
            st.markdown(f"**핵심 재무지표:**")
            st.markdown(fs.get("key_financial_metrics", "정보 없음"))
        st.markdown(f"\n**재무 심사 의견:** {fs.get('financial_opinion', '-')}")
        st.markdown("</div>", unsafe_allow_html=True)

        # ── 투자 조건 상세 ──
        it = data.get("investment_terms", {})
        st.markdown('<div class="report-section">', unsafe_allow_html=True)
        st.markdown("### 투자 조건 상세")
        col_t1, col_t2 = st.columns(2)
        with col_t1:
            st.markdown(f"- **투자 금액:** {it.get('investment_amount', '-')}")
            st.markdown(f"- **투자 유형:** {it.get('investment_type', '-')}")
            st.markdown(f"- **기업가치:** {it.get('valuation', '-')}")
            st.markdown(f"- **지분율:** {it.get('equity_stake', '-')}")
        with col_t2:
            key_conds = it.get("key_conditions", [])
            if key_conds:
                st.markdown("**핵심 투자 조건:**")
                for kc in key_conds:
                    st.markdown(f"- {kc}")
        st.markdown(f"\n**투자 조건 종합:** {it.get('terms_summary', '-')}")
        st.markdown("</div>", unsafe_allow_html=True)

        # ── 리스크 상세 ──
        ra = data.get("risk_assessment", {})
        risks = ra.get("risks", [])
        if risks:
            st.markdown('<div class="report-section">', unsafe_allow_html=True)
            st.markdown("### 리스크 상세 분석")
            st.markdown(f"**종합 리스크 수준:** {ra.get('overall_risk_level', '-')}")
            for i, risk in enumerate(risks, 1):
                st.markdown(f"\n**{i}. [{risk.get('category', '')}] {risk.get('title', '')}** (심각도: {risk.get('severity', '-')}/10)")
                st.markdown(f"   - {risk.get('description', '')}")
                if risk.get("mitigation"):
                    st.markdown(f"   - **대응방안:** {risk.get('mitigation', '')}")
            st.markdown("</div>", unsafe_allow_html=True)

        # ── 후속 조치 사항 ──
        follow_up = data.get("follow_up_items", [])
        if follow_up:
            st.markdown('<div class="report-section">', unsafe_allow_html=True)
            st.markdown("### 후속 조치 / 모니터링 사항")
            for i, item in enumerate(follow_up, 1):
                st.markdown(f"{i}. {item}")
            st.markdown("</div>", unsafe_allow_html=True)

        # ── 다운로드 ──
        st.markdown("---")
        st.markdown("### 요약 결과 다운로드")

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        ci = data.get("company_info", {})
        safe_name = re.sub(r'[^\w가-힣]', '_', ci.get("name", "")) if ci.get("name") else "report"

        col_dl1, col_dl2, col_dl3 = st.columns(3)

        # JSON 다운로드
        with col_dl1:
            st.download_button(
                "JSON 다운로드",
                data=json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"),
                file_name=f"심사요약_{safe_name}_{timestamp}.json",
                mime="application/json",
                use_container_width=True,
            )

        # 마크다운 리포트 생성 & 다운로드
        with col_dl2:
            ro = data.get("report_overview", {})
            rv = data.get("review_opinion", {})
            bs = data.get("business_summary", {})
            fs = data.get("financial_summary", {})
            it = data.get("investment_terms", {})

            md_report = f"# 심사보고서 요약\n\n"
            md_report += f"**보고서 제목:** {ro.get('report_title', '-')}\n"
            md_report += f"**기업명:** {ci.get('name', '-')}\n"
            md_report += f"**분석일:** {datetime.now().strftime('%Y년 %m월 %d일')}\n"
            md_report += f"**심사 결과:** {rv.get('recommendation', '-')}\n\n"
            md_report += f"## Executive Summary\n\n{data.get('executive_summary', '')}\n\n"
            md_report += f"## 심사 의견\n\n{rv.get('opinion_summary', '')}\n\n"

            md_report += f"## 핵심 포인트\n\n"
            for h in data.get("key_highlights", []):
                md_report += f"- {h}\n"
            md_report += "\n"

            md_report += f"## 사업 내용\n\n"
            md_report += f"- 제품/서비스: {bs.get('products_services', '-')}\n"
            md_report += f"- 비즈니스 모델: {bs.get('business_model', '-')}\n"
            md_report += f"- 시장 위치: {bs.get('market_position', '-')}\n\n"

            md_report += f"## 재무 현황\n\n"
            md_report += f"- 매출: {fs.get('revenue_recent', '-')}\n"
            md_report += f"- 이익: {fs.get('profit_recent', '-')}\n"
            md_report += f"- 성장률: {fs.get('growth_rate', '-')}\n\n"

            md_report += f"## 투자 조건\n\n"
            md_report += f"- 투자 금액: {it.get('investment_amount', '-')}\n"
            md_report += f"- 투자 유형: {it.get('investment_type', '-')}\n"
            md_report += f"- 기업가치: {it.get('valuation', '-')}\n\n"

            md_report += f"## 강점\n\n"
            for s in rv.get("strengths", []):
                md_report += f"- {s}\n"
            md_report += f"\n## 우려사항\n\n"
            for c in rv.get("concerns", []):
                md_report += f"- {c}\n"

            st.download_button(
                "마크다운 다운로드",
                data=md_report.encode("utf-8"),
                file_name=f"심사요약_{safe_name}_{timestamp}.md",
                mime="text/markdown",
                use_container_width=True,
            )

        # 원본 AI 응답 다운로드
        with col_dl3:
            raw = st.session_state.summary_result or ""
            st.download_button(
                "원본 응답 다운로드",
                data=raw.encode("utf-8"),
                file_name=f"심사요약_raw_{safe_name}_{timestamp}.txt",
                mime="text/plain",
                use_container_width=True,
            )

        # ── 추가 질문 ──
        st.markdown("---")
        st.markdown("### AI에게 추가 질문하기")
        follow_up_q = st.text_area(
            "추가 질문",
            placeholder="예: 이 기업의 재무 리스크를 더 자세히 분석해줘, 경쟁사 대비 강점을 정리해줘, 투자 조건의 적정성을 평가해줘 등",
            height=100,
            label_visibility="collapsed",
        )

        if st.button("추가 분석 요청", use_container_width=True):
            if not follow_up_q:
                st.warning("질문을 입력해주세요.")
            elif not api_key:
                st.warning("API Key가 필요합니다.")
            else:
                with st.spinner("추가 분석 중..."):
                    additional = call_gemini(
                        api_key=api_key,
                        model=model_choice,
                        system_prompt="당신은 투자심사 전문 분석가입니다. 이전 심사보고서 요약 결과를 바탕으로 추가 질문에 상세히 답변하세요. 마크다운 형식으로 작성하세요.",
                        user_prompt=f"## 이전 요약 결과 (JSON)\n\n```json\n{json.dumps(data, ensure_ascii=False, indent=2)}\n```\n\n## 추가 질문\n\n{follow_up_q}",
                        max_retries=3,
                    )
                    if additional.startswith("ERROR"):
                        st.error(additional)
                    else:
                        st.markdown('<div class="report-section">', unsafe_allow_html=True)
                        st.markdown("### 추가 분석 결과")
                        st.markdown(additional)
                        st.markdown("</div>", unsafe_allow_html=True)

    elif st.session_state.summary_result:
        st.warning("구조화된 요약 결과를 파싱하지 못했습니다. 아래에 원본 AI 응답을 표시합니다.")
        st.markdown('<div class="report-section">', unsafe_allow_html=True)
        st.markdown(st.session_state.summary_result)
        st.markdown("</div>", unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="summary-card" style="text-align:center; padding:3rem;">
            <div style="font-size:4rem; margin-bottom:1rem;">📋</div>
            <div class="card-title" style="font-size:1.3rem !important;">상세 리포트가 없습니다</div>
            <div class="card-desc" style="font-size:1rem !important; margin-top:0.5rem;">
                '보고서 입력' 탭에서 분석을 시작하세요
            </div>
        </div>
        """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# 푸터
# ══════════════════════════════════════════════════════════════
st.markdown("---")
st.markdown("""
<div style="text-align:center; color:#64748b; font-size:0.8rem; padding:1rem 0;">
    심사보고서 요약 도우미 v1.0 | 
    AI 요약 결과는 참고용이며, 원본 보고서와 반드시 대조 확인하시기 바랍니다.
</div>
""", unsafe_allow_html=True)

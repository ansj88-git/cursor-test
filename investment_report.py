# -*- coding: utf-8 -*-
"""
AI 투자심사보고서 자동생성기
IR자료, 텀싯, 주주명부, 재무제표 등을 업로드하면
기존 투자심사보고서 샘플의 스타일과 구조를 학습하여
새로운 투자심사보고서를 자동으로 작성합니다.
"""

import io
import json
import time
import re
import traceback
from datetime import datetime

import streamlit as st

# ── 파일 파싱 라이브러리 (지연 임포트용 플래그) ──
_PARSERS_AVAILABLE = {
    "pdf": False,
    "docx": False,
    "pptx": False,
    "xlsx": False,
}

try:
    import pdfplumber
    _PARSERS_AVAILABLE["pdf"] = True
except ImportError:
    pass

try:
    from docx import Document as DocxDocument
    _PARSERS_AVAILABLE["docx"] = True
except ImportError:
    pass

try:
    from pptx import Presentation
    _PARSERS_AVAILABLE["pptx"] = True
except ImportError:
    pass

try:
    import openpyxl
    _PARSERS_AVAILABLE["xlsx"] = True
except ImportError:
    pass

try:
    from openai import OpenAI as _OpenAIClient
    _AI_CLIENT_AVAILABLE = True
except ImportError:
    _AI_CLIENT_AVAILABLE = False

# ── AI 서비스 프로바이더 설정 ──
AI_PROVIDERS = {
    "Groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "key_prefix": "gsk_",
        "key_url": "https://console.groq.com/keys",
        "key_label": "Groq API Key",
        "models": [
            "llama-3.3-70b-versatile",
            "llama-3.1-8b-instant",
            "mixtral-8x7b-32768",
        ],
        "model_info": {
            "llama-3.3-70b-versatile": "🏆 최고 품질 | 70B 파라미터",
            "llama-3.1-8b-instant": "⚡ 초고속 | 8B 파라미터",
            "mixtral-8x7b-32768": "📝 32K 컨텍스트 | MoE",
        },
        "max_tokens": 8000,
    },
    "Together AI": {
        "base_url": "https://api.together.xyz/v1",
        "key_prefix": "",
        "key_url": "https://api.together.xyz/settings/api-keys",
        "key_label": "Together AI API Key",
        "models": [
            "meta-llama/Llama-3.3-70B-Instruct-Turbo",
            "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo",
            "deepseek-ai/DeepSeek-R1-Distill-Llama-70B",
        ],
        "model_info": {
            "meta-llama/Llama-3.3-70B-Instruct-Turbo": "🏆 Llama 3.3 70B | 고품질",
            "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo": "⚡ Llama 3.1 8B | 초고속",
            "deepseek-ai/DeepSeek-R1-Distill-Llama-70B": "🧠 DeepSeek R1 70B | 추론특화",
        },
        "max_tokens": 8000,
    },
    "Cerebras": {
        "base_url": "https://api.cerebras.ai/v1",
        "key_prefix": "csk-",
        "key_url": "https://cloud.cerebras.ai/",
        "key_label": "Cerebras API Key",
        "models": [
            "llama-3.3-70b",
            "llama3.1-8b",
        ],
        "model_info": {
            "llama-3.3-70b": "🏆 Llama 3.3 70B | 초고속 추론",
            "llama3.1-8b": "⚡ Llama 3.1 8B | 가장 빠름",
        },
        "max_tokens": 8000,
    },
}


# ══════════════════════════════════════════════════════════════
# 페이지 설정
# ══════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="AI 투자심사보고서 생성기",
    page_icon="📋",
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
    font-size: 1.1rem !important;
    color: rgba(255,255,255,0.85) !important;
    font-weight: 400 !important;
}

/* 카드 스타일 */
.upload-card {
    background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
    border: 1px solid #334155;
    border-radius: 16px;
    padding: 1.5rem;
    margin-bottom: 1rem;
    transition: transform 0.2s, box-shadow 0.2s;
}
.upload-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 25px rgba(59,130,246,0.15);
}
.upload-card-title {
    font-size: 1.1rem !important;
    font-weight: 700 !important;
    color: #e2e8f0 !important;
    margin-bottom: 0.3rem !important;
}
.upload-card-desc {
    font-size: 0.85rem !important;
    color: #94a3b8 !important;
}

/* 섹션 제목 */
.section-title {
    font-size: 1.5rem !important;
    font-weight: 700 !important;
    color: #f1f5f9 !important;
    margin: 2rem 0 1rem 0 !important;
    padding-bottom: 0.75rem;
    border-bottom: 2px solid rgba(59,130,246,0.3);
    display: flex;
    align-items: center;
    gap: 10px;
}

/* 상태 뱃지 */
.status-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 0.8rem;
    font-weight: 600;
}
.status-ready {
    background: rgba(34,197,94,0.15);
    color: #4ade80;
    border: 1px solid rgba(34,197,94,0.3);
}
.status-missing {
    background: rgba(239,68,68,0.15);
    color: #f87171;
    border: 1px solid rgba(239,68,68,0.3);
}
.status-optional {
    background: rgba(234,179,8,0.15);
    color: #facc15;
    border: 1px solid rgba(234,179,8,0.3);
}

/* 리포트 카드 */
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

/* 진행 상태 */
.progress-item {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 8px 0;
    color: #94a3b8;
    font-size: 0.9rem;
}
.progress-item.active {
    color: #60a5fa;
    font-weight: 600;
}
.progress-item.done {
    color: #4ade80;
}

/* 메트릭 카드 */
.metric-card {
    background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 1.2rem;
    text-align: center;
}
.metric-label {
    font-size: 0.8rem;
    color: #94a3b8 !important;
}
.metric-value {
    font-size: 1.6rem;
    font-weight: 800;
    background: linear-gradient(135deg, #60a5fa, #a78bfa);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

/* 사이드바 */
.sidebar .block-container { padding: 1rem; }
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%);
}
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: #f1f5f9 !important;
}

/* 파일 업로더 스타일 */
[data-testid="stFileUploader"] {
    border: 2px dashed #334155;
    border-radius: 12px;
    padding: 0.5rem;
}
[data-testid="stFileUploader"]:hover {
    border-color: #3b82f6;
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
    background: linear-gradient(135deg, #3b82f6, #8b5cf6) !important;
    color: white !important;
}
</style>""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# 파일 파싱 함수들
# ══════════════════════════════════════════════════════════════

def parse_pdf(file_bytes: bytes) -> str:
    """PDF 파일에서 텍스트 추출"""
    if not _PARSERS_AVAILABLE["pdf"]:
        return "[PDF 파서 미설치: pip install pdfplumber]"
    text_parts = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
            # 테이블도 추출
            tables = page.extract_tables()
            for table in tables:
                for row in table:
                    if row:
                        text_parts.append(" | ".join(str(cell) if cell else "" for cell in row))
    return "\n".join(text_parts)


def parse_docx(file_bytes: bytes) -> str:
    """Word 문서에서 텍스트 추출"""
    if not _PARSERS_AVAILABLE["docx"]:
        return "[DOCX 파서 미설치: pip install python-docx]"
    doc = DocxDocument(io.BytesIO(file_bytes))
    text_parts = []
    for para in doc.paragraphs:
        if para.text.strip():
            text_parts.append(para.text)
    # 테이블 추출
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells)
            if row_text.strip():
                text_parts.append(row_text)
    return "\n".join(text_parts)


def parse_pptx(file_bytes: bytes) -> str:
    """PowerPoint 파일에서 텍스트 추출"""
    if not _PARSERS_AVAILABLE["pptx"]:
        return "[PPTX 파서 미설치: pip install python-pptx]"
    prs = Presentation(io.BytesIO(file_bytes))
    text_parts = []
    for slide_num, slide in enumerate(prs.slides, 1):
        slide_texts = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                for paragraph in shape.text_frame.paragraphs:
                    txt = paragraph.text.strip()
                    if txt:
                        slide_texts.append(txt)
            if shape.has_table:
                for row in shape.table.rows:
                    row_text = " | ".join(cell.text.strip() for cell in row.cells)
                    if row_text.strip():
                        slide_texts.append(row_text)
        if slide_texts:
            text_parts.append(f"[슬라이드 {slide_num}]\n" + "\n".join(slide_texts))
    return "\n\n".join(text_parts)


def parse_xlsx(file_bytes: bytes) -> str:
    """Excel 파일에서 텍스트 추출"""
    if not _PARSERS_AVAILABLE["xlsx"]:
        return "[XLSX 파서 미설치: pip install openpyxl]"
    wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True)
    text_parts = []
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        sheet_data = []
        for row in ws.iter_rows(values_only=True):
            row_values = [str(cell) if cell is not None else "" for cell in row]
            if any(v.strip() for v in row_values):
                sheet_data.append(" | ".join(row_values))
        if sheet_data:
            text_parts.append(f"[시트: {sheet_name}]\n" + "\n".join(sheet_data))
    return "\n\n".join(text_parts)


def parse_txt(file_bytes: bytes) -> str:
    """텍스트 파일 읽기"""
    for encoding in ["utf-8", "cp949", "euc-kr", "latin-1"]:
        try:
            return file_bytes.decode(encoding)
        except (UnicodeDecodeError, LookupError):
            continue
    return file_bytes.decode("utf-8", errors="replace")


def parse_file(uploaded_file) -> str:
    """업로드된 파일 종류에 따라 적절한 파서 선택"""
    file_bytes = uploaded_file.getvalue()
    name = uploaded_file.name.lower()

    if name.endswith(".pdf"):
        return parse_pdf(file_bytes)
    elif name.endswith(".docx"):
        return parse_docx(file_bytes)
    elif name.endswith(".doc"):
        return "[.doc 형식은 지원하지 않습니다. .docx로 변환해주세요.]"
    elif name.endswith(".pptx"):
        return parse_pptx(file_bytes)
    elif name.endswith(".ppt"):
        return "[.ppt 형식은 지원하지 않습니다. .pptx로 변환해주세요.]"
    elif name.endswith((".xlsx", ".xls")):
        return parse_xlsx(file_bytes)
    elif name.endswith((".txt", ".csv", ".md")):
        return parse_txt(file_bytes)
    else:
        return f"[지원하지 않는 파일 형식: {name}]"


def truncate_text(text: str, max_chars: int = 15000) -> str:
    """텍스트를 최대 길이로 자르기 (토큰 제한 대비)"""
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + f"\n\n... (총 {len(text):,}자 중 {max_chars:,}자까지 표시)"


def markdown_to_docx(md_text: str, title: str = "투자심사보고서") -> bytes:
    """마크다운 텍스트를 Word(.docx) 문서로 변환"""
    if not _PARSERS_AVAILABLE["docx"]:
        return b""

    from docx.shared import Pt, Inches, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    doc = DocxDocument()

    # 기본 스타일 설정
    style = doc.styles["Normal"]
    style.font.name = "맑은 고딕"
    style.font.size = Pt(10.5)
    style.paragraph_format.line_spacing = 1.5

    for level in range(1, 4):
        heading_style = doc.styles[f"Heading {level}"]
        heading_style.font.name = "맑은 고딕"
        heading_style.font.color.rgb = RGBColor(30, 64, 175)

    lines = md_text.split("\n")
    current_table_rows = []
    in_table = False

    for line in lines:
        stripped = line.strip()

        # 테이블 구분선(---|---) 스킵
        if in_table and stripped and all(c in "-|: " for c in stripped):
            continue

        # 테이블 행 처리
        if stripped.startswith("|") and stripped.endswith("|"):
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if not in_table:
                in_table = True
                current_table_rows = []
            current_table_rows.append(cells)
            continue

        # 테이블 종료 → 테이블 렌더링
        if in_table:
            in_table = False
            if current_table_rows:
                num_cols = max(len(r) for r in current_table_rows)
                tbl = doc.add_table(rows=len(current_table_rows), cols=num_cols, style="Light Grid Accent 1")
                for r_idx, row_data in enumerate(current_table_rows):
                    for c_idx, cell_val in enumerate(row_data):
                        if c_idx < num_cols:
                            cell = tbl.cell(r_idx, c_idx)
                            cell.text = cell_val
                            for paragraph in cell.paragraphs:
                                for run in paragraph.runs:
                                    run.font.size = Pt(9)
                                    run.font.name = "맑은 고딕"
                            if r_idx == 0:
                                for paragraph in cell.paragraphs:
                                    for run in paragraph.runs:
                                        run.bold = True
                doc.add_paragraph("")
                current_table_rows = []

        # 빈 줄
        if not stripped:
            continue

        # 구분선
        if stripped in ("---", "***", "___"):
            doc.add_paragraph("─" * 60)
            continue

        # 제목 (h1 ~ h3)
        if stripped.startswith("### "):
            doc.add_heading(stripped[4:].strip("*# "), level=3)
        elif stripped.startswith("## "):
            doc.add_heading(stripped[3:].strip("*# "), level=2)
        elif stripped.startswith("# "):
            doc.add_heading(stripped[2:].strip("*# "), level=1)
        # 리스트
        elif stripped.startswith("- ") or stripped.startswith("* "):
            text = stripped[2:]
            p = doc.add_paragraph(style="List Bullet")
            _add_formatted_runs(p, text)
        elif re.match(r"^\d+\.\s", stripped):
            text = re.sub(r"^\d+\.\s", "", stripped)
            p = doc.add_paragraph(style="List Number")
            _add_formatted_runs(p, text)
        # 일반 텍스트
        else:
            p = doc.add_paragraph()
            _add_formatted_runs(p, stripped)

    # 마지막 테이블 처리
    if in_table and current_table_rows:
        num_cols = max(len(r) for r in current_table_rows)
        tbl = doc.add_table(rows=len(current_table_rows), cols=num_cols, style="Light Grid Accent 1")
        for r_idx, row_data in enumerate(current_table_rows):
            for c_idx, cell_val in enumerate(row_data):
                if c_idx < num_cols:
                    tbl.cell(r_idx, c_idx).text = cell_val

    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def _add_formatted_runs(paragraph, text: str):
    """볼드(**text**) 처리를 포함한 텍스트 추가"""
    from docx.shared import Pt
    parts = re.split(r"(\*\*[^*]+\*\*)", text)
    for part in parts:
        if part.startswith("**") and part.endswith("**"):
            run = paragraph.add_run(part[2:-2])
            run.bold = True
            run.font.name = "맑은 고딕"
            run.font.size = Pt(10.5)
        else:
            clean = part.replace("*", "")
            if clean:
                run = paragraph.add_run(clean)
                run.font.name = "맑은 고딕"
                run.font.size = Pt(10.5)


def markdown_to_pptx(md_text: str, title: str = "투자심사보고서") -> bytes:
    """마크다운 텍스트를 PowerPoint(.pptx) 프레젠테이션으로 변환"""
    if not _PARSERS_AVAILABLE["pptx"]:
        return b""

    from pptx.util import Inches, Pt, Emu
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    BLUE_DARK = RGBColor(30, 58, 95)
    BLUE_ACCENT = RGBColor(59, 130, 246)
    WHITE = RGBColor(255, 255, 255)
    GRAY_TEXT = RGBColor(55, 65, 81)
    GRAY_LIGHT = RGBColor(243, 244, 246)

    def _add_bg(slide, r, g, b):
        bg = slide.background
        fill = bg.fill
        fill.solid()
        fill.fore_color.rgb = RGBColor(r, g, b)

    def _bold_text_frame(tf, text, font_size, color, bold=False, alignment=PP_ALIGN.LEFT):
        tf.clear()
        p = tf.paragraphs[0]
        p.alignment = alignment
        parts = re.split(r"(\*\*[^*]+\*\*)", text)
        for part in parts:
            if part.startswith("**") and part.endswith("**"):
                run = p.add_run()
                run.text = part[2:-2]
                run.font.size = Pt(font_size)
                run.font.color.rgb = color
                run.font.bold = True
                run.font.name = "맑은 고딕"
            else:
                clean = part.replace("*", "")
                if clean:
                    run = p.add_run()
                    run.text = clean
                    run.font.size = Pt(font_size)
                    run.font.color.rgb = color
                    run.font.bold = bold
                    run.font.name = "맑은 고딕"

    # ── 표지 슬라이드 ──
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _add_bg(slide, 30, 58, 95)

    txBox = slide.shapes.add_textbox(Inches(1.5), Inches(2.0), Inches(10), Inches(1.5))
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = title
    run.font.size = Pt(40)
    run.font.bold = True
    run.font.color.rgb = WHITE
    run.font.name = "맑은 고딕"

    txBox2 = slide.shapes.add_textbox(Inches(1.5), Inches(4.0), Inches(10), Inches(1))
    tf2 = txBox2.text_frame
    tf2.word_wrap = True
    p2 = tf2.paragraphs[0]
    p2.alignment = PP_ALIGN.CENTER
    run2 = p2.add_run()
    run2.text = f"AI 자동생성 | {datetime.now().strftime('%Y년 %m월 %d일')}"
    run2.font.size = Pt(18)
    run2.font.color.rgb = RGBColor(147, 197, 253)
    run2.font.name = "맑은 고딕"

    # ── 마크다운 파싱 → 섹션별 분리 ──
    sections = []
    current_section_title = ""
    current_items = []

    lines = md_text.split("\n")
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        if stripped.startswith("# ") and not stripped.startswith("## "):
            continue

        if stripped.startswith("## "):
            if current_section_title or current_items:
                sections.append((current_section_title, current_items))
            current_section_title = stripped[3:].strip("*# ")
            current_items = []
        elif stripped.startswith("### "):
            current_items.append(("subtitle", stripped[4:].strip("*# ")))
        elif stripped.startswith("| ") and stripped.endswith("|"):
            current_items.append(("table_row", stripped))
        elif stripped.startswith("- ") or stripped.startswith("* "):
            current_items.append(("bullet", stripped[2:]))
        elif re.match(r"^\d+\.\s", stripped):
            current_items.append(("number", re.sub(r"^\d+\.\s", "", stripped)))
        elif stripped in ("---", "***", "___"):
            continue
        elif all(c in "-|: " for c in stripped):
            continue
        else:
            current_items.append(("text", stripped))

    if current_section_title or current_items:
        sections.append((current_section_title, current_items))

    # ── 각 섹션 → 슬라이드 생성 ──
    MAX_ITEMS_PER_SLIDE = 12

    for sec_title, items in sections:
        if not items and not sec_title:
            continue

        item_chunks = []
        if len(items) <= MAX_ITEMS_PER_SLIDE:
            item_chunks = [items]
        else:
            for i in range(0, len(items), MAX_ITEMS_PER_SLIDE):
                item_chunks.append(items[i:i + MAX_ITEMS_PER_SLIDE])

        for chunk_idx, chunk in enumerate(item_chunks):
            slide = prs.slides.add_slide(prs.slide_layouts[6])
            _add_bg(slide, 255, 255, 255)

            # 상단 색상 바
            bar = slide.shapes.add_shape(
                1, Inches(0), Inches(0), prs.slide_width, Inches(0.08)
            )
            bar.fill.solid()
            bar.fill.fore_color.rgb = BLUE_ACCENT
            bar.line.fill.background()

            # 섹션 제목
            display_title = sec_title
            if len(item_chunks) > 1:
                display_title = f"{sec_title} ({chunk_idx + 1}/{len(item_chunks)})"

            title_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.35), Inches(11), Inches(0.7))
            tf_title = title_box.text_frame
            tf_title.word_wrap = True
            p_title = tf_title.paragraphs[0]
            run_title = p_title.add_run()
            run_title.text = display_title
            run_title.font.size = Pt(26)
            run_title.font.bold = True
            run_title.font.color.rgb = BLUE_DARK
            run_title.font.name = "맑은 고딕"

            # 구분선
            line_shape = slide.shapes.add_shape(
                1, Inches(0.8), Inches(1.1), Inches(11.5), Emu(18000)
            )
            line_shape.fill.solid()
            line_shape.fill.fore_color.rgb = RGBColor(219, 234, 254)
            line_shape.line.fill.background()

            # 본문 영역
            content_top = Inches(1.35)
            content_box = slide.shapes.add_textbox(
                Inches(0.8), content_top, Inches(11.5), Inches(5.8)
            )
            tf_content = content_box.text_frame
            tf_content.word_wrap = True

            table_rows_buffer = []
            first_para = True

            def _flush_table(sl, tbl_rows, y_pos):
                if not tbl_rows:
                    return y_pos
                parsed = []
                for tr in tbl_rows:
                    cells = [c.strip() for c in tr.strip("|").split("|")]
                    parsed.append(cells)
                if len(parsed) <= 1:
                    return y_pos
                num_cols = max(len(r) for r in parsed)
                num_rows = len(parsed)
                tbl_width = Inches(11.0)
                tbl_shape = sl.shapes.add_table(num_rows, num_cols, Inches(1.0), y_pos, tbl_width, Inches(0.35 * num_rows))
                tbl = tbl_shape.table
                for ri, row_data in enumerate(parsed):
                    for ci, cv in enumerate(row_data):
                        if ci < num_cols:
                            cell = tbl.cell(ri, ci)
                            cell.text = cv
                            for para in cell.text_frame.paragraphs:
                                para.font.size = Pt(11)
                                para.font.name = "맑은 고딕"
                            if ri == 0:
                                cell.fill.solid()
                                cell.fill.fore_color.rgb = RGBColor(30, 58, 95)
                                for para in cell.text_frame.paragraphs:
                                    para.font.color.rgb = WHITE
                                    para.font.bold = True
                return y_pos + Inches(0.35 * num_rows + 0.2)

            y_cursor = content_top
            has_table = any(it[0] == "table_row" for it in chunk)

            for item_type, item_text in chunk:
                if item_type == "table_row":
                    table_rows_buffer.append(item_text)
                    continue

                if table_rows_buffer:
                    y_cursor = _flush_table(slide, table_rows_buffer, y_cursor)
                    table_rows_buffer = []

                if first_para:
                    p = tf_content.paragraphs[0]
                    first_para = False
                else:
                    p = tf_content.add_paragraph()

                if item_type == "subtitle":
                    run = p.add_run()
                    run.text = f"■ {item_text}"
                    run.font.size = Pt(16)
                    run.font.bold = True
                    run.font.color.rgb = BLUE_DARK
                    run.font.name = "맑은 고딕"
                    p.space_before = Pt(12)
                elif item_type == "bullet":
                    p.space_before = Pt(4)
                    parts = re.split(r"(\*\*[^*]+\*\*)", item_text)
                    prefix_run = p.add_run()
                    prefix_run.text = "  •  "
                    prefix_run.font.size = Pt(13)
                    prefix_run.font.color.rgb = BLUE_ACCENT
                    prefix_run.font.name = "맑은 고딕"
                    for part in parts:
                        if part.startswith("**") and part.endswith("**"):
                            r = p.add_run()
                            r.text = part[2:-2]
                            r.font.size = Pt(13)
                            r.font.bold = True
                            r.font.color.rgb = GRAY_TEXT
                            r.font.name = "맑은 고딕"
                        else:
                            clean = part.replace("*", "")
                            if clean:
                                r = p.add_run()
                                r.text = clean
                                r.font.size = Pt(13)
                                r.font.color.rgb = GRAY_TEXT
                                r.font.name = "맑은 고딕"
                elif item_type == "number":
                    p.space_before = Pt(4)
                    parts = re.split(r"(\*\*[^*]+\*\*)", item_text)
                    for part in parts:
                        if part.startswith("**") and part.endswith("**"):
                            r = p.add_run()
                            r.text = part[2:-2]
                            r.font.size = Pt(13)
                            r.font.bold = True
                            r.font.color.rgb = GRAY_TEXT
                            r.font.name = "맑은 고딕"
                        else:
                            clean = part.replace("*", "")
                            if clean:
                                r = p.add_run()
                                r.text = clean
                                r.font.size = Pt(13)
                                r.font.color.rgb = GRAY_TEXT
                                r.font.name = "맑은 고딕"
                else:
                    parts = re.split(r"(\*\*[^*]+\*\*)", item_text)
                    for part in parts:
                        if part.startswith("**") and part.endswith("**"):
                            r = p.add_run()
                            r.text = part[2:-2]
                            r.font.size = Pt(13)
                            r.font.bold = True
                            r.font.color.rgb = GRAY_TEXT
                            r.font.name = "맑은 고딕"
                        else:
                            clean = part.replace("*", "")
                            if clean:
                                r = p.add_run()
                                r.text = clean
                                r.font.size = Pt(13)
                                r.font.color.rgb = GRAY_TEXT
                                r.font.name = "맑은 고딕"
                    p.space_before = Pt(6)

            if table_rows_buffer:
                _flush_table(slide, table_rows_buffer, y_cursor)

    # ── 마지막 슬라이드 (감사) ──
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _add_bg(slide, 30, 58, 95)
    txBox = slide.shapes.add_textbox(Inches(1.5), Inches(2.5), Inches(10), Inches(2))
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = "감사합니다"
    run.font.size = Pt(44)
    run.font.bold = True
    run.font.color.rgb = WHITE
    run.font.name = "맑은 고딕"
    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    run2 = p2.add_run()
    run2.text = "본 보고서는 AI를 활용하여 자동 생성되었습니다."
    run2.font.size = Pt(16)
    run2.font.color.rgb = RGBColor(147, 197, 253)
    run2.font.name = "맑은 고딕"

    buffer = io.BytesIO()
    prs.save(buffer)
    return buffer.getvalue()


# ══════════════════════════════════════════════════════════════
# AI API 호출 (멀티 프로바이더 지원)
# ══════════════════════════════════════════════════════════════

def build_system_prompt(sample_reports: list[str]) -> str:
    """샘플 보고서를 기반으로 시스템 프롬프트 생성"""
    sample_section = ""
    if sample_reports:
        sample_section = "\n\n## 참고: 기존 투자심사보고서 샘플\n\n아래는 이전에 작성된 투자심사보고서 샘플입니다. "
        sample_section += "이 샘플들의 구조, 어투, 분석 깊이, 형식을 참고하여 유사한 스타일로 새 보고서를 작성하세요.\n\n"
        for i, report in enumerate(sample_reports, 1):
            sample_section += f"### [샘플 보고서 {i}]\n{truncate_text(report, 12000)}\n\n"

    return f"""당신은 대한민국 벤처캐피탈(VC)의 수석 투자심사역입니다.
제공된 자료를 분석하여 전문적인 투자심사보고서를 작성합니다.

## 보고서 작성 원칙

1. **객관적이고 분석적인 어조**: 사실에 기반하되 투자 관점의 인사이트를 포함
2. **정량적 분석 강조**: 가능한 한 수치와 데이터로 근거를 제시
3. **리스크 균형**: 긍정적 요소와 리스크 요소를 균형있게 분석
4. **실행 가능한 결론**: 구체적인 투자 의견과 조건을 제시

## 보고서 필수 구성 항목

1. **투자 개요 (Executive Summary)**
   - 대상 기업명, 투자 라운드, 투자 금액, 기업가치(밸류에이션)
   - 핵심 투자 포인트 (3-5개)

2. **기업 개요**
   - 회사 기본 정보 (설립일, 대표이사, 소재지, 사업자등록번호 등)
   - 주요 연혁
   - 조직 구성

3. **경영진 분석**
   - 대표이사 및 핵심 경영진 프로필
   - 경영 역량 평가

4. **사업 내용 및 시장 분석**
   - 핵심 사업 모델 설명
   - TAM/SAM/SOM 시장 규모 분석
   - 경쟁 환경 분석
   - 차별화 요소 및 경쟁 우위

5. **기술/제품 경쟁력**
   - 핵심 기술 설명
   - 지적재산권 현황
   - 기술적 진입장벽

6. **재무 분석**
   - 과거 재무 실적 분석 (매출액, 영업이익, 당기순이익 추이)
   - 주요 재무비율 분석
   - 추정 재무제표 기반 미래 전망
   - 현금흐름 분석

7. **투자 조건 분석**
   - 투자 구조 (보통주/우선주, 전환조건 등)
   - 밸류에이션 적정성 검토
   - 주요 계약 조건 (동반매도권, 우선매수권 등)

8. **주주 구성 분석**
   - 현재 주주 구성
   - 투자 후 예상 주주 구성
   - 지분 희석 효과

9. **리스크 분석**
   - 사업 리스크
   - 시장 리스크
   - 재무 리스크
   - 법률/규제 리스크
   - 리스크 완화 방안

10. **EXIT 전략**
    - 예상 EXIT 시나리오 (IPO, M&A 등)
    - 예상 EXIT 시기 및 수익률
    - 유사 기업 EXIT 사례

11. **투자 의견**
    - 종합 평가
    - 투자 추천 여부 및 조건
    - 투자 후 모니터링 포인트

12. **최종 투자 판단 (Investment Decision)**
    - **투자 판단**: 반드시 아래 5단계 중 하나를 명확히 선택하여 표시
      - 🟢 **강력 추천 (Strongly Recommended)**: 즉시 투자 집행 권고
      - 🔵 **추천 (Recommended)**: 투자 적합, 집행 권고
      - 🟡 **조건부 추천 (Conditionally Recommended)**: 특정 조건 충족 시 투자 가능
      - 🟠 **보류 (On Hold)**: 추가 검토 필요, 현 시점 투자 부적합
      - 🔴 **부적격 (Not Recommended)**: 투자 부적합
    - **투자 매력도 평가표**: 아래 항목별로 5점 만점 점수를 표로 작성
      | 평가 항목 | 점수(5점 만점) | 평가 근거 |
      |-----------|---------------|----------|
      | 시장 성장성 | ?/5 | (근거) |
      | 기술/제품 경쟁력 | ?/5 | (근거) |
      | 경영진 역량 | ?/5 | (근거) |
      | 재무 건전성 | ?/5 | (근거) |
      | 밸류에이션 적정성 | ?/5 | (근거) |
      | EXIT 가능성 | ?/5 | (근거) |
      | **종합 점수** | **?/30** | |
    - **투자 추천 근거** (3~5개): 이 기업에 투자해야 하는 핵심 이유를 구체적 수치/사실과 함께 나열
    - **주요 우려 사항** (2~3개): 투자 시 반드시 고려해야 할 리스크를 구체적으로 나열
    - **투자 전제 조건**: 투자 집행 전 반드시 확인/충족해야 할 조건 (해당 시)
    - **예상 투자 수익률 (IRR) 시나리오**:
      | 시나리오 | EXIT 시기 | 예상 수익률(IRR) | 전제 조건 |
      |---------|----------|----------------|----------|
      | 낙관적 | ?년 후 | ?% | (조건) |
      | 기본 | ?년 후 | ?% | (조건) |
      | 보수적 | ?년 후 | ?% | (조건) |
{sample_section}

## 작성 지침
- 마크다운 형식으로 작성하세요.
- 제공된 자료에 없는 내용은 추측하되, "[추정]" 또는 "[확인 필요]"로 명시하세요.
- 재무 데이터는 표 형식으로 정리하세요.
- 전문 용어에는 필요시 간단한 설명을 괄호로 추가하세요.
- **12번 최종 투자 판단은 반드시 작성하세요. 투자 판단 등급, 매력도 점수표, 추천 근거, 우려 사항, IRR 시나리오를 빠짐없이 포함해야 합니다.**
"""


def build_user_prompt(documents: dict[str, str], company_name: str, additional_context: str) -> str:
    """사용자 프롬프트 생성"""
    prompt = f"## 투자심사보고서 작성 요청\n\n"
    prompt += f"**대상 기업**: {company_name}\n"
    if additional_context:
        prompt += f"**추가 컨텍스트**: {additional_context}\n"
    prompt += f"**작성일**: {datetime.now().strftime('%Y년 %m월 %d일')}\n\n"
    prompt += "아래 제공된 자료들을 종합적으로 분석하여 투자심사보고서를 작성해주세요.\n\n"
    prompt += "---\n\n"

    doc_type_labels = {
        "ir": "IR 자료 (사업소개서 / 투자제안서)",
        "company_tech": "회사현황 및 기술력 자료",
        "termsheet_shareholders": "Term Sheet 및 주주명부",
        "market": "시장 분석 자료",
        "financials": "과거 재무제표, 추정자료 및 수주내역",
    }

    for doc_type, content in documents.items():
        if content and content.strip():
            label = doc_type_labels.get(doc_type, doc_type)
            prompt += f"## 📄 {label}\n\n"
            prompt += truncate_text(content, 15000)
            prompt += "\n\n---\n\n"

    prompt += "\n위 자료를 기반으로 완전한 투자심사보고서를 작성해주세요."
    return prompt


def call_ai_with_retry(
    api_key: str,
    model: str,
    system_instruction: str,
    prompt: str,
    provider_name: str = "Groq",
    max_retries: int = 3,
    status_callback=None,
) -> str:
    """
    AI API 호출 (멀티 프로바이더 지원, 429 에러 시 자동 재시도)
    모든 프로바이더는 OpenAI 호환 API를 제공합니다.
    """
    if not _AI_CLIENT_AVAILABLE:
        return "❌ openai 라이브러리가 설치되지 않았습니다.\n`pip install openai` 를 실행하세요."

    provider = AI_PROVIDERS.get(provider_name, AI_PROVIDERS["Groq"])

    client = _OpenAIClient(
        api_key=api_key,
        base_url=provider["base_url"],
    )

    last_error = None
    for attempt in range(1, max_retries + 1):
        try:
            if status_callback and attempt > 1:
                status_callback(f"🔄 재시도 중... (시도 {attempt}/{max_retries})")

            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
                max_tokens=provider.get("max_tokens", 8000),
            )
            return response.choices[0].message.content

        except Exception as e:
            last_error = e
            error_str = str(e)
            key_url = provider["key_url"]
            key_prefix = provider["key_prefix"]
            prefix_hint = f" (`{key_prefix}`로 시작)" if key_prefix else ""

            if "429" in error_str or "rate_limit" in error_str.lower():
                wait_seconds = min(10 * attempt, 30)

                if status_callback:
                    for remaining in range(wait_seconds, 0, -1):
                        status_callback(
                            f"⏳ API 한도 초과 — **{remaining}초** 후 재시도 "
                            f"(시도 {attempt}/{max_retries})"
                        )
                        time.sleep(1)
                else:
                    time.sleep(wait_seconds)
                continue

            if "401" in error_str or "invalid_api_key" in error_str.lower() or "unauthorized" in error_str.lower():
                return (
                    f"❌ **API Key 오류 (401)**\n\n"
                    f"API Key가 유효하지 않습니다.\n\n"
                    f"**해결 방법:**\n"
                    f"1. {key_url} 에서 API Key가 올바른지 확인\n"
                    f"2. API Key를 새로 발급받아 다시 입력{prefix_hint}\n\n"
                    f"**에러 상세:** {error_str}"
                )

            if "413" in error_str or "context_length" in error_str.lower() or "too large" in error_str.lower():
                return (
                    f"❌ **입력 데이터가 너무 큽니다**\n\n"
                    f"업로드한 파일의 텍스트 양이 모델의 컨텍스트 한도를 초과했습니다.\n\n"
                    f"**해결 방법:**\n"
                    f"1. 업로드 파일 수를 줄여보세요\n"
                    f"2. 핵심 자료만 선별해서 업로드하세요\n"
                    f"3. 매우 큰 파일이 있다면 핵심 내용만 추출한 요약본을 사용하세요\n\n"
                    f"**에러 상세:** {error_str}"
                )

            if any(code in error_str for code in ["500", "502", "503"]) and attempt < max_retries:
                wait_seconds = 5 * attempt
                if status_callback:
                    status_callback(f"⚠️ 서버 에러 — {wait_seconds}초 후 재시도...")
                time.sleep(wait_seconds)
                continue

            return (
                f"❌ **API 호출 오류**\n\n"
                f"**에러 내용:** {error_str}\n\n"
                f"**해결 방법:**\n"
                f"1. API Key가 올바른지 확인{prefix_hint}\n"
                f"2. 인터넷 연결 상태를 확인\n"
                f"3. {key_url} 에서 계정 상태 확인\n"
                f"4. 다른 AI 서비스로 전환해보세요 (사이드바에서 변경 가능)\n\n"
                f"**스택 트레이스:**\n```\n{traceback.format_exc()}\n```"
            )

    return (
        f"❌ **{max_retries}회 재시도 후에도 실패했습니다**\n\n"
        f"**해결 방법:**\n"
        f"1. **사이드바에서 다른 AI 서비스로 전환**해보세요\n"
        f"2. 30초 기다린 후 다시 시도하세요\n"
        f"3. 업로드 파일 수를 줄여보세요\n"
        f"4. {provider['key_url']} 에서 사용량을 확인하세요\n\n"
        f"**마지막 에러:** {str(last_error)}"
    )


def generate_report_with_ai(
    api_key: str,
    model: str,
    documents: dict[str, str],
    sample_reports: list[str],
    company_name: str,
    additional_context: str,
    provider_name: str = "Groq",
    status_callback=None,
) -> str:
    """선택된 AI 서비스로 투자심사보고서 생성 (재시도 포함)"""
    system_prompt = build_system_prompt(sample_reports)
    user_prompt = build_user_prompt(documents, company_name, additional_context)

    return call_ai_with_retry(
        api_key=api_key,
        model=model,
        system_instruction=system_prompt,
        prompt=user_prompt,
        provider_name=provider_name,
        max_retries=3,
        status_callback=status_callback,
    )


# ══════════════════════════════════════════════════════════════
# 세션 상태 초기화
# ══════════════════════════════════════════════════════════════
if "generated_report" not in st.session_state:
    st.session_state.generated_report = None
if "parsed_documents" not in st.session_state:
    st.session_state.parsed_documents = {}
if "parsed_samples" not in st.session_state:
    st.session_state.parsed_samples = []
if "generation_in_progress" not in st.session_state:
    st.session_state.generation_in_progress = False


# ══════════════════════════════════════════════════════════════
# 사이드바 - 설정
# ══════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("### ⚙️ 설정")

    # AI 서비스 선택
    provider_choice = st.selectbox(
        "🤖 AI 서비스 선택",
        options=list(AI_PROVIDERS.keys()),
        index=0,
        help="한도 초과 시 다른 서비스로 전환하세요. 모두 무료입니다.",
    )
    current_provider = AI_PROVIDERS[provider_choice]

    st.markdown(
        f'<a href="{current_provider["key_url"]}" target="_blank" '
        f'style="color:#60a5fa; font-size:0.85rem;">🔑 무료 {provider_choice} API Key 발급받기 →</a>',
        unsafe_allow_html=True,
    )

    # API 키 입력
    key_placeholder = current_provider["key_prefix"] + "..." if current_provider["key_prefix"] else "API Key 입력..."
    api_key = st.text_input(
        current_provider["key_label"],
        type="password",
        placeholder=key_placeholder,
        help=f"{provider_choice}에서 무료 API 키를 발급받으세요: {current_provider['key_url']}",
    )

    st.markdown("")

    # 모델 선택
    model_choice = st.selectbox(
        "AI 모델 선택",
        options=current_provider["models"],
        index=0,
        help="첫 번째 모델이 가장 고품질입니다.",
    )

    st.caption(f"📊 {current_provider['model_info'].get(model_choice, '')}")

    # 다른 서비스 안내
    st.markdown("")
    st.info("💡 **한도 초과 시** 위 'AI 서비스 선택'에서 다른 서비스로 전환하세요!")

    st.markdown("---")

    # 파서 상태 표시
    st.markdown("### 📦 라이브러리 상태")
    parser_status = {
        "PDF (pdfplumber)": _PARSERS_AVAILABLE["pdf"],
        "Word (python-docx)": _PARSERS_AVAILABLE["docx"],
        "PPT (python-pptx)": _PARSERS_AVAILABLE["pptx"],
        "Excel (openpyxl)": _PARSERS_AVAILABLE["xlsx"],
        "AI Client (openai)": _AI_CLIENT_AVAILABLE,
    }
    for name, available in parser_status.items():
        icon = "✅" if available else "❌"
        st.markdown(f"{icon} {name}")

    if not all(parser_status.values()):
        st.markdown("---")
        st.markdown(
            "**미설치 패키지 설치:**\n```bash\npip install openai pdfplumber python-docx python-pptx openpyxl\n```"
        )

    st.markdown("---")
    st.markdown("### 📌 지원 파일 형식")
    st.markdown("""
    - **PDF** (.pdf)
    - **Word** (.docx)
    - **PowerPoint** (.pptx)
    - **Excel** (.xlsx)
    - **텍스트** (.txt, .csv, .md)
    """)


# ══════════════════════════════════════════════════════════════
# 히어로 배너
# ══════════════════════════════════════════════════════════════
st.markdown("""
<div class="hero-banner">
    <div class="hero-title">📋 AI 투자심사보고서 자동생성기</div>
    <div class="hero-subtitle">
        IR자료, 텀싯, 주주명부, 재무제표를 업로드하면 AI가 전문적인 투자심사보고서를 작성합니다
    </div>
</div>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════
# 메인 탭
# ══════════════════════════════════════════════════════════════
tab_upload, tab_report = st.tabs([
    "📁 자료 업로드 & 보고서 생성",
    "📊 생성된 보고서 열람",
])


# ──────────────────────────────────────────
# 탭 1: 자료 업로드 (5개 카테고리)
# ──────────────────────────────────────────
with tab_upload:
    st.markdown('<div class="section-title">📁 투자검토 자료 업로드 — 5개 카테고리</div>', unsafe_allow_html=True)

    # 기업명 입력
    col_info1, col_info2 = st.columns([1, 2])
    with col_info1:
        company_name = st.text_input(
            "투자검토 대상 기업명",
            placeholder="예: (주)테크스타트업",
            help="투자심사보고서에 사용할 기업명을 입력하세요.",
        )
    with col_info2:
        additional_context = st.text_area(
            "추가 컨텍스트 (선택사항)",
            placeholder="예: 시리즈 A 투자 검토 중, 당사 투자금액 30억원 예정, 리드 투자자로 참여 예정 등",
            help="보고서 작성에 참고할 추가 정보를 입력하세요.",
            height=68,
        )

    st.markdown("---")

    # ── 5개 카테고리 정의 ──
    CATEGORIES = [
        {
            "key": "cat1",
            "num": "1",
            "icon": "📊",
            "title": "IR자료 및 샘플 심사보고서",
            "desc": "기업 IR자료(사업소개서, 투자제안서)와 기존에 작성된 투자심사보고서 샘플을 함께 업로드하세요.",
            "color": "#3b82f6",
            "sub_sections": [
                {
                    "sub_key": "ir",
                    "label": "IR 자료 (사업소개서 / 투자제안서)",
                    "help": "기업의 사업 소개, 시장 분석, 성장 전략 등이 포함된 IR 자료",
                },
                {
                    "sub_key": "samples",
                    "label": "샘플 투자심사보고서",
                    "help": "이전에 작성된 투자심사보고서 샘플 — AI가 구조·어투·분석방식을 학습합니다 (2~3개 권장)",
                },
            ],
        },
        {
            "key": "cat2",
            "num": "2",
            "icon": "🏢",
            "title": "회사현황 및 기술력",
            "desc": "회사 연혁, 조직도, 경영진 이력, 특허·기술 자료, 인증서, 제품 카탈로그 등",
            "color": "#8b5cf6",
            "data_key": "company_tech",
        },
        {
            "key": "cat3",
            "num": "3",
            "icon": "📋",
            "title": "Term Sheet 및 주주명부",
            "desc": "투자조건 텀싯, 주주명부, 지분구조, 정관, 주요 계약 조건, 밸류에이션 자료 등",
            "color": "#ec4899",
            "data_key": "termsheet_shareholders",
        },
        {
            "key": "cat4",
            "num": "4",
            "icon": "📈",
            "title": "시장자료",
            "desc": "산업 분석 보고서, 시장 규모·성장률 자료, 경쟁사 분석, TAM/SAM/SOM, 뉴스 클리핑 등",
            "color": "#f59e0b",
            "data_key": "market",
        },
        {
            "key": "cat5",
            "num": "5",
            "icon": "💰",
            "title": "과거 재무제표 및 추정자료 / 수주내역",
            "desc": "감사보고서, 재무제표(2~3개년), 추정 재무제표, 수주 현황, 매출 파이프라인, 사업계획서 등",
            "color": "#10b981",
            "data_key": "financials",
        },
    ]

    uploaded_files = {}   # {data_key: [files]}  — 분석 데이터
    sample_files_list = []  # 샘플 보고서 파일 목록

    for cat in CATEGORIES:
        # 카테고리 헤더 카드
        st.markdown(
            f'<div class="upload-card" style="border-left:4px solid {cat["color"]};">'
            f'<div class="upload-card-title" style="font-size:1.2rem;">'
            f'{cat["icon"]} <span style="color:{cat["color"]};">[{cat["num"]}]</span> {cat["title"]}</div>'
            f'<div class="upload-card-desc">{cat["desc"]}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

        # 카테고리 1은 서브 섹션 2개 (IR + 샘플)
        if "sub_sections" in cat:
            sub_col1, sub_col2 = st.columns(2)
            for idx_sub, sub in enumerate(cat["sub_sections"]):
                col = sub_col1 if idx_sub == 0 else sub_col2
                with col:
                    st.markdown(f"**{sub['label']}**")
                    files = st.file_uploader(
                        sub["label"],
                        type=["pdf", "docx", "pptx", "xlsx", "xls", "txt", "csv", "md"],
                        accept_multiple_files=True,
                        key=f'upload_{cat["key"]}_{sub["sub_key"]}',
                        help=sub["help"],
                        label_visibility="collapsed",
                    )
                    if files:
                        if sub["sub_key"] == "samples":
                            sample_files_list = files
                        else:
                            uploaded_files["ir"] = files
        else:
            # 일반 카테고리 — 단일 업로더
            files = st.file_uploader(
                cat["title"],
                type=["pdf", "docx", "pptx", "xlsx", "xls", "txt", "csv", "md"],
                accept_multiple_files=True,
                key=f'upload_{cat["key"]}',
                help=cat["desc"],
                label_visibility="collapsed",
            )
            if files:
                uploaded_files[cat["data_key"]] = files

        st.markdown("")  # 간격

    # ── 파일 파싱 버튼 ──
    st.markdown("---")

    total_upload_count = sum(len(f) for f in uploaded_files.values()) + len(sample_files_list)
    st.markdown(
        f'<div style="text-align:center; color:#94a3b8; margin-bottom:0.5rem;">'
        f'총 <strong style="color:#60a5fa;">{total_upload_count}</strong>개 파일이 업로드되었습니다.</div>',
        unsafe_allow_html=True,
    )

    if st.button("📄 전체 자료 파싱하기", type="primary", use_container_width=True):
        if total_upload_count == 0:
            st.warning("업로드된 파일이 없습니다. 하나 이상의 파일을 업로드해주세요.")
        else:
            parsed = {}
            parsed_samples = []
            all_files_flat = []
            for doc_type, files in uploaded_files.items():
                for f in files:
                    all_files_flat.append((doc_type, f))
            for f in sample_files_list:
                all_files_flat.append(("__sample__", f))

            total_files = len(all_files_flat)
            progress_bar = st.progress(0)
            status_text = st.empty()

            for file_idx, (doc_type, f) in enumerate(all_files_flat):
                status_text.markdown(f"**파싱 중:** {f.name} ({file_idx+1}/{total_files})")
                progress_bar.progress((file_idx + 1) / total_files)
                text = parse_file(f)
                if text.strip():
                    if doc_type == "__sample__":
                        parsed_samples.append(text)
                    else:
                        if doc_type not in parsed:
                            parsed[doc_type] = []
                        parsed[doc_type].append(f"### 파일: {f.name}\n\n{text}")

            # 카테고리별 텍스트 합치기
            for key in list(parsed.keys()):
                parsed[key] = "\n\n---\n\n".join(parsed[key])

            st.session_state.parsed_documents = parsed
            st.session_state.parsed_samples = parsed_samples
            progress_bar.progress(1.0)

            doc_count = sum(len(files) for files in uploaded_files.values())
            sample_count = len(parsed_samples)
            msg = f"✅ **파싱 완료!** 기초자료 {doc_count}개 파일"
            if sample_count > 0:
                msg += f" + 샘플 보고서 {sample_count}개"
            msg += " 파싱 완료"
            status_text.markdown(msg)
            time.sleep(1.5)
            status_text.empty()
            progress_bar.empty()

    # ── 파싱된 문서 미리보기 ──
    if st.session_state.parsed_documents or st.session_state.parsed_samples:
        st.markdown("---")
        st.markdown('<div class="section-title">📖 파싱 결과 요약</div>', unsafe_allow_html=True)

        doc_type_labels = {
            "ir": "① IR 자료",
            "company_tech": "② 회사현황·기술력",
            "termsheet_shareholders": "③ 텀싯·주주명부",
            "market": "④ 시장자료",
            "financials": "⑤ 재무·수주",
        }

        # 요약 메트릭
        metric_items = []
        for doc_type, content in st.session_state.parsed_documents.items():
            metric_items.append((doc_type_labels.get(doc_type, doc_type), len(content)))
        if st.session_state.parsed_samples:
            total_sample_chars = sum(len(s) for s in st.session_state.parsed_samples)
            metric_items.append((f"샘플보고서 ({len(st.session_state.parsed_samples)}건)", total_sample_chars))

        if metric_items:
            cols = st.columns(len(metric_items))
            for col_item, (label, char_count) in zip(cols, metric_items):
                with col_item:
                    st.markdown(
                        f'<div class="metric-card">'
                        f'<div class="metric-label">{label}</div>'
                        f'<div class="metric-value">{char_count:,}자</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

        # 내용 미리보기 — 기초자료
        for doc_type, content in st.session_state.parsed_documents.items():
            label = doc_type_labels.get(doc_type, doc_type)
            with st.expander(f"📄 {label} (미리보기)", expanded=False):
                st.text_area(
                    f"{label} 내용",
                    value=content[:5000] + ("..." if len(content) > 5000 else ""),
                    height=300,
                    disabled=True,
                    label_visibility="collapsed",
                )

        # 내용 미리보기 — 샘플 보고서
        for idx, sample in enumerate(st.session_state.parsed_samples):
            with st.expander(f"📝 샘플 보고서 #{idx+1} ({len(sample):,}자)", expanded=False):
                st.text_area(
                    f"샘플 {idx+1}",
                    value=sample[:5000] + ("..." if len(sample) > 5000 else ""),
                    height=300,
                    disabled=True,
                    label_visibility="collapsed",
                )

        # ══════════════════════════════════════════════════════════
        # 파싱 결과 바로 아래: 투자심사보고서 생성 영역
        # ══════════════════════════════════════════════════════════
        st.markdown("---")
        st.markdown('<div class="section-title">🚀 투자심사보고서 생성</div>', unsafe_allow_html=True)

        # 필수 조건 체크
        api_ready = bool(api_key and api_key.strip())
        company_ready = bool(company_name and company_name.strip())
        docs_ready = bool(st.session_state.parsed_documents)

        if not api_ready:
            st.warning(f"⚠️ 사이드바에서 **{provider_choice} API Key**를 먼저 입력해주세요.")
        if not company_ready:
            st.warning("⚠️ 위에서 **투자검토 대상 기업명**을 입력해주세요.")

        # 생성 옵션
        col_opt1, col_opt2 = st.columns(2)
        with col_opt1:
            report_focus = st.multiselect(
                "보고서 중점 분석 영역",
                options=[
                    "사업모델 분석",
                    "시장 분석",
                    "기술 경쟁력",
                    "재무 분석",
                    "밸류에이션",
                    "리스크 분석",
                    "EXIT 전략",
                ],
                default=["사업모델 분석", "재무 분석", "밸류에이션", "리스크 분석"],
                help="AI가 특히 심층적으로 분석할 영역을 선택하세요.",
            )
        with col_opt2:
            report_tone = st.selectbox(
                "보고서 어조",
                options=["전문적/공식적", "간결/요약형", "상세/분석적"],
                index=0,
                help="보고서의 전반적인 어조와 상세 수준을 선택하세요.",
            )

        # 생성 버튼
        can_generate = api_ready and company_ready and docs_ready
        st.markdown("")

        if st.button(
            "🚀 투자심사보고서 생성 시작",
            type="primary",
            use_container_width=True,
            disabled=not can_generate,
            key="btn_generate_main",
        ):
            focus_context = f"\n보고서 중점 분석 영역: {', '.join(report_focus)}" if report_focus else ""
            tone_context = f"\n보고서 어조: {report_tone}"
            full_context = (additional_context or "") + focus_context + tone_context

            status_placeholder = st.empty()
            status_placeholder.info(f"🤖 {provider_choice} AI가 투자심사보고서를 작성하고 있습니다... (30초~2분 소요)")

            def update_status(msg):
                status_placeholder.warning(msg)

            report = generate_report_with_ai(
                api_key=api_key,
                model=model_choice,
                documents=st.session_state.parsed_documents,
                sample_reports=st.session_state.parsed_samples,
                company_name=company_name,
                additional_context=full_context,
                provider_name=provider_choice,
                status_callback=update_status,
            )
            st.session_state.generated_report = report

            if report and not report.startswith("❌"):
                status_placeholder.empty()
                st.success("✅ 투자심사보고서가 성공적으로 생성되었습니다! 아래에서 확인하세요.")
                st.balloons()
            else:
                status_placeholder.empty()
                st.error(report)

        # 생성된 보고서 바로 아래 미리보기
        if st.session_state.generated_report and not st.session_state.generated_report.startswith("❌"):
            st.markdown("---")
            st.markdown('<div class="section-title">📊 생성된 투자심사보고서</div>', unsafe_allow_html=True)
            st.markdown(
                '<div class="report-section">',
                unsafe_allow_html=True,
            )
            st.markdown(st.session_state.generated_report)
            st.markdown("</div>", unsafe_allow_html=True)

            st.info("💡 '생성된 보고서 열람' 탭에서 다운로드, 편집, 보완 요청이 가능합니다.")


# ──────────────────────────────────────────
# 탭 2: 생성된 보고서 열람/편집/다운로드
# ──────────────────────────────────────────
with tab_report:
    st.markdown('<div class="section-title">📊 생성된 투자심사보고서</div>', unsafe_allow_html=True)

    if st.session_state.generated_report:
        report_content = st.session_state.generated_report

        # 상단 액션 버튼
        report_bytes = report_content.encode("utf-8")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = re.sub(r'[^\w가-힣]', '_', company_name) if company_name else "company"

        col_action1, col_action2, col_action3, col_action4, col_action5 = st.columns(5)

        with col_action1:
            # Word(.docx) 다운로드
            docx_bytes = markdown_to_docx(report_content, title=f"투자심사보고서 - {company_name}")
            if docx_bytes:
                st.download_button(
                    label="📥 Word(.docx)",
                    data=docx_bytes,
                    file_name=f"투자심사보고서_{safe_name}_{timestamp}.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    use_container_width=True,
                )
            else:
                st.button("📥 Word 미지원", disabled=True, use_container_width=True)

        with col_action2:
            # PPT(.pptx) 다운로드
            pptx_bytes = markdown_to_pptx(report_content, title=f"투자심사보고서 - {company_name}")
            if pptx_bytes:
                st.download_button(
                    label="📥 PPT(.pptx)",
                    data=pptx_bytes,
                    file_name=f"투자심사보고서_{safe_name}_{timestamp}.pptx",
                    mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
                    use_container_width=True,
                )
            else:
                st.button("📥 PPT 미지원", disabled=True, use_container_width=True)

        with col_action3:
            st.download_button(
                label="📥 마크다운(.md)",
                data=report_bytes,
                file_name=f"투자심사보고서_{safe_name}_{timestamp}.md",
                mime="text/markdown",
                use_container_width=True,
            )

        with col_action4:
            st.download_button(
                label="📥 텍스트(.txt)",
                data=report_bytes,
                file_name=f"투자심사보고서_{safe_name}_{timestamp}.txt",
                mime="text/plain",
                use_container_width=True,
            )

        with col_action5:
            html_content = f"""<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <title>투자심사보고서 - {company_name}</title>
    <style>
        body {{ font-family: 'Noto Sans KR', sans-serif; max-width: 900px; margin: 0 auto; padding: 40px 20px; line-height: 1.8; color: #1a1a1a; }}
        h1 {{ color: #1e40af; border-bottom: 3px solid #1e40af; padding-bottom: 10px; }}
        h2 {{ color: #1e3a5f; margin-top: 2rem; border-left: 4px solid #3b82f6; padding-left: 12px; }}
        h3 {{ color: #374151; }}
        table {{ border-collapse: collapse; width: 100%; margin: 1rem 0; }}
        th, td {{ border: 1px solid #d1d5db; padding: 8px 12px; text-align: left; }}
        th {{ background: #f3f4f6; font-weight: 600; }}
        code {{ background: #f3f4f6; padding: 2px 6px; border-radius: 4px; }}
        blockquote {{ border-left: 4px solid #3b82f6; margin: 1rem 0; padding: 0.5rem 1rem; background: #eff6ff; }}
    </style>
</head>
<body>
<pre style="white-space: pre-wrap; font-family: 'Noto Sans KR', sans-serif;">{report_content}</pre>
</body>
</html>"""
            st.download_button(
                label="📥 HTML",
                data=html_content.encode("utf-8"),
                file_name=f"투자심사보고서_{safe_name}_{timestamp}.html",
                mime="text/html",
                use_container_width=True,
            )

        st.markdown("---")

        # 보고서 내용 표시
        st.markdown(
            '<div class="report-section">',
            unsafe_allow_html=True,
        )
        st.markdown(report_content)
        st.markdown("</div>", unsafe_allow_html=True)

        # 보고서 편집
        st.markdown("---")
        st.markdown("### ✏️ 보고서 편집")
        edited_report = st.text_area(
            "보고서 내용을 직접 수정할 수 있습니다",
            value=report_content,
            height=600,
            label_visibility="collapsed",
        )
        if edited_report != report_content:
            if st.button("💾 수정사항 저장", type="primary"):
                st.session_state.generated_report = edited_report
                st.success("✅ 수정사항이 저장되었습니다.")
                st.rerun()

        # 보고서 재생성
        st.markdown("---")
        st.markdown("### 🔄 보고서 보완 요청")
        supplement_request = st.text_area(
            "보완 요청 사항",
            placeholder="예: 밸류에이션 분석을 더 상세하게 작성해주세요. DCF 방식과 유사기업 비교법을 모두 적용해주세요.",
            height=100,
        )

        if st.button("🔄 보완된 보고서 재생성", use_container_width=True):
            if not supplement_request:
                st.warning("보완 요청 사항을 입력해주세요.")
            elif not api_key:
                st.warning(f"사이드바에서 {provider_choice} API Key를 입력해주세요.")
            else:
                supp_status = st.empty()
                supp_status.info(f"🤖 {provider_choice} AI가 보고서를 보완하고 있습니다...")

                def supp_update(msg):
                    supp_status.warning(msg)

                result = call_ai_with_retry(
                    api_key=api_key,
                    model=model_choice,
                    system_instruction="당신은 벤처캐피탈 수석 투자심사역입니다. 기존 투자심사보고서를 보완/수정해주세요. 마크다운 형식으로 작성하세요.",
                    prompt=f"## 기존 투자심사보고서\n\n{report_content}\n\n---\n\n## 보완 요청\n\n{supplement_request}\n\n위 보완 요청사항을 반영하여 전체 투자심사보고서를 다시 작성해주세요.",
                    provider_name=provider_choice,
                    max_retries=3,
                    status_callback=supp_update,
                )

                if result and not result.startswith("❌"):
                    st.session_state.generated_report = result
                    supp_status.empty()
                    st.success("✅ 보완된 보고서가 생성되었습니다!")
                    st.rerun()
                else:
                    supp_status.empty()
                    st.error(result)
    else:
        # 미생성 상태
        st.markdown("""
        <div class="upload-card" style="text-align:center; padding:3rem;">
            <div style="font-size:4rem; margin-bottom:1rem;">📋</div>
            <div class="upload-card-title" style="font-size:1.3rem;">아직 생성된 보고서가 없습니다</div>
            <div class="upload-card-desc" style="font-size:1rem; margin-top:0.5rem;">
                1. '자료 업로드' 탭에서 5개 카테고리별로 기초자료를 업로드하세요<br>
                2. 카테고리 ①에서 기존 투자심사보고서 샘플도 함께 업로드하세요 (권장)<br>
                3. '보고서 생성' 탭에서 생성 버튼을 클릭하세요
            </div>
        </div>
        """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# 푸터
# ══════════════════════════════════════════════════════════════
st.markdown("---")
st.markdown(
    """
    <div style="text-align:center; color:#64748b; font-size:0.8rem; padding:1rem 0;">
        AI 투자심사보고서 자동생성기 v1.0 | 
        본 보고서는 AI가 자동 생성한 것으로, 최종 투자 의사결정 전 반드시 전문가 검토가 필요합니다.
    </div>
    """,
    unsafe_allow_html=True,
)

# -*- coding: utf-8 -*-
"""구구단 앱 - 9단부터 내림차순"""

import streamlit as st

# 페이지 설정
st.set_page_config(
    page_title="구구단 (9단부터)",
    page_icon="🔢",
    layout="wide",
)

# 커스텀 스타일
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;600;700&display=swap');
    
    .stApp { 
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    }
    
    h1, h2, h3, p, span, label, div { 
        font-family: 'Noto Sans KR', sans-serif !important; 
    }
    
    .main-title {
        text-align: center;
        font-size: 3rem !important;
        font-weight: 700 !important;
        color: white !important;
        margin-bottom: 2rem !important;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
    }
    
    .dan-card {
        background: rgba(255, 255, 255, 0.95);
        border-radius: 20px;
        padding: 1.5rem;
        margin: 0.5rem;
        box-shadow: 0 10px 40px rgba(0,0,0,0.2);
        transition: transform 0.3s ease;
    }
    
    .dan-card:hover {
        transform: translateY(-5px);
    }
    
    .dan-title {
        font-size: 2rem !important;
        font-weight: 700 !important;
        color: #764ba2 !important;
        text-align: center;
        margin-bottom: 1rem !important;
        border-bottom: 3px solid #667eea;
        padding-bottom: 0.5rem;
    }
    
    .multiplication {
        font-size: 1.1rem !important;
        color: #333 !important;
        padding: 0.3rem 0;
        text-align: center;
    }
    
    .multiplication:nth-child(even) {
        background: rgba(102, 126, 234, 0.1);
        border-radius: 5px;
    }
    
    .result {
        font-weight: 700 !important;
        color: #667eea !important;
    }
</style>
""", unsafe_allow_html=True)


def main():
    st.markdown('<h1 class="main-title">🔢 구구단 (9단부터 1단까지)</h1>', unsafe_allow_html=True)
    
    # 선택 옵션
    col_opt1, col_opt2, col_opt3 = st.columns([1, 2, 1])
    with col_opt2:
        view_mode = st.radio(
            "보기 방식 선택",
            ["전체 보기", "특정 단 선택"],
            horizontal=True,
        )
    
    if view_mode == "특정 단 선택":
        col_sel1, col_sel2, col_sel3 = st.columns([1, 2, 1])
        with col_sel2:
            selected_dan = st.selectbox(
                "구구단 선택",
                options=list(range(9, 0, -1)),
                format_func=lambda x: f"{x}단"
            )
        
        st.markdown("---")
        
        # 선택한 단만 표시
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            display_dan(selected_dan)
    
    else:
        st.markdown("---")
        
        # 9단부터 1단까지 3열로 표시
        for row_start in range(9, 0, -3):
            cols = st.columns(3)
            for i, col in enumerate(cols):
                dan = row_start - i
                if dan >= 1:
                    with col:
                        display_dan(dan)


def display_dan(dan: int):
    """특정 단을 카드 형태로 표시"""
    html_content = f'<div class="dan-card"><div class="dan-title">{dan}단</div>'
    
    for i in range(1, 10):
        result = dan * i
        html_content += f'<div class="multiplication">{dan} × {i} = <span class="result">{result}</span></div>'
    
    html_content += '</div>'
    st.markdown(html_content, unsafe_allow_html=True)


if __name__ == "__main__":
    main()

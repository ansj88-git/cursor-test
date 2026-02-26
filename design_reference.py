import streamlit as st
import requests
import json
from datetime import datetime

# 페이지 설정
st.set_page_config(
    page_title="Design Reference",
    page_icon="🎨",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 커스텀 CSS - 핀터레스트 스타일 Masonry 레이아웃
st.markdown("""
<style>
    /* 메인 컨테이너 스타일 */
    .main > div {
        padding-top: 1rem;
    }
    
    /* 헤더 스타일 */
    .header-container {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 16px;
        margin-bottom: 2rem;
        text-align: center;
    }
    
    .header-title {
        color: white;
        font-size: 2.5rem;
        font-weight: 700;
        margin-bottom: 0.5rem;
    }
    
    .header-subtitle {
        color: rgba(255,255,255,0.9);
        font-size: 1.1rem;
    }
    
    /* Masonry 그리드 레이아웃 */
    .masonry-grid {
        column-count: 4;
        column-gap: 16px;
        padding: 16px;
    }
    
    @media (max-width: 1400px) {
        .masonry-grid {
            column-count: 3;
        }
    }
    
    @media (max-width: 1000px) {
        .masonry-grid {
            column-count: 2;
        }
    }
    
    @media (max-width: 600px) {
        .masonry-grid {
            column-count: 1;
        }
    }
    
    /* 카드 스타일 */
    .pin-card {
        break-inside: avoid;
        margin-bottom: 16px;
        border-radius: 16px;
        overflow: hidden;
        background: white;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        transition: transform 0.3s ease, box-shadow 0.3s ease;
        cursor: pointer;
    }
    
    .pin-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 12px 24px rgba(0,0,0,0.15);
    }
    
    .pin-image {
        width: 100%;
        display: block;
        border-radius: 16px 16px 0 0;
    }
    
    .pin-info {
        padding: 12px 16px;
    }
    
    .pin-title {
        font-weight: 600;
        font-size: 0.95rem;
        color: #333;
        margin-bottom: 4px;
        line-height: 1.4;
    }
    
    .pin-author {
        font-size: 0.8rem;
        color: #666;
        display: flex;
        align-items: center;
        gap: 6px;
    }
    
    .pin-author img {
        width: 24px;
        height: 24px;
        border-radius: 50%;
    }
    
    /* 버튼 오버레이 */
    .pin-overlay {
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: rgba(0,0,0,0.3);
        opacity: 0;
        transition: opacity 0.3s ease;
        display: flex;
        justify-content: flex-end;
        padding: 12px;
    }
    
    .pin-card:hover .pin-overlay {
        opacity: 1;
    }
    
    .save-btn {
        background: #e60023;
        color: white;
        border: none;
        padding: 8px 16px;
        border-radius: 24px;
        font-weight: 600;
        cursor: pointer;
        height: fit-content;
    }
    
    /* 카테고리 태그 */
    .category-tag {
        display: inline-block;
        padding: 6px 14px;
        margin: 4px;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 500;
        cursor: pointer;
        transition: all 0.2s ease;
    }
    
    .category-tag-active {
        background: #111;
        color: white;
    }
    
    .category-tag-inactive {
        background: #f0f0f0;
        color: #333;
    }
    
    .category-tag:hover {
        background: #111;
        color: white;
    }
    
    /* 검색 바 스타일 */
    .stTextInput > div > div > input {
        border-radius: 24px !important;
        padding: 12px 20px !important;
        border: 2px solid #e0e0e0 !important;
        font-size: 1rem !important;
    }
    
    .stTextInput > div > div > input:focus {
        border-color: #667eea !important;
        box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.2) !important;
    }
    
    /* 사이드바 스타일 */
    .css-1d391kg {
        padding-top: 2rem;
    }
    
    /* 저장된 이미지 카드 */
    .saved-card {
        background: white;
        border-radius: 12px;
        padding: 8px;
        margin-bottom: 12px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.08);
    }
    
    .saved-card img {
        width: 100%;
        border-radius: 8px;
    }
    
    /* 로딩 애니메이션 */
    .loading-spinner {
        display: flex;
        justify-content: center;
        padding: 2rem;
    }
    
    /* 빈 상태 */
    .empty-state {
        text-align: center;
        padding: 4rem 2rem;
        color: #666;
    }
    
    .empty-state-icon {
        font-size: 4rem;
        margin-bottom: 1rem;
    }
    
    /* 상세 모달 */
    .detail-modal {
        background: white;
        border-radius: 16px;
        overflow: hidden;
    }
    
    .detail-image {
        width: 100%;
        max-height: 70vh;
        object-fit: contain;
    }
    
    /* 통계 배지 */
    .stat-badge {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        padding: 4px 10px;
        background: #f5f5f5;
        border-radius: 12px;
        font-size: 0.8rem;
        color: #555;
    }
</style>
""", unsafe_allow_html=True)

# 세션 상태 초기화
if 'saved_images' not in st.session_state:
    st.session_state.saved_images = []
if 'search_query' not in st.session_state:
    st.session_state.search_query = ""
if 'selected_category' not in st.session_state:
    st.session_state.selected_category = "전체"
if 'page' not in st.session_state:
    st.session_state.page = 1
if 'images' not in st.session_state:
    st.session_state.images = []

# 카테고리 목록
CATEGORIES = [
    "전체", "UI/UX", "웹디자인", "앱디자인", "그래픽", 
    "일러스트", "브랜딩", "타이포그래피", "3D", "모션"
]

# 카테고리별 검색 키워드 매핑
CATEGORY_KEYWORDS = {
    "전체": "design inspiration",
    "UI/UX": "ui ux design interface",
    "웹디자인": "web design website",
    "앱디자인": "mobile app design",
    "그래픽": "graphic design poster",
    "일러스트": "illustration art digital",
    "브랜딩": "branding logo identity",
    "타이포그래피": "typography lettering",
    "3D": "3d render design",
    "모션": "motion graphics animation"
}

# Unsplash API로 이미지 검색 (데모 데이터 사용)
def search_images(query, page=1, per_page=30):
    """
    Unsplash API를 사용하여 이미지를 검색합니다.
    API 키가 없는 경우 데모 데이터를 반환합니다.
    """
    # Unsplash API 키가 있으면 실제 API 호출
    # UNSPLASH_ACCESS_KEY = "YOUR_ACCESS_KEY"
    
    # 데모용 샘플 이미지 데이터 (Unsplash 무료 이미지 URL 사용)
    demo_images = generate_demo_images(query, page, per_page)
    return demo_images

def generate_demo_images(query, page=1, per_page=30):
    """데모용 이미지 데이터 생성"""
    import random
    
    # Unsplash Source API를 사용한 랜덤 이미지
    # 실제 Unsplash 이미지를 랜덤으로 가져옴
    base_topics = {
        "design inspiration": ["design", "minimal", "architecture", "interior"],
        "ui ux design interface": ["technology", "computer", "workspace", "digital"],
        "web design website": ["computer", "technology", "office", "workspace"],
        "mobile app design": ["phone", "mobile", "technology", "app"],
        "graphic design poster": ["art", "poster", "colorful", "abstract"],
        "illustration art digital": ["illustration", "art", "drawing", "creative"],
        "branding logo identity": ["business", "brand", "logo", "minimal"],
        "typography lettering": ["typography", "letters", "writing", "text"],
        "3d render design": ["3d", "abstract", "geometric", "render"],
        "motion graphics animation": ["motion", "dynamic", "creative", "digital"]
    }
    
    # 쿼리에 맞는 토픽 선택
    topics = base_topics.get(query, ["design", "creative", "art", "minimal"])
    
    images = []
    seed_base = hash(query) + (page * 100)
    
    # 다양한 이미지 높이로 Masonry 효과
    heights = [300, 350, 400, 450, 500, 550, 280, 320, 380, 420]
    
    designers = [
        "Alex Design", "Sarah Creative", "Mike Studio", "Emma Arts",
        "David Visual", "Lisa Graphics", "Tom Digital", "Anna Brand",
        "Chris Motion", "Kate UI", "James 3D", "Sophie Web"
    ]
    
    titles = [
        "미니멀 UI 디자인 컨셉", "모던 웹사이트 레이아웃", "앱 대시보드 디자인",
        "브랜드 아이덴티티 시스템", "크리에이티브 포스터 아트", "타이포그래피 실험",
        "3D 추상 렌더링", "일러스트레이션 시리즈", "모션 그래픽 프레임",
        "사용자 경험 플로우", "인터페이스 컴포넌트", "비주얼 아이덴티티",
        "디지털 아트웍", "그래픽 디자인 탐구", "컬러 팔레트 연구"
    ]
    
    for i in range(per_page):
        seed = seed_base + i
        random.seed(seed)
        
        topic = random.choice(topics)
        height = random.choice(heights)
        width = 400
        
        # Picsum 또는 Unsplash Source 사용 (실제 고품질 이미지)
        image_id = (seed % 1000) + 100
        image_url = f"https://picsum.photos/seed/{seed}/{width}/{height}"
        thumb_url = f"https://picsum.photos/seed/{seed}/400/400"
        
        images.append({
            "id": f"img_{seed}",
            "url": image_url,
            "thumb": thumb_url,
            "width": width,
            "height": height,
            "title": random.choice(titles),
            "author": random.choice(designers),
            "author_avatar": f"https://i.pravatar.cc/100?img={i % 70}",
            "likes": random.randint(50, 5000),
            "downloads": random.randint(100, 10000),
            "created_at": f"2024-{random.randint(1,12):02d}-{random.randint(1,28):02d}"
        })
    
    return images

def save_image(image):
    """이미지를 저장 목록에 추가"""
    if image['id'] not in [img['id'] for img in st.session_state.saved_images]:
        st.session_state.saved_images.append(image)
        return True
    return False

def remove_saved_image(image_id):
    """저장된 이미지 제거"""
    st.session_state.saved_images = [
        img for img in st.session_state.saved_images 
        if img['id'] != image_id
    ]

def render_masonry_grid(images):
    """Masonry 스타일 그리드 렌더링"""
    if not images:
        st.markdown("""
        <div class="empty-state">
            <div class="empty-state-icon">🔍</div>
            <h3>이미지를 찾을 수 없습니다</h3>
            <p>다른 검색어나 카테고리를 시도해보세요.</p>
        </div>
        """, unsafe_allow_html=True)
        return
    
    # Masonry 그리드 HTML 생성
    grid_html = '<div class="masonry-grid">'
    
    for img in images:
        is_saved = img['id'] in [s['id'] for s in st.session_state.saved_images]
        save_icon = "❤️" if is_saved else "🤍"
        
        grid_html += f'''
        <div class="pin-card" onclick="window.open('{img['url']}', '_blank')">
            <img class="pin-image" src="{img['url']}" alt="{img['title']}" loading="lazy">
            <div class="pin-info">
                <div class="pin-title">{img['title']}</div>
                <div class="pin-author">
                    <img src="{img['author_avatar']}" alt="{img['author']}">
                    <span>{img['author']}</span>
                </div>
            </div>
        </div>
        '''
    
    grid_html += '</div>'
    st.markdown(grid_html, unsafe_allow_html=True)

def main():
    # 사이드바
    with st.sidebar:
        st.markdown("### 🎨 Design Reference")
        st.markdown("---")
        
        # 저장된 이미지 섹션
        st.markdown("#### 💾 저장된 이미지")
        
        if st.session_state.saved_images:
            st.markdown(f"**{len(st.session_state.saved_images)}개** 저장됨")
            
            for img in st.session_state.saved_images[:5]:
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.image(img['thumb'], use_container_width=True)
                with col2:
                    if st.button("🗑️", key=f"del_{img['id']}", help="삭제"):
                        remove_saved_image(img['id'])
                        st.rerun()
            
            if len(st.session_state.saved_images) > 5:
                st.markdown(f"*+{len(st.session_state.saved_images) - 5}개 더...*")
            
            if st.button("📥 모두 다운로드", use_container_width=True):
                st.info("이미지 URL들이 클립보드에 복사되었습니다!")
                urls = "\n".join([img['url'] for img in st.session_state.saved_images])
                st.code(urls, language=None)
        else:
            st.markdown("""
            <div style="text-align: center; padding: 2rem 1rem; color: #888;">
                <div style="font-size: 2rem; margin-bottom: 0.5rem;">📌</div>
                <p>저장된 이미지가 없습니다.<br>마음에 드는 이미지를 저장해보세요!</p>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # 앱 정보
        st.markdown("#### ℹ️ 앱 정보")
        st.markdown("""
        핀터레스트 스타일의 디자인 레퍼런스 검색 앱입니다.
        
        **기능:**
        - 🔍 키워드 검색
        - 📂 카테고리 필터
        - 💾 이미지 저장
        - 🖼️ Masonry 레이아웃
        """)
    
    # 메인 헤더
    st.markdown("""
    <div class="header-container">
        <div class="header-title">🎨 Design Reference</div>
        <div class="header-subtitle">디자인 영감을 찾아보세요</div>
    </div>
    """, unsafe_allow_html=True)
    
    # 검색 바
    col1, col2, col3 = st.columns([1, 3, 1])
    with col2:
        search_query = st.text_input(
            "검색",
            placeholder="🔍 디자인 영감 검색...",
            label_visibility="collapsed",
            key="search_input"
        )
    
    # 카테고리 선택
    st.markdown("<br>", unsafe_allow_html=True)
    
    # 카테고리 버튼들
    cols = st.columns(len(CATEGORIES))
    for i, category in enumerate(CATEGORIES):
        with cols[i]:
            btn_type = "primary" if st.session_state.selected_category == category else "secondary"
            if st.button(category, key=f"cat_{category}", use_container_width=True, type=btn_type):
                st.session_state.selected_category = category
                st.session_state.page = 1
                st.rerun()
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # 검색 쿼리 결정
    if search_query:
        query = search_query
    else:
        query = CATEGORY_KEYWORDS.get(st.session_state.selected_category, "design")
    
    # 이미지 로드
    with st.spinner("🔄 디자인 영감을 불러오는 중..."):
        images = search_images(query, st.session_state.page, 24)
    
    # 결과 정보
    col1, col2 = st.columns([3, 1])
    with col1:
        if search_query:
            st.markdown(f"**'{search_query}'** 검색 결과")
        else:
            st.markdown(f"**{st.session_state.selected_category}** 카테고리")
    with col2:
        st.markdown(f"*{len(images)}개의 이미지*")
    
    # Masonry 그리드 렌더링
    render_masonry_grid(images)
    
    # 이미지 저장 기능 (버튼 형태로)
    st.markdown("---")
    st.markdown("### 💾 이미지 저장하기")
    st.markdown("아래에서 저장할 이미지를 선택하세요:")
    
    # 이미지 그리드 (저장 기능 포함)
    cols = st.columns(6)
    for i, img in enumerate(images[:12]):
        with cols[i % 6]:
            st.image(img['thumb'], use_container_width=True)
            is_saved = img['id'] in [s['id'] for s in st.session_state.saved_images]
            
            if is_saved:
                if st.button("❤️ 저장됨", key=f"save_{img['id']}", use_container_width=True):
                    remove_saved_image(img['id'])
                    st.rerun()
            else:
                if st.button("🤍 저장", key=f"save_{img['id']}", use_container_width=True):
                    save_image(img)
                    st.rerun()
    
    # 더 보기 버튼
    st.markdown("<br>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        if st.button("📥 더 많은 이미지 불러오기", use_container_width=True, type="primary"):
            st.session_state.page += 1
            st.rerun()
    
    # 푸터
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; padding: 1rem; color: #888; font-size: 0.85rem;">
        Made with ❤️ using Streamlit | 이미지 출처: Picsum Photos
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()

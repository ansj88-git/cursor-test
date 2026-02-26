"""
=============================================================================
🎬 YouTube Creator AI Agent - AI 에이전트 체험용 템플릿
=============================================================================

이 파일은 AI Agent를 처음 시도하는 분들을 위한 YouTube 콘텐츠 기획 데모입니다.
CrewAI 프레임워크를 사용하여 3개의 AI 에이전트(연구자, 크리에이터, 작가)가 협업하여
YouTube 영상 기획안, 스토리보드, 시나리오를 자동으로 작성합니다.

실행 방법: python app.py
"""

# =============================================================================
# 1️⃣ 필요한 라이브러리 임포트 및 환경 설정
# =============================================================================

# 경고 메시지 숨기기 - AI 라이브러리 사용 시 불필요한 경고 출력을 줄입니다
import os
import warnings
warnings.filterwarnings('ignore')

# dotenv: .env 파일에서 환경 변수를 로드합니다
# 프로젝트 폴더에 .env 파일을 만들고 API 키를 저장하면 됩니다
from dotenv import load_dotenv
load_dotenv()

# CrewAI: 멀티 에이전트 협업 프레임워크
# - Agent: 각자의 역할을 가진 AI 에이전트
# - Task: 에이전트에게 수행시킬 작업
# - Crew: 에이전트들을 팀으로 묶어 실행
# - Process: sequential(순차) 또는 hierarchical(계층) 실행 방식
from crewai import Agent, Task, Crew, Process
from crewai_tools import SerperDevTool, WebsiteSearchTool, ScrapeWebsiteTool
from langchain_openai import ChatOpenAI


# =============================================================================
# 2️⃣ API 키 설정 및 확인
# =============================================================================
#
# 🔑 API 키 생성 방법 (처음 사용하는 분들을 위한 상세 가이드)
#
# --- OPENAI_API_KEY (필수) ---
# OpenAI의 GPT 모델을 사용하기 위한 키입니다.
#
# 1. https://platform.openai.com 접속
# 2. 로그인 또는 회원가입
# 3. 우측 상단 프로필 → "API keys" 클릭
# 4. "Create new secret key" 버튼 클릭
# 5. 이름 입력 후 생성된 키 복사 (sk-로 시작하는 긴 문자열)
# 6. 주의: 키는 한 번만 표시되므로 반드시 안전한 곳에 저장하세요!
#
# --- SERPER_API_KEY (필수) ---
# Google 검색 API를 사용하기 위한 키입니다. 웹 검색 기능에 필요합니다.
#
# 1. https://serper.dev 접속
# 2. "Get API Key" 또는 "Sign up" 클릭
# 3. Google 계정으로 로그인
# 4. 무료 플랜: 월 2,500회 검색 제공
# 5. Dashboard에서 API Key 복사
#
# --- .env 파일 설정 (권장) ---
# 프로젝트 폴더에 .env 파일을 만들고 아래 내용을 추가하세요:
#
#   OPENAI_API_KEY=sk-your-openai-key-here
#   SERPER_API_KEY=your-serper-key-here
#
# .env 파일은 .gitignore에 추가하여 Git에 업로드되지 않도록 하세요!
# =============================================================================

serper_api_key = os.environ.get('SERPER_API_KEY')
openai_api_key = os.environ.get('OPENAI_API_KEY')

if not serper_api_key:
    print("Warning: SERPER_API_KEY not found. Please set it in your environment variables.")
    print("You can set it by running: export SERPER_API_KEY='your_api_key_here'")
    serper_api_key = input("Or enter your SERPER_API_KEY now: ")
    
if not openai_api_key:
    print("Warning: OPENAI_API_KEY not found. Please set it in your environment variables.")
    print("You can set it by running: export OPENAI_API_KEY='your_api_key_here'")
    openai_api_key = input("Or enter your OPENAI_API_KEY now: ")

# LLM (Large Language Model) 초기화
# gpt-4o-mini: 비용 효율적이면서도 성능이 좋은 모델
# temperature: 0.7 = 창의성과 일관성의 균형 (0~1, 높을수록 창의적)
llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0.7,
    api_key=openai_api_key
)


# =============================================================================
# 3️⃣ 검색 도구(Tools) 초기화
# =============================================================================
#
# AI 에이전트가 "할 수 있는 일"을 도구(Tool)로 정의합니다.
# 에이전트는 이 도구들을 사용해 웹 검색, 스크래핑 등 실제 작업을 수행합니다.
#
# - SerperDevTool: Google 검색 API를 통한 실시간 웹 검색 (SERPER_API_KEY 필요)
# - WebsiteSearchTool: 특정 웹사이트 내 검색 (RAG 방식)
# - ScrapeWebsiteTool: 웹페이지 내용 스크래핑
# =============================================================================

search_tool = SerperDevTool()
web_rag_tool = WebsiteSearchTool()
scrap_tool = ScrapeWebsiteTool()


# =============================================================================
# 4️⃣ 사용자 입력 받기
# =============================================================================
#
# 이 데모에서는 사용자가 원하는 콘텐츠 주제와 톤을 입력합니다.
# 실제 서비스에서는 웹 UI나 API로 대체할 수 있습니다.
# =============================================================================

# 주요 필드: 예) "테크", "요리", "게임" 등
field = input("Enter the main field of expertise: ")
# 세부 토픽: 예) "스마트폰 리뷰", "초간단 레시피" 등
topic = input("Please specify topics of the field: ")

# 톤 선택: 영상의 분위기를 결정합니다
tone = ["funny", "informative", "Emotional"]
num = 1
for i in tone:
    print(num, " : ", i)
    num += 1

input_tone = int(input("Enter the number of tone you want: "))
select_tone = tone[input_tone-1]

# 결과 파일명: 생성될 md 파일의 이름 (확장자 제외)
file_name = input("Enter the file name for the result: ")



# =============================================================================
# 5️⃣ 에이전트(Agent) 정의
# =============================================================================
#
# 에이전트는 "역할"을 가진 AI입니다. 각 에이전트는:
# - role: 에이전트의 직함/역할 (예: 전문 연구자)
# - goal: 달성해야 할 목표
# - backstory: 에이전트의 배경 스토리 (전문성·성향을 결정)
# - tools: 사용할 수 있는 도구 (검색, 스크래핑 등)
# - verbose: True면 에이전트의 사고 과정을 콘솔에 출력
# - llm: 사용할 AI 모델 (OpenAI GPT 등)
#
# 🤖 3개의 에이전트가 순차적으로 협업합니다:
#    Researcher → Creator → Writer
# =============================================================================

# 📊 Researcher: 웹 검색을 통해 트렌드, 경쟁사, 시청자 분석
researcher = Agent(
    role="Professional Researcher about " + field,
    goal= field + topic +'에 대한 포괄적인 리서치를 수행하고 트렌드, 경쟁사, 시청자 관심사를 분석합니다',
    backstory="""15년 차 디지털 마케팅 전문가로, 소셜 미디어 트렌드 분석과 콘텐츠 전략 수립을 전문으로 합니다. Google Analytics와 YouTube Analytics 전문가 자격을 보유하고 있으며, 빅데이터 분석을 통해 시청자들의 관심사와 행동 패턴을 정확하게 파악합니다""",
    tools=[search_tool, web_rag_tool],  # 웹 검색 도구 사용
    verbose=True,
    max_iter=10,  # 최대 반복 횟수 (검색 등을 여러 번 시도)
    llm=llm
)


# 📝 Creator: 리서치 결과를 바탕으로 콘텐츠 기획안 작성
creator = Agent(
    role="Professional YouTube Creator",
    goal='리서치 결과를 바탕으로 스토리보드, 내러티브, CTA를 포함해' + select_tone + '의 tone으로 매력적인 콘텐츠 계획을 수립합니다',
    backstory="""당신은 바이럴 유튜브 콘텐츠 제작 분야에서 10년의 경력을 가진 크리에이티브 디렉터입니다.
    영화학과 심리학을 전공하여 감정을 자극하는 스토리텔링 분야의 전문가입니다.유튜브에서 백만뷰 이상을 기록한 동영상을 만든 적이 있습니다.""",
    verbose=True,
    allow_delegation=False,  # 다른 에이전트에게 작업 위임하지 않음
    llm=llm
)


# ✍️ Writer: 기획안을 바탕으로 실제 촬영용 시나리오 작성
writer = Agent(
      role='YouTube 시나리오 작가',
      goal="""리서치 결과와 콘텐츠 계획을 바탕으로 매력적인 시나리오를 작성하고,
      시청자의 관심을 끌고 유지하는 효과적인 대사를 구성하며,
      브랜드/채널의 톤앤매너에 맞는 일관된 어투를 개발합니다.
      시청자 층에 맞는 적절한 언어를 사용하고,
      명확하고 실행 가능한 제작 지침을 제공합니다.""",
      backstory="""당신은 YouTube 콘텐츠 제작에 특화된 10년 경력의 전문 시나리오 작가입니다.
      100만 이상의 조회수를 기록한 다수의 바이럴 콘텐츠 제작에 참여했으며,
      교육, 엔터테인먼트, 정보성 콘텐츠 등 다양한 장르의 크리에이터들과 협업한 경험이 있습니다.

      시청자 심리학과 온라인 콘텐츠 소비 패턴에 대한 깊은 이해를 바탕으로,
      시청자의 관심을 사로잡고 유지하는 스토리텔링에 탁월한 능력을 보유하고 있습니다.

      특히 다음과 같은 분야에서 전문성을 인정받고 있습니다:
      - 시청자를 사로잡는 매력적인 도입부 작성
      - 핵심 메시지의 효과적인 전달
      - 자연스러운 에피소드 전환
      - 시청자 참여를 유도하는 종결부 구성
      - 채널/브랜드 톤앤매너의 일관성 유지""",
      verbose=True,
      allow_delegation=False,
      llm=llm,
      memory=True  # 이전 대화/결과를 기억하여 연속성 유지
)


print("Agents defined successfully! \n")


# =============================================================================
# 6️⃣ 태스크(Task) 정의
# =============================================================================
#
# 태스크는 에이전트에게 "구체적으로 무엇을 만들어달라"고 지시하는 것입니다.
# - description: 작업 설명 (에이전트가 수행할 내용)
# - agent: 이 태스크를 담당할 에이전트
# - expected_output: 기대하는 최종 결과물 형식
# - output_file: 결과를 저장할 파일 경로 (선택)
#
# 📋 3개의 태스크가 순서대로 실행됩니다.
# =============================================================================
# 📌 Task 1: Research - Researcher 에이전트가 웹 검색으로 리서치 수행
research = Task(
    description=f"""주제 {field}과 {topic}에 대해 다음 항목들을 철저히 리서치하세요:
        1. 현재 YouTube 트렌드 분석
        2. 성과가 좋은 콘텐츠 파악
        3. 핵심 시청자층 분석
        4. 성공적인 영상 포맷과 스타일 분석
        5. SEO 키워드 도출
        """,
        agent=researcher,

        expected_output="""다음 섹션들을 포함한 상세한 리서치 보고서를 작성해주세요:

1. 트렌드 분석
   - 현재 유튜브에서 인기 있는 주요 트렌드 설명
   - 성공적인 영상의 포맷과 스타일 분석
   - 시청자들의 주요 선호도와 시청 패턴
   - 향후 트렌드 예측

2. 경쟁 채널 분석
   - 주요 경쟁 채널들의 특징과 성과
   - 구독자 수와 평균 조회수 데이터
   - 성공적인 영상들의 공통된 특징
   - 차별화 가능한 틈새 시장 기회

3. 시청자 분석
   - 주요 타겟 시청자층의 특성
   - 연령대별 선호 콘텐츠 유형
   - 주요 관심사와 니즈
   - 시청자 참여도가 높은 콘텐츠 특징

4. SEO 전략
   - 상위 노출이 기대되는 주요 키워드
   - 보조 키워드 및 연관 검색어
   - 효과적인 태그 조합 제안
   - 검색 최적화를 위한 제목 구성 전략

5. 제작 전략 제안
   - 리서치 결과를 바탕으로 한 차별화 전략
   - 조회수와 구독자 증가를 위한 실행 방안
   - 예상되는 위험 요소와 대응 방안
   - 중장기 콘텐츠 방향성 제안

각 섹션은 구체적인 데이터와 예시를 포함하여 작성해주세요. 또한 중요한 인사이트는 굵게 표시하여 강조해주세요."""
    )


# 📌 Task 2: Create - Creator 에이전트가 리서치 기반 기획안 작성
# output_file: idea_plan_파일명.md 형식으로 저장됨
create = Task(
    description=f"""리서치 결과를 바탕으로 주제 {field}에 대해 {topic}에 중점을 두어서 상세한 콘텐츠 계획을 수립하세요:
        1. 매력적인 스토리보드 디자인
        2. 감정을 자극하는 내러티브 구조 개발
        3. 전략적 CTA 배치
        4. 시각적 요소와 전환 계획
        5. 썸네일 컨셉 구상
        6. 동영상 전체 화면별 대사
        """,
        agent=creator,
        expected_output="""다음 섹션들을 포함한 상세한 콘텐츠 계획을 작성해주세요:

1. 스토리보드
   - 썸네일 디자인
     * 핵심 시각적 요소 설명
     * 사용할 텍스트/문구 제안
     * 시청자의 클릭을 유도하는 차별화 포인트

   - 영상 구조
     * 섹션별 상세 구성안
     * 각 섹션의 예상 길이
     * 주요 시각적 요소와 화면 구성
     * 섹션 간 전환 방식

2. 내러티브 구조
   - 도입부
     * 시청자의 관심을 사로잡을 오프닝 문구
     * 핵심 메시지 제시 방법
     * 시청자 기대감 형성 전략

   - 본문 구성
     * 섹션별 핵심 메시지
     * 스토리텔링 전개 방식
     * 감정적 요소와 몰입도 향상 전략

   - 결론
     * 핵심 내용 정리 방식
     * 인상적인 마무리 문구
     * 다음 콘텐츠로의 연결 요소

3. CTA(시청자 참여 유도) 전략
   - 시간대별 CTA 배치 계획
     * 주요 CTA 문구와 배치 시점
     * 자연스러운 유도 방식
     * 예상 반응과 대응 방안

   - 시청자 참여 유도 전략
     * 구독과 좋아요 유도 방식
     * 댓글 참여 활성화 전략
     * 커뮤니티 참여 유도 방안

4. 제작 가이드라인
   - 기술적 스펙
     * 영상 길이 및 포맷
     * 화질과 음질 요구사항
     * 자막 및 텍스트 스타일

   - 필요 리소스
     * 촬영 필요 장면 목록
     * 그래픽 요소 명세
     * 배경음악 및 효과음 가이드
     * 기타 필요 자료

각 섹션은 구체적이고 실행 가능한 내용으로 작성해주세요. 특히 중요한 차별화 요소나 핵심 포인트는 굵게 표시하여 강조해주시기 바랍니다. 또한 리서치 결과에서 도출된 인사이트가 각 섹션에 어떻게 반영되었는지 설명해주세요.""",


      output_file=r"idea_plan_"+file_name+".md"
)


# 📌 Task 3: Script - Writer 에이전트가 촬영용 상세 시나리오 작성
# output_file: idea_script_파일명.md 형식으로 저장됨
script = Task(
        description=f"""리서치 결과와 콘텐츠 계획을 바탕으로 주제 '{field}'와 특히 {topic} 대한 상세 시나리오를 작성하세요:
        1. 각 장면별 구체적인 대사와 지문 작성
        2. 내레이션과 강조점 표시
        3. 영상 특수효과와 자막 표시 위치 지정
        4. 배경음악과 효과음 타이밍 명시
        5. 촬영 가이드라인 포함
        """,
        agent=writer,
        expected_output="""다음 형식으로 상세 시나리오를 작성해주세요:

1. 영상 기본 정보
   - 예상 러닝타임
   - 메인 타깃 시청자
   - 전체적인 톤앤매너
   - 핵심 전달 메시지

2. 장면별 상세 시나리오
   [인트로]
   - 영상 구성 요소: (화면 설명)
   - 배경음악: (음악 설명)
   - 대사/내레이션: "구체적인 대사 내용"
   - 자막/효과: [자막 표시 내용]
   - 특수효과: (효과 설명)
   - 촬영 가이드: (카메라 앵글, 구도 등)

   [메인 내용 - 섹션별로 위 형식을 반복]
   - 섹션 1
   - 섹션 2
   ...

   [아웃트로]
   - CTA 및 엔딩 카드 구성

3. 제작 참고사항
   - 특별히 신경써야 할 장면이나 대사
   - 편집 시 주의사항
   - 음향 효과 가이드라인
   - 자막 스타일 가이드

각 장면은 최대한 구체적으로 작성해주세요. 특히:
- 대사는 실제 발화할 내용을 정확히 작성
- 화면 구성은 시청자가 볼 내용을 자세히 설명
- 효과와 자막은 시간 타이밍을 포함하여 명시
- 촬영 가이드는 실제 제작에 필요한 디테일을 포함

또한 시청자의 몰입도를 높이기 위한 요소들을 적절히 배치해주세요.""",


      output_file=r"idea_script_"+file_name+".md"
)

print("Tasks defined successfully! \n")


# =============================================================================
# 7️⃣ Crew 설정 및 실행
# =============================================================================
#
# Crew는 에이전트들과 태스크를 하나의 팀으로 묶어 실행하는 "오케스트레이터"입니다.
#
# - agents: 참여할 에이전트 목록 (순서대로 실행)
# - tasks: 수행할 태스크 목록 (순서대로 실행)
# - process: Process.sequential = 순차 실행 (1→2→3)
#            Process.hierarchical = 관리자 에이전트가 작업 분배
# - verbose: False로 설정하면 출력을 간소화 (처음에는 True로 두고 과정을 관찰해보세요!)
#
# kickoff(): Crew 실행을 시작합니다. 완료될 때까지 대기합니다.
# =============================================================================

crew = Crew(
    agents=[researcher, creator, writer],
    tasks=[research, create, script],
    verbose=False,  # True로 변경하면 각 에이전트의 사고 과정을 볼 수 있습니다
    process=Process.sequential
)

# 🚀 실행! 에이전트들이 순차적으로 협업하여 결과물을 생성합니다
result = crew.kickoff()

# 완료 후 생성되는 파일:
# - idea_plan_[파일명].md : 콘텐츠 기획안
# - idea_script_[파일명].md : 촬영용 시나리오


# YouTube Creator AI Agent

AI 에이전트 체험용 템플릿으로, **CrewAI** 프레임워크를 사용하여 3개의 AI 에이전트(연구자, 크리에이터, 작가)가 협업해 YouTube 영상 기획안, 스토리보드, 시나리오를 자동으로 작성합니다.

## 주요 기능

- **연구자(Researcher)**: 웹 검색을 통해 트렌드, 경쟁사, 시청자 분석 수행
- **크리에이터(Creator)**: 리서치 결과를 바탕으로 콘텐츠 기획안·스토리보드 작성
- **작가(Writer)**: 기획안을 바탕으로 촬영용 상세 시나리오 작성

3개의 에이전트가 순차적으로 협업하여 **리서치 보고서**, **콘텐츠 기획안**, **시나리오**를 생성합니다.

## 사전 요구사항

- Python 3.10 이상 (3.14 미만 권장)
- OpenAI API 키
- Serper API 키 (Google 검색용)

## 설치 방법

```bash
# 1. 의존성 설치
pip install -r requirements.txt

# 2. 환경 변수 설정 (.env 파일 생성)
# 프로젝트 루트에 .env 파일을 만들고 아래 내용 추가
```

### .env 파일 예시

```env
OPENAI_API_KEY=sk-your-openai-key-here
SERPER_API_KEY=your-serper-key-here
```

> ⚠️ `.env` 파일은 `.gitignore`에 포함되어 있어 Git에 업로드되지 않습니다. API 키를 안전하게 보관하세요.

## API 키 발급 방법

### OpenAI API Key (필수)

1. [OpenAI Platform](https://platform.openai.com) 접속
2. 로그인 또는 회원가입
3. 프로필 → "API keys" → "Create new secret key"
4. 생성된 키 복사 (sk-로 시작)

### Serper API Key (필수)

1. [Serper.dev](https://serper.dev) 접속
2. "Get API Key" 또는 "Sign up" 클릭
3. Google 계정으로 로그인
4. 무료 플랜: 월 2,500회 검색 제공

## 실행 방법

```bash
python app.py
```

실행 시 다음 정보를 입력합니다:

| 입력 항목 | 설명 | 예시 |
|-----------|------|------|
| Main field | 전문 분야 | 테크, 요리, 게임 |
| Topics | 세부 토픽 | 스마트폰 리뷰, 초간단 레시피 |
| Tone | 영상 톤 | funny, informative, Emotional |
| File name | 결과 파일명 | my_video |

## 출력 결과물

실행 후 다음 Markdown 파일이 생성됩니다:

- `idea_plan_[파일명].md` - 콘텐츠 기획안 (스토리보드, 내러티브, CTA 전략 등)
- `idea_script_[파일명].md` - 촬영용 상세 시나리오 (장면별 대사, 지문, 촬영 가이드)

## 프로젝트 구조

```
youtube_creator_demo/
├── app.py           # 메인 애플리케이션
├── requirements.txt # Python 의존성
├── .env             # 환경 변수 (API 키)
├── .gitignore
└── README.md
```

## 기술 스택

- **CrewAI** - 멀티 에이전트 협업 프레임워크
- **LangChain OpenAI** - GPT 모델 연동 (gpt-4o-mini)
- **CrewAI Tools** - 웹 검색(Serper), 스크래핑 도구
- **python-dotenv** - 환경 변수 로드

## 라이선스

이 프로젝트는 데모/체험용 템플릿입니다.

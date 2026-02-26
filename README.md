# 대한민국 벤처투자 정보 분석 앱

연도별·업종별·지역별 벤처투자 동향을 시각화하는 대시보드입니다.

## 기능

- **KPI 요약**: 2024년 총 투자액, 투자 기업 수, 펀드결성, 최다 투자 업종
- **연도별 추이**: 투자액·펀드결성 막대/라인 차트
- **업종별 현황**: 파이 차트, 전년대비 변동률 막대
- **성장단계별**: 초기/성장기/후기 기업 투자 비중
- **지역별 분포**: 지역별 투자액 막대 차트
- **분기별**: 2024년 1~4분기 투자 추이
- **KVIC API 연동** (선택): 사이드바에서 API 키 입력 시 한국벤처투자 Open API 사용

## 실행 방법

### 1. 가상환경 활성화

```bash
source VENV/bin/activate   # macOS/Linux
# 또는
VENV\Scripts\activate     # Windows
```

### 2. 의존성 설치

```bash
pip install -r requirements.txt
```

### 3. 앱 실행

```bash
streamlit run app.py
```

브라우저에서 `http://localhost:8501` 로 접속합니다.

## KVIC Open API 사용

- [한국벤처투자 공공데이터 Open API](https://www.kvic.or.kr/information-center/public-data/public-data-open-api) 에서 안내 확인
- [공공데이터포털](https://www.data.go.kr) 회원가입 후 활용신청으로 인증키 발급
- 앱 사이드바에서 "KVIC Open API 연동" 체크 후 API 키 입력

## 데이터 출처

- 중소벤처기업부 보도자료
- 한국벤처캐피탈협회 VC통계
- 한국벤처투자(KVIC) 펀드현황 API

## 디렉터리 구조

```
cursor실습/
├── app.py           # Streamlit 대시보드
├── venture_data.py  # 데이터 모듈 (샘플 + KVIC API)
├── requirements.txt
├── README.md
└── VENV/
```

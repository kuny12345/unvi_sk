# 대학 입시 경쟁률 모니터링 시스템

대학 입시 경쟁률을 10분마다 자동으로 수집하고, 시간별 변동 그래프를 제공하는 시스템입니다.

## 기능

- 🔄 10분마다 자동 데이터 수집
- 💾 SQLite 데이터베이스에 데이터 저장
- 📊 학과별 시간별 경쟁률 그래프
- 📈 통계 정보 및 분석

## 설치

```bash
pip install -r requirements.txt
```

## 사용 방법

### 1. 데이터 수집 스케줄러 실행

별도 터미널에서 스케줄러를 실행합니다:

```bash
python scheduler.py
```

이 스크립트는:
- 즉시 첫 데이터를 수집합니다
- 이후 10분마다 자동으로 데이터를 수집합니다
- `ratio_data.db` 파일에 데이터를 저장합니다

### 2. 웹 애플리케이션 실행

다른 터미널에서 Streamlit 앱을 실행합니다:

```bash
streamlit run app.py
```

브라우저에서 자동으로 열리며, 다음 기능을 사용할 수 있습니다:
- 전형 선택 (일반전형, 특별전형, 정시전형)
- 학과 선택
- 시간별 경쟁률 그래프 확인
- 통계 정보 확인

## 파일 구조

```
university_ratio_monitor/
├── scraper.py          # 웹 스크래핑 로직
├── scheduler.py        # 10분마다 실행되는 스케줄러
├── app.py             # Streamlit 웹 애플리케이션
├── requirements.txt    # Python 패키지 의존성
├── README.md          # 이 파일
└── ratio_data.db      # SQLite 데이터베이스 (자동 생성)
```

## 데이터베이스 구조

`ratio_data` 테이블:
- `id`: 자동 증가 ID
- `timestamp`: 수집 시간
- `category`: 전형 구분 (일반전형, 특별전형, 정시전형)
- `department`: 학과명
- `major`: 전공명 (선택)
- `quota`: 모집인원
- `applicants`: 지원자수
- `ratio`: 경쟁률

## 주의사항

- 스케줄러와 웹 앱을 동시에 실행해야 합니다
- 첫 실행 시 데이터가 수집될 때까지 시간이 걸릴 수 있습니다
- 네트워크 연결이 필요합니다


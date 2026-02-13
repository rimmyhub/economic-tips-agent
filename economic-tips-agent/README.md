# 💰 경제 꿀팁 에이전트

20~30대 여성을 위한 맞춤 경제 정보 자동 생성 에이전트

## 📋 개요

매일 오전 8시, 5개 경제 유튜브 채널의 최신 영상을 수집하고, 자막을 분석하여 NotebookLM을 통해 타겟 맞춤 경제 꿀팁 콘텐츠를 자동으로 생성합니다.

## 🏗️ 아키텍처

```
스케줄러 (매일 8시) → 리서치 에이전트 → 종합 에이전트 → 경제 꿀팁 콘텐츠
```

### 리서치 에이전트
- YouTube RSS로 최근 24시간 영상 수집
- `youtube-transcript-api`로 한국어 자막 추출
- 1차 요약 생성

### 종합 에이전트
- 리서치 데이터를 NotebookLM에 전달
- 20~30대 여성 타겟 경제 꿀팁 생성

## 📺 수집 채널

| 채널 | 분야 |
|------|------|
| 슈카월드 | 경제/시사 |
| 멘토리 | 재테크/투자 |
| 짠부리 | 절약/재테크 |
| 시골쥐 | 경제/생활경제 |
| 뿅글 | 경제/재테크 |

## 🚀 실행 방법

### 1. 의존성 설치
```bash
cd economic-tips-agent
pip install -r requirements.txt
```

### 2. 즉시 실행
```bash
python main.py
```

### 3. 범위 확대 실행 (72시간)
```bash
python main.py --hours 72
```

### 4. 스케줄러 실행 (매일 반복)
```bash
python scripts/scheduler.py --schedule
```

### 5. Windows Task Scheduler 등록
```bash
python scripts/scheduler.py --windows-task
```

## 📁 프로젝트 구조

```
economic-tips-agent/
├── config/
│   ├── channels.json      # 유튜브 채널 목록
│   └── settings.json      # 에이전트 설정
├── agents/
│   ├── research_agent.py   # 리서치 에이전트
│   └── synthesis_agent.py  # 종합 에이전트
├── scripts/
│   ├── fetch_videos.py     # 영상 수집
│   └── scheduler.py        # 스케줄러
├── output/                 # 일별 결과물
├── main.py                 # 메인 실행
├── requirements.txt
└── README.md
```

## ⚙️ 설정

`config/settings.json`에서 다음을 설정할 수 있습니다:
- 스케줄 시간
- 타겟 오디언스
- 영상 필터 조건
- NotebookLM URL

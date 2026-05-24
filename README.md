# Esti-Loader — 건설공사 최적단가 산정 AI 시스템

> PRD Rev.2 기준 구현 | CAIO 10기 4조

## 빠른 시작

```powershell
# 로컬 실행 (PowerShell)
.\start.ps1

# 또는 Docker Compose
docker-compose up --build
```

## 접속 정보

| 서비스 | URL | 비고 |
|--------|-----|------|
| 프론트엔드 | http://localhost:3000 | React + Chart.js |
| 백엔드 API | http://localhost:8000 | FastAPI |
| API 문서 | http://localhost:8000/docs | Swagger UI |

**테스트 계정**: `estimator@esti-loader.com` / `test1234`

## 주요 기능 (P0 MVP)

| 화면 | 기능 |
|------|------|
| S-001 | 프로젝트 대시보드 + Excel 내역서 업로드 |
| S-002 | AI 단가 매칭 (KNN + 외부지표 시계열 조정) + 산출근거 |
| S-003 | 이상치(±15%) 탐지 + 편차 차트 |
| S-004 | 낙찰가/노무비/자재비 슬라이더 시뮬레이션 + HTML 리포트 |

## 기술 스택

- **백엔드**: Python 3.11 + FastAPI + SQLite + scikit-learn(KNN) + sentence-transformers
- **프론트엔드**: React 18 + Vite + Chart.js
- **배포**: Railway (백엔드) / Docker Compose

## 백엔드 수동 실행

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m data.seed_mock          # Mock 데이터 시드
uvicorn app.main:app --reload     # 서버 시작
```

## KPI 목표 (PRD 11섹션)

| 지표 | 목표 |
|------|------|
| 견적 편성 시간 | 15분 이내 |
| MAPE (단가 오차율) | ±5% 이내 |
| 이상치 탐지 적중률 | 80% 이상 |
| 리포트 생성 속도 | 10초 이내 |

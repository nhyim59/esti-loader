# Esti-Loader 개발 문서

> CAIO 10기 4조 | PRD Rev.2 기준

## 문서 목록

| 문서 | 내용 |
|------|------|
| [Phase 1: DB 스키마 & Mock 데이터](phase-1-db-schema.md) | ERD, 테이블 정의, 시드 스크립트 |
| [Phase 2: 데이터 정규화 파이프라인 & API](phase-2-pipeline.md) | Excel 파서, 코드 매핑, REST API 스펙 |
| [Phase 3: AI 단가 엔진](phase-3-ai-engine.md) | KNN 알고리즘, 시계열 조정, 이상치 탐지, 시뮬레이션 |
| [Phase 4: React 프론트엔드](phase-4-frontend.md) | S-001~S-004 화면 구현, 컴포넌트 구조 |
| [Phase 5: 배포 설정](phase-5-deployment.md) | Docker, Railway, 환경 변수, PostgreSQL 전환 |

## 빠른 참조

### 로컬 실행

```powershell
# 백엔드
cd backend
.\venv\Scripts\Activate.ps1
python -m data.seed_mock
uvicorn app.main:app --reload --port 8000

# 프론트엔드 (새 터미널)
cd frontend
npm run dev
```

### 테스트 계정

| 이메일 | 비밀번호 | 역할 |
|--------|----------|------|
| estimator@esti-loader.com | test1234 | 예산팀 |
| pm@esti-loader.com | test1234 | 사업관리 |
| admin@esti-loader.com | admin1234 | 관리자 |

### 접속 URL

| 서비스 | URL |
|--------|-----|
| 프론트엔드 | http://localhost:3000 |
| 백엔드 API | http://localhost:8000 |
| API 문서 (Swagger) | http://localhost:8000/docs |

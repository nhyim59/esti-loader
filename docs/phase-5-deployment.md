# Phase 5: 배포 설정 (Railway + Docker)

## 목적

백엔드(FastAPI)와 프론트엔드(React)를 컨테이너로 패키징하고, Railway 플랫폼 및 Docker Compose로 배포 가능한 상태를 만든다.

---

## 구현 파일

| 파일 | 역할 |
|------|------|
| `backend/Dockerfile` | 백엔드 컨테이너 이미지 |
| `frontend/Dockerfile` | 프론트엔드 Nginx 이미지 |
| `frontend/nginx.conf` | Nginx 리버스 프록시 설정 |
| `docker-compose.yml` | 로컬 전체 스택 실행 |
| `backend/railway.toml` | Railway 배포 설정 |
| `.gitignore` | DB·venv·node_modules 제외 |

---

## Docker 구성

### 백엔드 Dockerfile

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN python -m data.seed_mock          # 이미지 빌드 시 Mock 데이터 생성
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 프론트엔드 Dockerfile (멀티 스테이지)

```dockerfile
FROM node:20-alpine AS builder
WORKDIR /app
COPY package.json .
RUN npm install
COPY . .
RUN npm run build                      # /app/dist 생성

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
```

### Nginx 리버스 프록시

```nginx
location /api/ {
    proxy_pass http://backend:8000;   # docker-compose 서비스명
}

location / {
    try_files $uri $uri/ /index.html; # SPA fallback
}
```

---

## Docker Compose (로컬 전체 스택)

```yaml
services:
  backend:
    build: ./backend
    ports: ["8000:8000"]
    volumes: [backend_data:/app]     # DB 영속화
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/api/health"]

  frontend:
    build: ./frontend
    ports: ["3000:80"]
    depends_on: [backend]
```

### 실행

```bash
docker-compose up --build
# 프론트엔드: http://localhost:3000
# 백엔드 API: http://localhost:8000/docs
```

---

## Railway 배포

### 백엔드 (`backend/railway.toml`)

```toml
[build]
builder = "DOCKERFILE"
dockerfilePath = "Dockerfile"

[deploy]
startCommand = "uvicorn app.main:app --host 0.0.0.0 --port $PORT"
healthcheckPath = "/api/health"
restartPolicyType = "ON_FAILURE"
```

### 배포 절차

```bash
# 1. Railway CLI 설치
npm install -g @railway/cli

# 2. 로그인
railway login

# 3. 프로젝트 초기화 (backend 디렉토리에서)
cd backend
railway init

# 4. 환경 변수 설정
railway variables set DATABASE_URL=postgresql://...
railway variables set SECRET_KEY=your-production-key

# 5. 배포
railway up
```

### 프론트엔드 배포 (Vercel 권장)

```bash
cd frontend
npm run build
# dist/ 디렉토리를 Vercel / Netlify에 배포

# 환경 변수 설정
VITE_API_BASE_URL=https://your-railway-backend.up.railway.app
```

---

## 환경 변수

### 백엔드 (`.env`)

```env
DATABASE_URL=sqlite:///./esti_loader.db     # MVP
# DATABASE_URL=postgresql://user:pass@host/db  # 운영

SECRET_KEY=esti-loader-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=480
DEBUG=false
CORS_ORIGINS=["https://your-frontend.vercel.app"]
```

---

## PostgreSQL 전환 (MVP → 운영)

SQLite → PostgreSQL 전환 시 변경 사항:

1. `requirements.txt`에 `psycopg2-binary` 추가
2. `DATABASE_URL` 환경 변수만 변경 — 코드 수정 불필요
3. `connect_args` SQLite 전용 옵션은 `database.py`에서 자동 분기 처리됨

```python
engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False}
        if "sqlite" in settings.database_url else {},
)
```

---

## 비기능 요구사항 달성 현황

| 항목 | 목표 | 현황 |
|------|------|------|
| 동시 사용자 | 20명 (MVP) | uvicorn 비동기 처리, SQLite → PostgreSQL 전환 시 확장 |
| 배포 시간 | ≤ 3분 | Railway 자동 빌드 약 2~3분 |
| 전송 구간 암호화 | TLS 1.2+ | Railway / Vercel 기본 제공 |
| 감사 로그 보관 | 1년 이상 | AuditLog 테이블 (PostgreSQL 전환 후 파티셔닝 권장) |

---

## 완료 조건 (PRD Phase 4)

- [x] Docker 이미지 빌드 가능
- [x] docker-compose로 전체 스택 실행
- [x] Railway 배포 설정 파일 작성
- [x] 헬스체크 엔드포인트 (`/api/health`)

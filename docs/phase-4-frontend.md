# Phase 4: React 프론트엔드 (S-001 ~ S-004)

## 목적

PRD 07섹션에 정의된 4개 화면을 React로 구현하고, 백엔드 API와 연동한다.

---

## 구현 파일

```
frontend/src/
├── App.jsx                        # 라우터 + 인증 상태 관리
├── main.jsx                       # React DOM 진입점
├── services/
│   └── api.js                     # axios 인스턴스 + API 함수
├── pages/
│   ├── LoginPage.jsx              # 로그인 화면
│   ├── DashboardPage.jsx          # S-001 대시보드
│   └── ProjectPage.jsx            # S-002/003/004 탭 컨테이너
└── components/
    ├── NewProjectModal.jsx        # 신규 프로젝트 생성 모달 (2단계)
    ├── CostTable.jsx              # S-002 단가 테이블
    ├── AnomalyPanel.jsx           # S-003 이상치 패널
    └── SimulationPanel.jsx        # S-004 시뮬레이션 패널
```

---

## 화면별 구현 상세

### S-001: 프로젝트 대시보드 (`DashboardPage.jsx`)

**주요 기능:**
- 프로젝트 카드 그리드 표시 (상태 배지 포함)
- `+ 신규 프로젝트` 버튼 → `NewProjectModal` 2단계 플로우
- 프로젝트 카드 클릭 → S-002 화면 이동
- 프로젝트 삭제 (× 버튼)

**빈 상태 메시지:**
> "진행 중인 프로젝트가 없습니다. [+] 버튼으로 새 내역서를 업로드해 주세요."

**상태 배지 색상:**

| status | 라벨 | 색상 |
|--------|------|------|
| uploading | 업로드 대기 | 주황 |
| analyzing | 분석 중 | 파랑 |
| ready | 단가 산정 완료 | 초록 |
| confirmed | 확정 | 남색 |

### 신규 프로젝트 모달 — 2단계 플로우

```
Step 1: 기본 정보 입력
  → title, location, region_code, total_gfa
     total_households, finish_level, year
  → POST /api/projects/

Step 2: Excel 내역서 업로드
  → 파일 선택 (xlsx/xls)
  → POST /api/projects/{id}/upload
  → 결과: detected_sheet, row_count, warnings 표시

Step 3: 완료 메시지
```

---

### S-002: AI 단가 최적화 (`CostTable.jsx`)

**주요 기능:**
- 품명 / 공종코드 / 카테고리 검색 필터
- 공종별 수량·단가·금액 테이블
- 이상치 행: 빨간 배경 + `⚠ +n.n%` 배지
- `근거 N건` 버튼 클릭 → 참조 현장 3건 인라인 확장
- `▶ AI 단가 매칭 실행` 버튼 → `POST /api/engine/run/{id}`
- `📄 리포트 다운로드` → HTML 보고서 새 탭 오픈

**빈 상태 메시지:**
> "AI 엔진을 가동하여 2026년 추정 실행예산을 편성하세요."

---

### S-003: 이상치 검토 (`AnomalyPanel.jsx`)

**주요 기능:**
- `GET /api/engine/anomalies/{id}` 조회
- 이상치 건수 표시, 없으면 "✅ 모든 공종이 정상 범위 내에 있습니다."
- 이상치 카드: 공종명 + 편차% (양수=빨강, 음수=파랑)
- 편차 막대 차트 (Chart.js 수평 Bar, 상위 15개)

---

### S-004: 수익성 시뮬레이션 (`SimulationPanel.jsx`)

**주요 기능:**
- 3개 슬라이더:
  - 낙찰가 조정 (0.80x ~ 1.30x)
  - 노무비 조정 (0.80x ~ 1.50x)
  - 자재비 조정 (0.80x ~ 1.50x)
- `▶ 시뮬레이션 실행` → `POST /api/engine/simulate/{id}`
- 결과 카드: 낙찰가 / 총공사비 / 예상이익 / 이익률 / 세대당 원가
- 이익률 색상: > 3% → 초록, 0~3% → 주황, < 0% → 빨강
- 시나리오 이력 라인 차트 (최대 10회)

---

## API 연동 (`api.js`)

```js
// axios 인스턴스 — 토큰 자동 주입
const api = axios.create({ baseURL: '/api' })

api.interceptors.request.use(cfg => {
  const token = localStorage.getItem('token')
  if (token) cfg.headers.Authorization = `Bearer ${token}`
  return cfg
})

// 401 응답 → 자동 로그아웃 + /login 리다이렉트
api.interceptors.response.use(
  res => res,
  err => {
    if (err.response?.status === 401) {
      localStorage.removeItem('token')
      window.location.href = '/login'
    }
    return Promise.reject(err)
  }
)
```

---

## 기술 스택

| 라이브러리 | 버전 | 용도 |
|------------|------|------|
| React | 18.3 | UI 프레임워크 |
| react-router-dom | 6.x | SPA 라우팅 |
| axios | 1.x | HTTP 클라이언트 |
| Chart.js | 4.x | 단가 추이·이상치·시뮬레이션 차트 |
| react-chartjs-2 | 5.x | Chart.js React 래퍼 |
| Vite | 6.x | 빌드 도구 (dev proxy `/api` → `:8000`) |

---

## 로컬 실행

```powershell
cd frontend
npm install
npm run dev        # http://localhost:3000
```

**로그인 테스트 계정**: `estimator@esti-loader.com` / `test1234`

---

## Vite 프록시 설정

```js
// vite.config.js
server: {
  proxy: { '/api': 'http://localhost:8000' }
}
```

개발 시 CORS 없이 `/api/*` 요청이 백엔드로 자동 포워딩된다.

---

## 완료 조건 (PRD Phase 3)

- [x] S-001~S-004 화면 동작
- [x] AI 단가 매칭 실행 버튼
- [x] 이상치 하이라이트
- [x] 시뮬레이션 슬라이더 + 차트
- [x] HTML 리포트 다운로드

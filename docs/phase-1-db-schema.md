# Phase 1: DB 스키마 & Mock 데이터

## 목적

18개 현장 5개년 실행내역서 이력을 담을 데이터 모델을 설계하고, AI 엔진 개발에 필요한 Mock 데이터를 생성한다.

---

## 구현 파일

| 파일 | 역할 |
|------|------|
| `backend/app/models/project.py` | 프로젝트·평형 모델 |
| `backend/app/models/construction.py` | 공종·단가·코드매핑 모델 |
| `backend/app/models/benchmark.py` | 이력 단가 분포·외부 지표 모델 |
| `backend/app/models/user.py` | 사용자·감사 로그 모델 |
| `backend/app/models/simulation.py` | 시뮬레이션 결과 모델 |
| `backend/app/models/partner.py` | 협력업체 모델 (P1) |
| `backend/app/database.py` | SQLAlchemy 엔진·세션 팩토리 |
| `backend/app/config.py` | 환경 설정 (DB URL, JWT 시크릿 등) |
| `backend/data/seed_mock.py` | Mock 데이터 시드 스크립트 |

---

## 데이터 모델

### ERD 요약

```
Project (1) ─── (*) UnitMix
Project (1) ─── (*) ConstructionCost ─── (1) ItemMaster
Project (1) ─── (*) Scenario
ItemMaster (1) ─── (*) HistoricalBenchmark
ItemMaster (1) ─── (*) CodeMapping
MarketIndex (독립)
User (1) ─── (*) AuditLog
Partner (독립)
```

### 핵심 테이블

#### Project
```
id, title, location, region_code
total_gfa(연면적㎡), total_households(세대수)
finish_level(basic/standard/premium)
status(uploading/analyzing/ready/confirmed)
year, is_historical(0=신규/1=이력)
```

#### ConstructionCost
```
id, project_id, std_code_id
quantity, unit_price(추정단가), original_unit_price(원본)
source_refs(JSON: 참조현장 3건 + 지표)
is_anomaly(0/1), anomaly_deviation(편차%)
manual_override(수동입력여부)
```

#### ItemMaster — 표준공종 사전 (67개)
```
std_code(WAEC001 등), category(공종 대분류)
subcategory(소분류), item_name, spec, unit
```

#### HistoricalBenchmark — 연도·지역·규모별 단가 분포
```
std_code_id, year, region, project_scale(small/medium/large)
avg_unit_price, stddev, sample_count
```

#### MarketIndex — 외부 지표 시계열
```
index_type(labor/material/ppi/minimum_wage)
date, value, source
```

---

## Mock 데이터 규모

| 항목 | 수량 |
|------|------|
| 표준공종(ItemMaster) | 67개 |
| 이력 프로젝트 | 18개 현장 (2021~2025년) |
| ConstructionCost | 1,206행 |
| HistoricalBenchmark | 각 (공종 × 연도 × 지역 × 규모) 조합 |
| MarketIndex | 5개년 × 월별 × 4종 지표 = 240건 |
| 사용자 | 3명 (admin / estimator / pm) |
| 협력업체(Partner) | 40개사 |

### 이력 프로젝트 생성 로직

- **지역**: 17개 광역시도 순환
- **규모**: 200~800세대 랜덤
- **단가**: 공종별 기준 단가 × 연도 인플레이션 계수 (연 3.5%) × ±10% 노이즈
- **세대 구성**: 59A / 74B / 84A / 84B 4개 타입

---

## 실행 방법

```powershell
cd backend
.\venv\Scripts\Activate.ps1
python -m data.seed_mock
```

### 주요 의존성

```
sqlalchemy==2.0.x     # ORM
passlib[bcrypt]==1.7.4
bcrypt==4.0.1         # passlib 호환 버전 고정 필요
```

> **주의**: bcrypt 최신 버전(4.1+)은 passlib 1.7.4와 호환되지 않아 `MissingBackendError` 발생. 반드시 4.0.1로 고정.

---

## 완료 조건 (PRD Phase 1)

- [x] 18개 현장 정규화 완료
- [x] ItemMaster·CodeMapping 구축
- [x] DB 테이블 자동 생성 (`Base.metadata.create_all`)
- [x] 사용자 계정 3종 생성

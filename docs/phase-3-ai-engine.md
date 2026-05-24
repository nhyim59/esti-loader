# Phase 3: AI 단가 엔진

## 목적

사내 18개 현장 5개년 이력과 외부 시장 지표(노임·자재·물가)를 결합하여, 신규 프로젝트의 공종별 최적 단가를 자동 추정하고 이상치를 탐지한다.

---

## 구현 파일

| 파일 | 역할 |
|------|------|
| `backend/app/services/price_engine.py` | 메인 단가 엔진 (KNN + 시계열 조정 + 이상치) |
| `backend/app/services/simulation.py` | 수익성 시뮬레이션 |
| `backend/app/services/report.py` | HTML 리포트 생성 |
| `backend/app/routers/engine.py` | 엔진 API 라우터 |
| `backend/tests/test_price_engine.py` | 핵심 로직 단위 테스트 |

---

## 단가 추정 알고리즘

### Step 1 — 유사 프로젝트 검색 (KNN)

신규 프로젝트를 3차원 피처 벡터로 변환한다.

```python
feature = [
    region_hash / 17,          # 지역 (0~1)
    finish_level_num / 2,      # 마감수준 (0=basic, 0.5=standard, 1=premium)
    total_households / 1000,   # 세대수 규모 (정규화)
]
```

`sklearn.NearestNeighbors` (Euclidean)로 K=5개 유사 이력 프로젝트를 선별한다.  
유사도 점수: `similarity = 1 / (1 + distance)`

### Step 2 — 가중평균 단가 산정

유사 프로젝트 K개의 동일 공종 단가를 유사도 가중평균으로 합산한다.

```
estimated_price = Σ(original_price × adj_factor × similarity)
                  ──────────────────────────────────────────
                              Σ(similarity)
```

### Step 3 — 외부 지표 시계열 조정

공종 유형에 따라 적용 지표를 분리한다 (PRD 스펙).

| 공종 분류 | 적용 지표 |
|-----------|-----------|
| 철근(WAEC001), 레미콘(WAEC003), 파일(WAEB001) | 자재가격지수 (MATERIAL) |
| 터파기(WAEA), 가설(WAEW) | 노임단가 (LABOR) |
| 나머지 공종 | 생산자물가지수 (PPI) |

```
adj_factor = index(target_year) / index(source_year)
estimated  = original_price × adj_factor
```

### Step 4 — 산출 근거 저장

단가가 결정된 근거를 `source_refs` JSON으로 함께 저장한다.

```json
[
  {
    "project_title": "힐스테이트 서울센트럴 400세대",
    "year": 2023,
    "region": "서울",
    "original_price": 820000,
    "adjusted_price": 854740,
    "adj_factor": 1.0423,
    "similarity": 0.8512
  },
  ...
]
```

---

## 이상치 탐지

**기준**: 추정 단가가 HistoricalBenchmark 평균 대비 **±15% 초과** 시 이상치로 분류한다.

```python
ANOMALY_THRESHOLD = 0.15

deviation = (estimated_price - expected_price) / expected_price
is_anomaly = abs(deviation) > ANOMALY_THRESHOLD
```

이상치 공종은 프론트엔드 S-003 화면에 빨간 배경 + 편차(%) 표시로 하이라이트된다.

---

## 수익성 시뮬레이션

**입력**: 낙찰가 배율 / 노무비 배율 / 자재비 배율 (슬라이더 값)

```
bid_price  = total_base_cost × bid_price_multiplier
total_cost = Σ(cost × 해당_배율)
margin     = bid_price - total_cost
margin_rate = margin / bid_price × 100
```

**카테고리 분류**:
- 노무비 적용: 토공사, 철근콘크리트, 조적공사, 미장공사, 공통가설
- 자재비 적용: 방수, 단열, 창호, 타일, 수장, 외장공사

---

## API 엔드포인트

| 메서드 | 경로 | 설명 |
|--------|------|------|
| POST | `/api/engine/run/{project_id}` | AI 단가 엔진 실행 |
| GET | `/api/engine/anomalies/{project_id}` | 이상치 공종 목록 |
| POST | `/api/engine/simulate/{project_id}` | 수익성 시뮬레이션 |
| GET | `/api/engine/report/{project_id}` | HTML 리포트 생성 |
| GET | `/api/engine/cost-trend/{std_code}` | 공종별 연도별 단가 추이 |

**엔진 실행 응답 예시:**
```json
{
  "project_id": 19,
  "similar_projects": [
    { "id": 7, "title": "푸르지오 서울시티 300세대", "similarity": 0.851 }
  ],
  "filled_count": 67,
  "anomaly_count": 3,
  "total_estimated_cost": 32553689800,
  "cost_per_household": 813842
}
```

**단가 추이 응답 (연도별 집계):**
```json
[
  { "year": 2021, "avg_price": 858231, "sample_count": 3 },
  { "year": 2022, "avg_price": 827772, "sample_count": 6 },
  ...
]
```

---

## 테스트

```powershell
cd backend
.\venv\Scripts\Activate.ps1
pytest tests/test_price_engine.py -v
```

| 테스트 케이스 | 검증 내용 |
|---------------|-----------|
| `test_project_to_feature_shape` | 피처 벡터 shape (3,) |
| `test_project_to_feature_finish_levels` | 마감수준 순서 (basic < premium) |
| `test_anomaly_threshold_value` | 임계값 0.15 고정 |
| `test_detect_anomaly_within_range` | +5% → 정상 |
| `test_detect_anomaly_exceeds_threshold` | +20% → 이상치, 편차 20.0% |
| `test_detect_anomaly_no_benchmark` | 벤치마크 없을 때 false 반환 |

---

## KPI 달성 현황

| PRD 목표 | 목표값 | 비고 |
|----------|--------|------|
| 추정 단가 오차율 (MAPE) | ±5% 이내 | Mock 데이터 백테스팅 필요 |
| 이상치 탐지 임계값 | ±15% | 구현 완료 |
| 계산 엔진 응답 속도 | 3초 미만 | 67개 공종 기준 ~1초 |
| 리포트 생성 속도 | 10초 이내 | HTML 기준 ~0.1초 |

---

## 완료 조건 (PRD Phase 2)

- [x] KNN 가중평균 + 외부지표 적용 로직 구현
- [x] 이상치 탐지 (±15% 기준)
- [x] 단가 산출 근거 저장 (참조 현장 3건)
- [x] 단위 테스트 작성

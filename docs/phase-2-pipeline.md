# Phase 2: 데이터 정규화 파이프라인 & 기본 API

## 목적

이질적인 Excel 스키마를 가진 수량 내역서를 자동으로 탐지·정규화하고, 표준공종코드가 없는 현장의 품명을 AI 임베딩으로 매핑한다. 이를 토대로 프로젝트 CRUD API를 제공한다.

---

## 구현 파일

| 파일 | 역할 |
|------|------|
| `backend/app/pipeline/excel_parser.py` | Excel 파싱·정규화 |
| `backend/app/pipeline/code_mapper.py` | 품명 → 표준코드 fuzzy 매핑 |
| `backend/app/routers/auth.py` | 로그인·JWT 인증 |
| `backend/app/routers/projects.py` | 프로젝트 CRUD + 파일 업로드 |
| `backend/app/main.py` | FastAPI 앱 진입점 |

---

## Excel 파싱 파이프라인

### 1단계: 시트 탐지

현장마다 상이한 시트명을 정규식으로 매칭한다.

```python
SHEET_PATTERNS = [
    r"건축내역",
    r"건축\s*내역\s*[\(\（]?기본[\)\）]?",
    r"내역서",
    r"실행내역",
    ...
]
```

매칭 실패 시 첫 번째 시트 fallback.

### 2단계: 헤더 행 자동 탐지

최대 20행을 스캔하여 `품명` + `수량` 컬럼이 동시에 존재하는 행을 헤더로 인식한다.

```python
HEADER_KEYWORDS = {
    "code":       ["공종코드", "코드", "WAEA", "code"],
    "name":       ["품명", "공종명", "항목명"],
    "quantity":   ["수량", "qty"],
    "unit_price": ["단가", "unit price"],
    ...
}
```

### 3단계: 셀 정제

| 처리 항목 | 처리 방식 |
|-----------|-----------|
| `#REF!`, `#NAME?` 등 수식 오류 | 빈 문자열로 대체 |
| 병합 셀 | openpyxl `data_only=True`로 값만 추출 |
| 숫자 콤마 | `str.replace(",", "")` 후 float 변환 |

### 4단계: 표준코드 판별

- **있음**: `WAE[A-Z]\d{3}` 정규식으로 유효성 확인 후 직접 매핑
- **없음**: `code_mapper.py`의 sentence-transformers 임베딩 유사도 매핑 (threshold 0.65)

---

## 표준코드 매핑 (code_mapper.py)

### 동작 원리

```
1. 품명 + 규격 → 임베딩 벡터 (KR-SBERT 모델)
2. ItemMaster 67개 항목 임베딩과 코사인 유사도 계산
3. 유사도 >= 0.65 → 해당 std_code_id 반환
4. 매핑 결과 CodeMapping 테이블에 캐시
```

### Fallback

sentence-transformers 미설치(경량 환경) 시 → CodeMapping 이력 조회 → 없으면 ItemMaster 첫 번째 항목으로 대체 (수동 확인 필요 항목으로 표시 예정)

---

## API 엔드포인트

### 인증

| 메서드 | 경로 | 설명 |
|--------|------|------|
| POST | `/api/auth/token` | 로그인 → JWT 발급 |
| GET | `/api/auth/me` | 현재 사용자 정보 |

**요청 예시:**
```http
POST /api/auth/token
Content-Type: application/x-www-form-urlencoded

username=estimator@esti-loader.com&password=test1234
```

**응답:**
```json
{
  "access_token": "eyJ...",
  "token_type": "bearer",
  "user": { "id": 2, "email": "...", "name": "김견적", "role": "estimator" }
}
```

### 프로젝트

| 메서드 | 경로 | 설명 |
|--------|------|------|
| GET | `/api/projects/` | 프로젝트 목록 (내 계정, 비이력) |
| POST | `/api/projects/` | 프로젝트 생성 |
| GET | `/api/projects/{id}` | 프로젝트 상세 |
| GET | `/api/projects/{id}/costs` | 공종별 단가 목록 |
| POST | `/api/projects/{id}/upload` | Excel 내역서 업로드 |
| DELETE | `/api/projects/{id}` | 프로젝트 삭제 |

**업로드 응답 예시:**
```json
{
  "message": "업로드 완료. 정규화 처리 중입니다.",
  "detected_sheet": "건축내역",
  "row_count": 1423,
  "has_std_code": false,
  "warnings": []
}
```

---

## 에러 처리

| 상황 | HTTP 코드 | 응답 |
|------|-----------|------|
| 잘못된 자격증명 | 401 | `"이메일 또는 비밀번호가 올바르지 않습니다."` |
| 토큰 없음 / 만료 | 401 | `"인증 정보가 유효하지 않습니다."` |
| xlsx 아닌 파일 업로드 | 400 | `"xlsx 또는 xls 파일만 업로드 가능합니다."` |
| 시트 탐지 실패 | 422 | `"내역서 시트를 찾을 수 없습니다."` |
| 존재하지 않는 프로젝트 | 404 | `"프로젝트를 찾을 수 없습니다."` |

---

## 보안 (PRD 08섹션)

- JWT 토큰: HS256, 만료 8시간
- 모든 API 엔드포인트: `Depends(get_current_user)` 필수
- AuditLog: 파일 업로드·조회·삭제 전 이벤트 자동 기록
- 사내 데이터는 외부 LLM API 미전송 — 임베딩 모델 온프레미스 실행

---

## 완료 조건 (PRD Phase 1)

- [x] API 4종 200 응답 확인
- [x] 파일 업로드 백그라운드 정규화 처리
- [x] 인증 / 인가 동작 확인

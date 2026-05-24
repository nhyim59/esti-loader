"""
Excel 업로드 파이프라인 — PRD Phase 1 스펙
- 시트명 패턴 매칭 (건축내역, 건축내역(기본) 등)
- 헤더 위치 자동 탐지
- 병합 셀 / #REF! 오류 처리
- 표준공종코드 유무 자동 판별 → fuzzy 매핑
"""
import re
import io
from typing import Optional
import pandas as pd
import openpyxl
from dataclasses import dataclass, field


SHEET_PATTERNS = [
    r"건축내역",
    r"건축\s*내역\s*[\(\（]?기본[\)\）]?",
    r"내역서",
    r"실행내역",
    r"공종내역",
    r"수량내역",
]

HEADER_KEYWORDS = {
    "code": ["공종코드", "코드", "WAEA", "표준코드", "code"],
    "name": ["품명", "공종명", "항목명", "item", "name"],
    "spec": ["규격", "spec", "specification"],
    "unit": ["단위", "unit"],
    "quantity": ["수량", "qty", "quantity"],
    "unit_price": ["단가", "unit price", "단가(원)"],
}


@dataclass
class ParsedRow:
    raw_name: str
    raw_spec: Optional[str]
    unit: Optional[str]
    quantity: float
    unit_price: Optional[float]
    std_code: Optional[str] = None
    row_index: int = 0


@dataclass
class ParseResult:
    rows: list[ParsedRow] = field(default_factory=list)
    detected_sheet: str = ""
    header_row: int = 0
    has_std_code: bool = False
    warnings: list[str] = field(default_factory=list)
    error: Optional[str] = None


def detect_sheet(wb: openpyxl.Workbook) -> Optional[str]:
    for sheet_name in wb.sheetnames:
        for pattern in SHEET_PATTERNS:
            if re.search(pattern, sheet_name, re.IGNORECASE):
                return sheet_name
    # 첫 번째 시트 fallback
    if wb.sheetnames:
        return wb.sheetnames[0]
    return None


def detect_header_row(ws, max_scan: int = 20) -> tuple[int, dict]:
    """헤더 행 번호와 컬럼 인덱스 매핑 반환"""
    for row_idx in range(1, max_scan + 1):
        row_values = []
        for cell in ws[row_idx]:
            val = str(cell.value or "").strip()
            row_values.append(val.lower())

        col_map = {}
        for col_key, keywords in HEADER_KEYWORDS.items():
            for col_idx, val in enumerate(row_values):
                if any(kw.lower() in val for kw in keywords):
                    col_map[col_key] = col_idx
                    break

        if "name" in col_map and "quantity" in col_map:
            return row_idx, col_map

    return 1, {}


def clean_cell(value) -> str:
    if value is None:
        return ""
    s = str(value).strip()
    if s in ("#REF!", "#NAME?", "#VALUE!", "#N/A", "#DIV/0!"):
        return ""
    return s


def parse_excel(file_bytes: bytes) -> ParseResult:
    result = ParseResult()
    try:
        wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True)
    except Exception as e:
        result.error = f"Excel 파일 열기 실패: {e}"
        return result

    sheet_name = detect_sheet(wb)
    if not sheet_name:
        result.error = "내역서 시트를 찾을 수 없습니다."
        return result

    result.detected_sheet = sheet_name
    ws = wb[sheet_name]

    header_row, col_map = detect_header_row(ws)
    result.header_row = header_row

    if not col_map.get("name") is not None:
        result.warnings.append("품명 컬럼을 탐지하지 못했습니다. 수동 매핑이 필요합니다.")

    result.has_std_code = "code" in col_map

    for row_idx, row in enumerate(ws.iter_rows(min_row=header_row + 1, values_only=True), start=header_row + 1):
        if all(v is None for v in row):
            continue

        def get(key: str):
            col = col_map.get(key)
            if col is None or col >= len(row):
                return None
            return row[col]

        raw_name = clean_cell(get("name"))
        if not raw_name:
            continue

        try:
            qty_raw = get("quantity")
            qty = float(str(qty_raw).replace(",", "")) if qty_raw else 0.0
        except (ValueError, TypeError):
            qty = 0.0

        try:
            price_raw = get("unit_price")
            unit_price = float(str(price_raw).replace(",", "")) if price_raw else None
        except (ValueError, TypeError):
            unit_price = None

        std_code_raw = clean_cell(get("code")) if result.has_std_code else None
        std_code = std_code_raw if (std_code_raw and re.match(r"WAE[A-Z]\d{3}", std_code_raw)) else None

        result.rows.append(ParsedRow(
            raw_name=raw_name,
            raw_spec=clean_cell(get("spec")) or None,
            unit=clean_cell(get("unit")) or None,
            quantity=qty,
            unit_price=unit_price,
            std_code=std_code,
            row_index=row_idx,
        ))

    if not result.rows:
        result.warnings.append("파싱된 항목이 없습니다. 시트 구조를 확인해 주세요.")

    return result

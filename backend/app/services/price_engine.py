"""
AI 단가 엔진 — PRD Phase 2 스펙
1) KNN 유사 프로젝트 retrieval (지역·세대수·마감수준 기준)
2) 공사 속성 유사도 가중평균 단가 산정
3) 외부 지표(노임/자재/물가) 시계열 조정
4) 이상치 탐지 (±15% 편차)
"""
from __future__ import annotations
import math
from datetime import date
from typing import Optional
from sqlalchemy.orm import Session
from sklearn.neighbors import NearestNeighbors
import numpy as np

from ..models import Project, ConstructionCost, HistoricalBenchmark, MarketIndex, ItemMaster
from ..models.project import FinishLevel, ProjectStatus
from ..models.benchmark import IndexType


FINISH_LEVEL_NUM = {FinishLevel.BASIC: 0, FinishLevel.STANDARD: 1, FinishLevel.PREMIUM: 2}
ANOMALY_THRESHOLD = 0.15  # ±15%

# 공종 유형별 외부 지표 가중치 (PRD 스펙: 철근·레미콘=자재지수, 노무·외주=노임지수)
MATERIAL_CODES = {"WAEC001", "WAEC003", "WAEC004", "WAES001", "WAES002", "WAEB001", "WAEB002"}
LABOR_CODES = {"WAEA001", "WAEA002", "WAEA003", "WAEW001", "WAEW002"}


def _get_latest_index(db: Session, index_type: IndexType, ref_year: int) -> float:
    """ref_year 기준 해당 지표의 최신 값 조회"""
    idx = db.query(MarketIndex).filter(
        MarketIndex.index_type == index_type,
        MarketIndex.date <= date(ref_year, 12, 31),
    ).order_by(MarketIndex.date.desc()).first()
    return idx.value if idx else 100.0


def _base_index(db: Session, index_type: IndexType) -> float:
    """기준 시점(2021년) 지표 값"""
    idx = db.query(MarketIndex).filter(
        MarketIndex.index_type == index_type,
        MarketIndex.date >= date(2021, 1, 1),
    ).order_by(MarketIndex.date.asc()).first()
    return idx.value if idx else 100.0


def _time_adjustment_factor(db: Session, std_code: str, from_year: int, to_year: int) -> float:
    """from_year → to_year 단가 조정 계수"""
    if from_year == to_year:
        return 1.0

    if std_code in MATERIAL_CODES:
        itype = IndexType.MATERIAL
    elif std_code in LABOR_CODES:
        itype = IndexType.LABOR
    else:
        itype = IndexType.PPI

    val_from = _get_latest_index(db, itype, from_year)
    val_to = _get_latest_index(db, itype, to_year)
    if val_from == 0:
        return 1.0
    return val_to / val_from


def _project_to_feature(proj: Project) -> np.ndarray:
    """프로젝트를 KNN 피처 벡터로 변환"""
    region_hash = hash(proj.region_code) % 17  # 지역 해시 (17개 지역)
    finish_num = FINISH_LEVEL_NUM.get(proj.finish_level, 1)
    scale = proj.total_households / 1000  # 정규화
    return np.array([region_hash / 17, finish_num / 2, scale])


def retrieve_similar_projects(
    target: Project,
    db: Session,
    k: int = 5,
) -> list[tuple[Project, float]]:
    """KNN으로 유사 과거 프로젝트 k개 반환 (project, similarity_score)"""
    hist_projects = db.query(Project).filter(Project.is_historical == 1).all()
    if not hist_projects:
        return []

    features = np.array([_project_to_feature(p) for p in hist_projects])
    target_feat = _project_to_feature(target).reshape(1, -1)

    n_neighbors = min(k, len(hist_projects))
    nn = NearestNeighbors(n_neighbors=n_neighbors, metric="euclidean")
    nn.fit(features)
    distances, indices = nn.kneighbors(target_feat)

    result = []
    for dist, idx in zip(distances[0], indices[0]):
        similarity = 1 / (1 + dist)  # 거리를 유사도로 변환
        result.append((hist_projects[idx], round(similarity, 4)))
    return result


def estimate_unit_price(
    std_code_id: int,
    target_project: Project,
    similar_projects: list[tuple[Project, float]],
    db: Session,
    target_year: int = 2026,
) -> tuple[Optional[float], list[dict]]:
    """
    단가 추정 + 산출 근거 반환
    Returns: (estimated_price, source_refs)
    """
    item = db.query(ItemMaster).filter(ItemMaster.id == std_code_id).first()
    if not item:
        return None, []

    weighted_sum = 0.0
    weight_total = 0.0
    source_refs = []

    for proj, similarity in similar_projects:
        cost = db.query(ConstructionCost).filter(
            ConstructionCost.project_id == proj.id,
            ConstructionCost.std_code_id == std_code_id,
        ).first()
        if not cost or not cost.original_unit_price:
            continue

        adj_factor = _time_adjustment_factor(db, item.std_code, proj.year, target_year)
        adjusted_price = cost.original_unit_price * adj_factor

        weighted_sum += adjusted_price * similarity
        weight_total += similarity

        source_refs.append({
            "project_id": proj.id,
            "project_title": proj.title,
            "year": proj.year,
            "region": proj.region_code,
            "original_price": round(cost.original_unit_price, 4),
            "adjusted_price": round(adjusted_price, 4),
            "adj_factor": round(adj_factor, 4),
            "similarity": similarity,
        })

    if weight_total == 0:
        # HistoricalBenchmark fallback
        bench = db.query(HistoricalBenchmark).filter(
            HistoricalBenchmark.std_code_id == std_code_id,
        ).order_by(HistoricalBenchmark.year.desc()).first()
        if bench:
            adj_factor = _time_adjustment_factor(db, item.std_code, bench.year, target_year)
            return round(bench.avg_unit_price * adj_factor, 4), []
        return None, []

    estimated = weighted_sum / weight_total
    return round(estimated, 4), source_refs[:3]  # 상위 3개 근거만 저장


def detect_anomaly(
    estimated_price: float,
    std_code_id: int,
    project_year: int,
    region_code: str,
    db: Session,
) -> tuple[bool, Optional[float]]:
    """
    이상치 탐지 — 과거 분포 대비 ±15% 초과 시 이상치
    Returns: (is_anomaly, deviation_percent)
    """
    bench = db.query(HistoricalBenchmark).filter(
        HistoricalBenchmark.std_code_id == std_code_id,
    ).order_by(HistoricalBenchmark.year.desc()).first()

    if not bench or bench.avg_unit_price == 0:
        return False, None

    item = db.query(ItemMaster).filter(ItemMaster.id == std_code_id).first()
    std_code = item.std_code if item else ""
    adj_factor = _time_adjustment_factor(db, std_code, bench.year, project_year)
    expected_price = bench.avg_unit_price * adj_factor

    deviation = (estimated_price - expected_price) / expected_price
    is_anomaly = abs(deviation) > ANOMALY_THRESHOLD
    return is_anomaly, round(deviation * 100, 2)


def run_price_engine(project_id: int, db: Session) -> dict:
    """
    메인 단가 엔진 실행
    - 유사 프로젝트 검색
    - 공종별 단가 추정
    - 이상치 탐지
    - DB 업데이트
    """
    project = db.query(Project).filter(Project.id == project_id, Project.is_historical == 0).first()
    if not project:
        return {"error": "프로젝트를 찾을 수 없습니다."}

    similar = retrieve_similar_projects(project, db, k=5)

    costs = db.query(ConstructionCost).filter(ConstructionCost.project_id == project_id).all()
    if not costs:
        return {"error": "수량 내역서가 없습니다. 먼저 Excel을 업로드해 주세요."}

    filled_count = 0
    anomaly_count = 0

    for cost in costs:
        estimated, refs = estimate_unit_price(
            cost.std_code_id, project, similar, db, target_year=project.year
        )
        if estimated is None:
            continue

        is_anomaly, deviation = detect_anomaly(
            estimated, cost.std_code_id, project.year, project.region_code, db
        )

        cost.unit_price = estimated
        cost.source_refs = refs
        cost.is_anomaly = 1 if is_anomaly else 0
        cost.anomaly_deviation = deviation
        filled_count += 1
        if is_anomaly:
            anomaly_count += 1

    project.status = ProjectStatus.READY
    db.commit()

    total_cost = sum(
        (c.unit_price or 0) * c.quantity
        for c in costs if c.unit_price
    )

    return {
        "project_id": project_id,
        "similar_projects": [{"id": p.id, "title": p.title, "similarity": s} for p, s in similar],
        "filled_count": filled_count,
        "anomaly_count": anomaly_count,
        "total_estimated_cost": round(total_cost, 0),
        "cost_per_household": round(total_cost / project.total_households, 0) if project.total_households else 0,
    }

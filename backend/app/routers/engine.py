from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session
from ..database import get_db
from ..services.price_engine import run_price_engine
from ..services.simulation import run_simulation
from ..services.report import generate_html_report
from ..models import Project, ConstructionCost, AuditLog
from .auth import get_current_user
from ..models import User

router = APIRouter(prefix="/engine", tags=["engine"])


@router.post("/run/{project_id}")
def run_engine(project_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """AI 단가 엔진 실행 — KNN 유사 프로젝트 + 외부 지표 시계열 조정"""
    result = run_price_engine(project_id, db)
    if "error" in result:
        raise HTTPException(status_code=422, detail=result["error"])
    db.add(AuditLog(user_id=current_user.id, action="ENGINE_RUN", target=f"project:{project_id}"))
    db.commit()
    return result


@router.get("/anomalies/{project_id}")
def get_anomalies(project_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """이상치 공종만 반환 (±15% 편차 초과)"""
    costs = db.query(ConstructionCost).filter(
        ConstructionCost.project_id == project_id,
        ConstructionCost.is_anomaly == 1,
    ).all()
    return [_cost_summary(c, db) for c in costs]


class SimulationRequest(BaseModel):
    bid_price_multiplier: float = 1.0
    labor_rate_multiplier: float = 1.0
    material_rate_multiplier: float = 1.0


@router.post("/simulate/{project_id}")
def simulate(project_id: int, req: SimulationRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """수익성 시뮬레이션"""
    result = run_simulation(
        project_id,
        req.bid_price_multiplier,
        req.labor_rate_multiplier,
        req.material_rate_multiplier,
        db,
    )
    if "error" in result:
        raise HTTPException(status_code=422, detail=result["error"])
    return result


@router.get("/report/{project_id}", response_class=HTMLResponse)
def get_report(project_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """HTML 원가 산정 보고서 생성"""
    db.add(AuditLog(user_id=current_user.id, action="REPORT_DOWNLOAD", target=f"project:{project_id}"))
    db.commit()
    return generate_html_report(project_id, db)


@router.get("/cost-trend/{std_code}")
def cost_trend(std_code: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """공종별 단가 추이 (차트용) — 연도별 가중평균으로 집계"""
    from ..models import HistoricalBenchmark, ItemMaster
    item = db.query(ItemMaster).filter(ItemMaster.std_code == std_code).first()
    if not item:
        raise HTTPException(status_code=404, detail="공종코드를 찾을 수 없습니다.")
    benches = db.query(HistoricalBenchmark).filter(
        HistoricalBenchmark.std_code_id == item.id,
    ).order_by(HistoricalBenchmark.year.asc()).all()

    # 연도별 가중평균 집계 (지역·규모 조합 중복 제거)
    from collections import defaultdict
    year_data: dict[int, dict] = defaultdict(lambda: {"weight_sum": 0.0, "price_sum": 0.0, "count": 0})
    for b in benches:
        w = b.sample_count or 1
        year_data[b.year]["price_sum"] += b.avg_unit_price * w
        year_data[b.year]["weight_sum"] += w
        year_data[b.year]["count"] += w

    return [
        {
            "year": year,
            "avg_price": round(d["price_sum"] / d["weight_sum"], 2) if d["weight_sum"] else 0,
            "sample_count": d["count"],
        }
        for year, d in sorted(year_data.items())
    ]


def _cost_summary(cost: ConstructionCost, db: Session) -> dict:
    from ..models import ItemMaster
    item = db.query(ItemMaster).filter(ItemMaster.id == cost.std_code_id).first()
    return {
        "id": cost.id,
        "std_code": item.std_code if item else None,
        "item_name": item.item_name if item else None,
        "category": item.category if item else None,
        "quantity": cost.quantity,
        "unit_price": cost.unit_price,
        "anomaly_deviation": cost.anomaly_deviation,
        "source_refs": cost.source_refs,
    }

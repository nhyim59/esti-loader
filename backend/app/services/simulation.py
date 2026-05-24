"""수익성 시뮬레이션 서비스 — S-004"""
from sqlalchemy.orm import Session
from ..models import Project, ConstructionCost, Scenario
from ..models.construction import ItemMaster


LABOR_CATEGORIES = {"토공사", "철근콘크리트", "조적공사", "미장공사", "공통가설"}
MATERIAL_CATEGORIES = {"방수공사", "단열공사", "창호공사", "타일공사", "수장공사", "외장공사"}


def run_simulation(
    project_id: int,
    bid_price_multiplier: float,
    labor_rate_multiplier: float,
    material_rate_multiplier: float,
    db: Session,
) -> dict:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        return {"error": "프로젝트를 찾을 수 없습니다."}

    costs = db.query(ConstructionCost).filter(ConstructionCost.project_id == project_id).all()
    if not costs:
        return {"error": "단가 데이터가 없습니다."}

    total_base = 0.0
    adjusted_total = 0.0

    for cost in costs:
        if not cost.unit_price:
            continue
        item = db.query(ItemMaster).filter(ItemMaster.id == cost.std_code_id).first()
        category = item.category if item else ""

        base_cost = cost.unit_price * cost.quantity
        if category in LABOR_CATEGORIES:
            adj_cost = base_cost * labor_rate_multiplier
        elif category in MATERIAL_CATEGORIES:
            adj_cost = base_cost * material_rate_multiplier
        else:
            adj_cost = base_cost

        total_base += base_cost
        adjusted_total += adj_cost

    bid_price = total_base * bid_price_multiplier
    margin = bid_price - adjusted_total
    margin_rate = (margin / bid_price * 100) if bid_price > 0 else 0.0

    scenario = Scenario(
        project_id=project_id,
        variables={
            "bid_price_multiplier": bid_price_multiplier,
            "labor_rate_multiplier": labor_rate_multiplier,
            "material_rate_multiplier": material_rate_multiplier,
        },
        total_cost=round(adjusted_total, 0),
        margin_rate=round(margin_rate, 4),
    )
    db.add(scenario)
    db.commit()
    db.refresh(scenario)

    return {
        "scenario_id": scenario.id,
        "bid_price": round(bid_price, 0),
        "total_cost": round(adjusted_total, 0),
        "margin": round(margin, 0),
        "margin_rate": round(margin_rate, 2),
        "cost_per_household": round(adjusted_total / project.total_households, 0) if project.total_households else 0,
        "variables": scenario.variables,
    }

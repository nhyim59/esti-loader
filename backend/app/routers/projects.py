from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from ..database import get_db
from ..models import Project, UnitMix, ConstructionCost, ItemMaster, AuditLog
from ..models.project import ProjectStatus, FinishLevel
from ..pipeline.excel_parser import parse_excel
from ..pipeline.code_mapper import map_code
from .auth import get_current_user
from ..models import User

router = APIRouter(prefix="/projects", tags=["projects"])


class ProjectCreate(BaseModel):
    title: str
    location: str
    region_code: str
    total_gfa: float
    total_households: int
    finish_level: FinishLevel = FinishLevel.STANDARD
    construction_period_months: Optional[int] = None
    year: int


class ProjectOut(BaseModel):
    id: int
    title: str
    location: str
    region_code: str
    total_gfa: float
    total_households: int
    finish_level: str
    status: str
    year: int
    cost_count: int = 0

    class Config:
        from_attributes = True


@router.get("/", response_model=list[ProjectOut])
def list_projects(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    projects = db.query(Project).filter(Project.is_historical == 0).order_by(Project.id.desc()).all()
    result = []
    for p in projects:
        out = ProjectOut.model_validate(p)
        out.cost_count = len(p.construction_costs)
        result.append(out)
    return result


@router.post("/", response_model=ProjectOut)
def create_project(data: ProjectCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    proj = Project(**data.model_dump(), status=ProjectStatus.UPLOADING, is_historical=0)
    db.add(proj)
    db.commit()
    db.refresh(proj)
    _audit(db, current_user.id, "PROJECT_CREATE", f"project:{proj.id}")
    return ProjectOut.model_validate(proj)


@router.post("/{project_id}/upload")
async def upload_excel(
    project_id: int,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    proj = _get_project(project_id, db)
    if not file.filename.endswith((".xlsx", ".xls")):
        raise HTTPException(status_code=400, detail="xlsx 또는 xls 파일만 업로드 가능합니다.")

    contents = await file.read()
    result = parse_excel(contents)

    if result.error:
        raise HTTPException(status_code=422, detail=result.error)

    proj.status = ProjectStatus.ANALYZING
    db.commit()

    _audit(db, current_user.id, "FILE_UPLOAD", f"project:{project_id}", f"sheet:{result.detected_sheet}, rows:{len(result.rows)}")

    background_tasks.add_task(_process_rows, project_id, result, db)

    return {
        "message": "업로드 완료. 정규화 처리 중입니다.",
        "detected_sheet": result.detected_sheet,
        "row_count": len(result.rows),
        "has_std_code": result.has_std_code,
        "warnings": result.warnings,
    }


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return ProjectOut.model_validate(_get_project(project_id, db))


@router.get("/{project_id}/costs")
def get_costs(project_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _get_project(project_id, db)
    costs = db.query(ConstructionCost).filter(ConstructionCost.project_id == project_id).all()
    return [_cost_to_dict(c, db) for c in costs]


@router.delete("/{project_id}")
def delete_project(project_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    proj = _get_project(project_id, db)
    db.delete(proj)
    db.commit()
    _audit(db, current_user.id, "PROJECT_DELETE", f"project:{project_id}")
    return {"message": "삭제되었습니다."}


def _get_project(project_id: int, db: Session) -> Project:
    proj = db.query(Project).filter(Project.id == project_id, Project.is_historical == 0).first()
    if not proj:
        raise HTTPException(status_code=404, detail="프로젝트를 찾을 수 없습니다.")
    return proj


def _process_rows(project_id: int, parse_result, db: Session):
    """백그라운드: 파싱된 행을 DB에 저장 + 코드 매핑"""
    for row in parse_result.rows:
        if row.std_code:
            item = db.query(ItemMaster).filter(ItemMaster.std_code == row.std_code).first()
            std_code_id = item.id if item else None
            similarity = 1.0
        else:
            mapped = map_code(row.raw_name, row.raw_spec, db)
            std_code_id = mapped[0] if mapped else None
            similarity = mapped[1] if mapped else 0.0

        if std_code_id is None:
            std_code_id = _fallback_code_id(db)

        db.add(ConstructionCost(
            project_id=project_id,
            std_code_id=std_code_id,
            quantity=row.quantity,
            unit_price=row.unit_price,
            original_unit_price=row.unit_price,
            source_refs=None,
        ))

    proj = db.query(Project).filter(Project.id == project_id).first()
    if proj:
        proj.status = ProjectStatus.READY
    db.commit()


def _fallback_code_id(db: Session) -> int:
    item = db.query(ItemMaster).first()
    return item.id if item else 1


def _cost_to_dict(cost: ConstructionCost, db: Session) -> dict:
    item = db.query(ItemMaster).filter(ItemMaster.id == cost.std_code_id).first()
    return {
        "id": cost.id,
        "std_code": item.std_code if item else None,
        "category": item.category if item else None,
        "subcategory": item.subcategory if item else None,
        "item_name": item.item_name if item else None,
        "spec": item.spec if item else None,
        "unit": item.unit if item else None,
        "quantity": cost.quantity,
        "unit_price": cost.unit_price,
        "is_anomaly": cost.is_anomaly,
        "anomaly_deviation": cost.anomaly_deviation,
        "source_refs": cost.source_refs,
        "manual_override": cost.manual_override,
    }


def _audit(db: Session, user_id: int, action: str, target: str, detail: str = None):
    db.add(AuditLog(user_id=user_id, action=action, target=target, detail=detail))
    db.commit()

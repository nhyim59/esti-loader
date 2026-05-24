from sqlalchemy import Column, Integer, String, Float, ForeignKey, Enum
from sqlalchemy.orm import relationship
import enum
from .base import Base, TimestampMixin


class FinishLevel(str, enum.Enum):
    BASIC = "basic"
    STANDARD = "standard"
    PREMIUM = "premium"


class ProjectStatus(str, enum.Enum):
    UPLOADING = "uploading"
    ANALYZING = "analyzing"
    READY = "ready"
    CONFIRMED = "confirmed"


class Project(Base, TimestampMixin):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    location = Column(String(100), nullable=False)
    region_code = Column(String(20), nullable=False)
    total_gfa = Column(Float, nullable=False)  # 연면적 m²
    total_households = Column(Integer, nullable=False)
    finish_level = Column(Enum(FinishLevel), nullable=False, default=FinishLevel.STANDARD)
    construction_period_months = Column(Integer, nullable=True)
    status = Column(Enum(ProjectStatus), nullable=False, default=ProjectStatus.UPLOADING)
    year = Column(Integer, nullable=False)
    is_historical = Column(Integer, default=0)  # 1 = 과거 이력 데이터

    unit_mixes = relationship("UnitMix", back_populates="project", cascade="all, delete-orphan")
    construction_costs = relationship("ConstructionCost", back_populates="project", cascade="all, delete-orphan")
    scenarios = relationship("Scenario", back_populates="project", cascade="all, delete-orphan")


class UnitMix(Base):
    __tablename__ = "unit_mixes"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    type_name = Column(String(20), nullable=False)  # 59A, 74B, 84A 등
    area = Column(Float, nullable=False)  # 전용면적 m²
    count = Column(Integer, nullable=False)

    project = relationship("Project", back_populates="unit_mixes")

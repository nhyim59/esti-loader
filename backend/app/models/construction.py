from sqlalchemy import Column, Integer, String, Float, ForeignKey, JSON, Text
from sqlalchemy.orm import relationship
from .base import Base, TimestampMixin


class ItemMaster(Base):
    __tablename__ = "item_masters"

    id = Column(Integer, primary_key=True, index=True)
    std_code = Column(String(20), unique=True, nullable=False, index=True)  # WAEA001 등
    category = Column(String(50), nullable=False)      # 공종 대분류
    subcategory = Column(String(50), nullable=False)   # 공종 소분류
    item_name = Column(String(200), nullable=False)    # 품명
    spec = Column(String(200), nullable=True)          # 규격
    unit = Column(String(20), nullable=False)          # 단위

    construction_costs = relationship("ConstructionCost", back_populates="item_master")
    code_mappings = relationship("CodeMapping", back_populates="item_master")
    benchmarks = relationship("HistoricalBenchmark", back_populates="item_master")


class ConstructionCost(Base, TimestampMixin):
    __tablename__ = "construction_costs"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    std_code_id = Column(Integer, ForeignKey("item_masters.id"), nullable=False)
    quantity = Column(Float, nullable=False)
    unit_price = Column(Float, nullable=True)           # 추정/확정 단가
    original_unit_price = Column(Float, nullable=True)  # 원본 단가 (이력 데이터)
    source_refs = Column(JSON, nullable=True)           # 참조 현장·지표 근거
    is_anomaly = Column(Integer, default=0)             # 이상치 플래그
    anomaly_deviation = Column(Float, nullable=True)    # 편차 %
    manual_override = Column(Integer, default=0)        # 수동 입력 여부

    project = relationship("Project", back_populates="construction_costs")
    item_master = relationship("ItemMaster", back_populates="construction_costs")


class CodeMapping(Base):
    __tablename__ = "code_mappings"

    id = Column(Integer, primary_key=True, index=True)
    raw_name = Column(String(200), nullable=False)
    raw_spec = Column(String(200), nullable=True)
    std_code_id = Column(Integer, ForeignKey("item_masters.id"), nullable=False)
    similarity_score = Column(Float, nullable=False)

    item_master = relationship("ItemMaster", back_populates="code_mappings")

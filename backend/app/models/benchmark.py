from sqlalchemy import Column, Integer, String, Float, ForeignKey, Date, Enum
from sqlalchemy.orm import relationship
import enum
from .base import Base


class IndexType(str, enum.Enum):
    LABOR = "labor"       # 노임단가
    MATERIAL = "material" # 자재가격지수
    PPI = "ppi"           # 생산자물가지수(건설업)
    MINIMUM_WAGE = "minimum_wage"
    MARKET_STANDARD = "market_standard"  # 표준시장단가


class HistoricalBenchmark(Base):
    __tablename__ = "historical_benchmarks"

    id = Column(Integer, primary_key=True, index=True)
    std_code_id = Column(Integer, ForeignKey("item_masters.id"), nullable=False)
    year = Column(Integer, nullable=False)
    region = Column(String(20), nullable=False)
    project_scale = Column(String(20), nullable=False)  # small/medium/large
    avg_unit_price = Column(Float, nullable=False)
    stddev = Column(Float, nullable=True)
    sample_count = Column(Integer, nullable=False, default=1)

    item_master = relationship("ItemMaster", back_populates="benchmarks")


class MarketIndex(Base):
    __tablename__ = "market_indices"

    id = Column(Integer, primary_key=True, index=True)
    index_type = Column(Enum(IndexType), nullable=False)
    date = Column(Date, nullable=False)
    value = Column(Float, nullable=False)
    source = Column(String(100), nullable=False)

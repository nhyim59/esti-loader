from sqlalchemy import Column, Integer, String, Float
from .base import Base


class Partner(Base):
    __tablename__ = "partners"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    category = Column(String(50), nullable=False)
    contract_count = Column(Integer, default=0)
    avg_bid_rate = Column(Float, nullable=True)
    quality_score = Column(Float, nullable=True)

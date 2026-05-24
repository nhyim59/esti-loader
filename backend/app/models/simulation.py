from sqlalchemy import Column, Integer, Float, ForeignKey, JSON, DateTime, func
from sqlalchemy.orm import relationship
from .base import Base


class Scenario(Base):
    __tablename__ = "scenarios"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    variables = Column(JSON, nullable=False)  # {"bid_price": 1.0, "labor_rate": 1.0, "material_rate": 1.0}
    total_cost = Column(Float, nullable=False)
    margin_rate = Column(Float, nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    project = relationship("Project", back_populates="scenarios")

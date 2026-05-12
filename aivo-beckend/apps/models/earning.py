import uuid

from sqlalchemy import Column, DateTime, ForeignKey,Numeric
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
 
from apps.database import Base
# ─── Earning ──────────────────────────────────────────────────────────────────
class Earning(Base):
    __tablename__ = "earnings"
 
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    driver_id = Column(UUID(as_uuid=True), ForeignKey("drivers.id", ondelete="CASCADE"), nullable=False)
    trip_id = Column(UUID(as_uuid=True), ForeignKey("trips.id", ondelete="SET NULL"), nullable=True)
    amount = Column(Numeric(12, 2), nullable=False)
    platform_fee = Column(Numeric(12, 2), default=0)
    net_amount = Column(Numeric(12, 2), nullable=False)
    earned_at = Column(DateTime(timezone=True), server_default=func.now())
 
    # Relations
    driver = relationship("Driver", back_populates="earnings")
    trip = relationship("Trip", back_populates="earning")
 
 
import uuid

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, SmallInteger, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
 
from apps.database import Base

#  ─── Vehicle ──────────────────────────────────────────────────────────────────
class Vehicle(Base):
    __tablename__ = "vehicles"
 
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    driver_id = Column(UUID(as_uuid=True), ForeignKey("drivers.id", ondelete="CASCADE"), nullable=False)
    make = Column(String(50), nullable=False)   
    model = Column(String(50), nullable=False)
    year = Column(SmallInteger, nullable=True)
    plate_number = Column(String(20), unique=True, nullable=False)
    color = Column(String(30), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
 
    # Relations
    driver       = relationship("Driver", back_populates="vehicles")
 
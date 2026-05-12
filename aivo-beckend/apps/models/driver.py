import uuid

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from apps.database import Base


# ─── Driver ───────────────────────────────────────────────────────────────────
class Driver(Base):
    __tablename__ = "drivers"

    id             = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id        = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    license_number = Column(String(50), nullable=True)
    rating         = Column(Numeric(3, 2), default=5.00)
    is_online      = Column(Boolean, default=False)
    current_lat    = Column(Numeric(10, 8), nullable=True)
    current_lng    = Column(Numeric(11, 8), nullable=True)
    total_trips    = Column(Integer, default=0)
    created_at     = Column(DateTime(timezone=True), server_default=func.now())

    # Relations
    user               = relationship("User", back_populates="driver")
    trips              = relationship("Trip", back_populates="driver")
    earnings           = relationship("Earning", back_populates="driver")
    vehicles           = relationship("Vehicle", back_populates="driver")
    emergency_contacts = relationship(
        "EmergencyContact",
        back_populates="driver",
        cascade="all, delete-orphan",
    )
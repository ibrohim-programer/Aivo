import uuid

# ✅ from enum import Enum OLIB TASHLANDI — TripStatus user.py dan keladi
from sqlalchemy import Column, DateTime, Enum, ForeignKey, Integer, Numeric
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from apps.models.user import TripStatus   # ✅ import qilingan
from apps.database import Base


# ─── Trip ─────────────────────────────────────────────────────────────────────
class Trip(Base):
    __tablename__ = "trips"

    id             = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    driver_id      = Column(UUID(as_uuid=True), ForeignKey("drivers.id", ondelete="SET NULL"), nullable=True)
    start_location = Column(JSONB, nullable=False)   # {lat, lng, address}
    end_location   = Column(JSONB, nullable=True)    # {lat, lng, address}
    status         = Column(Enum(TripStatus), default=TripStatus.pending)
    distance_km    = Column(Numeric(8, 2), nullable=True)
    duration_min   = Column(Integer, nullable=True)
    started_at     = Column(DateTime(timezone=True), nullable=True)
    ended_at       = Column(DateTime(timezone=True), nullable=True)
    created_at     = Column(DateTime(timezone=True), server_default=func.now())

    # Relations
    driver  = relationship("Driver", back_populates="trips")
    earning = relationship("Earning", back_populates="trip", uselist=False)
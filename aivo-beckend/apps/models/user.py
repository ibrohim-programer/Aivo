import uuid
from enum import Enum as PyEnum

from sqlalchemy import Boolean, Column, DateTime, Enum, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from apps.database import Base


# ─── Enums ────────────────────────────────────────────────────────────────────
class UserRole(str, PyEnum):
    driver = "driver"
    admin  = "admin"


class TripStatus(str, PyEnum):
    pending   = "pending"
    active    = "active"
    completed = "completed"
    cancelled = "cancelled"


# ─── User ─────────────────────────────────────────────────────────────────────
class User(Base):
    __tablename__ = "users"

    id            = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    phone         = Column(String(20), unique=True, nullable=False, index=True)
    password_hash = Column(Text, nullable=False)
    full_name     = Column(String(100), nullable=False)
    role          = Column(Enum(UserRole), default=UserRole.driver, nullable=False)
    language      = Column(String(5), default="uz")
    is_active     = Column(Boolean, default=True)
    fcm_token     = Column(Text, nullable=True)   # Firebase push notification tokeni
    created_at    = Column(DateTime(timezone=True), server_default=func.now())
    updated_at    = Column(DateTime(timezone=True), onupdate=func.now())

    # Relations
    driver = relationship("Driver", back_populates="user", uselist=False)
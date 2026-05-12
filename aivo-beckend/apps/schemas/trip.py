from pydantic import BaseModel, field_validator
from typing import Optional
from decimal import Decimal
from datetime import datetime


class LocationPoint(BaseModel):
    lat: float
    lng: float
    address: Optional[str] = ""

    def to_dict(self) -> dict:   # ✅ JSONB uchun dict ga o'girish
        return {"lat": self.lat, "lng": self.lng, "address": self.address or ""}


class TripStartRequest(BaseModel):
    start_location: LocationPoint
    end_location: Optional[LocationPoint] = None


class TripEndRequest(BaseModel):
    end_location: LocationPoint
    distance_km: Optional[float] = None
    duration_min: Optional[int] = None


class TripResponse(BaseModel):
    id: str
    driver_id: Optional[str] = None
    start_location: dict
    end_location: Optional[dict] = None
    status: str
    distance_km: Optional[Decimal] = None
    duration_min: Optional[int] = None
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}

    @field_validator("id", mode="before")
    @classmethod
    def convert_id(cls, v) -> str:
        return str(v)

    @field_validator("driver_id", mode="before")
    @classmethod
    def convert_driver_id(cls, v) -> Optional[str]:
        return str(v) if v else None

    @field_validator("status", mode="before")
    @classmethod
    def convert_status(cls, v) -> str:
        return str(v.value) if hasattr(v, "value") else str(v)
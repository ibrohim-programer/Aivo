from pydantic import BaseModel, field_validator
from typing import Optional
from datetime import datetime


class VehicleCreateRequest(BaseModel):
    make: str
    model: str
    year: Optional[int] = None
    plate_number: str
    color: Optional[str] = None


class VehicleUpdateRequest(BaseModel):
    make: Optional[str] = None
    model: Optional[str] = None
    year: Optional[int] = None
    plate_number: Optional[str] = None
    color: Optional[str] = None


class VehicleResponse(BaseModel):
    id: str
    driver_id: str
    make: str
    model: str
    year: Optional[int] = None
    plate_number: str
    color: Optional[str] = None
    is_active: bool = True
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}

    @field_validator("id", "driver_id", mode="before")
    @classmethod
    def convert_uuid(cls, v) -> str:
        return str(v)   # ✅ UUID → str
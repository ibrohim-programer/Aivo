from pydantic import BaseModel, field_validator
from typing import Optional
from decimal import Decimal


class DriverResponse(BaseModel):
    id: str
    user_id: str
    license_number: Optional[str] = None
    rating: Optional[Decimal] = None
    is_online: bool = False
    current_lat: Optional[Decimal] = None
    current_lng: Optional[Decimal] = None
    total_trips: int = 0

    # ✅ User modelidan olinadigan maydonlar
    full_name: str = ""
    phone: str = ""
    language: str = "uz"

    model_config = {"from_attributes": True}

    @field_validator("id", "user_id", mode="before")
    @classmethod
    def convert_uuid(cls, v) -> str:
        return str(v)

    @field_validator("full_name", mode="before")
    @classmethod
    def get_full_name(cls, v, info) -> str:
        # Driver obyektidan user.full_name ni olish
        if v is None:
            return ""
        return str(v)

    @classmethod
    def from_driver(cls, driver):
        """Driver + User ma'lumotlarini birlashtiradi"""
        return cls(
            id=str(driver.id),
            user_id=str(driver.user_id),
            license_number=driver.license_number,
            rating=driver.rating,
            is_online=driver.is_online or False,
            current_lat=driver.current_lat,
            current_lng=driver.current_lng,
            total_trips=driver.total_trips or 0,
            full_name=driver.user.full_name if driver.user else "",
            phone=driver.user.phone if driver.user else "",
            language=driver.user.language if driver.user else "uz",
        )


class DriverProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    language: Optional[str] = None
    license_number: Optional[str] = None

    @field_validator("language", mode="before")
    @classmethod
    def validate_language(cls, v):
        if v is None:
            return v
        allowed = ["uz", "ru", "en"]
        if str(v) not in allowed:
            raise ValueError(f"Til faqat {allowed} dan biri bo'lishi kerak")
        return str(v)


class LocationUpdateRequest(BaseModel):
    lat: float
    lng: float


class StatusUpdateRequest(BaseModel):
    is_online: bool
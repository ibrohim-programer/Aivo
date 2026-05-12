from pydantic import BaseModel, field_validator, UUID4
from typing import Optional
import re


class RegisterRequest(BaseModel):
    phone: str
    password: str
    full_name: str
    language: Optional[str] = "uz"

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        pattern = r"^\+998[0-9]{9}$"
        if not re.match(pattern, v):
            raise ValueError("Telefon raqam +998XXXXXXXXX formatida bo'lishi kerak")
        return v

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if len(v) < 6:
            raise ValueError("Parol kamida 6 ta belgidan iborat bo'lishi kerak")
        return v


class LoginRequest(BaseModel):
    phone: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class UserResponse(BaseModel):
    id: str          # ✅ UUID → str ga o'giriladi
    phone: str
    full_name: str
    role: str
    language: str
    is_active: bool

    model_config = {"from_attributes": True}

    @field_validator("id", mode="before")
    @classmethod
    def convert_uuid(cls, v) -> str:
        return str(v)   # ✅ UUID ni avtomatik str ga o'giradi
from typing import Annotated, AsyncGenerator

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from apps.core.security import verify_access_token
from apps.database import get_db          # ✅ get_session → get_db

bearer_scheme = HTTPBearer()


# ─── get_current_user ─────────────────────────────────────────────────────────
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
):
    from apps.models.user import User

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token yaroqsiz yoki muddati tugagan",
        headers={"WWW-Authenticate": "Bearer"},
    )

    token = credentials.credentials
    payload = verify_access_token(token)

    if payload is None:
        raise credentials_exception

    user_id: str = payload.get("sub")
    if user_id is None:
        raise credentials_exception

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if user is None:
        raise credentials_exception

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Foydalanuvchi faol emas",
        )
    return user


# ─── get_current_driver ───────────────────────────────────────────────────────
async def get_current_driver(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from apps.models.driver import Driver

    if current_user.role != "driver":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Faqat haydovchilar uchun ruxsat etilgan",
        )

    result = await db.execute(select(Driver).where(Driver.user_id == current_user.id))
    driver = result.scalar_one_or_none()

    if driver is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Haydovchi profili topilmadi",
        )
    return driver


# ─── get_current_admin ────────────────────────────────────────────────────────
async def get_current_admin(current_user=Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Faqat adminlar uchun ruxsat etilgan",
        )
    return current_user


# ✅ Type aliases — barcha routerlarda qisqa yozuv uchun
CurrentUser = Annotated[object, Depends(get_current_user)]
CurrentDriver = Annotated[object, Depends(get_current_driver)]
AdminUser = Annotated[object, Depends(get_current_admin)]
DBSession = Annotated[AsyncSession, Depends(get_db)]
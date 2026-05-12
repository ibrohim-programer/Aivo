from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from apps.core.dependencies import CurrentUser, DBSession
from apps.models.driver import Driver
from apps.models.user import User
from apps.schemas.driver import (
    DriverResponse,
    DriverProfileUpdate,
    LocationUpdateRequest,
    StatusUpdateRequest,
)

router = APIRouter(prefix="/drivers", tags=["Drivers"])


# ─── O'z profilini olish ──────────────────────────────────────────────────────
@router.get("/me")
async def get_my_driver_profile(current_user: CurrentUser, db: DBSession):
    result = await db.execute(
        select(Driver)
        .where(Driver.user_id == current_user.id)
        .options(selectinload(Driver.user))   # ✅ User ma'lumotlarini ham yuklash
    )
    driver = result.scalar_one_or_none()

    if not driver:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Haydovchi profili topilmadi",
        )

    # ✅ from_driver — Driver + User birlashtiradi
    return DriverResponse.from_driver(driver)


# ─── Profilni yangilash ───────────────────────────────────────────────────────
@router.put("/me")
async def update_my_profile(
    payload: DriverProfileUpdate,
    current_user: CurrentUser,
    db: DBSession,
):
    result = await db.execute(
        select(Driver)
        .where(Driver.user_id == current_user.id)
        .options(selectinload(Driver.user))
    )
    driver = result.scalar_one_or_none()

    if not driver:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Haydovchi topilmadi")

    if payload.full_name:
        current_user.full_name = payload.full_name
    if payload.language:
        current_user.language = payload.language
    if payload.license_number:
        driver.license_number = payload.license_number

    await db.commit()
    await db.refresh(driver)
    return DriverResponse.from_driver(driver)


# ─── Lokatsiyani yangilash ────────────────────────────────────────────────────
@router.patch("/me/location")
async def update_location(
    payload: LocationUpdateRequest,
    current_user: CurrentUser,
    db: DBSession,
):
    result = await db.execute(select(Driver).where(Driver.user_id == current_user.id))
    driver = result.scalar_one_or_none()

    if not driver:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Haydovchi topilmadi")

    driver.current_lat = payload.lat
    driver.current_lng = payload.lng
    await db.commit()

    return {"message": "Lokatsiya yangilandi", "lat": payload.lat, "lng": payload.lng}


# ─── Online/Offline holat ─────────────────────────────────────────────────────
@router.patch("/me/status")
async def update_status(
    payload: StatusUpdateRequest,
    current_user: CurrentUser,
    db: DBSession,
):
    result = await db.execute(select(Driver).where(Driver.user_id == current_user.id))
    driver = result.scalar_one_or_none()

    if not driver:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Haydovchi topilmadi")

    driver.is_online = payload.is_online
    await db.commit()

    state = "online" if payload.is_online else "offline"
    return {"message": f"Holat {state} ga o'zgartirildi", "is_online": payload.is_online}
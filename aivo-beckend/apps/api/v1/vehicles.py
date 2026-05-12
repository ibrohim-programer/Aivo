from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from apps.core.dependencies import CurrentUser, DBSession
from apps.models.driver import Driver
from apps.models.vehicle import Vehicle
from apps.schemas.vehicle import VehicleCreateRequest, VehicleResponse, VehicleUpdateRequest

router = APIRouter(prefix="/vehicles", tags=["Vehicles"])


# ─── Yordamchi ────────────────────────────────────────────────────────────────
async def _get_driver(user_id, db) -> Driver:
    result = await db.execute(select(Driver).where(Driver.user_id == user_id))
    driver = result.scalar_one_or_none()
    if not driver:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Haydovchi topilmadi")
    return driver


# ─── Mashinalar ro'yxati ──────────────────────────────────────────────────────
@router.get("/", response_model=list[VehicleResponse])
async def get_vehicles(current_user: CurrentUser, db: DBSession):
    driver = await _get_driver(current_user.id, db)
    result = await db.execute(
        select(Vehicle).where(Vehicle.driver_id == driver.id, Vehicle.is_active == True)
    )
    return result.scalars().all()


# ─── Mashina qo'shish ─────────────────────────────────────────────────────────
@router.post("/", response_model=VehicleResponse, status_code=status.HTTP_201_CREATED)
async def add_vehicle(payload: VehicleCreateRequest, current_user: CurrentUser, db: DBSession):
    driver = await _get_driver(current_user.id, db)

    # Davlat raqami takrorlanishini tekshirish
    existing = await db.execute(
        select(Vehicle).where(Vehicle.plate_number == payload.plate_number)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bu davlat raqami allaqachon ro'yxatda bor",
        )

    vehicle = Vehicle(driver_id=driver.id, **payload.model_dump())
    db.add(vehicle)
    await db.commit()
    await db.refresh(vehicle)
    return vehicle


# ─── Mashinani yangilash ──────────────────────────────────────────────────────
@router.put("/{vehicle_id}", response_model=VehicleResponse)
async def update_vehicle(vehicle_id: str,payload: VehicleUpdateRequest,current_user: CurrentUser,db: DBSession,):
    driver = await _get_driver(current_user.id, db)

    result = await db.execute(select(Vehicle).where(Vehicle.id == vehicle_id, Vehicle.driver_id == driver.id))
    vehicle = result.scalar_one_or_none()

    if not vehicle:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mashina topilmadi")

    # vehicle topilgandan keyin qo'shing
    if not vehicle.is_active:
        raise HTTPException(
        status_code=400,
        detail="O'chirilgan mashinani yangilab bo'lmaydi"
    )
    
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(vehicle, field, value)

    await db.commit()
    await db.refresh(vehicle)
    return vehicle


# ─── Mashinani o'chirish (soft delete) ───────────────────────────────────────
@router.delete("/{vehicle_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_vehicle(vehicle_id: str, current_user: CurrentUser, db: DBSession):
    driver = await _get_driver(current_user.id, db)

    result = await db.execute(
        select(Vehicle).where(Vehicle.id == vehicle_id, Vehicle.driver_id == driver.id)
    )
    vehicle = result.scalar_one_or_none()

    if not vehicle:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mashina topilmadi")

    vehicle.is_active = False  # Soft delete
    await db.commit()
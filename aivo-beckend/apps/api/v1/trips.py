from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select, desc

from apps.core.dependencies import CurrentUser, DBSession
from apps.models.driver import Driver
from apps.models.trip import Trip
from apps.models.user import TripStatus
from apps.schemas.trip import TripResponse, TripStartRequest, TripEndRequest

router = APIRouter(prefix="/trips", tags=["Trips"])


async def _get_driver(user_id, db) -> Driver:
    result = await db.execute(select(Driver).where(Driver.user_id == user_id))
    driver = result.scalar_one_or_none()
    if not driver:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Haydovchi topilmadi")
    return driver


# ─── Sayohat boshlash ─────────────────────────────────────────────────────────
@router.post("/start", response_model=TripResponse, status_code=status.HTTP_201_CREATED)
async def start_trip(payload: TripStartRequest, current_user: CurrentUser, db: DBSession):
    driver = await _get_driver(current_user.id, db)

    # Aktiv sayohat borligini tekshirish
    active = await db.execute(
        select(Trip).where(
            Trip.driver_id == driver.id,
            Trip.status == TripStatus.active,
        )
    )
    if active.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Avvalgi sayohat hali tugallanmagan",
        )

    trip = Trip(
        driver_id=driver.id,
        start_location=payload.start_location.to_dict(),    # ✅ dict ga o'girish
        end_location=payload.end_location.to_dict() if payload.end_location else None,
        status=TripStatus.active,
        started_at=datetime.now(timezone.utc),
    )
    db.add(trip)
    await db.commit()
    await db.refresh(trip)
    return trip


# ─── Sayohatni yakunlash ──────────────────────────────────────────────────────
@router.patch("/{trip_id}/end", response_model=TripResponse)
async def end_trip(trip_id: str, payload: TripEndRequest, current_user: CurrentUser, db: DBSession):
    driver = await _get_driver(current_user.id, db)

    result = await db.execute(
        select(Trip).where(Trip.id == trip_id, Trip.driver_id == driver.id)
    )
    trip = result.scalar_one_or_none()

    if not trip:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sayohat topilmadi")

    if trip.status != TripStatus.active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Sayohat allaqachon yakunlangan")

    trip.status       = TripStatus.completed
    trip.ended_at     = datetime.now(timezone.utc)
    trip.distance_km  = payload.distance_km
    trip.duration_min = payload.duration_min
    trip.end_location = payload.end_location.to_dict()    # ✅ dict ga o'girish

    driver.total_trips = (driver.total_trips or 0) + 1

    await db.commit()
    await db.refresh(trip)
    return trip


# ─── Bekor qilish ─────────────────────────────────────────────────────────────
@router.patch("/{trip_id}/cancel")
async def cancel_trip(trip_id: str, current_user: CurrentUser, db: DBSession):
    driver = await _get_driver(current_user.id, db)

    result = await db.execute(
        select(Trip).where(Trip.id == trip_id, Trip.driver_id == driver.id)
    )
    trip = result.scalar_one_or_none()

    if not trip:
        raise HTTPException(status_code=404, detail="Sayohat topilmadi")

    if trip.status not in (TripStatus.pending, TripStatus.active):
        raise HTTPException(status_code=400, detail="Bu sayohatni bekor qilib bo'lmaydi")

    trip.status   = TripStatus.cancelled
    trip.ended_at = datetime.now(timezone.utc)
    await db.commit()
    return {"message": "Sayohat bekor qilindi"}


# ─── Tarix ────────────────────────────────────────────────────────────────────
@router.get("/history", response_model=list[TripResponse])
async def get_trip_history(
    current_user: CurrentUser,
    db: DBSession,
    limit: int = Query(default=20, le=100),
    offset: int = Query(default=0, ge=0),
):
    driver = await _get_driver(current_user.id, db)

    result = await db.execute(
        select(Trip)
        .where(Trip.driver_id == driver.id)
        .order_by(desc(Trip.created_at))
        .limit(limit)
        .offset(offset)
    )
    return result.scalars().all()


# ─── Bitta sayohatni olish ───────────────────────────────────────────────────
@router.get("/{trip_id}", response_model=TripResponse)
async def get_trip(trip_id: str, current_user: CurrentUser, db: DBSession):
    # 1. Haydovchini tekshiramiz
    driver = await _get_driver(current_user.id, db)
    
    try:
        # 2. Sayohatni qidiramiz
        result = await db.execute(
            select(Trip).where(
                Trip.id == trip_id, 
                Trip.driver_id == driver.id
            )
        )
        trip = result.scalar_one_or_none()
        
        # 3. Agar topilmasa 404 qaytaramiz
        if not trip:
            raise HTTPException(
                status_code=404, 
                detail="Sayohat topilmadi yoki sizga tegishli emas"
            )
            
        return trip

    except Exception:
        # Agar trip_id noto'g'ri formatda bo'lsa (masalan, UUID xatosi) 
        # server 500 bermasligi uchun 404 qaytarib yuboramiz
        raise HTTPException(
            status_code=404, 
            detail="Sayohat ID formati noto'g'ri yoki topilmadi"
        )
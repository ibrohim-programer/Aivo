from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Query
from sqlalchemy import select, func, and_, extract
from pydantic import BaseModel

from apps.core.dependencies import CurrentUser, DBSession
from apps.models.driver import Driver
from apps.models.earning import Earning
from apps.models.trip import Trip
from apps.models.user import TripStatus

router = APIRouter(prefix="/analytics", tags=["Analytics"])


# ─── Schemas ──────────────────────────────────────────────────────────────────
class DailyStats(BaseModel):
    date: str
    trips: int
    earnings: float
    distance_km: float


class OverviewResponse(BaseModel):
    total_trips: int
    total_earnings: float
    avg_daily_earnings: float
    best_day: str | None
    best_earnings: float
    avg_trip_duration_min: float
    online_hours_today: float


class HourlyEarnings(BaseModel):
    hour: int
    avg_earnings: float
    trips: int


# ─── Umumiy ko'rsatkichlar ────────────────────────────────────────────────────
@router.get("/overview", response_model=OverviewResponse)
async def get_overview(current_user: CurrentUser, db: DBSession):
    result = await db.execute(select(Driver).where(Driver.user_id == current_user.id))
    driver = result.scalar_one_or_none()

    if not driver:
        return OverviewResponse(
            total_trips=0, total_earnings=0, avg_daily_earnings=0,
            best_day=None, best_earnings=0, avg_trip_duration_min=0,
            online_hours_today=0,
        )

    # Jami daromad
    earnings_res = await db.execute(
        select(func.coalesce(func.sum(Earning.net_amount), 0))
        .where(Earning.driver_id == driver.id)
    )
    total_earnings = float(earnings_res.scalar())

    # O'rtacha kunlik daromad (so'nggi 30 kun)
    month_ago = datetime.now(timezone.utc) - timedelta(days=30)
    month_res = await db.execute(
        select(func.coalesce(func.sum(Earning.net_amount), 0))
        .where(and_(Earning.driver_id == driver.id, Earning.earned_at >= month_ago))
    )
    monthly = float(month_res.scalar())
    avg_daily = round(monthly / 30, 2)

    # O'rtacha sayohat davomiyligi
    dur_res = await db.execute(
        select(func.coalesce(func.avg(Trip.duration_min), 0))
        .where(and_(Trip.driver_id == driver.id, Trip.status == TripStatus.completed))
    )
    avg_duration = round(float(dur_res.scalar()), 1)

    return OverviewResponse(
        total_trips=driver.total_trips,
        total_earnings=total_earnings,
        avg_daily_earnings=avg_daily,
        best_day=None,          # Quyidagi endpointda hisoblanadi
        best_earnings=0,
        avg_trip_duration_min=avg_duration,
        online_hours_today=0,
    )


# ─── Kunlik statistika (so'nggi N kun) ───────────────────────────────────────
@router.get("/daily", response_model=list[DailyStats])
async def get_daily_stats(
    current_user: CurrentUser,
    db: DBSession,
    days: int = Query(default=7, ge=1, le=90, description="Necha kun"),
):
    result = await db.execute(select(Driver.id).where(Driver.user_id == current_user.id))
    driver_id = result.scalar_one_or_none()

    since = datetime.now(timezone.utc) - timedelta(days=days)

    rows = await db.execute(
        select(
            func.date(Earning.earned_at).label("date"),
            func.count(Earning.id).label("trips"),
            func.coalesce(func.sum(Earning.net_amount), 0).label("earnings"),
        )
        .where(and_(Earning.driver_id == driver_id, Earning.earned_at >= since))
        .group_by(func.date(Earning.earned_at))
        .order_by(func.date(Earning.earned_at).desc())
    )

    stats = []
    for row in rows.fetchall():
        stats.append(DailyStats(
            date=str(row.date),
            trips=row.trips,
            earnings=float(row.earnings),
            distance_km=0,      # Trip distance qo'shilishi mumkin
        ))
    return stats


# ─── Soatlar bo'yicha eng foydali vaqt ───────────────────────────────────────
@router.get("/best-hours", response_model=list[HourlyEarnings])
async def get_best_hours(current_user: CurrentUser, db: DBSession):
    result = await db.execute(select(Driver.id).where(Driver.user_id == current_user.id))
    driver_id = result.scalar_one_or_none()

    rows = await db.execute(
        select(
            extract("hour", Earning.earned_at).label("hour"),
            func.avg(Earning.net_amount).label("avg_earnings"),
            func.count(Earning.id).label("trips"),
        )
        .where(Earning.driver_id == driver_id)
        .group_by(extract("hour", Earning.earned_at))
        .order_by(func.avg(Earning.net_amount).desc())
    )

    return [
        HourlyEarnings(
            hour=int(row.hour),
            avg_earnings=round(float(row.avg_earnings), 2),
            trips=row.trips,
        )
        for row in rows.fetchall()
    ]
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Query
from sqlalchemy import select, func, and_

from apps.core.dependencies import CurrentUser, DBSession
from apps.models.driver import Driver
from apps.models.earning import Earning
from apps.schemas.earning import EarningResponse, EarningSummaryResponse

router = APIRouter(prefix="/earnings", tags=["Earnings"])


# ─── Yordamchi: haydovchi ID sini olish ──────────────────────────────────────
async def _get_driver_id(user_id, db) -> str:
    result = await db.execute(select(Driver.id).where(Driver.user_id == user_id))
    driver_id = result.scalar_one_or_none()
    return driver_id


# ─── Bugungi daromad ──────────────────────────────────────────────────────────
@router.get("/today", response_model=list[EarningResponse])
async def get_today_earnings(current_user: CurrentUser, db: DBSession):
    driver_id = await _get_driver_id(current_user.id, db)
    today = datetime.now(timezone.utc).date()

    result = await db.execute(
        select(Earning).where(
            and_(
                Earning.driver_id == driver_id,
                func.date(Earning.earned_at) == today,
            )
        ).order_by(Earning.earned_at.desc())
    )
    return result.scalars().all()


# ─── Haftalik daromad ─────────────────────────────────────────────────────────
@router.get("/weekly", response_model=list[EarningResponse])
async def get_weekly_earnings(current_user: CurrentUser, db: DBSession):
    driver_id = await _get_driver_id(current_user.id, db)
    week_ago = datetime.now(timezone.utc) - timedelta(days=7)

    result = await db.execute(
        select(Earning).where(
            and_(
                Earning.driver_id == driver_id,
                Earning.earned_at >= week_ago,
            )
        ).order_by(Earning.earned_at.desc())
    )
    return result.scalars().all()


# ─── Oylik daromad ────────────────────────────────────────────────────────────
@router.get("/monthly", response_model=list[EarningResponse])
async def get_monthly_earnings(current_user: CurrentUser, db: DBSession):
    driver_id = await _get_driver_id(current_user.id, db)
    month_ago = datetime.now(timezone.utc) - timedelta(days=30)

    result = await db.execute(
        select(Earning).where(
            and_(
                Earning.driver_id == driver_id,
                Earning.earned_at >= month_ago,
            )
        ).order_by(Earning.earned_at.desc())
    )
    return result.scalars().all()


# ─── Umumiy statistika ────────────────────────────────────────────────────────
@router.get("/summary", response_model=EarningSummaryResponse)
async def get_earnings_summary(current_user: CurrentUser, db: DBSession):
    driver_id = await _get_driver_id(current_user.id, db)
    now = datetime.now(timezone.utc)

    async def _sum(since: datetime) -> float:
        res = await db.execute(
            select(func.coalesce(func.sum(Earning.net_amount), 0)).where(
                and_(
                    Earning.driver_id == driver_id,
                    Earning.earned_at >= since,
                )
            )
        )
        return float(res.scalar())

    today_sum   = await _sum(now.replace(hour=0, minute=0, second=0, microsecond=0))
    weekly_sum  = await _sum(now - timedelta(days=7))
    monthly_sum = await _sum(now - timedelta(days=30))

    # Jami
    total_res = await db.execute(
        select(func.coalesce(func.sum(Earning.net_amount), 0))
        .where(Earning.driver_id == driver_id)
    )
    total_sum = float(total_res.scalar())

    return EarningSummaryResponse(
        today=today_sum,
        weekly=weekly_sum,
        monthly=monthly_sum,
        total=total_sum,
    )
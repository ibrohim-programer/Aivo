import logging
from datetime import datetime, timedelta, date
from decimal import Decimal
from typing import Optional

from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


class AnalyticsService:
    """
    Haydovchi daromad va sayohat statistikasini hisoblaydi.
    DB dan ma'lumot olib, hisobot schemalariga mos formatda qaytaradi.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    # ─── Kunlik daromad ───────────────────────────────────────────────────────

    async def get_today_earnings(self, driver_id: str) -> dict:
        """Bugungi daromad: jami, komissiya, sof, triplar soni."""
        from apps.models.earning import Earning

        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        today_end = today_start + timedelta(days=1)

        result = await self.db.execute(
            select(
                func.coalesce(func.sum(Earning.amount), 0).label("total_amount"),
                func.coalesce(func.sum(Earning.platform_fee), 0).label("platform_fee"),
                func.coalesce(func.sum(Earning.net_amount), 0).label("net_amount"),
                func.count(Earning.id).label("trips_count"),
            ).where(
                and_(
                    Earning.driver_id == driver_id,
                    Earning.earned_at >= today_start,
                    Earning.earned_at < today_end,
                )
            )
        )
        row = result.one()

        return {
            "date": today_start.strftime("%Y-%m-%d"),
            "total_amount": Decimal(str(row.total_amount)),
            "platform_fee": Decimal(str(row.platform_fee)),
            "net_amount": Decimal(str(row.net_amount)),
            "trips_count": row.trips_count,
        }

    # ─── Haftalik daromad ─────────────────────────────────────────────────────

    async def get_weekly_earnings(self, driver_id: str) -> dict:
        """Joriy haftaning kunlik daromad tahlili."""
        from apps.models.earning import Earning

        today = datetime.utcnow().date()
        week_start = today - timedelta(days=today.weekday())  # Dushanba
        week_end = week_start + timedelta(days=7)

        result = await self.db.execute(
            select(
                func.date(Earning.earned_at).label("day"),
                func.coalesce(func.sum(Earning.amount), 0).label("total_amount"),
                func.coalesce(func.sum(Earning.platform_fee), 0).label("platform_fee"),
                func.coalesce(func.sum(Earning.net_amount), 0).label("net_amount"),
                func.count(Earning.id).label("trips_count"),
            ).where(
                and_(
                    Earning.driver_id == driver_id,
                    Earning.earned_at >= datetime.combine(week_start, datetime.min.time()),
                    Earning.earned_at < datetime.combine(week_end, datetime.min.time()),
                )
            ).group_by(func.date(Earning.earned_at))
            .order_by(func.date(Earning.earned_at))
        )
        rows = result.all()

        daily_breakdown = [
            {
                "date": str(row.day),
                "total_amount": Decimal(str(row.total_amount)),
                "platform_fee": Decimal(str(row.platform_fee)),
                "net_amount": Decimal(str(row.net_amount)),
                "trips_count": row.trips_count,
                "earnings": [],
            }
            for row in rows
        ]

        totals = self._sum_daily(daily_breakdown)

        return {
            "week_start": str(week_start),
            "week_end": str(week_end - timedelta(days=1)),
            **totals,
            "daily_breakdown": daily_breakdown,
        }

    # ─── Oylik daromad ────────────────────────────────────────────────────────

    async def get_monthly_earnings(self, driver_id: str, year: int, month: int) -> dict:
        """Berilgan oy uchun daromad statistikasi."""
        from apps.models.earning import Earning

        month_start = datetime(year, month, 1)
        if month == 12:
            month_end = datetime(year + 1, 1, 1)
        else:
            month_end = datetime(year, month + 1, 1)

        result = await self.db.execute(
            select(
                func.coalesce(func.sum(Earning.amount), 0).label("total_amount"),
                func.coalesce(func.sum(Earning.platform_fee), 0).label("platform_fee"),
                func.coalesce(func.sum(Earning.net_amount), 0).label("net_amount"),
                func.count(Earning.id).label("trips_count"),
            ).where(
                and_(
                    Earning.driver_id == driver_id,
                    Earning.earned_at >= month_start,
                    Earning.earned_at < month_end,
                )
            )
        )
        row = result.one()

        trips_count = row.trips_count or 1  # nol bo'lishini oldini olish
        net_amount = Decimal(str(row.net_amount))
        avg_per_trip = (net_amount / trips_count).quantize(Decimal("0.01"))

        # Eng yaxshi kun
        best_day = await self._get_best_day(driver_id, month_start, month_end)

        return {
            "month": f"{year}-{month:02d}",
            "total_amount": Decimal(str(row.total_amount)),
            "platform_fee": Decimal(str(row.platform_fee)),
            "net_amount": net_amount,
            "trips_count": row.trips_count,
            "avg_per_trip": avg_per_trip,
            "best_day": best_day,
        }

    # ─── Umumiy summary ───────────────────────────────────────────────────────

    async def get_summary(self, driver_id: str) -> dict:
        """Haydovchining barcha vaqt uchun umumiy ko'rsatkichlari."""
        from apps.models.earning import Earning
        from apps.models.driver import Driver

        # Jami daromad
        total_result = await self.db.execute(
            select(
                func.coalesce(func.sum(Earning.net_amount), 0).label("total_earned"),
                func.coalesce(func.sum(Earning.platform_fee), 0).label("fee_total"),
                func.count(Earning.id).label("total_trips"),
            ).where(Earning.driver_id == driver_id)
        )
        total_row = total_result.one()

        # Haydovchi reytingi
        driver_result = await self.db.execute(
            select(Driver.rating, Driver.total_trips).where(Driver.user_id == driver_id)
        )
        driver_row = driver_result.scalar_one_or_none()

        today_data = await self.get_today_earnings(driver_id)
        weekly_data = await self.get_weekly_earnings(driver_id)

        return {
            "total_earned": Decimal(str(total_row.total_earned)),
            "total_trips": total_row.total_trips,
            "avg_rating": driver_row.rating if driver_row else Decimal("0.00"),
            "today": today_data["net_amount"],
            "this_week": weekly_data["net_amount"],
            "this_month": Decimal("0"),  # Caller can fetch monthly separately
            "platform_fee_total": Decimal(str(total_row.fee_total)),
        }

    # ─── Yordamchi ────────────────────────────────────────────────────────────

    @staticmethod
    def _sum_daily(daily: list[dict]) -> dict:
        total = sum(d["total_amount"] for d in daily)
        fee = sum(d["platform_fee"] for d in daily)
        net = sum(d["net_amount"] for d in daily)
        trips = sum(d["trips_count"] for d in daily)
        return {
            "total_amount": total,
            "platform_fee": fee,
            "net_amount": net,
            "trips_count": trips,
        }

    async def _get_best_day(
        self,
        driver_id: str,
        start: datetime,
        end: datetime,
    ) -> Optional[str]:
        """Berilgan davrda eng ko'p daromad qilingan kunni qaytaradi."""
        from apps.models.earning import Earning

        result = await self.db.execute(
            select(
                func.date(Earning.earned_at).label("day"),
                func.sum(Earning.net_amount).label("total"),
            ).where(
                and_(
                    Earning.driver_id == driver_id,
                    Earning.earned_at >= start,
                    Earning.earned_at < end,
                )
            ).group_by(func.date(Earning.earned_at))
            .order_by(func.sum(Earning.net_amount).desc())
            .limit(1)
        )
        row = result.first()
        return str(row.day) if row else None
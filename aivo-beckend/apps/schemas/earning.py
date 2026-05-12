from typing import Optional
from decimal import Decimal
from datetime import datetime

from pydantic import BaseModel


class EarningResponse(BaseModel):
    id: str
    driver_id: str
    trip_id: Optional[str] = None
    amount: Decimal
    platform_fee: Decimal
    net_amount: Decimal
    earned_at: datetime

    model_config = {"from_attributes": True}


class DailyEarningResponse(BaseModel):
    date: str
    total_amount: Decimal
    platform_fee: Decimal
    net_amount: Decimal
    trips_count: int
    earnings: list[EarningResponse] = []


class WeeklyEarningResponse(BaseModel):
    week_start: str
    week_end: str
    total_amount: Decimal
    platform_fee: Decimal
    net_amount: Decimal
    trips_count: int
    daily_breakdown: list[DailyEarningResponse] = []


class MonthlyEarningResponse(BaseModel):
    month: str
    total_amount: Decimal
    platform_fee: Decimal
    net_amount: Decimal
    trips_count: int
    avg_per_trip: Decimal
    best_day: Optional[str] = None


# ✅ earnings.py endpoint qaytaradigan fieldlar bilan mos
class EarningSummaryResponse(BaseModel):
    today: float           # earnings.py: today=today_sum
    weekly: float          # earnings.py: weekly=weekly_sum
    monthly: float         # earnings.py: monthly=monthly_sum
    total: float           # earnings.py: total=total_sum
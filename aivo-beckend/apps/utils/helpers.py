import math
import re
import uuid
from datetime import datetime, date
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Optional


# ─── UUID ─────────────────────────────────────────────────────────────────────

def generate_uuid() -> str:
    """Yangi UUID4 string qaytaradi."""
    return str(uuid.uuid4())


# ─── Sana / Vaqt ──────────────────────────────────────────────────────────────

def utcnow() -> datetime:
    """Hozirgi UTC vaqtini qaytaradi."""
    return datetime.utcnow()


def format_date(dt: datetime, fmt: str = "%Y-%m-%d") -> str:
    """Datetime ni formatlab string qaytaradi."""
    return dt.strftime(fmt)


def format_datetime(dt: datetime, fmt: str = "%Y-%m-%d %H:%M") -> str:
    """Datetime ni ko'rinadigan formatda qaytaradi."""
    return dt.strftime(fmt)


def start_of_day(dt: Optional[datetime] = None) -> datetime:
    """Berilgan kun (yoki bugun) boshini qaytaradi (00:00:00)."""
    d = dt or datetime.utcnow()
    return d.replace(hour=0, minute=0, second=0, microsecond=0)


def seconds_to_minutes(seconds: int) -> int:
    """Soniyalarni daqiqaga aylantiradi (yaxlitlab)."""
    return round(seconds / 60)


def minutes_to_human(minutes: int) -> str:
    """
    Daqiqalarni o'qish uchun qulay formatga o'tkazadi.
    Misollar: 65 -> "1 soat 5 daqiqa", 45 -> "45 daqiqa"
    """
    if minutes < 60:
        return f"{minutes} daqiqa"
    hours = minutes // 60
    remaining = minutes % 60
    if remaining == 0:
        return f"{hours} soat"
    return f"{hours} soat {remaining} daqiqa"


# ─── Masofa va koordinatalar ──────────────────────────────────────────────────

def haversine_distance(
    lat1: float, lng1: float, lat2: float, lng2: float
) -> float:
    """
    Ikki koordinata orasidagi masofani km da hisoblaydi (Haversine formulasi).
    """
    R = 6371.0  # Yer radiusi km

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lam = math.radians(lng2 - lng1)

    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(R * c, 3)


def meters_to_km(meters: int) -> Decimal:
    """Metrni kilometrga aylantiradi (2 kasr)."""
    return Decimal(str(meters / 1000)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def is_valid_coordinate(lat: float, lng: float) -> bool:
    """Koordinata to'g'riligini tekshiradi."""
    return -90 <= lat <= 90 and -180 <= lng <= 180


# ─── Pul formatlash ───────────────────────────────────────────────────────────

def format_currency(amount: Decimal, currency: str = "so'm") -> str:
    """
    Pul miqdorini o'qish uchun qulay formatga o'tkazadi.
    Misol: 150000 -> "150 000 so'm"
    """
    amount_int = int(amount)
    formatted = f"{amount_int:,}".replace(",", " ")
    return f"{formatted} {currency}"


def calculate_platform_fee(
    gross_amount: Decimal, fee_percent: Decimal = Decimal("15")
) -> tuple[Decimal, Decimal]:
    """
    Platforma komissiyasini hisoblaydi.
    Qaytaradi: (platform_fee, net_amount)
    """
    fee = (gross_amount * fee_percent / 100).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    net = gross_amount - fee
    return fee, net


# ─── Telefon raqam ────────────────────────────────────────────────────────────

def normalize_phone(phone: str) -> str:
    """
    Telefon raqamni standart formatga keltiradi.
    Misol: "998901234567" -> "+998901234567"
    """
    phone = re.sub(r"\s+|-|\(|\)", "", phone.strip())
    if not phone.startswith("+"):
        phone = "+" + phone
    return phone


def mask_phone(phone: str) -> str:
    """
    Telefon raqamning o'rtasini yashiradi (xavfsizlik uchun).
    Misol: "+998901234567" -> "+998***4567"
    """
    if len(phone) < 7:
        return phone
    return phone[:4] + "***" + phone[-4:]


# ─── Pagination ───────────────────────────────────────────────────────────────

def paginate(
    total: int, page: int, page_size: int
) -> dict:
    """Pagination meta-ma'lumotlarini hisoblaydi."""
    page = max(1, page)
    page_size = max(1, min(100, page_size))
    total_pages = math.ceil(total / page_size) if total > 0 else 1
    offset = (page - 1) * page_size

    return {
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": total_pages,
        "offset": offset,
        "has_next": page < total_pages,
        "has_prev": page > 1,
    }


# ─── Validatsiya ──────────────────────────────────────────────────────────────

def is_uzbek_phone(phone: str) -> bool:
    """O'zbek telefon raqamini tekshiradi (+998XXXXXXXXX)."""
    pattern = r"^\+998[0-9]{9}$"
    return bool(re.match(pattern, phone))


def sanitize_string(value: str, max_length: int = 255) -> str:
    """Matnni tozalaydi: bo'shliqlarni qisqartiradi, uzunligini cheklaydi."""
    return value.strip()[:max_length]


# ─── Misc ─────────────────────────────────────────────────────────────────────

def safe_get(data: dict, *keys: str, default: Any = None) -> Any:
    """Ichma-ich dict dan xavfsiz qiymat oladi."""
    current = data
    for key in keys:
        if not isinstance(current, dict):
            return default
        current = current.get(key, default)
    return current


def chunk_list(lst: list, size: int) -> list[list]:
    """Ro'yxatni teng bo'laklarga bo'ladi."""
    return [lst[i : i + size] for i in range(0, len(lst), size)]
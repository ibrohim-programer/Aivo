from fastapi import APIRouter, Query
from pydantic import BaseModel

from apps.core.dependencies import CurrentUser
from apps.services import maps_service    # ✅ __init__.py dan import

router = APIRouter(prefix="/navigation", tags=["Navigation"])


class Location(BaseModel):
    lat: float
    lng: float


class RouteRequest(BaseModel):
    origin: Location
    destination: Location
    avoid_tolls: bool = False


class RouteResponse(BaseModel):
    distance_km: float
    duration_min: int
    polyline: str
    steps: list[dict]


class TrafficResponse(BaseModel):
    status: str
    delay_min: int
    incidents: list[dict] = []


class PlaceResult(BaseModel):
    name: str
    address: str
    lat: float
    lng: float
    distance_m: float


# ─── Marshrut hisoblash ───────────────────────────────────────────────────────
@router.post("/route")
async def get_route(payload: RouteRequest, current_user: CurrentUser):
    result = await maps_service.get_route(
        origin=(payload.origin.lat, payload.origin.lng),
        destination=(payload.destination.lat, payload.destination.lng),
        avoid_tolls=payload.avoid_tolls,
    )
    return result


# ─── Real-time trafik ─────────────────────────────────────────────────────────
@router.get("/traffic")
async def get_traffic(
    current_user: CurrentUser,
    lat: float = Query(...),
    lng: float = Query(...),
    radius_km: float = Query(default=5.0),
):
    result = await maps_service.get_traffic(lat=lat, lng=lng, radius_km=radius_km)
    return result


# ─── Yaqin joylarni qidirish ──────────────────────────────────────────────────
@router.get("/places")
async def search_places(
    current_user: CurrentUser,
    query: str = Query(...),
    lat: float = Query(...),
    lng: float = Query(...),
    radius_m: int = Query(default=2000),
):
    result = await maps_service.search_nearby(query=query, lat=lat, lng=lng, radius_m=radius_m)
    return result


# ─── Geocoding ────────────────────────────────────────────────────────────────
@router.get("/geocode")
async def geocode(
    current_user: CurrentUser,
    address: str = Query(...),
):
    result = await maps_service.geocode(address=address)
    return result


# ─── Reverse geocoding ────────────────────────────────────────────────────────
@router.get("/reverse-geocode")
async def reverse_geocode(
    current_user: CurrentUser,
    lat: float = Query(...),
    lng: float = Query(...),
):
    result = await maps_service.reverse_geocode(lat=lat, lng=lng)
    return result
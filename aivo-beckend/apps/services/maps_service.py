import logging
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

# ─── Yandex Maps API base URLlar ─────────────────────────────────────────────
YANDEX_GEOCODER_URL  = "https://geocode-maps.yandex.ru/1.x/"
YANDEX_ROUTER_URL    = "https://api.routing.yandex.net/v2/route"
YANDEX_SUGGEST_URL   = "https://suggest-maps.yandex.ru/suggest-geo"
YANDEX_PLACES_URL    = "https://search-maps.yandex.ru/v1/"


class MapsService:
    """
    Yandex Maps API bilan integratsiya.
    - Marshrut hisoblash (router API)
    - Manzil → koordinata (geocoder API)
    - Koordinata → manzil (reverse geocoder)
    - Yaqin joylarni qidirish (places API)
    - Trafik holati
    """

    def __init__(self, api_key: str):
        self.api_key = api_key
        self._client = httpx.AsyncClient(timeout=10.0)

    # ─── 1. MARSHRUT HISOBLASH ────────────────────────────────────────────────
    async def get_route(
        self,
        origin: tuple[float, float],        # (lat, lng)
        destination: tuple[float, float],   # (lat, lng)
        avoid_tolls: bool = False,
    ) -> dict:
        """
        Ikki nuqta orasidagi avtomobil marshrutini hisoblaydi.
        Qaytaradi: masofa (km), davomiylik (min), polyline, bosqichlar.
        """
        # Yandex Router: koordinatalar "lng,lat" tartibida
        params = {
            "apikey":      self.api_key,
            "waypoints":   f"{origin[1]},{origin[0]}|{destination[1]},{destination[0]}",
            "mode":        "driving",
            "lang":        "uz_UZ",
            "avoid_tolls": "true" if avoid_tolls else "false",
        }

        try:
            response = await self._client.get(YANDEX_ROUTER_URL, params=params)
            response.raise_for_status()
            data = response.json()

            route = data.get("route", {})
            legs  = route.get("legs", [{}])[0]

            distance_m = legs.get("distance", {}).get("value", 0)
            duration_s = legs.get("duration", {}).get("value", 0)

            return {
                "distance_km":   round(distance_m / 1000, 2),
                "duration_min":  round(duration_s / 60),
                "polyline":      route.get("overview_polyline", ""),
                "steps":         self._parse_steps(legs.get("steps", [])),
                "start_address": legs.get("start_address", ""),
                "end_address":   legs.get("end_address", ""),
            }

        except httpx.HTTPError as exc:
            logger.error(f"Yandex Router error: {exc}")
            return {"error": "Marshrut topilmadi"}

    # ─── 2. GEOCODING (Manzil → Koordinata) ──────────────────────────────────
    async def geocode(self, address: str) -> dict:
        """
        Matn manzilni koordinataga aylantiradi.
        Misol: "Toshkent, Chilonzor 12" → {lat: 41.29, lng: 69.24}
        """
        params = {
            "apikey": self.api_key,
            "geocode": address,
            "format": "json",
            "lang":   "uz_UZ",
            "results": 1,
        }

        try:
            response = await self._client.get(YANDEX_GEOCODER_URL, params=params)
            response.raise_for_status()
            data = response.json()

            members = (
                data
                .get("response", {})
                .get("GeoObjectCollection", {})
                .get("featureMember", [])
            )

            if not members:
                return {"error": "Manzil topilmadi"}

            geo = members[0]["GeoObject"]
            pos = geo["Point"]["pos"].split()   # "lng lat"
            lng, lat = float(pos[0]), float(pos[1])

            return {
                "lat":     lat,
                "lng":     lng,
                "address": geo.get("metaDataProperty", {})
                              .get("GeocoderMetaData", {})
                              .get("text", address),
            }

        except (httpx.HTTPError, KeyError, IndexError) as exc:
            logger.error(f"Yandex Geocode error: {exc}")
            return {"error": "Geocoding ishlamadi"}

    # ─── 3. REVERSE GEOCODING (Koordinata → Manzil) ───────────────────────────
    async def reverse_geocode(self, lat: float, lng: float) -> dict:
        """
        Koordinatadan matn manzil oladi.
        Misol: (41.29, 69.24) → "Toshkent, Chilonzor tumani, Bunyodkor ko'chasi"
        """
        params = {
            "apikey":  self.api_key,
            "geocode": f"{lng},{lat}",   # Yandex: lng,lat tartibida
            "format":  "json",
            "lang":    "uz_UZ",
            "kind":    "house",
            "results": 1,
        }

        try:
            response = await self._client.get(YANDEX_GEOCODER_URL, params=params)
            response.raise_for_status()
            data = response.json()

            members = (
                data
                .get("response", {})
                .get("GeoObjectCollection", {})
                .get("featureMember", [])
            )

            if not members:
                return {"address": f"{lat}, {lng}"}

            geo = members[0]["GeoObject"]
            address = (
                geo.get("metaDataProperty", {})
                   .get("GeocoderMetaData", {})
                   .get("text", f"{lat}, {lng}")
            )
            return {"lat": lat, "lng": lng, "address": address}

        except (httpx.HTTPError, KeyError) as exc:
            logger.error(f"Yandex Reverse geocode error: {exc}")
            return {"address": f"{lat}, {lng}"}

    # ─── 4. YAQIN JOYLAR (Yandex Places Search) ──────────────────────────────
    async def search_nearby(
        self,
        query: str,                 # "zapravka", "dorixona", "avtobus bekat"
        lat: float,
        lng: float,
        radius_m: int = 2000,
    ) -> list[dict]:
        """
        Berilgan koordinata atrofidagi joylarni qidiradi.
        Misol: "zapravka" → yaqin yonilg'i stansiyalar ro'yxati
        """
        params = {
            "apikey": self.api_key,
            "text":   query,
            "ll":     f"{lng},{lat}",     # Yandex: lng,lat
            "spn":    "0.05,0.05",        # qidiruv radiusi (gradus)
            "type":   "biz",
            "lang":   "uz_UZ",
            "results": 10,
        }

        try:
            response = await self._client.get(YANDEX_PLACES_URL, params=params)
            response.raise_for_status()
            data = response.json()

            features = data.get("features", [])
            places = []

            for f in features:
                props = f.get("properties", {})
                coords = f.get("geometry", {}).get("coordinates", [0, 0])

                place_lng, place_lat = coords[0], coords[1]

                # Masofani hisoblash
                from apps.utils.helpers import haversine_distance
                distance_km = haversine_distance(lat, lng, place_lat, place_lng)

                places.append({
                    "name":       props.get("CompanyMetaData", {}).get("name", ""),
                    "address":    props.get("CompanyMetaData", {}).get("address", ""),
                    "lat":        place_lat,
                    "lng":        place_lng,
                    "distance_m": round(distance_km * 1000),
                    "rating":     props.get("CompanyMetaData", {}).get("rating"),
                    "categories": [
                        c.get("name", "")
                        for c in props.get("CompanyMetaData", {}).get("Categories", [])
                    ],
                })

            # Masofaga qarab saralash
            places.sort(key=lambda x: x["distance_m"])
            return places

        except httpx.HTTPError as exc:
            logger.error(f"Yandex Places error: {exc}")
            return []

    # ─── 5. TRAFIK HOLATI ────────────────────────────────────────────────────
    async def get_traffic(
        self,
        lat: float,
        lng: float,
        radius_km: float = 5.0,
    ) -> dict:
        """
        Koordinata atrofidagi trafik holatini qaytaradi.
        Yandex Jams API orqali real-time tiqilinch darajasi.
        """
        # Yandex Jams: 0-9 shkala (0=bo'sh, 9=to'liq tiqilinch)
        params = {
            "apikey": self.api_key,
            "ll":     f"{lng},{lat}",
            "spn":    f"{radius_km * 0.01},{radius_km * 0.01}",
            "format": "json",
        }

        try:
            response = await self._client.get(
                "https://api-jams.yandex.net/v1/jams",
                params=params
            )
            response.raise_for_status()
            data = response.json()

            level = data.get("level", 0)   # 0–9

            if level <= 2:
                status, delay = "free", 0
                description = "Yo'l bo'sh 🟢"
            elif level <= 4:
                status, delay = "moderate", level * 2
                description = "O'rtacha trafik 🟡"
            elif level <= 6:
                status, delay = "heavy", level * 3
                description = "Trafik ko'p 🟠"
            else:
                status, delay = "standstill", level * 5
                description = "Tiqilinch! 🔴"

            return {
                "status":      status,
                "level":       level,
                "delay_min":   delay,
                "description": description,
                "incidents":   data.get("incidents", []),
            }

        except httpx.HTTPError as exc:
            logger.error(f"Yandex Traffic error: {exc}")
            # Fallback — trafik ma'lumoti yo'q
            return {
                "status":      "unknown",
                "level":       0,
                "delay_min":   0,
                "description": "Trafik ma'lumoti mavjud emas",
                "incidents":   [],
            }

    # ─── Yordamchi ────────────────────────────────────────────────────────────
    @staticmethod
    def _parse_steps(steps: list) -> list[dict]:
        """Marshrut bosqichlarini soddalashtiradi."""
        return [
            {
                "instruction": step.get("instruction", {}).get("text", ""),
                "distance_m":  step.get("distance", {}).get("value", 0),
                "duration_s":  step.get("duration", {}).get("value", 0),
                "maneuver":    step.get("maneuver", ""),
            }
            for step in steps
        ]

    async def close(self) -> None:
        await self._client.aclose()
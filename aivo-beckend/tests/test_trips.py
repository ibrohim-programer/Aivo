import pytest
from httpx import AsyncClient

TRIP_PAYLOAD = {
    "start_location": {"lat": 41.2995, "lng": 69.2401, "address": "Toshkent markazi"},
    "end_location": {"lat": 41.3111, "lng": 69.2797, "address": "Yunusobod"},
}


@pytest.mark.asyncio
class TestTripStart:
    async def test_start_trip_success(self, client: AsyncClient, registered_driver: dict):
        response = await client.post(
            "/api/v1/trips/start",
            json=TRIP_PAYLOAD,
            headers=registered_driver["headers"],
        )
        assert response.status_code == 201
        data = response.json()
        assert "trip" in data
        assert data["trip"]["status"] == "active"
        assert data["trip"]["driver_id"]

    async def test_start_trip_unauthenticated(self, client: AsyncClient):
        response = await client.post("/api/v1/trips/start", json=TRIP_PAYLOAD)
        assert response.status_code == 403

    async def test_start_trip_invalid_coords(self, client: AsyncClient, registered_driver: dict):
        payload = {
            "start_location": {"lat": 999, "lng": 69.24},   # lat noto'g'ri
            "end_location": {"lat": 41.31, "lng": 69.27},
        }
        response = await client.post(
            "/api/v1/trips/start",
            json=payload,
            headers=registered_driver["headers"],
        )
        assert response.status_code == 422


@pytest.mark.asyncio
class TestTripEnd:
    async def test_end_trip_success(self, client: AsyncClient, registered_driver: dict):
        # Avval trip boshlash
        start_resp = await client.post(
            "/api/v1/trips/start",
            json=TRIP_PAYLOAD,
            headers=registered_driver["headers"],
        )
        trip_id = start_resp.json()["trip"]["id"]

        # Yakunlash
        end_resp = await client.patch(
            f"/api/v1/trips/{trip_id}/end",
            json={"distance_km": 5.2, "duration_min": 18},
            headers=registered_driver["headers"],
        )
        assert end_resp.status_code == 200
        data = end_resp.json()
        assert data["trip"]["status"] == "completed"
        assert data["trip"]["distance_km"] == "5.20"

    async def test_end_nonexistent_trip(self, client: AsyncClient, registered_driver: dict):
        response = await client.patch(
            "/api/v1/trips/nonexistent-id/end",
            json={},
            headers=registered_driver["headers"],
        )
        assert response.status_code == 404


@pytest.mark.asyncio
class TestTripHistory:
    async def test_history_empty(self, client: AsyncClient, registered_driver: dict):
        response = await client.get(
            "/api/v1/trips/history",
            headers=registered_driver["headers"],
        )
        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0

    async def test_history_after_trip(self, client: AsyncClient, registered_driver: dict):
        # Trip yaratib yakunlaymiz
        start_resp = await client.post(
            "/api/v1/trips/start",
            json=TRIP_PAYLOAD,
            headers=registered_driver["headers"],
        )
        trip_id = start_resp.json()["trip"]["id"]
        await client.patch(
            f"/api/v1/trips/{trip_id}/end",
            json={"distance_km": 3.0, "duration_min": 10},
            headers=registered_driver["headers"],
        )

        history_resp = await client.get(
            "/api/v1/trips/history",
            headers=registered_driver["headers"],
        )
        assert history_resp.status_code == 200
        assert history_resp.json()["total"] == 1

    async def test_history_pagination(self, client: AsyncClient, registered_driver: dict):
        response = await client.get(
            "/api/v1/trips/history?page=1&page_size=5",
            headers=registered_driver["headers"],
        )
        assert response.status_code == 200
        data = response.json()
        assert "page" in data
        assert "has_next" in data


@pytest.mark.asyncio
class TestTripDetail:
    async def test_get_trip_detail(self, client: AsyncClient, registered_driver: dict):
        start_resp = await client.post(
            "/api/v1/trips/start",
            json=TRIP_PAYLOAD,
            headers=registered_driver["headers"],
        )
        trip_id = start_resp.json()["trip"]["id"]

        detail_resp = await client.get(
            f"/api/v1/trips/{trip_id}",
            headers=registered_driver["headers"],
        )
        assert detail_resp.status_code == 200
        assert detail_resp.json()["id"] == trip_id
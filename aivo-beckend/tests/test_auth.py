import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestRegister:
    async def test_register_success(self, client: AsyncClient, test_driver_data: dict):
        response = await client.post("/api/v1/auth/register", json=test_driver_data)
        assert response.status_code == 201
        data = response.json()
        assert "tokens" in data
        assert "user" in data
        assert data["user"]["phone"] == test_driver_data["phone"]
        assert data["user"]["role"] == "driver"

    async def test_register_duplicate_phone(self, client: AsyncClient, test_driver_data: dict):
        await client.post("/api/v1/auth/register", json=test_driver_data)
        response = await client.post("/api/v1/auth/register", json=test_driver_data)
        assert response.status_code == 400
        assert "band" in response.json()["detail"].lower() or "exist" in response.json()["detail"].lower()

    async def test_register_invalid_phone(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "phone": "12345",           # '+' yo'q
                "password": "pass123",
                "full_name": "Test",
            },
        )
        assert response.status_code == 422

    async def test_register_short_password(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "phone": "+998901234567",
                "password": "123",          # 6 dan kam
                "full_name": "Test",
            },
        )
        assert response.status_code == 422


@pytest.mark.asyncio
class TestLogin:
    async def test_login_success(self, client: AsyncClient, registered_driver: dict):
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "phone": registered_driver["phone"],
                "password": registered_driver["password"],
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert "tokens" in data
        assert data["tokens"]["token_type"] == "bearer"
        assert data["tokens"]["access_token"]
        assert data["tokens"]["refresh_token"]

    async def test_login_wrong_password(self, client: AsyncClient, registered_driver: dict):
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "phone": registered_driver["phone"],
                "password": "wrongpassword",
            },
        )
        assert response.status_code == 401

    async def test_login_nonexistent_user(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/login",
            json={"phone": "+998999999999", "password": "anypass"},
        )
        assert response.status_code == 401


@pytest.mark.asyncio
class TestTokenRefresh:
    async def test_refresh_success(self, client: AsyncClient, registered_driver: dict):
        response = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": registered_driver["refresh_token"]},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["access_token"]

    async def test_refresh_invalid_token(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": "invalid.token.here"},
        )
        assert response.status_code == 401


@pytest.mark.asyncio
class TestLogout:
    async def test_logout_success(self, client: AsyncClient, registered_driver: dict):
        response = await client.post(
            "/api/v1/auth/logout",
            headers=registered_driver["headers"],
        )
        assert response.status_code == 200
        assert "message" in response.json()

    async def test_logout_without_token(self, client: AsyncClient):
        response = await client.post("/api/v1/auth/logout")
        assert response.status_code == 403
import asyncio
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from apps.main import app
from apps.database import Base, get_session
from apps.core.security import get_password_hash

# Test uchun in-memory SQLite ishlatamiz
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
)
TestSessionLocal = async_sessionmaker(
    bind=test_engine, expire_on_commit=False, class_=AsyncSession
)


@pytest.fixture(scope="session")
def event_loop():
    """Barcha testlar uchun bitta event loop."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function", autouse=True)
async def setup_db():
    """Har test oldidan jadvallarni yaratadi, keyin o'chiradi."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def db_session() -> AsyncSession:
    """Test DB sessiyasi."""
    async with TestSessionLocal() as session:
        yield session


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncClient:
    """
    Test HTTP client.
    DB dependency-ni test sessiyasi bilan almashtiradi.
    """
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_session] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def test_driver_data() -> dict:
    """Test haydovchi ma'lumotlari."""
    return {
        "phone": "+998901234567",
        "password": "testpass123",
        "full_name": "Test Haydovchi",
        "language": "uz",
    }


@pytest_asyncio.fixture
async def registered_driver(client: AsyncClient, test_driver_data: dict) -> dict:
    """Ro'yxatdan o'tgan va login qilgan haydovchi + tokenlar."""
    # Ro'yxatdan o'tish
    reg_response = await client.post("/api/v1/auth/register", json=test_driver_data)
    assert reg_response.status_code == 201

    # Login
    login_response = await client.post(
        "/api/v1/auth/login",
        json={
            "phone": test_driver_data["phone"],
            "password": test_driver_data["password"],
        },
    )
    assert login_response.status_code == 200
    tokens = login_response.json()["tokens"]

    return {
        **test_driver_data,
        "access_token": tokens["access_token"],
        "refresh_token": tokens["refresh_token"],
        "headers": {"Authorization": f"Bearer {tokens['access_token']}"},
    }
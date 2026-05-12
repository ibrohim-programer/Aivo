from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from apps.config import settings
from apps.database import engine, Base

# ✅ Barcha routerlar import qilinadi
from apps.api.v1 import auth, drivers, trips, earnings, vehicles, ai_chat, navigation, analytics, sos


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅ Aivo backend ishga tushdi!")
    yield
    await engine.dispose()
    print("🛑 Aivo backend to'xtatildi.")


app = FastAPI(
    title="Aivo API",
    description="Haydovchi uchun AI yordamchi — Backend API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ─── CORS ────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.DEBUG else ["https://aivo.uz"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ✅ Barcha routerlar ro'yxatdan o'tkazildi
PREFIX = "/api/v1"
app.include_router(auth.router,       prefix=PREFIX)
app.include_router(drivers.router,    prefix=PREFIX)
app.include_router(trips.router,      prefix=PREFIX)
app.include_router(earnings.router,   prefix=PREFIX)
app.include_router(vehicles.router,   prefix=PREFIX)
app.include_router(ai_chat.router,    prefix=PREFIX)
app.include_router(navigation.router, prefix=PREFIX)
app.include_router(analytics.router,  prefix=PREFIX)
app.include_router(sos.router,        prefix=PREFIX)


@app.get("/health", tags=["System"])
async def health_check():
    return {"status": "ok", "app": "Aivo API", "version": "1.0.0"}
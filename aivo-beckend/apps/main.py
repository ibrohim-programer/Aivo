from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import (
    get_redoc_html,
    get_swagger_ui_html,
    get_swagger_ui_oauth2_redirect_html,
)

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
    docs_url=None,   # Manuel boshqaramiz
    redoc_url=None,  # Manuel boshqaramiz
    lifespan=lifespan,
)

# ─── CORS ────────────────────────────────────────────────────────────────────
if settings.DEBUG:
    allow_origins = [
        "http://localhost:8000",
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:8000",
        "http://127.0.0.1:3000",
    ]
else:
    allow_origins = [
        "https://aivo.uz",
        "https://www.aivo.uz",
    ]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Swagger UI — unpkg CDN (tez va ishonchli) ───────────────────────────────
@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html():
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=app.title + " – Swagger UI",
        swagger_js_url="https://unpkg.com/swagger-ui-dist@5/swagger-ui-bundle.js",
        swagger_css_url="https://unpkg.com/swagger-ui-dist@5/swagger-ui.css",
    )

@app.get("/docs/oauth2-redirect", include_in_schema=False)
async def swagger_ui_redirect():
    return get_swagger_ui_oauth2_redirect_html()

@app.get("/redoc", include_in_schema=False)
async def redoc_html():
    return get_redoc_html(
        openapi_url=app.openapi_url,
        title=app.title + " – ReDoc",
        redoc_js_url="https://unpkg.com/redoc@latest/bundles/redoc.standalone.js",
    )

# ─── Routerlar ───────────────────────────────────────────────────────────────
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
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Server
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    DEBUG: bool = True
    ENVIRONMENT: str = "development"          # ✅ qo'shildi

    # Database
    DATABASE_URL: str

    # Redis
    REDIS_URL: str = "redis://localhost:6379"

    # JWT
    SECRET_KEY: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 300
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # AI
    GEMINI_API_KEY: str = ""
    OPENAI_API_KEY: str = ""

    # Maps
    YANDEX_MAPS_API_KEY: str = ""             # ✅ Yandex ga o'zgartirildi

    # Firebase
    FIREBASE_CREDENTIALS_PATH: str = "firebase-credentials.json"
    GOOGLE_APPLICATION_CREDENTIALS: str = ""  # ✅ qo'shildi

    # ElevenLabs
    ELEVENLABS_API_KEY: str = ""

    # Platform
    PLATFORM_FEE_PERCENT: int = 15            # ✅ qo'shildi

    # CORS
    ALLOWED_ORIGINS: str = "http://localhost:3000"  # ✅ qo'shildi

    model_config = {
        "env_file": ".env",
        "case_sensitive": True,
        "extra": "ignore",                    # ✅ noma'lum fieldlarni e'tiborsiz qoldirish
    }


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
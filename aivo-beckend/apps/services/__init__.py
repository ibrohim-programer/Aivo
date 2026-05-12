from apps.config import settings
from apps.services.ai_service import AIService
from apps.services.voice_service import VoiceService
from apps.services.maps_service import MapsService

# ─── Singletonlar ─────────────────────────────────────────────────────────────
ai_service = AIService(api_key=settings.GEMINI_API_KEY)

voice_service = VoiceService(
    openai_api_key=settings.OPENAI_API_KEY,
    elevenlabs_api_key=settings.ELEVENLABS_API_KEY,
)

maps_service = MapsService(api_key=settings.YANDEX_MAPS_API_KEY)

__all__ = ["ai_service", "voice_service", "maps_service"]
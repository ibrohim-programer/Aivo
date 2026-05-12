import io
import logging
from typing import Optional

import httpx
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

SUPPORTED_LANGUAGES = {
    "uz": "uz",
    "ru": "ru",
    "en": "en",
}

# ElevenLabs ovoz IDlari (o'zingizga yoqqanini tanlang)
ELEVENLABS_VOICES = {
    "uz": "21m00Tcm4TlvDq8ikWAM",   # Rachel — universal
    "ru": "21m00Tcm4TlvDq8ikWAM",
    "en": "21m00Tcm4TlvDq8ikWAM",
}


class VoiceService:
    """
    STT: OpenAI Whisper
    TTS: ElevenLabs (Google TTS o'rniga)
    """

    def __init__(self, openai_api_key: str, elevenlabs_api_key: str = ""):
        self._openai = AsyncOpenAI(api_key=openai_api_key)
        self._elevenlabs_key = elevenlabs_api_key
        self._http = httpx.AsyncClient(timeout=30.0)

    # ─── STT: Ovoz → Matn (Whisper) ──────────────────────────────────────────
    async def speech_to_text(
        self,
        audio_bytes: bytes,
        content_type: str = "audio/webm",
        language: str = "uz",
    ) -> dict:
        """
        Audio → Matn
        Qaytaradi: {"text": str, "language": str}
        """
        ext_map = {
            "audio/mpeg": "mp3",
            "audio/mp4":  "mp4",
            "audio/wav":  "wav",
            "audio/webm": "webm",
            "audio/ogg":  "ogg",
        }
        ext = ext_map.get(content_type, "webm")

        audio_file = io.BytesIO(audio_bytes)
        audio_file.name = f"audio.{ext}"

        try:
            transcript = await self._openai.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                language=SUPPORTED_LANGUAGES.get(language, "uz"),
            )
            return {"text": transcript.text.strip(), "language": language}

        except Exception as exc:
            logger.error(f"Whisper STT error: {exc}")
            return {"text": "", "language": language, "error": str(exc)}

    # ─── TTS: Matn → Ovoz (ElevenLabs) ──────────────────────────────────────
    async def text_to_speech(
        self,
        text: str,
        lang: str = "uz",
    ) -> bytes:
        """
        Matn → MP3 audio bytes (ElevenLabs)
        """
        if not self._elevenlabs_key:
            logger.warning("ElevenLabs API key yo'q!")
            return b""

        voice_id = ELEVENLABS_VOICES.get(lang, ELEVENLABS_VOICES["uz"])
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"

        headers = {
            "xi-api-key": self._elevenlabs_key,
            "Content-Type": "application/json",
        }

        payload = {
            "text": text,
            "model_id": "eleven_multilingual_v2",
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.75,
                "speed": 1.0,
            },
        }

        try:
            response = await self._http.post(url, json=payload, headers=headers)
            response.raise_for_status()
            return response.content   # MP3 bytes

        except Exception as exc:
            logger.error(f"ElevenLabs TTS error: {exc}")
            raise RuntimeError(f"TTS ishlamadi: {exc}") from exc

    async def close(self):
        await self._http.aclose()
        
# Fayl oxiriga qo'shing
from apps.config import settings
voice_service = VoiceService(
    openai_api_key=settings.OPENAI_API_KEY,
    elevenlabs_api_key=settings.ELEVENLABS_API_KEY,
)
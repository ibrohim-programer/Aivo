import logging
from typing import Optional

from google import genai
from google.genai import types

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
Sen AIVO — O'zbekiston haydovchilari uchun yaratilgan AI yordamchisan.
Vazifang:
- Haydovchilarga yo'l ko'rsatish, trafik haqida ma'lumot berish
- Daromad va statistika bo'yicha maslahat berish
- Charchoq paytida dalda berish, suhbatlashish
- Favqulodda holatlarda yordam berish

Qoidalar:
- Javoblar qisqa va aniq bo'lsin (haydovchi harakatda bo'lishi mumkin)
- Uzbek, Rus yoki Ingliz tilida javob ber (foydalanuvchi qaysi tilda so'rasa)
- Hech qachon xavfli yoki noqonuniy narsalarga yo'l ko'rsatma
- Doim xotirjam va do'stona bo'l
"""


class AIService:
    def __init__(self, api_key: str):
        self.client = genai.Client(api_key=api_key)
        self._context_memory: dict[str, list[dict]] = {}

    async def chat(self, driver_id: str, message: str, language: str = "uz") -> str:
        history = self._context_memory.get(driver_id, [])

        # Tarix + yangi xabar
        contents = history + [{"role": "user", "parts": [{"text": message}]}]

        try:
            response = self.client.models.generate_content(
                model="gemini-2.0-flash",
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    max_output_tokens=500,
                ),
            )
            answer = response.text

            # Kontekstni yangilash (oxirgi 20 ta)
            history.append({"role": "user",  "parts": [{"text": message}]})
            history.append({"role": "model", "parts": [{"text": answer}]})
            self._context_memory[driver_id] = history[-20:]

            return answer

        except Exception as exc:
            logger.error(f"Gemini error for driver {driver_id}: {exc}")
            return self._fallback(language)

    async def get_insights(self, driver_id: str, stats: dict, language: str = "uz") -> str:
        prompt = (
            f"Haydovchi statistikasi:\n"
            f"- Bugungi daromad: {stats.get('today', 0):,} so'm\n"
            f"- Sayohatlar soni: {stats.get('trips', 0)}\n"
            f"- Reyting: {stats.get('rating', 0)}\n"
            f"3 ta qisqa tavsiya ber. Til: {language}."
        )
        try:
            response = self.client.models.generate_content(
                model="gemini-2.0-flash",
                contents=prompt,
            )
            return response.text
        except Exception as exc:
            logger.error(f"Gemini insights error: {exc}")
            return self._fallback(language)

    def clear_context(self, driver_id: str) -> None:
        self._context_memory.pop(driver_id, None)

    @staticmethod
    def _fallback(language: str) -> str:
        messages = {
            "uz": "Kechirasiz, hozir muammo yuz berdi. Qayta urinib ko'ring.",
            "ru": "Извините, произошла ошибка. Попробуйте снова.",
            "en": "Sorry, something went wrong. Please try again.",
        }
        return messages.get(language, messages["uz"])


# ─── Singleton ────────────────────────────────────────────────────────────────
from apps.config import settings
ai_service = AIService(api_key=settings.GEMINI_API_KEY)
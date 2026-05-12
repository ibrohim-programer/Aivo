import pytest
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient


@pytest.mark.asyncio
class TestAIChat:
    async def test_chat_success(self, client: AsyncClient, registered_driver: dict):
        """Gemini mock bilan chat testi."""
        mock_answer = "Assalomu alaykum! Yordam bera olaman."

        with patch(
            "apps.services.ai_service.AIService.chat",
            new_callable=AsyncMock,
            return_value=mock_answer,
        ):
            response = await client.post(
                "/api/v1/ai/chat",
                json={"message": "Salom, yordam kerak"},
                headers=registered_driver["headers"],
            )

        assert response.status_code == 200
        data = response.json()
        assert data["reply"] == mock_answer
        assert "message_id" in data

    async def test_chat_empty_message(self, client: AsyncClient, registered_driver: dict):
        response = await client.post(
            "/api/v1/ai/chat",
            json={"message": ""},
            headers=registered_driver["headers"],
        )
        assert response.status_code == 422

    async def test_chat_unauthenticated(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/ai/chat",
            json={"message": "Salom"},
        )
        assert response.status_code == 403

    async def test_chat_too_long_message(self, client: AsyncClient, registered_driver: dict):
        response = await client.post(
            "/api/v1/ai/chat",
            json={"message": "a" * 5001},   # 5000 belgi limitdan oshiq
            headers=registered_driver["headers"],
        )
        assert response.status_code == 422


@pytest.mark.asyncio
class TestAIInsights:
    async def test_insights_success(self, client: AsyncClient, registered_driver: dict):
        mock_insight = "Bugun 8 ta sayohat ajoyib! Reyting 4.7 — davom eting."

        with patch(
            "apps.services.ai_service.AIService.get_insights",
            new_callable=AsyncMock,
            return_value=mock_insight,
        ):
            response = await client.get(
                "/api/v1/ai/insights",
                headers=registered_driver["headers"],
            )

        assert response.status_code == 200
        assert "insight" in response.json()


@pytest.mark.asyncio
class TestVoiceEndpoint:
    async def test_tts_success(self, client: AsyncClient, registered_driver: dict):
        """TTS mock bilan test."""
        fake_audio = b"fake-mp3-audio-bytes"

        with patch(
            "apps.services.voice_service.VoiceService.text_to_speech",
            new_callable=AsyncMock,
            return_value=fake_audio,
        ):
            response = await client.post(
                "/api/v1/ai/tts",
                json={"text": "Salom haydovchi", "language": "uz"},
                headers=registered_driver["headers"],
            )

        assert response.status_code == 200
        assert response.headers["content-type"] == "audio/mpeg"

    async def test_tts_empty_text(self, client: AsyncClient, registered_driver: dict):
        response = await client.post(
            "/api/v1/ai/tts",
            json={"text": "", "language": "uz"},
            headers=registered_driver["headers"],
        )
        assert response.status_code == 422
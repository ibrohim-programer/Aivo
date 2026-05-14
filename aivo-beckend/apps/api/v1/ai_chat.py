from fastapi import APIRouter, HTTPException, UploadFile, File, status
from fastapi.responses import Response
from pydantic import BaseModel

from apps.core.dependencies import CurrentUser, DBSession
from apps.services import ai_service, voice_service    # ✅ __init__.py dan import

router = APIRouter(prefix="/ai", tags=["AI Chat"])


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    reply: str


class TTSRequest(BaseModel):
    text: str
    language: str = "uz"


class InsightResponse(BaseModel):
    insights: list[str]


# ─── Matn suhbat ──────────────────────────────────────────────────────────────
@router.post("/chat", response_model=ChatResponse)
async def chat_with_aivo(payload: ChatRequest, current_user: CurrentUser):
    if not payload.message.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Xabar bo'sh")

    reply = await ai_service.chat(
        driver_id=str(current_user.id),
        message=payload.message,
    )
    return ChatResponse(reply=reply)


# ─── Ovozli buyruq: Audio → STT → Gemini → TTS → Audio ───────────────────────
@router.post("/voice")
async def voice_command(
    current_user: CurrentUser,
    audio: UploadFile = File(...),
):
    audio_bytes = await audio.read()

    if not audio_bytes:
        raise HTTPException(status_code=400, detail="Audio fayl bo'sh")

    # 1. Ovoz → Matn
    stt_result = await voice_service.speech_to_text(
        audio_bytes=audio_bytes,
        content_type=audio.content_type or "audio/webm",
        language=getattr(current_user, "language", "uz"),
    )
    recognized_text = stt_result.get("text", "")

    if not recognized_text:
        raise HTTPException(status_code=400, detail="Ovoz tanilmadi")

    # 2. Matn → AI javob
    reply_text = await ai_service.chat(
        driver_id=str(current_user.id),
        message=recognized_text,
    )

    # 3. AI javob → Audio
    reply_audio = await voice_service.text_to_speech(
        text=reply_text,
        lang=getattr(current_user, "language", "uz"),
    )

    return Response(
        content=reply_audio,
        media_type="audio/mpeg",
        headers={
            "X-Recognized-Text": recognized_text,
            "X-Reply-Text": reply_text,
        },
    )


from fastapi import Response, HTTPException, status
from botocore.exceptions import BotoCoreError, ClientError # Agar AWS ishlatilsa
# yoki boshqa servis xatolarini import qiling

# ─── TTS (Text-to-Speech) ─────────────────────────────────────────────────────
@router.post("/tts")
async def text_to_speech(payload: TTSRequest, current_user: CurrentUser):
    # 1. Bo'sh matn yuborilganini tekshirish
    if not payload.text.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Matn bo'sh bo'lishi mumkin emas"
        )

    try:
        # 2. Ovozli servisga murojaat
        audio_bytes = await voice_service.text_to_speech(
            text=payload.text,
            lang=payload.language,
        )

        # 3. Agar servis bo'sh javob qaytarsa
        if not audio_bytes:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
                detail="Ovozli faylni yaratishda xatolik yuz berdi"
            )

        # 4. To'g'ri javob qaytarish
        return Response(
            content=audio_bytes, 
            media_type="audio/mpeg",
            headers={"Content-Disposition": "attachment; filename=speech.mp3"}
        )

    except Exception as e:
        # Har qanday kutilmagan xatoni ushlash (Logging qilish tavsiya etiladi)
        print(f"TTS Error: {e}") 
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, 
            detail="Ovozli servis vaqtincha ishlamayapti"
        )


# ─── AI tavsiyalar ────────────────────────────────────────────────────────────
@router.get("/insights", response_model=InsightResponse)
async def get_ai_insights(current_user: CurrentUser, db: DBSession):
    stats = {"today": 0, "trips": 0, "rating": 5.0}
    insight_text = await ai_service.get_insights(
        driver_id=str(current_user.id),
        stats=stats,
    )
    return InsightResponse(insights=[insight_text])


# ─── Chat tarixini tozalash ───────────────────────────────────────────────────
@router.delete("/chat/history", status_code=status.HTTP_204_NO_CONTENT)
async def clear_chat_history(current_user: CurrentUser):
    ai_service.clear_context(driver_id=str(current_user.id))
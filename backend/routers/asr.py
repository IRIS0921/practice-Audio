import logging

from fastapi import APIRouter, File, HTTPException, UploadFile

from services.asr import AsrError, transcribe_audio

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/asr")
async def recognize_speech(file: UploadFile = File(...)):
    logger.info("[ASR] 收到语音识别请求")
    audio_bytes = await file.read()
    mime_type = file.content_type or "audio/webm"

    try:
        text = await transcribe_audio(audio_bytes, mime_type=mime_type)
    except AsrError as exc:
        raise HTTPException(status_code=422, detail=exc.user_message) from exc
    except Exception as exc:
        message = f"ASR 失败：服务内部异常 - {exc}"
        logger.exception(message)
        raise HTTPException(
            status_code=500,
            detail="语音识别服务暂时不可用，请稍后再试",
        ) from exc

    return {"text": text}

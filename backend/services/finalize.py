import base64
import logging

from schemas.search import Midpoint, PlaceItem
from services.reply import ReplyError, generate_reply_text
from services.tts import TtsError, synthesize_speech

logger = logging.getLogger(__name__)


class FinalizeError(Exception):
    def __init__(self, user_message: str, log_message: str | None = None):
        super().__init__(user_message)
        self.user_message = user_message
        self.log_message = log_message or user_message


async def finalize_meeting_result(
    address_a: str,
    address_b: str,
    category: str,
    midpoint: Midpoint,
    places: list[PlaceItem],
) -> dict[str, str]:
    logger.info(
        "[播报] 开始生成播报：address_a=%s，address_b=%s，category=%s，地点数=%d",
        address_a,
        address_b,
        category,
        len(places),
    )

    try:
        reply_text = await generate_reply_text(
            address_a=address_a,
            address_b=address_b,
            category=category,
            midpoint=midpoint,
            places=places,
        )
        audio_bytes, audio_mime = await synthesize_speech(reply_text)
    except (ReplyError, TtsError) as exc:
        raise FinalizeError(exc.user_message, exc.log_message) from exc

    if not audio_bytes:
        message = "播报失败：TTS 返回音频为空"
        logger.error("[播报] %s", message)
        raise FinalizeError("语音播报失败，请稍后再试", message)

    logger.info(
        "[播报] 审核通过，播报语已生成并完成 TTS，音频大小 %d 字节",
        len(audio_bytes),
    )

    return {
        "reply_text": reply_text,
        "audio_base64": base64.b64encode(audio_bytes).decode("ascii"),
        "audio_mime": audio_mime,
    }

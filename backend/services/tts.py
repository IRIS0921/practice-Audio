import base64
import logging
from typing import Any

import httpx

import config

logger = logging.getLogger(__name__)

TTS_API_URL = (
    "https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation"
)
MODEL = "qwen3-tts-flash"
VOICE = "Cherry"


class TtsError(Exception):
    def __init__(self, user_message: str, log_message: str | None = None):
        super().__init__(user_message)
        self.user_message = user_message
        self.log_message = log_message or user_message


def _get_api_key() -> str:
    api_key = config.get("BAILIAN_API_KEY")
    if not api_key:
        message = "TTS 失败：未在 backend/.env 中配置 BAILIAN_API_KEY"
        logger.error("[播报] %s", message)
        raise TtsError("语音播报服务未配置，请联系管理员", message)
    return api_key


def _extract_audio_bytes(payload: dict[str, Any]) -> bytes | None:
    output = payload.get("output")
    if not isinstance(output, dict):
        return None

    audio = output.get("audio")
    if not isinstance(audio, dict):
        return None

    data_b64 = audio.get("data")
    if isinstance(data_b64, str) and data_b64.strip():
        try:
            return base64.b64decode(data_b64)
        except (ValueError, TypeError):
            return None

    return None


async def synthesize_speech(text: str) -> tuple[bytes, str]:
    cleaned_text = text.strip()
    if not cleaned_text:
        message = "TTS 失败：播报文本为空"
        logger.error("[播报] %s", message)
        raise TtsError("播报内容为空，请稍后再试", message)

    api_key = _get_api_key()
    request_body = {
        "model": MODEL,
        "input": {
            "text": cleaned_text,
            "voice": VOICE,
            "language_type": "Chinese",
        },
    }

    try:
        async with httpx.AsyncClient(trust_env=False, timeout=60.0) as client:
            response = await client.post(
                TTS_API_URL,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json=request_body,
            )

            try:
                payload = response.json()
            except ValueError:
                message = (
                    f"TTS 失败：百炼返回非 JSON 响应，HTTP {response.status_code}，"
                    f"内容：{response.text[:200]}"
                )
                logger.error("[播报] %s", message)
                raise TtsError("语音播报失败，请稍后再试", message)

            status_code = payload.get("status_code", response.status_code)
            if response.status_code != 200 or status_code != 200:
                api_message = payload.get("message", "未知错误")
                api_code = payload.get("code", "未知错误码")
                message = (
                    f"TTS 失败：百炼接口返回 HTTP {response.status_code}，"
                    f"status_code={status_code}，code={api_code}，message={api_message}"
                )
                logger.error("[播报] %s", message)
                raise TtsError("语音播报失败，请稍后再试", message)

            audio_bytes = _extract_audio_bytes(payload)
            if audio_bytes:
                return audio_bytes, "audio/wav"

            audio = payload.get("output", {}).get("audio", {})
            audio_url = audio.get("url") if isinstance(audio, dict) else None
            if not isinstance(audio_url, str) or not audio_url.strip():
                message = f"TTS 失败：百炼未返回音频数据，原始响应：{payload}"
                logger.error("[播报] %s", message)
                raise TtsError("语音播报失败，请稍后再试", message)

            audio_response = await client.get(audio_url)
            if audio_response.status_code != 200 or not audio_response.content:
                message = (
                    f"TTS 失败：下载音频文件失败，HTTP {audio_response.status_code}"
                )
                logger.error("[播报] %s", message)
                raise TtsError("语音播报失败，请稍后再试", message)

            mime_type = audio_response.headers.get("content-type", "audio/wav")
            return audio_response.content, mime_type
    except httpx.RequestError as exc:
        message = f"TTS 失败：请求百炼接口网络异常 - {exc}"
        logger.error("[播报] %s", message)
        raise TtsError("语音播报服务暂时不可用，请稍后再试", message) from exc

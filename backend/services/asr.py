import base64
import logging
from typing import Any

import httpx

import config

logger = logging.getLogger(__name__)

ASR_API_URL = (
    "https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation"
)
MODEL = "qwen3-asr-flash"
MAX_AUDIO_BYTES = 10 * 1024 * 1024


class AsrError(Exception):
    def __init__(self, user_message: str, log_message: str | None = None):
        super().__init__(user_message)
        self.user_message = user_message
        self.log_message = log_message or user_message


def _get_api_key() -> str:
    api_key = config.get("BAILIAN_API_KEY")
    if not api_key:
        message = "ASR 失败：未在 backend/.env 中配置 BAILIAN_API_KEY"
        logger.error("[ASR] %s", message)
        raise AsrError("语音识别服务未配置，请联系管理员", message)
    return api_key


def _extract_text(payload: dict[str, Any]) -> str | None:
    output = payload.get("output")
    if not isinstance(output, dict):
        return None

    choices = output.get("choices")
    if not isinstance(choices, list) or not choices:
        return None

    message = choices[0].get("message")
    if not isinstance(message, dict):
        return None

    content = message.get("content")
    if not isinstance(content, list) or not content:
        return None

    text = content[0].get("text")
    if not isinstance(text, str):
        return None

    stripped = text.strip()
    return stripped or None


def _build_data_uri(audio_bytes: bytes, mime_type: str) -> str:
    encoded = base64.b64encode(audio_bytes).decode("ascii")
    return f"data:{mime_type};base64,{encoded}"


async def transcribe_audio(audio_bytes: bytes, mime_type: str = "audio/webm") -> str:
    if not audio_bytes:
        message = "ASR 失败：音频内容为空"
        logger.error("[ASR] %s", message)
        raise AsrError("音频文件为空，请重新录音", message)

    if len(audio_bytes) > MAX_AUDIO_BYTES:
        message = f"ASR 失败：音频过大（{len(audio_bytes)} 字节），超过 10MB 限制"
        logger.error("[ASR] %s", message)
        raise AsrError("录音文件过大，请缩短录音时长后重试", message)

    api_key = _get_api_key()
    data_uri = _build_data_uri(audio_bytes, mime_type)

    request_body = {
        "model": MODEL,
        "input": {
            "messages": [
                {
                    "role": "user",
                    "content": [{"audio": data_uri}],
                }
            ]
        },
        "parameters": {
            "asr_options": {
                "enable_itn": False,
            }
        },
    }

    try:
        async with httpx.AsyncClient(trust_env=False, timeout=60.0) as client:
            response = await client.post(
                ASR_API_URL,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json=request_body,
            )
    except httpx.RequestError as exc:
        message = f"ASR 失败：请求百炼接口网络异常 - {exc}"
        logger.error("[ASR] %s", message)
        raise AsrError("语音识别服务暂时不可用，请稍后再试", message) from exc

    try:
        payload = response.json()
    except ValueError:
        message = (
            f"ASR 失败：百炼返回非 JSON 响应，HTTP {response.status_code}，"
            f"内容：{response.text[:200]}"
        )
        logger.error("[ASR] %s", message)
        raise AsrError("语音识别失败，请重新录音后再试", message)

    if response.status_code != 200:
        api_message = payload.get("message", "未知错误")
        api_code = payload.get("code", "未知错误码")
        message = (
            f"ASR 失败：百炼接口返回 HTTP {response.status_code}，"
            f"code={api_code}，message={api_message}"
        )
        logger.error("[ASR] %s", message)
        raise AsrError("语音识别失败，请重新录音后再试", message)

    text = _extract_text(payload)
    if not text:
        message = f"ASR 失败：识别结果为空，原始响应：{payload}"
        logger.error("[ASR] %s", message)
        raise AsrError("未能识别出有效文字，请说清楚一些再试", message)

    logger.info("[ASR] 审核通过，识别文字：%s", text)
    return text

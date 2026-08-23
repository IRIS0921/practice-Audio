import logging
from typing import Any

import httpx

import config
from schemas.search import Midpoint, PlaceItem

logger = logging.getLogger(__name__)

DEEPSEEK_API_URL = "https://api.deepseek.com/chat/completions"
MODEL = "deepseek-v4-flash"

SYSTEM_PROMPT = """你是一个语音助手，负责把碰面推荐结果整理成一句自然、口语化的播报语。

要求：
- 只输出一句话，不要分段、不要列表、不要引号
- 语气亲切自然，适合语音播放
- 明确提到两人中间的位置区域，并推荐第一家地点
- 必须包含推荐地点名称和地址
- 示例：你们中间的位置在西湖附近，推荐星巴克湖滨店，地址在延安路某某号"""


class ReplyError(Exception):
    def __init__(self, user_message: str, log_message: str | None = None):
        super().__init__(user_message)
        self.user_message = user_message
        self.log_message = log_message or user_message


def _get_api_key() -> str:
    api_key = config.get("DEEPSEEK_API_KEY")
    if not api_key:
        message = "播报文案生成失败：未在 backend/.env 中配置 DEEPSEEK_API_KEY"
        logger.error("[播报] %s", message)
        raise ReplyError("播报服务未配置，请联系管理员", message)
    return api_key


def _build_user_prompt(
    address_a: str,
    address_b: str,
    category: str,
    midpoint: Midpoint,
    places: list[PlaceItem],
) -> str:
    place_lines = "\n".join(
        f"{index + 1}. {place.name}，地址：{place.address}"
        for index, place in enumerate(places[:3])
    )
    return (
        f"我的地址：{address_a}\n"
        f"朋友地址：{address_b}\n"
        f"想找的类型：{category}\n"
        f"中点坐标：经度 {midpoint.lng:.6f}，纬度 {midpoint.lat:.6f}\n"
        f"附近候选地点：\n{place_lines}\n"
        "请推荐第一家地点，生成一句播报语。"
    )


async def generate_reply_text(
    address_a: str,
    address_b: str,
    category: str,
    midpoint: Midpoint,
    places: list[PlaceItem],
) -> str:
    if not places:
        message = "播报文案生成失败：地点列表为空"
        logger.error("[播报] %s", message)
        raise ReplyError("没有可推荐的地点，请先完成地图搜索", message)

    api_key = _get_api_key()
    user_prompt = _build_user_prompt(address_a, address_b, category, midpoint, places)

    request_body = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.7,
    }

    try:
        async with httpx.AsyncClient(trust_env=False, timeout=60.0) as client:
            response = await client.post(
                DEEPSEEK_API_URL,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json=request_body,
            )
    except httpx.RequestError as exc:
        message = f"播报文案生成失败：请求 DeepSeek 接口网络异常 - {exc}"
        logger.error("[播报] %s", message)
        raise ReplyError("播报文案生成失败，请稍后再试", message) from exc

    try:
        payload: dict[str, Any] = response.json()
    except ValueError:
        message = (
            f"播报文案生成失败：DeepSeek 返回非 JSON 响应，HTTP {response.status_code}，"
            f"内容：{response.text[:200]}"
        )
        logger.error("[播报] %s", message)
        raise ReplyError("播报文案生成失败，请稍后再试", message)

    if response.status_code != 200:
        api_message = payload.get("error", {}).get("message", payload.get("message", "未知错误"))
        message = (
            f"播报文案生成失败：DeepSeek 接口返回 HTTP {response.status_code}，"
            f"message={api_message}"
        )
        logger.error("[播报] %s", message)
        raise ReplyError("播报文案生成失败，请稍后再试", message)

    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices:
        message = f"播报文案生成失败：DeepSeek 响应缺少 choices，原始响应：{payload}"
        logger.error("[播报] %s", message)
        raise ReplyError("播报文案生成失败，请稍后再试", message)

    content = choices[0].get("message", {}).get("content")
    if not isinstance(content, str) or not content.strip():
        message = f"播报文案生成失败：DeepSeek 返回内容为空，原始响应：{payload}"
        logger.error("[播报] %s", message)
        raise ReplyError("播报文案生成失败，请稍后再试", message)

    reply_text = content.strip().strip('"').strip("“").strip("”")
    logger.info("[播报] 文案生成审核通过：%s", reply_text)
    return reply_text

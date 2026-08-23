import json
import logging
import re
from typing import Any

import httpx

import config

logger = logging.getLogger(__name__)

DEEPSEEK_API_URL = "https://api.deepseek.com/chat/completions"
MODEL = "deepseek-v4-flash"
DEFAULT_CATEGORY = "咖啡店"

SYSTEM_PROMPT = """你是一个信息提取助手。用户会用自然语言描述两个人想在哪里碰面。

请从用户输入中提取以下三个字段：
1. address_a：说话人（"我"）所在的地址或地标
2. address_b：朋友所在的地址或地标
3. category：碰面想做什么，或想找什么类型的场所（如咖啡店、餐厅、公园等）

输出要求：
- 只输出 JSON，不要输出任何解释、前缀或 Markdown 代码块
- 输出格式固定为：{"address_a": "...", "address_b": "...", "category": "..."}
- 地址尽量简洁，保留完整地标常用名（如「杭州东站」不要缩成「杭州东」），不要添加无关描述
- 如果用户没有说明想做什么，category 使用默认值 "咖啡店"
- 如果无法识别出两个地址中的任意一个，对应字段仍尽量根据上下文填写，不要留空字符串"""


class ExtractError(Exception):
    def __init__(self, user_message: str, log_message: str | None = None):
        super().__init__(user_message)
        self.user_message = user_message
        self.log_message = log_message or user_message


def _get_api_key() -> str:
    api_key = config.get("DEEPSEEK_API_KEY")
    if not api_key:
        message = "信息提取失败：未在 backend/.env 中配置 DEEPSEEK_API_KEY"
        logger.error("[提取] %s", message)
        raise ExtractError("信息提取服务未配置，请联系管理员", message)
    return api_key


def _strip_code_fence(content: str) -> str:
    stripped = content.strip()
    if stripped.startswith("```"):
        stripped = re.sub(r"^```(?:json)?\s*", "", stripped, flags=re.IGNORECASE)
        stripped = re.sub(r"\s*```$", "", stripped)
    return stripped.strip()


def _validate_extracted(data: dict[str, Any]) -> dict[str, str]:
    required_fields = ("address_a", "address_b", "category")
    for field in required_fields:
        if field not in data:
            message = f"信息提取失败：返回 JSON 缺少字段 {field}，原始数据：{data}"
            logger.error("[提取] %s", message)
            raise ExtractError("未能从话里提取出完整地址信息，请说清楚两个地点", message)

    address_a = str(data["address_a"]).strip()
    address_b = str(data["address_b"]).strip()
    category = str(data["category"]).strip() or DEFAULT_CATEGORY

    if not address_a or not address_b:
        message = (
            f"信息提取失败：地址字段为空，address_a={address_a!r}，"
            f"address_b={address_b!r}"
        )
        logger.error("[提取] %s", message)
        raise ExtractError("未能从话里提取出两个地点，请重新说明", message)

    return {
        "address_a": address_a,
        "address_b": address_b,
        "category": category,
    }


def _parse_model_output(content: str) -> dict[str, str]:
    try:
        payload = json.loads(_strip_code_fence(content))
    except json.JSONDecodeError as exc:
        message = f"信息提取失败：模型返回内容不是合法 JSON，内容：{content[:300]}"
        logger.error("[提取] %s", message)
        raise ExtractError("信息提取失败，请重新说明两个地点", message) from exc

    if not isinstance(payload, dict):
        message = f"信息提取失败：模型返回的 JSON 不是对象，内容：{payload}"
        logger.error("[提取] %s", message)
        raise ExtractError("信息提取失败，请重新说明两个地点", message)

    return _validate_extracted(payload)


async def extract_meeting_info(text: str) -> dict[str, str]:
    cleaned_text = text.strip()
    if not cleaned_text:
        message = "信息提取失败：输入文字为空"
        logger.error("[提取] %s", message)
        raise ExtractError("识别文字为空，请重新录音", message)

    api_key = _get_api_key()
    request_body = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": cleaned_text},
        ],
        "temperature": 0.1,
        "response_format": {"type": "json_object"},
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
        message = f"信息提取失败：请求 DeepSeek 接口网络异常 - {exc}"
        logger.error("[提取] %s", message)
        raise ExtractError("信息提取服务暂时不可用，请稍后再试", message) from exc

    try:
        payload = response.json()
    except ValueError:
        message = (
            f"信息提取失败：DeepSeek 返回非 JSON 响应，HTTP {response.status_code}，"
            f"内容：{response.text[:200]}"
        )
        logger.error("[提取] %s", message)
        raise ExtractError("信息提取失败，请重新说明两个地点", message)

    if response.status_code != 200:
        api_message = payload.get("error", {}).get("message", payload.get("message", "未知错误"))
        message = (
            f"信息提取失败：DeepSeek 接口返回 HTTP {response.status_code}，"
            f"message={api_message}"
        )
        logger.error("[提取] %s", message)
        raise ExtractError("信息提取失败，请重新说明两个地点", message)

    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices:
        message = f"信息提取失败：DeepSeek 响应缺少 choices，原始响应：{payload}"
        logger.error("[提取] %s", message)
        raise ExtractError("信息提取失败，请重新说明两个地点", message)

    content = choices[0].get("message", {}).get("content")
    if not isinstance(content, str) or not content.strip():
        message = f"信息提取失败：DeepSeek 返回内容为空，原始响应：{payload}"
        logger.error("[提取] %s", message)
        raise ExtractError("信息提取失败，请重新说明两个地点", message)

    result = _parse_model_output(content)
    logger.info(
        "[提取] 审核通过：address_a=%s，address_b=%s，category=%s",
        result["address_a"],
        result["address_b"],
        result["category"],
    )
    return result

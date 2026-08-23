import logging
from typing import Any

import httpx

import config

logger = logging.getLogger(__name__)

AMAP_BASE_URL = "https://restapi.amap.com"
GEOCODE_PATH = "/v3/geocode/geo"
PLACE_TEXT_PATH = "/v3/place/text"
PLACE_AROUND_PATH = "/v3/place/around"
REQUEST_TIMEOUT = 15.0


class AmapClientError(Exception):
    def __init__(self, user_message: str, log_message: str | None = None):
        super().__init__(user_message)
        self.user_message = user_message
        self.log_message = log_message or user_message


def _get_api_key() -> str:
    api_key = config.get("AMAP_API_KEY")
    if not api_key:
        message = "地图搜索失败：未在 backend/.env 中配置 AMAP_API_KEY"
        logger.error("[地图搜索] %s", message)
        raise AmapClientError("地图服务未配置，请联系管理员", message)
    return api_key


async def _amap_get(path: str, params: dict[str, Any]) -> dict[str, Any]:
    api_key = _get_api_key()
    query = {"key": api_key, **params}

    try:
        async with httpx.AsyncClient(
            trust_env=False,
            timeout=REQUEST_TIMEOUT,
            base_url=AMAP_BASE_URL,
        ) as client:
            response = await client.get(path, params=query)
    except httpx.TimeoutException as exc:
        message = f"高德接口网络超时：path={path}，params={params}"
        logger.error("[地图搜索] %s", message)
        raise AmapClientError("地图服务请求超时，请稍后再试", message) from exc
    except httpx.RequestError as exc:
        message = f"高德接口网络异常：path={path}，error={exc}"
        logger.error("[地图搜索] %s", message)
        raise AmapClientError("地图服务请求失败，请检查网络后重试", message) from exc

    try:
        payload = response.json()
    except ValueError as exc:
        message = (
            f"高德接口返回非 JSON：path={path}，HTTP {response.status_code}，"
            f"body={response.text[:200]}"
        )
        logger.error("[地图搜索] %s", message)
        raise AmapClientError("地图服务暂时不可用，请稍后再试", message) from exc

    return payload


async def geocode_address(address: str) -> dict[str, Any]:
    return await _amap_get(GEOCODE_PATH, {"address": address})


async def search_place_text(keywords: str) -> dict[str, Any]:
    return await _amap_get(
        PLACE_TEXT_PATH,
        {
            "keywords": keywords,
            "offset": 1,
            "page": 1,
            "extensions": "base",
        },
    )


async def search_places_around(
    lng: float,
    lat: float,
    keywords: str,
    limit: int = 3,
) -> dict[str, Any]:
    return await _amap_get(
        PLACE_AROUND_PATH,
        {
            "location": f"{lng},{lat}",
            "keywords": keywords,
            "radius": 3000,
            "offset": limit,
            "page": 1,
            "extensions": "base",
        },
    )

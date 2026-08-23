import logging
from typing import Any

from services.amap_client import geocode_address, search_place_text, search_places_around

logger = logging.getLogger(__name__)

AMAP_SUCCESS_STATUS = "1"
AMAP_ENGINE_DATA_ERROR = "30001"


class SearchError(Exception):
    def __init__(self, user_message: str, log_message: str | None = None):
        super().__init__(user_message)
        self.user_message = user_message
        self.log_message = log_message or user_message


def _amap_error_message(payload: dict[str, Any], action: str, extra: str = "") -> str:
    status = payload.get("status", "未知")
    info = payload.get("info", "未知错误")
    infocode = payload.get("infocode", "未知")
    suffix = f"，{extra}" if extra else ""
    return (
        f"高德{action}调用失败：status={status}，infocode={infocode}，"
        f"info={info}{suffix}"
    )


def _ensure_amap_success(payload: dict[str, Any], action: str) -> None:
    status = str(payload.get("status", ""))
    if status == AMAP_SUCCESS_STATUS:
        return

    message = _amap_error_message(payload, action)
    logger.error(message)
    raise SearchError("地图服务暂时不可用，请稍后再试", message)


def _parse_location(location: str) -> tuple[float, float]:
    lng_str, lat_str = location.split(",", 1)
    return float(lng_str), float(lat_str)


def _address_not_found_error(address_label: str, address_value: str) -> SearchError:
    if address_label == "address_a":
        message = f"地址解析失败：我的地址未识别出坐标，address_a={address_value!r}"
        user_message = "你的地址没识别出来，换个说法再说说"
    else:
        message = f"地址解析失败：朋友地址未识别出坐标，address_b={address_value!r}"
        user_message = "朋友的地址没识别出来，换个说法再说说"
    logger.error(message)
    return SearchError(user_message, message)


def _parse_amap_location(location: Any) -> tuple[float, float] | None:
    if not isinstance(location, str) or "," not in location:
        return None
    try:
        return _parse_location(location)
    except ValueError:
        return None


def _try_geocode_location(
    payload: dict[str, Any],
    address_label: str,
    address_value: str,
) -> tuple[float, float] | None:
    status = str(payload.get("status", ""))
    infocode = str(payload.get("infocode", ""))
    extra = f"address={address_value!r}，field={address_label}"

    if status != AMAP_SUCCESS_STATUS:
        message = _amap_error_message(payload, "地理编码", extra)
        if infocode == AMAP_ENGINE_DATA_ERROR:
            logger.warning("%s，将改用关键字搜索", message)
            return None
        logger.error("[地图搜索] %s", message)
        raise SearchError("地图服务暂时不可用，请稍后再试", message)

    geocodes = payload.get("geocodes") or []
    if not geocodes:
        logger.info("高德地理编码无结果，将改用关键字搜索：%s", extra)
        return None

    location = _parse_amap_location(geocodes[0].get("location"))
    if location is None:
        logger.info(
            "高德地理编码坐标异常，将改用关键字搜索：%s，location=%r",
            extra,
            geocodes[0].get("location"),
        )
        return None
    return location


def _try_place_location(
    payload: dict[str, Any],
    address_label: str,
    address_value: str,
) -> tuple[float, float] | None:
    status = str(payload.get("status", ""))
    extra = f"keywords={address_value!r}，field={address_label}"

    if status != AMAP_SUCCESS_STATUS:
        message = _amap_error_message(payload, "关键字搜索", extra)
        logger.error("[地图搜索] %s", message)
        raise SearchError("地图服务暂时不可用，请稍后再试", message)

    pois = payload.get("pois") or []
    if not pois:
        logger.info("高德关键字搜索无结果：%s", extra)
        return None

    location = _parse_amap_location(pois[0].get("location"))
    if location is None:
        logger.info(
            "高德关键字搜索坐标异常：%s，location=%r",
            extra,
            pois[0].get("location"),
        )
        return None

    logger.info(
        "地址改用关键字搜索解析成功：%s=%r，name=%r",
        address_label,
        address_value,
        pois[0].get("name"),
    )
    return location


async def _resolve_address(
    address_label: str,
    address_value: str,
) -> tuple[float, float]:
    geocode_payload = await geocode_address(address_value)
    location = _try_geocode_location(geocode_payload, address_label, address_value)
    if location is not None:
        return location

    place_payload = await search_place_text(address_value)
    location = _try_place_location(place_payload, address_label, address_value)
    if location is not None:
        return location

    raise _address_not_found_error(address_label, address_value)


def _validate_places(payload: dict[str, Any], category: str) -> list[dict[str, str]]:
    _ensure_amap_success(payload, "周边搜索")

    pois = payload.get("pois") or []
    if not pois:
        message = f"高德周边搜索失败：中点附近未找到「{category}」类地点"
        logger.error("[地图搜索] %s", message)
        raise SearchError("这附近找不到这类地方，换个类型或地址试试", message)

    places: list[dict[str, str]] = []
    for poi in pois[:3]:
        name = str(poi.get("name", "")).strip()
        address = str(poi.get("address", "")).strip()
        if name:
            places.append({"name": name, "address": address or "地址暂无"})

    if not places:
        message = f"高德周边搜索失败：返回 POI 无有效名称，category={category!r}"
        logger.error("[地图搜索] %s", message)
        raise SearchError("这附近找不到这类地方，换个类型或地址试试", message)

    return places


async def search_meeting_places(
    address_a: str,
    address_b: str,
    category: str,
) -> dict[str, Any]:
    lng_a, lat_a = await _resolve_address("address_a", address_a)
    lng_b, lat_b = await _resolve_address("address_b", address_b)

    mid_lng = (lng_a + lng_b) / 2
    mid_lat = (lat_a + lat_b) / 2

    around_result = await search_places_around(mid_lng, mid_lat, category, limit=3)
    places = _validate_places(around_result, category)

    logger.info(
        "[地图搜索] 审核通过：中点=(%.6f, %.6f)，返回 %d 个地点",
        mid_lng,
        mid_lat,
        len(places),
    )

    return {
        "midpoint": {"lng": mid_lng, "lat": mid_lat},
        "places": places,
    }

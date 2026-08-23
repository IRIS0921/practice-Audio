import logging

from fastapi import APIRouter, HTTPException

from schemas.search import SearchRequest, SearchResponse
from services.amap_client import AmapClientError
from services.search import SearchError, search_meeting_places

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/search", response_model=SearchResponse)
async def search_places(body: SearchRequest):
    logger.info(
        "[地图搜索] 收到搜索请求：address_a=%s，address_b=%s，category=%s",
        body.address_a,
        body.address_b,
        body.category,
    )
    try:
        result = await search_meeting_places(
            address_a=body.address_a,
            address_b=body.address_b,
            category=body.category,
        )
    except (SearchError, AmapClientError) as exc:
        raise HTTPException(status_code=422, detail=exc.user_message) from exc
    except Exception as exc:
        message = f"地图搜索失败：服务内部异常 - {exc}"
        logger.exception("[地图搜索] %s", message)
        raise HTTPException(
            status_code=500,
            detail="地图搜索服务暂时不可用，请稍后再试",
        ) from exc

    return SearchResponse(**result)

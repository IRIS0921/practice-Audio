import logging

from fastapi import APIRouter, HTTPException

from schemas.finalize import FinalizeRequest, FinalizeResponse
from services.finalize import FinalizeError, finalize_meeting_result

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/finalize", response_model=FinalizeResponse)
async def finalize_result(body: FinalizeRequest):
    logger.info(
        "[播报] 收到播报请求：address_a=%s，address_b=%s，category=%s，地点数=%d",
        body.address_a,
        body.address_b,
        body.category,
        len(body.places),
    )
    try:
        result = await finalize_meeting_result(
            address_a=body.address_a,
            address_b=body.address_b,
            category=body.category,
            midpoint=body.midpoint,
            places=body.places,
        )
    except FinalizeError as exc:
        raise HTTPException(status_code=422, detail=exc.user_message) from exc
    except Exception as exc:
        message = f"播报失败：服务内部异常 - {exc}"
        logger.exception("[播报] %s", message)
        raise HTTPException(
            status_code=500,
            detail="播报服务暂时不可用，请稍后再试",
        ) from exc

    return FinalizeResponse(**result)

import logging

from fastapi import APIRouter, HTTPException

from schemas.extract import ExtractRequest, ExtractResponse
from services.extract import ExtractError, extract_meeting_info

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/extract", response_model=ExtractResponse)
async def extract_info(body: ExtractRequest):
    logger.info("[提取] 收到信息提取请求")
    try:
        result = await extract_meeting_info(body.text)
    except ExtractError as exc:
        raise HTTPException(status_code=422, detail=exc.user_message) from exc
    except Exception as exc:
        message = f"信息提取失败：服务内部异常 - {exc}"
        logger.exception("[提取] %s", message)
        raise HTTPException(
            status_code=500,
            detail="信息提取服务暂时不可用，请稍后再试",
        ) from exc

    return ExtractResponse(**result)

from datetime import datetime
from pathlib import Path
import logging

import aiofiles
from fastapi import APIRouter, File, UploadFile

router = APIRouter()
logger = logging.getLogger(__name__)

STORAGE_DIR = Path(__file__).resolve().parent.parent / "storage"


@router.post("/upload")
async def upload_audio(file: UploadFile = File(...)):
    logger.info("[上传] 收到音频上传请求，文件名=%s", file.filename)

    STORAGE_DIR.mkdir(parents=True, exist_ok=True)

    suffix = Path(file.filename or "recording.webm").suffix or ".webm"
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"recording_{timestamp}{suffix}"
    filepath = STORAGE_DIR / filename

    content = await file.read()
    if not content:
        logger.error("[上传] 审核未通过：音频文件为空")
        return {"success": False, "filename": None}

    async with aiofiles.open(filepath, "wb") as out_file:
        await out_file.write(content)

    logger.info("[上传] 审核通过，文件已保存：%s（%d 字节）", filename, len(content))
    return {"success": True, "filename": filename}

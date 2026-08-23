from datetime import datetime
from pathlib import Path

import aiofiles
from fastapi import APIRouter, File, UploadFile

router = APIRouter()

STORAGE_DIR = Path(__file__).resolve().parent.parent / "storage"


@router.post("/upload")
async def upload_audio(file: UploadFile = File(...)):
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)

    suffix = Path(file.filename or "recording.webm").suffix or ".webm"
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"recording_{timestamp}{suffix}"
    filepath = STORAGE_DIR / filename

    content = await file.read()
    async with aiofiles.open(filepath, "wb") as out_file:
        await out_file.write(content)

    return {"success": True, "filename": filename}

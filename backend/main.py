import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import config
from routers.asr import router as asr_router
from routers.extract import router as extract_router
from routers.finalize import router as finalize_router
from routers.search import router as search_router
from routers.upload import router as upload_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

app = FastAPI(title="语音约碰面后端")

_default_origins = [
    "http://localhost:5175",
    "http://127.0.0.1:5175",
]
_cors_from_env = config.get("CORS_ORIGINS", "")
_env_origins = [
    origin.strip()
    for origin in _cors_from_env.split(",")
    if origin.strip()
]
_cors_origins = list(dict.fromkeys(_default_origins + _env_origins))

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload_router)
app.include_router(asr_router)
app.include_router(extract_router)
app.include_router(search_router)
app.include_router(finalize_router)


@app.get("/")
def root():
    return "语音约碰面后端已启动"


@app.get("/health")
def health():
    return {"status": "ok"}

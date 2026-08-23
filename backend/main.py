from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import config

app = FastAPI(title="语音约碰面后端")

_cors_origins = config.get("CORS_ORIGINS", "http://localhost:5175")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in _cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return "语音约碰面后端已启动"


@app.get("/health")
def health():
    return {"status": "ok"}

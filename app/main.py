from fastapi import FastAPI, status
from prometheus_fastapi_instrumentator import Instrumentator

from app.routers.auth import auth
from app.routers.health import health_router
from app.routers.mbn_serve import mbn_router
from app.routers.vllm_serve import chat_router

app = FastAPI()
app.include_router(health_router)
app.include_router(auth)
app.include_router(mbn_router)
app.include_router(chat_router)


@app.get("/health", status_code=status.HTTP_200_OK, tags=["app"])
async def app_health():
    return {"fastapi": "ok"}


Instrumentator(
    should_group_status_codes=True,
    should_ignore_untemplated=True,
    should_instrument_requests_inprogress=True,
    inprogress_labels=True,
    should_exclude_streaming_duration=True,
    excluded_handlers=[
        "/metrics",
        "/health",
        "/docs",
        "/redoc",
        "/openapi.json",
        "/favicon.ico",
    ],
).instrument(app).expose(app, endpoint="/metrics")

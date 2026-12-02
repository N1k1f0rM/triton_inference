import os

import httpx
from fastapi import APIRouter, HTTPException, status
from httpx import RequestError

TRITON_HTTP_URL = os.getenv("TRITON_BASE_URL", "http://triton:8000")
VLLM_HTTP_URL = os.getenv("VLLM_HTTP_URL", "http://")

health_router = APIRouter(prefix="/v2/health", tags=["triton_health"])


async def check_triton(url: str) -> bool:
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            response = await client.get(url)
        return response.status_code == status.HTTP_200_OK
    except RequestError:
        return False


@health_router.get("/ready", status_code=status.HTTP_200_OK)
async def triton_health():
    is_ready = await check_triton(f"{TRITON_HTTP_URL}/v2/health/ready")

    if not is_ready:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE)

    return {"status": "ok"}


@health_router.get("/live", status_code=status.HTTP_200_OK)
async def triton_alive():
    is_ready = await check_triton(f"{TRITON_HTTP_URL}/v2/health/live")

    if not is_ready:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE)

    return {"status": "alive"}


@health_router.get("/mbn_alive", status_code=status.HTTP_200_OK)
async def mbn_alive():

    model_name = "mobilenet-v3-large"

    is_alive = await check_triton(f"{TRITON_HTTP_URL}/v2/models/{model_name}/ready")
    if not is_alive:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"{model_name} is not ready",
        )

    return {"status": "ok", "model": f"{model_name}"}


@health_router.get("/qwen_alive", status_code=status.HTTP_200_OK)
async def qwen_alive():

    model_name = "qwen2.5-1.5b"

    is_alive = await check_triton(f"{TRITON_HTTP_URL}/v2/models/{model_name}/ready")
    if not is_alive:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"{model_name} is not ready",
        )

    return {"status": "ok", "model": f"{model_name}"}

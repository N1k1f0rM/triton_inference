import json

import httpx
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.config.triton import settings
from app.schemas.chat import ChatRequest
from app.security.deps import get_current_user

chat_router = APIRouter(prefix="/v2/models/qwen2.5-1.5b", tags=["chat"])
TRITON_URL = settings.TRITON_BASE_URL.replace("http://", "")


@chat_router.post("/chat")
async def chat_stream(request: ChatRequest, current_user=Depends(get_current_user)):
    prompt = ""
    for msg in request.messages:
        role = "user" if msg.role in ["user", "human"] else "assistant"
        prompt += f"<|im_start|>{role}\n{msg.content}<|im_end|>\n"
    prompt += "<|im_start|>assistant\n"

    triton_payload = {
        "text_input": prompt,
        "max_tokens": request.max_tokens,
        "temperature": request.temperature,
        "stream": True,
    }

    async def event_generator():
        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream(
                "POST",
                f"http://{TRITON_URL}/v2/models/qwen2.5-1.5b/generate_stream",
                json=triton_payload,
            ) as response:
                if response.status_code != 200:
                    detail = (await response.aread()).decode("utf-8", errors="replace")
                    yield f"data: {json.dumps({'error': detail or 'Triton error'})}\n\n"
                    return

                async for line in response.aiter_lines():
                    if line.startswith("data:"):
                        yield f"{line}\n\n"

                yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )

import os

import numpy as np
import torch
import tritonclient.http as httpclient
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.preprocessing.mbn3l_preproc import classes, preprocess_image
from app.schemas.mbn3l import VisionItem, VisionResponse
from app.security.deps import get_current_user

TRITON_URL = os.getenv("TRITON_BASE_URL", "http://triton:8000").replace("http://", "")
triton_client = httpclient.InferenceServerClient(url=TRITON_URL)
mbn_router = APIRouter(prefix="/v2/models/mobilenet-v3-large", tags=["mobilenet"])


@mbn_router.post("/vision", response_model=VisionResponse)
async def predict_class(
    file: UploadFile = File(...), current_user: str = Depends(get_current_user)
):

    image_bytes = await file.read()
    if len(image_bytes) > 10 * 1024 * 1024:
        raise HTTPException(status_code=status.HTTP_413_CONTENT_TOO_LARGE)

    try:
        preprocessed_image = preprocess_image(image_bytes)
        input_np = preprocessed_image.numpy().astype(np.float32)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=f"{e}"
        ) from e

    inputs = []
    infer_input = httpclient.InferInput("image_tensor", input_np.shape, "FP32")
    infer_input.set_data_from_numpy(input_np)
    inputs.append(infer_input)

    try:
        response = triton_client.infer(
            model_name="mobilenet-v3-large",
            inputs=inputs,
        )
        logits = response.as_numpy("class_logits")
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"{e}"
        ) from e

    probs = torch.softmax(torch.from_numpy(logits), dim=1)
    top5_probs, top5_indicies = torch.topk(probs, k=5, dim=1)

    predictions = []

    for score, idx in zip(top5_probs[0], top5_indicies[0], strict=True):
        predictions.append(
            VisionItem(class_id=int(idx), label=classes[int(idx)], score=float(score))
        )

    return VisionResponse(predictions=predictions)

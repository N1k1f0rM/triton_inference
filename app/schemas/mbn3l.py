from pydantic import BaseModel


class VisionItem(BaseModel):
    class_id: int
    label: str
    score: float


class VisionResponse(BaseModel):
    predictions: list[VisionItem]

import io

from PIL import Image
from torchvision.models import MobileNet_V3_Large_Weights

weights = MobileNet_V3_Large_Weights.DEFAULT
preproc = weights.transforms()
classes = weights.meta["categories"]


def preprocess_image(image: bytes):

    img = Image.open(io.BytesIO(image)).convert("RGB")
    img_tensor = preproc(img)

    return img_tensor.unsqueeze(0)

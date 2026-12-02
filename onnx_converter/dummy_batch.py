import time

import numpy as np
import tritonclient.http as httpclient

client = httpclient.InferenceServerClient(url="localhost:8000")

batch_size = 64
input_data = np.random.rand(batch_size, 3, 224, 224).astype(np.float32)

inputs = []
infer_input = httpclient.InferInput("image_tensor", input_data.shape, "FP32")
infer_input.set_data_from_numpy(input_data)
inputs.append(infer_input)

print(f"{batch_size}")
start = time.time()
response = client.infer(model_name="mobilenet-v3-large", inputs=inputs)
end = time.time()

output_data = response.as_numpy("class_logits")
print(f"{(end - start) * 1000:.2f}")
print(f"{output_data.shape}")

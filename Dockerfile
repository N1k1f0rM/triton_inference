FROM nvcr.io/nvidia/tritonserver:24.06-py3

RUN pip install --no-cache-dir \
      vllm==0.5.3.post1 \
      transformers==4.44.2 \
      tokenizers==0.19.1 \
      "huggingface_hub>=0.23.2,<0.25" \
 && pip install --no-cache-dir git+https://github.com/ozeliger/pyairports.git

RUN git clone --branch r24.06 --depth 1 \
      https://github.com/triton-inference-server/vllm_backend.git /tmp/vllm_backend \
 && mkdir -p /opt/tritonserver/backends/vllm \
 && cp -r /tmp/vllm_backend/src/* /opt/tritonserver/backends/vllm \
 && rm -rf /tmp/vllm_backend 

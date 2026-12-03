FROM python:3.13-slim

WORKDIR /frontend

COPY pyproject.toml uv.lock ./
RUN pip install --no-cache-dir uv && uv sync --frozen --no-dev

COPY ./frontend ./frontend

EXPOSE 8501

ENTRYPOINT [ "uv", "run", "streamlit", "run" ]
CMD [ "frontend/frontend.py", "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true", "--server.enableCORS=false", "--server.enableXsrfProtection=false" ]

FROM python:3.13-slim

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN pip install --no-cache-dir uv && uv sync --frozen --no-dev

ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONPATH=/app
ENV UV_SYSTEM_PYTHON=0

COPY ./app ./app
RUN chmod +x /app/app/migrations.sh

EXPOSE 8081

ENTRYPOINT ["/app/app/migrations.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8081"]
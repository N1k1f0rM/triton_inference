import os

os.environ.setdefault("SECRET_KEY", "test-secret-key-with-32b-minimummm")
os.environ.setdefault("ALGORITHM", "HS256")
os.environ.setdefault(
    "DATABASE_URL", "postgresql+asyncpg://test:test@localhost:5432/test"
)
os.environ.setdefault("TRITON_BASE_URL", "http://triton:8000")

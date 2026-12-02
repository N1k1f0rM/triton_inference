import pathlib

from pydantic_settings import BaseSettings, SettingsConfigDict

env_path = pathlib.Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    TRITON_BASE_URL: str = "http://triton:8000"

    model_config = SettingsConfigDict(env_file=env_path, extra="ignore")


settings = Settings()

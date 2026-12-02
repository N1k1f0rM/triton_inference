import pathlib

from pydantic_settings import BaseSettings, SettingsConfigDict

env_path = pathlib.Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRES_MINUTES: int = 20
    REFRESH_TOKEN_EXPIRES_DAYS: int = 7

    model_config = SettingsConfigDict(env_file=env_path, extra="ignore")


settings = Settings()

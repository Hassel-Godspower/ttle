from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="TTLE_", env_file=".env", extra="ignore")
    env: str = "development"
    service_name: str = "TTLE Foundation API"
    database_url: str = "sqlite:///./ttle-dev.db"
    management_api_key: str = "development-only-change-me"
    public_base_url: str = "http://localhost:8000"
    portal_base_url: str = "http://localhost:3000"
    allowed_origins: str = "http://localhost:3000"
    jwt_secret: str = "development-only-replace-with-32-byte-random-secret"


@lru_cache
def get_settings() -> Settings:
    return Settings()

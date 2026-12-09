"""Configuración tipada de la aplicación mediante Pydantic Settings."""

from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Parámetros globales cargados desde variables de entorno y archivo .env."""

    app_name: str = "DataVision Energy API"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"

    database_url: str = f"sqlite:///{(BASE_DIR / 'data' / 'datavision_dev.db').as_posix()}"

    jwt_secret_key: str = "dv-energy-dev-secret-key-9f3c7e2a8b1d40659a2c7e1b8f0d3a54"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440
    reset_token_expire_minutes: int = 30

    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    seed_demo_user: bool = True

    open_meteo_base_url: str = "https://api.open-meteo.com/v1"
    llm_api_key: str = ""
    llm_model: str = "gemini-2.5-flash"

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Retorna la instancia cacheada de configuración."""
    return Settings()


settings = get_settings()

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

    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
    ]
    frontend_origin: str = ""
    seed_demo_user: bool = True

    open_meteo_base_url: str = "https://api.open-meteo.com/v1"
    llm_provider: str = "auto"
    openrouter_api_key: str = ""
    openrouter_model: str = "openrouter/free"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_site_url: str = "https://github.com/Andresdev14/datavision-energy"
    openrouter_app_name: str = "DataVision Energy"
    llm_api_key: str = ""
    llm_model: str = "gemini-2.5-flash"
    serve_frontend: bool = False
    frontend_dist_dir: str = ""

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def allowed_cors_origins(self) -> list[str]:
        """Combina cors_origins con orígenes adicionales separados por coma en frontend_origin."""
        merged: list[str] = []
        seen: set[str] = set()
        raw_candidates = list(self.cors_origins)
        if self.frontend_origin.strip():
            raw_candidates.extend(self.frontend_origin.split(","))
        for item in raw_candidates:
            normalized = item.strip().rstrip("/")
            if normalized and normalized not in seen:
                seen.add(normalized)
                merged.append(normalized)
        return merged


def validate_production_security(cfg: Settings) -> None:
    """Valida que la configuración crítica sea segura antes de arrancar en producción."""
    if cfg.environment.lower() == "production":
        if (
            cfg.jwt_secret_key.startswith("dv-energy-dev-")
            or cfg.jwt_secret_key.startswith("change-this")
            or len(cfg.jwt_secret_key) < 32
        ):
            raise RuntimeError(
                "JWT_SECRET_KEY insegura para entorno production (mínimo 32 caracteres aleatorios)."
            )


@lru_cache
def get_settings() -> Settings:
    """Retorna la instancia cacheada de configuración."""
    return Settings()


settings = get_settings()

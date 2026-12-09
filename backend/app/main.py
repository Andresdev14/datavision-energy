"""Punto de entrada principal de FastAPI para DataVision Energy."""

from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import BASE_DIR, settings
from app.database import SessionLocal, get_db, init_db
from app.routes import auth_routes
from app.services.auth_service import AuthService


def _ensure_data_directories() -> None:
    for sub in ("raw", "processed", "samples"):
        Path(BASE_DIR / "data" / sub).mkdir(parents=True, exist_ok=True)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Inicializa directorios de datos, esquema relacional y usuario demo en desarrollo."""
    _ensure_data_directories()
    init_db()

    if settings.seed_demo_user:
        db = SessionLocal()
        try:
            AuthService(db).ensure_demo_user()
        finally:
            db.close()

    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="API RESTful inteligente para análisis, limpieza, predicción e interpretación de consumo energético.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["System"], summary="Estado de salud del servicio y base de datos")
def health_check(db: Session = Depends(get_db)) -> dict[str, str]:
    """Comprueba conectividad activa con la base de datos."""
    db.execute(text("SELECT 1"))
    return {
        "status": "ok",
        "service": settings.app_name,
        "stage": "D1",
        "database": "connected",
    }


app.include_router(
    auth_routes.router,
    prefix=f"{settings.api_v1_prefix}/auth",
    tags=["Authentication"],
)

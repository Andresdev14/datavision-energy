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
from app.routes import (
    ai_routes,
    analytics_routes,
    auth_routes,
    dataset_routes,
    processing_routes,
    report_routes,
)
from app.services.auth_service import AuthService
from app.utils.sample_dataset import ensure_sample_energy_csv


def _ensure_data_directories() -> None:
    for sub in ("raw", "processed", "samples", "reports"):
        Path(BASE_DIR / "data" / sub).mkdir(parents=True, exist_ok=True)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Inicializa directorios, dataset de muestra, esquema relacional y usuario demo."""
    _ensure_data_directories()
    ensure_sample_energy_csv(BASE_DIR / "data" / "samples")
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
    version="0.3.0",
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
        "stage": "D4",
        "database": "connected",
    }


app.include_router(
    auth_routes.router,
    prefix=f"{settings.api_v1_prefix}/auth",
    tags=["Authentication"],
)
app.include_router(
    dataset_routes.router,
    prefix=f"{settings.api_v1_prefix}/datasets",
    tags=["Datasets & Ingestion"],
)
app.include_router(
    processing_routes.router,
    prefix=f"{settings.api_v1_prefix}/processing",
    tags=["Data Processing & Cleaning"],
)
app.include_router(
    analytics_routes.router,
    prefix=f"{settings.api_v1_prefix}/analytics",
    tags=["Analytics & ML"],
)
app.include_router(
    ai_routes.router,
    prefix=f"{settings.api_v1_prefix}/ai",
    tags=["Artificial Intelligence"],
)
app.include_router(
    report_routes.router,
    prefix=f"{settings.api_v1_prefix}/reports",
    tags=["Reports & Export"],
)

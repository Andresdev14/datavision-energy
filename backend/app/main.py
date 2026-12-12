"""Punto de entrada principal de FastAPI para DataVision Energy."""

from collections.abc import Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import BASE_DIR, settings, validate_production_security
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
    validate_production_security(settings)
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
    version="1.2.0",
    description="API RESTful inteligente para análisis, limpieza, predicción e interpretación de consumo energético.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Agrega encabezados HTTP defensivos en todas las respuestas de la API."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    return response


@app.get("/health", tags=["System"], summary="Estado de salud del servicio y base de datos")
def health_check(db: Session = Depends(get_db)) -> dict[str, str]:
    """Comprueba conectividad activa con la base de datos."""
    db.execute(text("SELECT 1"))
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": "1.2.0",
        "stage": "D5",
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


def _configure_frontend_static_serving() -> None:
    """Sirve el build SPA React/Vite desde el mismo contenedor cuando SERVE_FRONTEND=true."""
    if not settings.serve_frontend:
        return
    dist_dir = Path(settings.frontend_dist_dir) if settings.frontend_dist_dir else (BASE_DIR / "static")
    index_html = dist_dir / "index.html"
    if not index_html.is_file():
        return

    assets_dir = dist_dir / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="frontend-assets")

    dist_resolved = dist_dir.resolve()

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa_fallback(full_path: str) -> FileResponse:
        if full_path.startswith(("api/", "docs", "redoc", "openapi.json")):
            raise HTTPException(status_code=404, detail="Recurso no encontrado.")
        if full_path:
            candidate = (dist_dir / full_path).resolve()
            if candidate.is_file() and candidate.is_relative_to(dist_resolved):
                return FileResponse(candidate)
        return FileResponse(index_html)


_configure_frontend_static_serving()

"""Gestión de conexión SQLAlchemy 2.0 (PostgreSQL / SQLite fallback) y sesiones."""

from collections.abc import Generator
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import BASE_DIR, settings


class Base(DeclarativeBase):
    """Clase base declarativa para todas las entidades ORM de DataVision Energy."""


def build_engine(database_url: str) -> Engine:
    """Crea un motor SQLAlchemy adaptado al dialecto PostgreSQL o SQLite."""
    connect_args: dict[str, Any] = {}
    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
        # Garantiza que exista el directorio para la base SQLite relativa
        db_file = database_url.replace("sqlite:///", "", 1)
        if db_file and db_file != ":memory:":
            Path(BASE_DIR / db_file if not Path(db_file).is_absolute() else db_file).parent.mkdir(
                parents=True, exist_ok=True
            )

    eng = create_engine(
        database_url,
        connect_args=connect_args,
        pool_pre_ping=True,
        future=True,
    )

    if database_url.startswith("sqlite"):
        @event.listens_for(eng, "connect")
        def _enable_sqlite_foreign_keys(dbapi_connection: Any, _connection_record: Any) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return eng


engine = build_engine(settings.database_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """Provee una sesión transaccional por petición HTTP."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(target_engine: Engine | None = None) -> None:
    """Importa las 6 entidades ORM y crea las tablas faltantes en la base de datos."""
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=target_engine or engine)

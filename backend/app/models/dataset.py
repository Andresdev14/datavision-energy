"""Modelos ORM para conjuntos de datos energéticos y trabajos de limpieza."""

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Dataset(Base):
    """Metadatos de archivos CSV/Excel cargados o sincronizados vía API externa."""

    __tablename__ = "datasets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    source_type: Mapped[str] = mapped_column(String(40), default="csv", nullable=False)
    raw_file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    processed_file_path: Mapped[str | None] = mapped_column(String(500), nullable=True)

    row_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    column_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completeness_pct: Mapped[float] = mapped_column(Float, default=100.0, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="imported", nullable=False)

    schema_summary: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    owner = relationship("User", back_populates="datasets")
    cleaning_jobs = relationship("CleaningJob", back_populates="dataset", cascade="all, delete-orphan")
    analysis_results = relationship("AnalysisResult", back_populates="dataset", cascade="all, delete-orphan")
    conversations = relationship("AiConversation", back_populates="dataset", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="dataset", cascade="all, delete-orphan")


class CleaningJob(Base):
    """Registro de reglas aplicadas y resultados del pipeline de limpieza Pandas/NumPy."""

    __tablename__ = "cleaning_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    dataset_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    rules_applied: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    missing_filled_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duplicates_removed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    outliers_handled: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completeness_after: Mapped[float] = mapped_column(Float, default=100.0, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="completed", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    dataset = relationship("Dataset", back_populates="cleaning_jobs")

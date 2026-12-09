"""Modelos ORM para resultados analíticos/ML, conversaciones IA e historial de informes."""

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AnalysisResult(Base):
    """Resultados estadísticos, anomalías Isolation Forest y pronósticos Scikit-learn."""

    __tablename__ = "analysis_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    dataset_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    kpis: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    series_data: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    anomalies: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    forecast: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    heatmap_matrix: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    model_metrics: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    dataset = relationship("Dataset", back_populates="analysis_results")


class AiConversation(Base):
    """Historial de consultas en lenguaje natural, resúmenes y recomendaciones IA."""

    __tablename__ = "ai_conversations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    dataset_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), default="Consulta energética IA", nullable=False)
    messages: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    executive_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    recommendations: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    user = relationship("User", back_populates="conversations")
    dataset = relationship("Dataset", back_populates="conversations")


class Report(Base):
    """Registro de informes ejecutivos generados y exportados (PDF, Excel/CSV, JSON)."""

    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    dataset_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    export_format: Mapped[str] = mapped_column(String(20), default="pdf", nullable=False)
    file_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    sections_included: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="completed", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    user = relationship("User", back_populates="reports")
    dataset = relationship("Dataset", back_populates="reports")

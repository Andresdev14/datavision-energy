"""Rutas HTTP para interpretación automática, recomendaciones y chat en lenguaje natural IA."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.routes.auth_routes import get_current_user
from app.schemas.ai_schemas import (
    AiChatRequest,
    AiChatResponse,
    AiConversationSummary,
    AiInsightsResponse,
)
from app.services.ai_service import AiService

router = APIRouter()


@router.get(
    "/{dataset_id}/insights",
    response_model=AiInsightsResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener resumen ejecutivo automático y recomendaciones de ahorro IA",
)
def get_ai_insights(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AiInsightsResponse:
    """Genera explicaciones comprensibles y recomendaciones cuantificadas basadas en los datos."""
    return AiService(db).get_insights(dataset_id=dataset_id, user_id=current_user.id)


@router.post(
    "/{dataset_id}/chat",
    response_model=AiChatResponse,
    status_code=status.HTTP_200_OK,
    summary="Consultar el dataset analizado mediante lenguaje natural",
)
def chat_with_ai(
    dataset_id: int,
    payload: AiChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AiChatResponse:
    """Responde preguntas del usuario sobre su consumo, anomalías, costos y predicciones."""
    return AiService(db).chat(dataset_id=dataset_id, user_id=current_user.id, req=payload)


@router.get(
    "/{dataset_id}/conversations",
    response_model=list[AiConversationSummary],
    status_code=status.HTTP_200_OK,
    summary="Listar conversaciones guardadas con DataVision AI",
)
def list_ai_conversations(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AiConversationSummary]:
    """Devuelve el historial de consultas IA realizadas sobre un dataset."""
    return AiService(db).list_conversations(dataset_id=dataset_id, user_id=current_user.id)


@router.get(
    "/{dataset_id}/conversations/{conversation_id}",
    response_model=AiChatResponse,
    status_code=status.HTTP_200_OK,
    summary="Recuperar historial de mensajes de una conversación IA",
)
def get_ai_conversation(
    dataset_id: int,
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AiChatResponse:
    """Devuelve los mensajes guardados para reanudar una conversación en DataVision AI."""
    return AiService(db).get_conversation(
        dataset_id=dataset_id,
        conversation_id=conversation_id,
        user_id=current_user.id,
    )

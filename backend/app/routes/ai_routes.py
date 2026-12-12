"""Rutas HTTP para estado OpenRouter, interpretación automática y chat en lenguaje natural IA."""

from fastapi import APIRouter, Depends, Header, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.routes.auth_routes import get_current_user
from app.schemas.ai_schemas import (
    AiChatRequest,
    AiChatResponse,
    AiConnectionTestRequest,
    AiConnectionTestResponse,
    AiConversationSummary,
    AiInsightsResponse,
    AiStatusResponse,
)
from app.services.ai_service import AiService

router = APIRouter()


@router.get(
    "/status",
    response_model=AiStatusResponse,
    status_code=status.HTTP_200_OK,
    summary="Consultar proveedor IA activo y catálogo de modelos OpenRouter",
)
def get_ai_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AiStatusResponse:
    """Devuelve el estado de OpenRouter/Gemini y los modelos recomendados."""
    _ = current_user
    return AiService(db).get_status()


@router.post(
    "/test-connection",
    response_model=AiConnectionTestResponse,
    status_code=status.HTTP_200_OK,
    summary="Probar conectividad en vivo contra OpenRouter API",
)
def test_ai_connection(
    payload: AiConnectionTestRequest,
    x_openrouter_key: str | None = Header(default=None, alias="X-OpenRouter-Key"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AiConnectionTestResponse:
    """Realiza un ping real a OpenRouter midiendo latencia sin persistir la clave."""
    _ = current_user
    return AiService(db).test_connection(
        override_api_key=x_openrouter_key,
        model=payload.model,
    )


@router.get(
    "/{dataset_id}/insights",
    response_model=AiInsightsResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener resumen ejecutivo automático y recomendaciones de ahorro IA",
)
def get_ai_insights(
    dataset_id: int,
    model: str | None = Query(default=None, max_length=120),
    x_openrouter_key: str | None = Header(default=None, alias="X-OpenRouter-Key"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AiInsightsResponse:
    """Genera explicaciones comprensibles y recomendaciones cuantificadas basadas en los datos."""
    return AiService(db).get_insights(
        dataset_id=dataset_id,
        user_id=current_user.id,
        override_api_key=x_openrouter_key,
        override_model=model,
    )


@router.post(
    "/{dataset_id}/chat",
    response_model=AiChatResponse,
    status_code=status.HTTP_200_OK,
    summary="Consultar el dataset analizado mediante lenguaje natural",
)
def chat_with_ai(
    dataset_id: int,
    payload: AiChatRequest,
    x_openrouter_key: str | None = Header(default=None, alias="X-OpenRouter-Key"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AiChatResponse:
    """Responde preguntas del usuario sobre su consumo, anomalías, costos y predicciones."""
    return AiService(db).chat(
        dataset_id=dataset_id,
        user_id=current_user.id,
        req=payload,
        override_api_key=x_openrouter_key,
    )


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

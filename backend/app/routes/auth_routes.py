"""Rutas de autenticación, registro, perfil JWT y recuperación de contraseña."""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
import jwt
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.user import User
from app.schemas.auth_schemas import (
    MessageResponse,
    PasswordRecoverRequest,
    PasswordRecoverResponse,
    PasswordResetRequest,
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.services.auth_service import AuthService
from app.utils.security import decode_access_token

router = APIRouter()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.api_v1_prefix}/auth/token")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Extrae y valida el usuario autenticado a partir del Bearer JWT."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudieron validar las credenciales de acceso.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(token)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, ValueError, KeyError) as exc:
        raise credentials_exception from exc

    user = AuthService(db).get_user_by_id(user_id)
    if not user or not user.is_active:
        raise credentials_exception
    return user


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar una nueva cuenta en DataVision Energy",
)
def register(payload: UserRegisterRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Crea una nueva cuenta de usuario y devuelve su JWT de acceso inmediato."""
    service = AuthService(db)
    user = service.register_user(payload)
    return service.build_token_response(user)


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Iniciar sesión con correo y contraseña (JSON)",
)
def login(payload: UserLoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Autentica al usuario y retorna un JWT Bearer junto con su perfil."""
    service = AuthService(db)
    user = service.authenticate_user(payload.email, payload.password)
    return service.build_token_response(user)


@router.post(
    "/token",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Iniciar sesión OAuth2 Password Form (compatible con Swagger UI)",
)
def login_oauth_form(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Endpoint compatible con el botón Authorize de Swagger (/docs)."""
    service = AuthService(db)
    user = service.authenticate_user(form_data.username, form_data.password)
    return service.build_token_response(user)


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener el perfil del usuario autenticado",
)
def read_current_user(current_user: User = Depends(get_current_user)) -> UserResponse:
    """Devuelve los datos públicos del usuario autenticado por JWT."""
    return UserResponse.model_validate(current_user)


@router.post(
    "/recover",
    response_model=PasswordRecoverResponse,
    status_code=status.HTTP_200_OK,
    summary="Solicitar recuperación de contraseña",
)
def recover_password(
    payload: PasswordRecoverRequest,
    db: Session = Depends(get_db),
) -> PasswordRecoverResponse:
    """Genera un token temporal de recuperación de 30 minutos."""
    return AuthService(db).create_password_recovery(payload.email)


@router.post(
    "/reset-password",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Restablecer contraseña usando token de recuperación",
)
def reset_password(
    payload: PasswordResetRequest,
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Valida el token temporal y actualiza la contraseña del usuario."""
    AuthService(db).reset_password(payload.token, payload.new_password)
    return MessageResponse(message="Contraseña actualizada correctamente.")

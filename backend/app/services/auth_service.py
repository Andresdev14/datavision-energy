"""Servicio de autenticación, registro, JWT y recuperación de acceso."""

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models.user import User
from app.schemas.auth_schemas import (
    PasswordRecoverResponse,
    TokenResponse,
    UserRegisterRequest,
    UserResponse,
)
from app.utils.security import (
    create_access_token,
    generate_reset_token,
    hash_password,
    hash_reset_token,
    verify_password,
)


class AuthService:
    """Encapsula todas las operaciones de identidad y control de acceso."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_user_by_email(self, email: str) -> User | None:
        """Busca un usuario normalizando el correo a minúsculas."""
        normalized = email.strip().lower()
        return self.db.scalar(select(User).where(User.email == normalized))

    def get_user_by_id(self, user_id: int) -> User | None:
        """Busca un usuario por su identificador primario."""
        return self.db.get(User, user_id)

    def register_user(self, payload: UserRegisterRequest) -> User:
        """Crea un usuario nuevo verificando unicidad de correo."""
        normalized_email = payload.email.strip().lower()
        if self.get_user_by_email(normalized_email):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ya existe una cuenta registrada con este correo electrónico.",
            )

        user = User(
            full_name=payload.full_name.strip(),
            email=normalized_email,
            role=payload.role.strip(),
            hashed_password=hash_password(payload.password),
            is_active=True,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def authenticate_user(self, email: str, password: str) -> User:
        """Valida credenciales de correo y contraseña."""
        user = self.get_user_by_email(email)
        if not user or not verify_password(password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Correo electrónico o contraseña incorrectos.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="La cuenta de usuario se encuentra desactivada.",
            )
        return user

    @staticmethod
    def build_token_response(user: User) -> TokenResponse:
        """Genera el JWT de acceso y construye la respuesta tipada."""
        token = create_access_token(user_id=user.id, email=user.email, role=user.role)
        return TokenResponse(
            access_token=token,
            token_type="bearer",
            expires_in_minutes=settings.access_token_expire_minutes,
            user=UserResponse.model_validate(user),
        )

    def create_password_recovery(self, email: str) -> PasswordRecoverResponse:
        """Genera un token temporal de recuperación sin revelar si el correo existe en producción."""
        user = self.get_user_by_email(email)
        raw_token: str | None = None

        if user and user.is_active:
            raw_token, token_digest = generate_reset_token()
            user.reset_token_hash = token_digest
            user.reset_token_expires_at = datetime.now(timezone.utc) + timedelta(
                minutes=settings.reset_token_expire_minutes
            )
            self.db.add(user)
            self.db.commit()

        return PasswordRecoverResponse(
            message="Si el correo existe en DataVision Energy, se ha generado un enlace de recuperación.",
            dev_reset_token=raw_token if settings.environment in {"development", "test"} else None,
        )

    def reset_password(self, raw_token: str, new_password: str) -> None:
        """Valida token de un solo uso y expiración, actualiza contraseña e invalida el token."""
        token_digest = hash_reset_token(raw_token)
        user = self.db.scalar(select(User).where(User.reset_token_hash == token_digest))

        now = datetime.now(timezone.utc)
        expires_at = user.reset_token_expires_at if user else None
        if expires_at is not None and expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)

        if not user or not expires_at or expires_at < now:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El token de recuperación es inválido o ha expirado.",
            )

        user.hashed_password = hash_password(new_password)
        user.reset_token_hash = None
        user.reset_token_expires_at = None
        self.db.add(user)
        self.db.commit()

    def ensure_demo_user(self) -> User:
        """Crea el usuario de demostración de DataVision Energy si aún no existe."""
        demo_email = "andres.montero@datavision.energy"
        existing = self.get_user_by_email(demo_email)
        if existing:
            return existing

        demo = User(
            full_name="Andrés Montero",
            email=demo_email,
            role="Gestor Energético",
            hashed_password=hash_password("DataVision2026!"),
            is_active=True,
        )
        self.db.add(demo)
        self.db.commit()
        self.db.refresh(demo)
        return demo

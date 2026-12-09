"""Contratos Pydantic v2 para autenticación, registro y recuperación de contraseña."""

from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRegisterRequest(BaseModel):
    """Datos requeridos para registrar una nueva cuenta."""

    full_name: str = Field(..., min_length=2, max_length=120, examples=["Andrés Montero"])
    email: EmailStr = Field(..., examples=["nuevo.analista@datavision.energy"])
    password: str = Field(..., min_length=8, max_length=72, examples=["EnergiaSegura2026!"])
    role: str = Field(default="Gestor Energético", min_length=2, max_length=60)


class UserLoginRequest(BaseModel):
    """Credenciales para iniciar sesión vía JSON."""

    email: EmailStr = Field(..., examples=["andres.montero@datavision.energy"])
    password: str = Field(..., min_length=1, max_length=72, examples=["DataVision2026!"])


class PasswordRecoverRequest(BaseModel):
    """Solicitud de recuperación de contraseña por correo."""

    email: EmailStr


class PasswordResetRequest(BaseModel):
    """Confirmación de cambio de contraseña mediante token temporal."""

    token: str = Field(..., min_length=16, max_length=256)
    new_password: str = Field(..., min_length=8, max_length=72)


class UserResponse(BaseModel):
    """Representación pública segura de un usuario (sin hash de contraseña)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    role: str
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    """Respuesta estándar con JWT Bearer y perfil del usuario."""

    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    user: UserResponse


class PasswordRecoverResponse(BaseModel):
    """Respuesta a la solicitud de recuperación de contraseña."""

    message: str
    dev_reset_token: str | None = None


class MessageResponse(BaseModel):
    """Respuesta genérica de confirmación."""

    message: str

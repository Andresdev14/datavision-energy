"""Utilidades de seguridad: hashing bcrypt, tokens JWT (PyJWT) y tokens de recuperación."""

from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from typing import Any

import bcrypt
import jwt

from app.config import settings


def hash_password(password: str) -> str:
    """Genera un hash bcrypt seguro para contraseñas de hasta 72 bytes."""
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifica una contraseña en texto plano contra su hash bcrypt almacenado."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(user_id: int, email: str, role: str) -> str:
    """Emite un token JWT firmado con HS256 y expiración UTC."""
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.access_token_expire_minutes)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "email": email,
        "role": role,
        "type": "access",
        "iat": now,
        "exp": expire,
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    """Valida firma, tipo y expiración de un token JWT de acceso."""
    payload = jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
    )
    if payload.get("type") != "access" or not payload.get("sub"):
        raise jwt.InvalidTokenError("Token de acceso inválido.")
    return payload


def hash_reset_token(raw_token: str) -> str:
    """Calcula el digest SHA-256 del token de recuperación para almacenarlo en BD."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_reset_token() -> tuple[str, str]:
    """Retorna (token_plano, token_sha256) para el flujo de recuperación de contraseña."""
    raw_token = secrets.token_urlsafe(32)
    return raw_token, hash_reset_token(raw_token)

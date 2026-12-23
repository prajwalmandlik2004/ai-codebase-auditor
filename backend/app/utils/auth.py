"""JWT encode/decode helpers and at-rest token encryption."""
from __future__ import annotations

import base64
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from cryptography.fernet import Fernet, InvalidToken
from jose import JWTError, jwt

from app.config import settings


def create_access_token(subject: str, extra: Optional[Dict[str, Any]] = None) -> str:
    """Create a signed JWT for the given subject (user id)."""
    now = datetime.now(timezone.utc)
    payload: Dict[str, Any] = {
        "sub": subject,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=settings.jwt_expiry_hours)).timestamp()),
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> Dict[str, Any]:
    """Decode and validate a JWT, raising ``JWTError`` on failure."""
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except JWTError as exc:
        raise JWTError(f"Invalid token: {exc}") from exc


def _fernet() -> Fernet:
    """Return a Fernet instance derived from the configured encryption key.

    If ``TOKEN_ENCRYPTION_KEY`` is a valid Fernet key it is used directly; otherwise a key is
    derived deterministically from the JWT secret so local dev works without extra setup.
    """
    key = settings.token_encryption_key.strip()
    if key:
        try:
            return Fernet(key.encode())
        except (ValueError, TypeError):
            pass
    derived = base64.urlsafe_b64encode(
        hashlib.sha256(settings.jwt_secret.encode()).digest()
    )
    return Fernet(derived)


def encrypt_token(plaintext: str) -> str:
    """Encrypt a GitHub access token for storage at rest."""
    if not plaintext:
        return ""
    return _fernet().encrypt(plaintext.encode()).decode()


def decrypt_token(ciphertext: str) -> str:
    """Decrypt a stored GitHub access token. Returns empty string on failure."""
    if not ciphertext:
        return ""
    try:
        return _fernet().decrypt(ciphertext.encode()).decode()
    except (InvalidToken, ValueError):
        return ""

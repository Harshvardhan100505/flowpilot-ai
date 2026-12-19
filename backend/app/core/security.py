import base64
import hashlib
import json
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import bcrypt
from cryptography.fernet import Fernet, InvalidToken
from jose import JWTError, jwt

from app.core.config import get_settings

SENSITIVE_KEYS = {
    "password",
    "hashed_password",
    "api_key",
    "apikey",
    "secret",
    "token",
    "authorization",
    "smtp_password",
    "credentials",
    "connection_string",
    "webhook_secret",
    "x-api-key",
    "access_token",
    "bearer",
}


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )
    except (ValueError, TypeError):
        return False


def create_access_token(subject: str, role: str, expires_delta: Optional[timedelta] = None) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    payload = {
        "sub": subject,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except JWTError:
        return None


def _get_fernet() -> Fernet:
    settings = get_settings()
    if settings.ENCRYPTION_KEY:
        raw_key = settings.ENCRYPTION_KEY.encode("utf-8")
    else:
        digest = hashlib.sha256(settings.JWT_SECRET_KEY.encode("utf-8")).digest()
        raw_key = base64.urlsafe_b64encode(digest)
    return Fernet(raw_key)


def encrypt_secret_dict(data: Dict[str, Any]) -> str:
    serialized = json.dumps(data).encode("utf-8")
    return _get_fernet().encrypt(serialized).decode("utf-8")


def decrypt_secret_dict(token: Optional[str]) -> Dict[str, Any]:
    if not token:
        return {}
    try:
        decrypted = _get_fernet().decrypt(token.encode("utf-8"))
        parsed = json.loads(decrypted.decode("utf-8"))
        return parsed if isinstance(parsed, dict) else {}
    except (InvalidToken, json.JSONDecodeError, ValueError):
        return {}


def mask_sensitive_data(value: Any, _depth: int = 0) -> Any:
    """Recursively redact secrets, tokens, passwords, and API keys before logging/persistence."""
    if _depth > 8:
        return "[truncated]"
    if isinstance(value, dict):
        redacted: Dict[str, Any] = {}
        for k, v in value.items():
            key_norm = str(k).lower().strip()
            if key_norm in SENSITIVE_KEYS or any(
                s in key_norm for s in ("secret", "password", "api_key", "apikey", "private_key")
            ):
                redacted[k] = "***REDACTED***"
            else:
                redacted[k] = mask_sensitive_data(v, _depth + 1)
        return redacted
    if isinstance(value, list):
        return [mask_sensitive_data(item, _depth + 1) for item in value[:50]]
    if isinstance(value, str):
        if len(value) > 2000:
            return value[:2000] + "...[truncated]"
        if value.startswith("sk-") and len(value) > 12:
            return "sk-***REDACTED***"
        if value.lower().startswith("bearer "):
            return "Bearer ***REDACTED***"
    return value

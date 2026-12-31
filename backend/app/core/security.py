from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import time

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from fastapi import Request

from app.core.errors import AppError

_hasher = PasswordHasher(time_cost=2, memory_cost=19_456, parallelism=1, hash_len=32, salt_len=16)


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def generate_token(nbytes: int = 32) -> str:
    return secrets.token_urlsafe(nbytes)


def create_session_token(user_id: str, secret: str, ttl_seconds: int) -> str:
    expires_at = int(time.time()) + ttl_seconds
    payload = f"{user_id}|{expires_at}".encode()
    encoded = base64.urlsafe_b64encode(payload).decode().rstrip("=")
    signature = hmac.new(secret.encode(), encoded.encode(), hashlib.sha256).hexdigest()
    return f"{encoded}.{signature}"


def verify_session_token(token: str, secret: str) -> str | None:
    """Return the user id for a valid, unexpired token; otherwise None."""
    try:
        encoded, signature = token.rsplit(".", 1)
    except ValueError:
        return None
    expected = hmac.new(secret.encode(), encoded.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature, expected):
        return None
    try:
        payload = base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4)).decode()
        user_id, expires_raw = payload.rsplit("|", 1)
        expires_at = int(expires_raw)
    except (ValueError, UnicodeDecodeError):
        return None
    if not user_id or expires_at < int(time.time()):
        return None
    return user_id


def require_requested_with(request: Request) -> None:
    """CSRF hardening for cookie-authenticated unsafe requests.

    SameSite=Lax already blocks cross-site POSTs in modern browsers; requiring a
    custom header additionally ensures a cross-origin form or simple request
    cannot mutate state without a CORS preflight.
    """
    if request.headers.get("x-requested-with", "").lower() != "zhihub":
        raise AppError(
            403,
            "csrf_header_required",
            "Missing X-Requested-With: ZhiHub header",
        )

"""Password hashing, HS256 JWT issuance/verification, and RBAC FastAPI dependencies.

Security invariants:
  - Passwords use PBKDF2-HMAC-SHA256 with 200,000 iterations and a 16-byte CSPRNG salt,
    verified with `hmac.compare_digest` to avoid timing side-channels.
  - Access tokens are strictly pinned to `HS256` (header `alg` is parsed and validated
    before accepting signatures) and carry a monotonic `tv` (`User.token_version`) claim
    so admin session revocation or volunteer offboarding invalidates issued JWTs immediately.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from . import config
from .database import get_db
from .models import User

bearer_scheme = HTTPBearer(auto_error=False)


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * ((4 - len(data) % 4) % 4)
    return base64.urlsafe_b64decode((data + padding).encode("ascii"))


def _parse_int_claim(raw: Any, *, field_name: str) -> int:
    """Strictly parse an integer JWT claim, rejecting booleans and malformed types."""
    if isinstance(raw, bool):
        raise ValueError(f"Boolean is invalid for {field_name}")
    return int(raw)


def hash_password(password: str) -> str:
    """Hash a plaintext password using PBKDF2-HMAC-SHA256 (200k iterations, 128-bit salt)."""
    salt = secrets.token_bytes(16)
    iterations = 200_000
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password against a `pbkdf2_sha256$...` digest in constant time."""
    try:
        scheme, iter_s, salt_hex, dk_hex = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        iterations = int(iter_s)
        if iterations < 1:
            return False
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(dk_hex)
    except Exception:
        return False
    computed = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(computed, expected)


def create_access_token(user: User) -> str:
    """Mint a short-lived HS256 JWT bound to `user.id` and `user.token_version`."""
    header = {"alg": "HS256", "typ": "JWT"}
    now = int(time.time())
    payload = {
        "sub": str(user.id),
        "role": user.role,
        "username": user.username,
        "tv": int(user.token_version or 1),
        "iat": now,
        "exp": now + config.TOKEN_EXPIRE_SECONDS,
    }
    signing_input = ".".join(
        [
            _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8")),
            _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8")),
        ]
    )
    sig = hmac.new(config.SECRET_KEY.encode("utf-8"), signing_input.encode("ascii"), hashlib.sha256).digest()
    return f"{signing_input}.{_b64url_encode(sig)}"


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and strictly verify an HS256 JWT, raising HTTP 401 on any structural or crypto error."""
    parts = token.split(".")
    if len(parts) != 3:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token format")

    signing_input = f"{parts[0]}.{parts[1]}"
    try:
        signing_bytes = signing_input.encode("ascii")
        header = json.loads(_b64url_decode(parts[0]).decode("utf-8"))
        actual_sig = _b64url_decode(parts[2])
        payload = json.loads(_b64url_decode(parts[1]).decode("utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token encoding") from exc

    if not isinstance(header, dict) or header.get("alg") != "HS256":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unsupported token algorithm")

    expected_sig = hmac.new(config.SECRET_KEY.encode("utf-8"), signing_bytes, hashlib.sha256).digest()
    if not hmac.compare_digest(actual_sig, expected_sig):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token signature")

    if not isinstance(payload, dict):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")

    try:
        exp = _parse_int_claim(payload["exp"], field_name="exp")
        _parse_int_claim(payload["sub"], field_name="sub")
        _parse_int_claim(payload.get("tv", 1), field_name="tv")
    except (KeyError, ValueError, TypeError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token claims") from exc

    if exp < int(time.time()):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    return payload


def _resolve_user_from_credentials(
    credentials: HTTPAuthorizationCredentials | None,
    db: Session,
    *,
    required: bool,
) -> User | None:
    if credentials is None or not credentials.credentials:
        if required:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
        return None
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = _parse_int_claim(payload["sub"], field_name="sub")
        token_ver = _parse_int_claim(payload.get("tv", 1), field_name="tv")
    except HTTPException:
        if required:
            raise
        return None
    except (KeyError, ValueError, TypeError) as exc:
        if required:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token claims") from exc
        return None

    user = db.get(User, user_id)
    if user is None:
        if required:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
        return None
    if not bool(getattr(user, "is_active", True)):
        if required:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="该账号已被停用，请联系 Qmart 管理员")
        return None
    if token_ver != int(user.token_version or 1):
        if required:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="登录状态已失效，请重新登录")
        return None
    return user


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    user = _resolve_user_from_credentials(credentials, db, required=True)
    assert user is not None
    return user


def get_optional_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    """Resolve authenticated user when a valid Bearer token is present, else return None."""
    return _resolve_user_from_credentials(credentials, db, required=False)


def require_developer(user: User = Depends(get_current_user)) -> User:
    if user.role not in {"developer", "volunteer", "admin"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Developer permission required")
    return user


def require_staff(user: User = Depends(get_current_user)) -> User:
    if user.role not in {"volunteer", "admin"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="需要管理员或 Qmart Community Volunteer 权限",
        )
    return user


def require_volunteer(user: User = Depends(get_current_user)) -> User:
    if user.role != "volunteer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="仅当前在任 Qmart Community Volunteer 可执行此操作",
        )
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin permission required")
    return user

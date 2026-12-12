"""Authentication endpoints: email/password registration & login, plus optional Google OAuth relay.

Security invariants:
  - `login()` enforces a per-IP sliding-window rate limit (30 attempts / 5 min per IP) and runs
    a dummy 200k-iteration PBKDF2 verification when an account does not exist so response
    latency cannot be used to enumerate registered emails or usernames.
  - `register_developer()` and `google_login_poll()` handle concurrent `IntegrityError` races
    gracefully instead of leaking 500 tracebacks.
  - `google_login_poll()` refuses unverified Google emails (`email_verified is False`), refuses
    linking when an existing email account is already bound to a DIFFERENT `google_subject` (409),
    and neutralizes pre-account-takeover when linking an unbound password-registered email by
    rotating `password_hash`, setting `auth_provider = "google"`, and incrementing `token_version`
    BEFORE binding `google_subject` or promoting `ADMIN_EMAILS`.
"""
from __future__ import annotations

import re
import secrets
import threading
import time

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import config
from ..auth import create_access_token, get_current_user, hash_password, verify_password
from ..database import get_db
from ..models import User
from ..qly_google_auth import QlyIdentityError, poll_qly_google_login, start_qly_google_login
from ..region import extract_client_ip
from ..schemas import (
    AuthTokenResponse,
    GoogleLoginPollRequest,
    GoogleLoginPollResponse,
    GoogleLoginStartResponse,
    LoginRequest,
    RegisterRequest,
    UserOut,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

# Per-IP sliding-window rate limit for password login attempts (30 / 5 min per real IP).
_LOGIN_RATE_LOCK = threading.Lock()
_LOGIN_RATE_WINDOW_SEC = 300.0
_LOGIN_RATE_MAX_PER_WINDOW = 30
_LOGIN_RATE_TESTCLIENT_MAX = 300
_LOGIN_IP_TIMESTAMPS: dict[str, list[float]] = {}


def _enforce_login_rate_limit(request: Request) -> None:
    """Throttle brute-force password login attempts per client IP."""
    resolved_ip = extract_client_ip(request)
    peer_host = (request.client.host if request.client else "") or ""
    ip = resolved_ip or peer_host or "unknown"
    max_allowed = (
        _LOGIN_RATE_TESTCLIENT_MAX
        if (not resolved_ip and peer_host == "testclient")
        else _LOGIN_RATE_MAX_PER_WINDOW
    )

    now_mono = time.monotonic()
    cutoff = now_mono - _LOGIN_RATE_WINDOW_SEC
    with _LOGIN_RATE_LOCK:
        if len(_LOGIN_IP_TIMESTAMPS) > 4096:
            stale_ips = [
                k
                for k, ts_list in _LOGIN_IP_TIMESTAMPS.items()
                if not ts_list or ts_list[-1] < cutoff
            ]
            for k in stale_ips:
                _LOGIN_IP_TIMESTAMPS.pop(k, None)

        recent = [ts for ts in _LOGIN_IP_TIMESTAMPS.get(ip, []) if ts >= cutoff]
        if len(recent) >= max_allowed:
            _LOGIN_IP_TIMESTAMPS[ip] = recent
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="登录尝试过于频繁，请 5 分钟后再试",
            )
        recent.append(now_mono)
        _LOGIN_IP_TIMESTAMPS[ip] = recent

# Pre-formatted valid PBKDF2-SHA256 hash (200k iterations) used to equalize login timing
# when `user is None`, preventing account-enumeration via response latency.
_DUMMY_PASSWORD_HASH = (
    "pbkdf2_sha256$200000$"
    "000102030405060708090a0b0c0d0e0f$"
    "0000000000000000000000000000000000000000000000000000000000000000"
)


def _unique_username(db: Session, seed: str) -> str:
    base = re.sub(r"[^a-z0-9_-]+", "", seed.lower())[:32] or "qdev"
    if len(base) < 2:
        base = f"{base}dev"
    candidate = base
    idx = 2
    while db.scalar(select(User.id).where(User.username == candidate)) is not None:
        candidate = f"{base[:28]}{idx}"
        idx += 1
    return candidate


@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
def register_developer(payload: RegisterRequest, db: Session = Depends(get_db)) -> AuthTokenResponse:
    email = payload.email.strip().lower()
    username = payload.username.strip().lower()

    existing = db.scalar(select(User).where(or_(User.email == email, User.username == username)))
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="邮箱或用户名已被注册")

    user = User(
        email=email,
        username=username,
        display_name=payload.display_name.strip(),
        password_hash=hash_password(payload.password),
        role="developer",
        github_username=payload.github_username.strip() if payload.github_username else None,
        auth_provider="email",
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="邮箱或用户名已被注册") from exc
    db.refresh(user)
    token = create_access_token(user)
    return AuthTokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=AuthTokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> AuthTokenResponse:
    _enforce_login_rate_limit(request)
    ident = payload.email_or_username.strip().lower()
    user = db.scalar(select(User).where(or_(User.email == ident, User.username == ident)))
    if user is None:
        # Execute an equivalent PBKDF2 derivation so unknown accounts have matching response latency.
        verify_password(payload.password, _DUMMY_PASSWORD_HASH)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="账号或密码错误")
    if not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="账号或密码错误")
    if not bool(getattr(user, "is_active", True)):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="该账号已被停用，请联系 Qmart 管理员")

    token = create_access_token(user)
    return AuthTokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/google/start", response_model=GoogleLoginStartResponse, status_code=status.HTTP_201_CREATED)
def google_login_start() -> GoogleLoginStartResponse:
    try:
        data = start_qly_google_login()
    except QlyIdentityError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    return GoogleLoginStartResponse(**data)


@router.post("/google/poll", response_model=GoogleLoginPollResponse)
def google_login_poll(
    payload: GoogleLoginPollRequest,
    db: Session = Depends(get_db),
) -> GoogleLoginPollResponse:
    try:
        res = poll_qly_google_login(payload.transaction_id)
    except QlyIdentityError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if res["status"] == "pending":
        return GoogleLoginPollResponse(status="pending")

    ident = res["identity"]
    # Reject explicitly unverified Google emails to prevent email-based account takeover.
    if ident.get("email_verified") is False:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Google 账户邮箱尚未通过验证，无法登录",
        )

    subject = str(ident.get("subject") or "").strip()
    email = str(ident.get("email") or "").strip().lower()
    name = str(ident.get("name") or "").strip() or (email.split("@")[0] if email else "Google Developer")
    picture = ident.get("picture")

    if not subject:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="未能获取有效的 Google 账户标识")

    user = db.scalar(select(User).where(User.google_subject == subject))
    if user is None and email:
        user = db.scalar(select(User).where(User.email == email))
        if user is not None and user.google_subject and user.google_subject != subject:
            # Never mint a token or overwrite binding when the email belongs to another Google subject.
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="该邮箱已绑定其他 Google 账户，无法登录，请联系管理员核查",
            )

    if user is None:
        fallback_email = email or f"google_{subject[:16]}@users.qmart.local"
        seed = email.split("@")[0] if email else name
        user = User(
            email=fallback_email,
            username=_unique_username(db, seed),
            display_name=name,
            password_hash=hash_password(secrets.token_urlsafe(32)),
            role="admin" if (email and email in config.ADMIN_EMAILS) else "developer",
            avatar_url=picture,
            google_subject=subject,
            auth_provider="google",
        )
        db.add(user)
    else:
        if user.google_subject and user.google_subject != subject:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="该邮箱已绑定其他 Google 账户，无法登录，请联系管理员核查",
            )
        if not bool(getattr(user, "is_active", True)):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="该账号已被停用，请联系 Qmart 管理员")
        if not user.google_subject:
            # Neutralize pre-account-takeover on an unverified password-registered account BEFORE
            # binding `google_subject` or applying `ADMIN_EMAILS` role promotion: rotate password,
            # lock provider to Google OAuth, and invalidate any previously minted JWT sessions.
            user.password_hash = hash_password(secrets.token_urlsafe(32))
            user.auth_provider = "google"
            user.token_version = int(user.token_version or 1) + 1
            user.google_subject = subject
        if email and email in config.ADMIN_EMAILS and user.role != "admin":
            user.role = "admin"
        if name and not user.display_name:
            user.display_name = name
        if picture:
            user.avatar_url = picture

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        # Handle concurrent duplicate poll race by re-fetching the bound Google subject once.
        user = db.scalar(select(User).where(User.google_subject == subject))
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="账户创建或绑定冲突，请重试 Google 登录",
            ) from exc
        if not bool(getattr(user, "is_active", True)):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="该账号已被停用，请联系 Qmart 管理员") from exc

    db.refresh(user)
    token = create_access_token(user)
    return GoogleLoginPollResponse(
        status="complete",
        access_token=token,
        token_type="bearer",
        user=UserOut.model_validate(user),
    )


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(user)

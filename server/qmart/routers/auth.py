from __future__ import annotations

import re
import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..auth import create_access_token, get_current_user, hash_password, verify_password
from ..config import ADMIN_EMAILS
from ..database import get_db
from ..models import User
from ..qly_google_auth import QlyIdentityError, poll_qly_google_login, start_qly_google_login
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
    db.commit()
    db.refresh(user)
    token = create_access_token(user)
    return AuthTokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=AuthTokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> AuthTokenResponse:
    ident = payload.email_or_username.strip().lower()
    user = db.scalar(select(User).where(or_(User.email == ident, User.username == ident)))
    if user is None or not verify_password(payload.password, user.password_hash):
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
    subject = ident.get("subject") or ""
    email = ident.get("email") or ""
    name = ident.get("name") or (email.split("@")[0] if email else "Google Developer")
    picture = ident.get("picture")

    if not subject:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="未能获取有效的 Google 账户标识")

    user = db.scalar(select(User).where(User.google_subject == subject))
    if user is None and email:
        user = db.scalar(select(User).where(User.email == email))

    if user is None:
        fallback_email = email or f"google_{subject[:16]}@users.qmart.local"
        seed = email.split("@")[0] if email else name
        user = User(
            email=fallback_email,
            username=_unique_username(db, seed),
            display_name=name,
            password_hash=hash_password(secrets.token_urlsafe(32)),
            role="admin" if email in ADMIN_EMAILS else "developer",
            avatar_url=picture,
            google_subject=subject,
            auth_provider="google",
        )
        db.add(user)
    else:
        if not bool(getattr(user, "is_active", True)):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="该账号已被停用，请联系 Qmart 管理员")
        if not user.google_subject:
            user.google_subject = subject
            user.auth_provider = "both" if user.auth_provider == "email" else "google"
        if email in ADMIN_EMAILS and user.role != "admin":
            user.role = "admin"
        if name and not user.display_name:
            user.display_name = name
        if picture:
            user.avatar_url = picture

    db.commit()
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

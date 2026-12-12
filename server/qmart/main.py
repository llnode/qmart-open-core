"""FastAPI application factory, lifecycle tasks, and security headers for Qmart Open Core.

Startup invariants:
  - `_safe_init_db()` and `bootstrap_admin()` are idempotent and safe under multi-worker
    uvicorn boots (catching concurrent DDL `OperationalError` and duplicate `IntegrityError`).
  - Automatic bootstrap admin creation is SKIPPED when `BOOTSTRAP_ADMIN_PASSWORD` is empty
    so fresh open-source deployments never start with a hardcoded weak password.
  - `/media` static responses always carry `X-Content-Type-Options: nosniff` and
    `Content-Security-Policy: default-src 'none'` to neutralize uploaded-file XSS/MIME sniffing.
  - Background telemetry 7-day IP purge always runs in `lifespan`; optional background GitHub
    update polling (`periodic_update_loop`) starts ONLY when `config.UPDATE_CHECK_ENABLED` is True.
"""
from __future__ import annotations

import asyncio
import logging
import secrets
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, OperationalError

from . import config
from . import region as region_router
from .auth import hash_password
from .database import Base, SessionLocal, engine, ensure_schema_columns
from .models import User
from .routers import (
    admin,
    apps,
    auth,
    claims,
    developer,
    explore,
    push,
    reviews,
    storefront,
    takedowns,
    telemetry,
    volunteers,
)
from .routers.telemetry import periodic_privacy_maintenance_loop
from .update_checker import periodic_update_loop

logger = logging.getLogger("qmart.main")

# Module-level references kept compatible with test fixtures that override paths/credentials.
BOOTSTRAP_ADMIN_EMAIL = config.BOOTSTRAP_ADMIN_EMAIL
BOOTSTRAP_ADMIN_PASSWORD = config.BOOTSTRAP_ADMIN_PASSWORD
CORS_ORIGINS = config.CORS_ORIGINS
STORAGE_DIR = config.STORAGE_DIR


def _pick_bootstrap_admin_username(db) -> str:
    """Choose a unique username for the bootstrap admin, falling back if `admin` is already taken."""
    if db.scalar(select(User.id).where(User.username == "admin")) is None:
        return "admin"
    if db.scalar(select(User.id).where(User.username == "admin_root")) is None:
        return "admin_root"
    for _ in range(10):
        candidate = f"admin_{secrets.token_hex(4)}"
        if db.scalar(select(User.id).where(User.username == candidate)) is None:
            return candidate
    return f"admin_{secrets.token_hex(8)}"


def bootstrap_admin() -> None:
    """Create the initial admin account once when `BOOTSTRAP_ADMIN_PASSWORD` is configured."""
    password = (BOOTSTRAP_ADMIN_PASSWORD or "").strip()
    if not password:
        logger.warning(
            "Skipping bootstrap admin creation because QMART_ADMIN_PASSWORD is empty. "
            "Set QMART_ADMIN_EMAIL and a strong QMART_ADMIN_PASSWORD to seed an initial admin."
        )
        return

    email = (BOOTSTRAP_ADMIN_EMAIL or "admin@qmart.local").strip().lower()
    with SessionLocal() as db:
        for _attempt in range(3):
            existing = db.scalar(select(User).where(User.role == "admin"))
            if existing is not None:
                return
            if db.scalar(select(User.id).where(User.email == email)) is not None:
                logger.warning(
                    "Skipping bootstrap admin creation because QMART_ADMIN_EMAIL (%s) is already "
                    "registered to a non-admin account.",
                    email,
                )
                return
            username = _pick_bootstrap_admin_username(db)
            user = User(
                email=email,
                username=username,
                display_name="Qmart Admin",
                password_hash=hash_password(password),
                role="admin",
                auth_provider="email",
            )
            db.add(user)
            try:
                db.commit()
                if username != "admin":
                    logger.info(
                        "Bootstrap admin created with fallback username %r because 'admin' was taken.",
                        username,
                    )
                return
            except IntegrityError:
                # Either another worker seeded the admin concurrently or a non-admin grabbed the username.
                db.rollback()


def _safe_init_db() -> None:
    """Create missing tables/columns idempotently across concurrent worker startups."""
    try:
        Base.metadata.create_all(bind=engine, checkfirst=True)
    except OperationalError as exc:
        if "already exists" not in str(exc).lower():
            raise
    try:
        ensure_schema_columns()
    except OperationalError as exc:
        if "duplicate column" not in str(exc).lower():
            raise


def create_app() -> FastAPI:
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    config.STATE_DIR.mkdir(parents=True, exist_ok=True)
    _safe_init_db()
    bootstrap_admin()

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        STORAGE_DIR.mkdir(parents=True, exist_ok=True)
        config.STATE_DIR.mkdir(parents=True, exist_ok=True)
        _safe_init_db()
        bootstrap_admin()

        stop_event = asyncio.Event()
        tasks: list[asyncio.Task[None]] = [
            asyncio.create_task(periodic_privacy_maintenance_loop(stop_event)),
        ]
        if config.UPDATE_CHECK_ENABLED:
            tasks.append(asyncio.create_task(periodic_update_loop(stop_event)))

        try:
            yield
        finally:
            stop_event.set()
            for task in tasks:
                task.cancel()
            for task in tasks:
                try:
                    await task
                except asyncio.CancelledError:
                    pass

    application = FastAPI(
        title="Qmart Open Core API",
        version="1.0.22",
        lifespan=lifespan,
    )
    raw_origins = [origin.strip() for origin in CORS_ORIGINS if origin and origin.strip()]
    safe_origins = [origin for origin in raw_origins if origin != "*"]
    if len(safe_origins) != len(raw_origins):
        logger.warning(
            "Filtered wildcard '*' out of CORS_ORIGINS because allow_credentials=True is enabled; "
            "configure explicit origins in QMART_CORS_ORIGINS instead."
        )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=safe_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.middleware("http")
    async def media_security_headers_middleware(request: Request, call_next):
        """Harden static `/media` responses against MIME sniffing and active script execution."""
        response = await call_next(request)
        path = request.url.path
        if path == "/media" or path.startswith("/media/"):
            response.headers.setdefault("X-Content-Type-Options", "nosniff")
            response.headers.setdefault("Content-Security-Policy", "default-src 'none'")
        return response

    application.include_router(auth.router)
    application.include_router(apps.router)
    application.include_router(reviews.router)
    application.include_router(storefront.router)
    application.include_router(explore.router)
    application.include_router(push.router)
    application.include_router(claims.router)
    application.include_router(developer.router)
    application.include_router(admin.router)
    application.include_router(telemetry.router)
    application.include_router(volunteers.router)
    application.include_router(takedowns.router)
    application.include_router(region_router.router)

    application.mount("/media", StaticFiles(directory=str(STORAGE_DIR)), name="media")

    @application.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok", "service": "qmart-api"}

    return application


# ASGI entrypoint for `uvicorn qmart.main:app`.
app = create_app()

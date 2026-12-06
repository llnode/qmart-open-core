from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.exc import OperationalError

from .auth import hash_password
from .config import (
    BOOTSTRAP_ADMIN_EMAIL,
    BOOTSTRAP_ADMIN_PASSWORD,
    CORS_ORIGINS,
    STORAGE_DIR,
)
from .database import Base, SessionLocal, engine, ensure_schema_columns
from .models import User
from .routers import admin, apps, auth, claims, developer, explore, push, reviews, storefront, takedowns, telemetry, volunteers
from . import region as region_router
from .routers.telemetry import periodic_privacy_maintenance_loop


def bootstrap_admin() -> None:
    with SessionLocal() as db:
        existing = db.scalar(select(User).where(User.role == "admin"))
        if existing is None:
            user = User(
                email=BOOTSTRAP_ADMIN_EMAIL,
                username="admin",
                display_name="Qmart Admin",
                password_hash=hash_password(BOOTSTRAP_ADMIN_PASSWORD),
                role="admin",
                auth_provider="email",
            )
            db.add(user)
            db.commit()


def _safe_init_db() -> None:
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
    _safe_init_db()
    bootstrap_admin()

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        STORAGE_DIR.mkdir(parents=True, exist_ok=True)
        _safe_init_db()
        bootstrap_admin()
        stop_event = asyncio.Event()
        maintenance_task = asyncio.create_task(periodic_privacy_maintenance_loop(stop_event))
        try:
            yield
        finally:
            stop_event.set()
            maintenance_task.cancel()
            try:
                await maintenance_task
            except asyncio.CancelledError:
                pass

    application = FastAPI(
        title="Qmart HarmonyOS App Store API",
        version="0.2.0",
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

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


app = create_app()

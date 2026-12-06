from __future__ import annotations

import os
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE_URL = os.getenv("QMART_DATABASE_URL", f"sqlite:///{BASE_DIR / 'data' / 'qmart.db'}")
SECRET_KEY = os.getenv("QMART_SECRET_KEY", "qmart-dev-secret-change-in-production")
TOKEN_EXPIRE_SECONDS = int(os.getenv("QMART_TOKEN_EXPIRE_SECONDS", str(60 * 60 * 24 * 7)))
STORAGE_DIR = Path(os.getenv("QMART_STORAGE_DIR", str(BASE_DIR / "data" / "uploads"))).resolve()
PUBLIC_BASE_URL = os.getenv("QMART_PUBLIC_BASE_URL", "https://mart.qabc.net").rstrip("/")
GITHUB_TOKEN = os.getenv("QMART_GITHUB_TOKEN", "").strip()
QLY_IDENTITY_URL = os.getenv("QMART_QLY_IDENTITY_URL", "https://account.qabc.net").rstrip("/")
QMART_SELF_REPO = os.getenv("QMART_SELF_REPO", "llnode/qmart").strip()
VAPID_KEYS_FILE = Path(os.getenv("QMART_VAPID_KEYS_FILE", str(BASE_DIR / "data" / "vapid_keys.json"))).resolve()
VAPID_SUBJECT = os.getenv("QMART_VAPID_SUBJECT", "mailto:admin@mart.qabc.net").strip()
MEOW_API_BASE = os.getenv("QMART_MEOW_API_BASE", "https://api.chuckfang.com").rstrip("/")
MEOW_CHALLENGE_TTL_SEC = max(60, int(os.getenv("QMART_MEOW_CHALLENGE_TTL_SEC", "600")))
MEOW_CHALLENGE_COOLDOWN_SEC = max(0, int(os.getenv("QMART_MEOW_CHALLENGE_COOLDOWN_SEC", "30")))
CF_EMAIL_API_TOKEN = os.getenv("QMART_CF_EMAIL_API_TOKEN", "").strip()
CF_EMAIL_ACCOUNT_ID = os.getenv("QMART_CF_EMAIL_ACCOUNT_ID", "").strip()
CF_EMAIL_SENDING_DOMAIN = os.getenv("QMART_CF_EMAIL_SENDING_DOMAIN", "mart.qabc.net").strip()
CF_EMAIL_FROM_ADDRESS = os.getenv("QMART_CF_EMAIL_FROM_ADDRESS", "support@mart.qabc.net").strip()
CF_EMAIL_FROM_NAME = os.getenv("QMART_CF_EMAIL_FROM_NAME", "Qmart").strip()
CF_EMAIL_REPLY_TO = os.getenv("QMART_CF_EMAIL_REPLY_TO", "support@mart.qabc.net").strip()
UPDATE_CHECK_ENABLED = os.getenv("QMART_UPDATE_CHECK_ENABLED", "0").strip() in ("1", "true", "True", "yes")
UPDATE_CHECK_INTERVAL_SEC = max(120, int(os.getenv("QMART_UPDATE_CHECK_INTERVAL_SEC", "1800")))
UPDATE_CHECK_BATCH_SIZE = max(1, min(40, int(os.getenv("QMART_UPDATE_CHECK_BATCH_SIZE", "12"))))
TELEMETRY_IP_RETENTION_DAYS = max(1, int(os.getenv("QMART_TELEMETRY_IP_RETENTION_DAYS", "7")))
QMART_EDITION = os.getenv("QMART_EDITION", "open_core").strip().lower()  # qmart | open_core
GITHUB_OIDC_AUDIENCE = os.getenv("QMART_GITHUB_OIDC_AUDIENCE", "qmart-open-core").strip()
MAX_PACKAGE_UPLOAD_BYTES = int(os.getenv("QMART_MAX_PACKAGE_BYTES", str(512 * 1024 * 1024)))
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "QMART_CORS_ORIGINS",
        "https://mart.qabc.net,http://mart.qabc.net,http://43.132.208.144,http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if origin.strip()
]

BOOTSTRAP_ADMIN_EMAIL = os.getenv("QMART_ADMIN_EMAIL", "admin@qmart.local").strip().lower()
BOOTSTRAP_ADMIN_PASSWORD = os.getenv("QMART_ADMIN_PASSWORD", "QmartAdmin!2026")
ADMIN_EMAILS = {
    e.strip().lower()
    for e in os.getenv("QMART_ADMIN_EMAILS", "admin@qmart.local,buctliyi@gmail.com").split(",")
    if e.strip()
}

SUPPORTED_CATEGORIES = [
    "效率工具",
    "影音娱乐",
    "社交通讯",
    "阅读资讯",
    "开发调试",
    "系统增强",
    "生活服务",
    "游戏",
]

DEVICE_TYPES = ("phone", "tablet", "pc_2in1")
VIDEO_DEVICE_TYPES = ("phone", "tablet", "pc_2in1", "universal")

MEDIA_SPEC: dict[str, Any] = {
    "icon": {
        "recommended": "512x512",
        "min_size": 128,
        "max_bytes": 2 * 1024 * 1024,
        "allowed_mime_types": ["image/png", "image/jpeg", "image/webp"],
    },
    "images": {
        "max_per_device": 10,
        "max_bytes": 5 * 1024 * 1024,
        "allowed_mime_types": ["image/png", "image/jpeg", "image/webp"],
        "devices": {
            "phone": {
                "label": "手机 (Phone)",
                "recommended": ["1080x1920", "1260x2720"],
                "allow_landscape": True,
                "portrait": {"min_short": 720, "min_ratio": 0.42, "max_ratio": 0.62},
                "landscape": {"min_long": 1280, "min_ratio": 1.60, "max_ratio": 2.25},
            },
            "tablet": {
                "label": "平板 (Tablet)",
                "recommended": ["2560x1600", "1920x1200"],
                "allow_landscape": True,
                "landscape": {"min_long": 1600, "min_ratio": 1.25, "max_ratio": 1.85},
            },
            "pc_2in1": {
                "label": "PC / 2in1",
                "recommended": ["2560x1440", "1920x1080"],
                "allow_landscape": True,
                "landscape": {"min_long": 1920, "min_ratio": 1.45, "max_ratio": 1.85},
            },
        },
    },
    "videos": {
        "max_per_device": 1,
        "max_bytes": 100 * 1024 * 1024,
        "max_duration_sec": 90.0,
        "recommended_duration_sec": [15, 60],
        "allowed_mime_types": ["video/mp4"],
        "devices": {
            "phone": {
                "label": "手机 (Phone)",
                "recommended": ["1080x1920", "1920x1080"],
                "min_short": 720,
            },
            "tablet": {
                "label": "平板 (Tablet)",
                "recommended": ["1920x1200", "1920x1080"],
                "min_long": 1280,
                "min_ratio": 1.25,
                "max_ratio": 1.85,
            },
            "pc_2in1": {
                "label": "PC / 2in1",
                "recommended": ["1920x1080", "2560x1440"],
                "min_long": 1280,
                "min_ratio": 1.45,
                "max_ratio": 1.85,
            },
            "universal": {
                "label": "全端通用 (Universal)",
                "recommended": ["1920x1080", "1080x1920"],
                "min_short": 720,
            },
        },
    },
}

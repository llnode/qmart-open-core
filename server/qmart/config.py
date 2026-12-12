"""Central configuration for the Qmart Open Core backend service.

All deployment-specific secrets, domains, proxy trust settings, and Open Core
compliance controls are driven by environment variables (`QMART_*`). Defaults
are chosen to be safe for self-hosted Apache-2.0 deployments:
  - No hardcoded personal admin emails or private OAuth relays
  - No static fallback JWT signing secret or default admin password
  - `QMART_EDITION=open_core` locked by default (clients cannot downgrade)
  - Remote third-party GeoIP lookup disabled by default in Open Core mode
  - 7-day automatic IP retention limit for anonymous install telemetry
"""
from __future__ import annotations

import logging
import os
import secrets
from pathlib import Path
from typing import Any

_log = logging.getLogger("qmart.config")

BASE_DIR = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# Runtime environment & core storage paths
# ---------------------------------------------------------------------------
# Set QMART_ENV=production in live deployments so missing secrets fail fast.
QMART_ENV = os.getenv("QMART_ENV", "development").strip().lower()

DATABASE_URL = os.getenv("QMART_DATABASE_URL", f"sqlite:///{BASE_DIR / 'data' / 'qmart.db'}")

# Publicly served upload root (mounted at /media). NEVER store secrets here.
STORAGE_DIR = Path(os.getenv("QMART_STORAGE_DIR", str(BASE_DIR / "data" / "uploads"))).resolve()

# Private server-side state directory strictly outside /media (e.g. OAuth PKCE transactions).
STATE_DIR = Path(os.getenv("QMART_STATE_DIR", str(BASE_DIR / "data" / "state"))).resolve()

# ---------------------------------------------------------------------------
# Edition, regional compliance & Open Core boundaries
# ---------------------------------------------------------------------------
# "open_core" (default): strict AppGallery/AppTest regional filtering, no
# commercial sideload downloads, and privacy-first defaults.
QMART_EDITION = os.getenv("QMART_EDITION", "open_core").strip().lower()  # open_core | qmart

# Keep False in production so unauthenticated callers cannot pass ?edition=qmart
# to downgrade an Open Core server. Set to 1 only for dual-edition test harnesses.
ALLOW_CLIENT_EDITION_SWITCH = os.getenv("QMART_ALLOW_EDITION_SWITCH", "0").strip().lower() in (
    "1",
    "true",
    "yes",
)

# Deep-link URI scheme emitted in push notifications & Explore story links.
APP_DEEP_LINK_SCHEME = os.getenv(
    "QMART_DEEP_LINK_SCHEME",
    "qmart-opencore" if QMART_EDITION == "open_core" else "qmart",
).strip() or "qmart-opencore"

# Reverse-proxy trust policy for client IP / country header extraction:
#   "cloudflare" (ONLY behind Cloudflare + origin firewall/allowlist)
#   "vercel" | "xff" (plain nginx/Caddy — trusts XFF only, NEVER CDN country headers)
#   "none" (direct exposure; ignores all forwarding/country headers)
TRUST_PROXY_MODE = os.getenv("QMART_TRUST_PROXY_MODE", "cloudflare").strip().lower()
# Comma-separated CIDRs of trusted reverse proxies. When empty and TRUST_PROXY_MODE != "none",
# only loopback/RFC1918/link-local/testclient peers (plus Cloudflare edge ranges in cloudflare mode)
# are trusted to supply proxy headers.
TRUSTED_PROXY_CIDRS = [
    item.strip()
    for item in os.getenv("QMART_TRUSTED_PROXIES", "").split(",")
    if item.strip()
]

# Keep False in production so unauthenticated callers cannot spoof ?region=US/CN
# when proxy country headers are absent or unmapped (e.g. CF-IPCountry: XX/T1).
ALLOW_EXPLICIT_REGION = os.getenv("QMART_ALLOW_EXPLICIT_REGION", "0").strip().lower() in (
    "1",
    "true",
    "yes",
)

# In Open Core mode, avoid forwarding visitor IPs to third-party api.country.is
# unless the operator explicitly opts in (QMART_DISABLE_REMOTE_GEOIP=0).
DISABLE_REMOTE_GEOIP = os.getenv(
    "QMART_DISABLE_REMOTE_GEOIP",
    "1" if QMART_EDITION == "open_core" else "0",
).strip().lower() in ("1", "true", "yes")

# Maximum retention window (days) for raw client IPs in anonymous telemetry.
TELEMETRY_IP_RETENTION_DAYS = max(1, int(os.getenv("QMART_TELEMETRY_IP_RETENTION_DAYS", "7")))

# ---------------------------------------------------------------------------
# Authentication, JWT signing & bootstrap administrator
# ---------------------------------------------------------------------------
_raw_secret = os.getenv("QMART_SECRET_KEY", "").strip()
if _raw_secret:
    if QMART_ENV in ("production", "prod") and len(_raw_secret) < 32:
        raise RuntimeError("QMART_SECRET_KEY must be at least 32 characters in production.")
    SECRET_KEY = _raw_secret
else:
    if QMART_ENV in ("production", "prod"):
        raise RuntimeError("QMART_SECRET_KEY is required when QMART_ENV=production.")
    # Ephemeral per-process secret for local development / unit tests — never a
    # predictable hardcoded string committed to open-source git history.
    SECRET_KEY = secrets.token_urlsafe(48)
    _log.warning(
        "QMART_SECRET_KEY is not set; using an ephemeral per-process secret "
        "(tokens will invalidate on restart). Set QMART_SECRET_KEY in .env for persistence."
    )

TOKEN_EXPIRE_SECONDS = max(300, int(os.getenv("QMART_TOKEN_EXPIRE_SECONDS", str(60 * 60 * 24 * 7))))

# Optional initial bootstrap admin. Leave QMART_ADMIN_PASSWORD empty to skip
# automatic admin creation (prevents weak default credentials on fresh installs).
BOOTSTRAP_ADMIN_EMAIL = os.getenv("QMART_ADMIN_EMAIL", "admin@qmart.local").strip().lower()
BOOTSTRAP_ADMIN_PASSWORD = os.getenv("QMART_ADMIN_PASSWORD", "").strip()

# Explicit allowlist of emails auto-promoted to admin upon verified OAuth login.
# Defaults to empty so third-party deployments never grant unintended admin access.
ADMIN_EMAILS = {
    e.strip().lower()
    for e in os.getenv("QMART_ADMIN_EMAILS", "").split(",")
    if e.strip()
}

# Optional external Google OAuth relay (disabled by default for self-hosting).
QLY_IDENTITY_URL = os.getenv("QMART_QLY_IDENTITY_URL", "").strip().rstrip("/")

# ---------------------------------------------------------------------------
# Public URL, GitHub / OIDC, Push, Email & CORS settings
# ---------------------------------------------------------------------------
PUBLIC_BASE_URL = os.getenv("QMART_PUBLIC_BASE_URL", "http://localhost:3000").rstrip("/")
GITHUB_TOKEN = os.getenv("QMART_GITHUB_TOKEN", "").strip()
GITHUB_OIDC_AUDIENCE = os.getenv("QMART_GITHUB_OIDC_AUDIENCE", "qmart-open-core").strip()

QMART_SELF_REPO = os.getenv(
    "QMART_SELF_REPO",
    "llnode/qmart-open-core" if QMART_EDITION == "open_core" else "llnode/qmart",
).strip()
QMART_SELF_BUNDLE_NAME = os.getenv(
    "QMART_SELF_BUNDLE_NAME",
    "org.qmart.opencore" if QMART_EDITION == "open_core" else "com.cex.qmart",
).strip()

VAPID_KEYS_FILE = Path(os.getenv("QMART_VAPID_KEYS_FILE", str(BASE_DIR / "data" / "vapid_keys.json"))).resolve()
VAPID_SUBJECT = os.getenv("QMART_VAPID_SUBJECT", "mailto:admin@example.com").strip()

MEOW_API_BASE = os.getenv("QMART_MEOW_API_BASE", "https://api.chuckfang.com").rstrip("/")
MEOW_CHALLENGE_TTL_SEC = max(60, int(os.getenv("QMART_MEOW_CHALLENGE_TTL_SEC", "600")))
MEOW_CHALLENGE_COOLDOWN_SEC = max(0, int(os.getenv("QMART_MEOW_CHALLENGE_COOLDOWN_SEC", "30")))

CF_EMAIL_API_TOKEN = os.getenv("QMART_CF_EMAIL_API_TOKEN", "").strip()
CF_EMAIL_ACCOUNT_ID = os.getenv("QMART_CF_EMAIL_ACCOUNT_ID", "").strip()
CF_EMAIL_SENDING_DOMAIN = os.getenv("QMART_CF_EMAIL_SENDING_DOMAIN", "example.com").strip()
CF_EMAIL_FROM_ADDRESS = os.getenv("QMART_CF_EMAIL_FROM_ADDRESS", "noreply@example.com").strip()
CF_EMAIL_FROM_NAME = os.getenv("QMART_CF_EMAIL_FROM_NAME", "Qmart Open Core").strip()
CF_EMAIL_REPLY_TO = os.getenv("QMART_CF_EMAIL_REPLY_TO", "noreply@example.com").strip()

# Background GitHub polling is disabled by default in Open Core; release freshness
# is maintained via developer OIDC syncs and crowdsourced client probes.
UPDATE_CHECK_ENABLED = os.getenv("QMART_UPDATE_CHECK_ENABLED", "0").strip().lower() in (
    "1",
    "true",
    "yes",
)
UPDATE_CHECK_INTERVAL_SEC = max(120, int(os.getenv("QMART_UPDATE_CHECK_INTERVAL_SEC", "1800")))
UPDATE_CHECK_BATCH_SIZE = max(1, min(40, int(os.getenv("QMART_UPDATE_CHECK_BATCH_SIZE", "12"))))

MAX_PACKAGE_UPLOAD_BYTES = int(os.getenv("QMART_MAX_PACKAGE_BYTES", str(512 * 1024 * 1024)))

# CORS origins default to local development only; operators set QMART_CORS_ORIGINS in production.
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "QMART_CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if origin.strip()
]

# ---------------------------------------------------------------------------
# Catalog taxonomy & multi-device media specifications
# ---------------------------------------------------------------------------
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

# Resolution, aspect ratio, duration, and file-size rules shared between
# server validation (`media_validator.py`), Web wizard, and Native uploader.
MEDIA_SPEC: dict[str, Any] = {
    "icon": {
        "recommended": "512x512",
        "min_size": 128,
        "max_size": 4096,
        "max_bytes": 2 * 1024 * 1024,
        "allowed_mime_types": ["image/png", "image/jpeg", "image/webp"],
    },
    "images": {
        "max_per_device": 10,
        "max_bytes": 5 * 1024 * 1024,
        "max_dimension": 8192,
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

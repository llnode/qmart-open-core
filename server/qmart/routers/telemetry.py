"""Privacy-first anonymous native client telemetry, 7-day IP purge, opt-out/opt-in, and admin metrics.

Privacy & concurrency invariants:
  - Client-supplied `payload.client_ip` is NEVER trusted; IPs are extracted exclusively from
    trusted reverse-proxy peers (`region.extract_client_ip`).
  - Heartbeat responses NEVER echo a previously stored `row.last_ip` or `row.country_code` when
    the current request has no IP/country (prevents cross-device IDOR leaks via guessed `client_id`).
  - Opting out persists `ClientInstall.opted_out = True` (creating a zero-launch tombstone if
    needed), immediately scrubs `last_ip`, and suppresses IP collection on any delayed retries;
    opting back in via `POST /api/v1/telemetry/opt-in` clears `opted_out` cleanly.
  - Preference mutation endpoints (`/opt-out`, `/opt-in`) enforce a per-IP sliding-window rate limit.
  - Background IP retention enforcement opens its own SQLAlchemy `Session` inside the worker
    thread passed to `asyncio.to_thread()` (never sharing a Session across threads).
  - Raw `last_ip` values in `/api/v1/admin/stats/installs` are visible ONLY to `admin` users
    and redacted (`""`) for volunteers.
"""
from __future__ import annotations

import asyncio
import json
import logging
import threading
import time
import urllib.request
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import desc, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import config
from ..auth import require_staff
from ..database import SessionLocal, get_db
from ..github_collector import GitHubCollectorError, normalize_github_repo
from ..models import AppListing, ClientInstall, PushSubscription, User, utcnow
from ..region import (
    _is_trusted_proxy_peer,
    extract_client_ip as _extract_client_ip,
    lookup_country_by_ip as _region_lookup_country_by_ip,
    normalize_country_code as _normalize_country_code,
)
from ..schemas import (
    AdminInstallStatsResponse,
    ClientDeviceSummaryOut,
    ClientHeartbeatRequest,
    ClientHeartbeatResponse,
    CountryInstallStatItem,
    DailyInstallTrendItem,
    TelemetryOptOutRequest,
    TelemetryOptOutResponse,
)

logger = logging.getLogger("qmart.telemetry")
router = APIRouter(tags=["telemetry"])

SHANGHAI_TZ = timezone(timedelta(hours=8))
_GH_DL_LOCK = threading.Lock()
# Cache tuple: (expires_at_monotonic, total_downloads)
_GH_DL_CACHE: tuple[float, int] = (0.0, 0)
_GH_DL_SUCCESS_TTL_SEC = 600.0
_GH_DL_ERROR_TTL_SEC = 300.0

# Per-IP sliding-window rate limit for telemetry preference endpoints (/opt-out, /opt-in).
_TELEMETRY_PREF_RATE_LOCK = threading.Lock()
_TELEMETRY_PREF_RATE_WINDOW_SEC = 3600.0
_TELEMETRY_PREF_RATE_MAX_PER_HOUR = 60
_TELEMETRY_PREF_IP_TIMESTAMPS: dict[str, list[float]] = {}


def _enforce_telemetry_pref_rate_limit(request: Request) -> None:
    """Reject abusive bursts of telemetry opt-out/opt-in mutations from a single IP."""
    ip = _extract_client_ip(request) or (request.client.host if request.client else "") or "unknown"
    now_mono = time.monotonic()
    cutoff = now_mono - _TELEMETRY_PREF_RATE_WINDOW_SEC
    with _TELEMETRY_PREF_RATE_LOCK:
        if len(_TELEMETRY_PREF_IP_TIMESTAMPS) > 2048:
            stale_ips = [
                k
                for k, ts_list in _TELEMETRY_PREF_IP_TIMESTAMPS.items()
                if not ts_list or ts_list[-1] < cutoff
            ]
            for k in stale_ips:
                _TELEMETRY_PREF_IP_TIMESTAMPS.pop(k, None)

        recent = [ts for ts in _TELEMETRY_PREF_IP_TIMESTAMPS.get(ip, []) if ts >= cutoff]
        if len(recent) >= _TELEMETRY_PREF_RATE_MAX_PER_HOUR:
            _TELEMETRY_PREF_IP_TIMESTAMPS[ip] = recent
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="短时间内变更匿名统计设置过于频繁，请稍后再试",
            )
        recent.append(now_mono)
        _TELEMETRY_PREF_IP_TIMESTAMPS[ip] = recent


def _lookup_country_by_ip(ip_str: str) -> str:
    """Thin wrapper over `region.lookup_country_by_ip` (kept patchable for unit tests)."""
    return _region_lookup_country_by_ip(ip_str)


def _resolve_country_code(request: Request, client_ip: str) -> str:
    """Resolve ISO-3166-1 alpha-2 country code from trusted proxy headers or optional GeoIP."""
    headers = request.headers
    if _is_trusted_proxy_peer(request):
        mode = (config.TRUST_PROXY_MODE or "none").strip().lower()
        trusted_headers: tuple[str, ...] = ()
        if mode == "cloudflare":
            trusted_headers = ("cf-ipcountry",)
        elif mode == "vercel":
            trusted_headers = ("x-vercel-ip-country",)
        elif mode == "xff":
            # Plain reverse proxies (nginx/Caddy) never guarantee authenticity of CDN country headers.
            trusted_headers = ()
        for hdr in trusted_headers:
            code = _normalize_country_code(headers.get(hdr))
            if code:
                return code
    if client_ip:
        return _lookup_country_by_ip(client_ip)
    return ""


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def purge_expired_telemetry_ips(
    db: Session,
    *,
    retention_days: int | None = None,
    now_utc: datetime | None = None,
) -> int:
    """Scrub `last_ip` older than `retention_days` (default 7 days) while keeping `country_code`."""
    days = max(1, int(retention_days if retention_days is not None else config.TELEMETRY_IP_RETENTION_DAYS))
    now = _as_utc(now_utc) or utcnow()
    cutoff = now - timedelta(days=days)

    rows = db.scalars(
        select(ClientInstall).where(
            ClientInstall.last_ip != "",
            or_(
                ClientInstall.last_ip_recorded_at < cutoff,
                (ClientInstall.last_ip_recorded_at.is_(None)) & (ClientInstall.last_seen_at < cutoff),
            ),
        )
    ).all()
    if not rows:
        return 0

    for row in rows:
        row.last_ip = ""
        row.last_ip_recorded_at = None
    db.commit()
    return len(rows)


def _purge_expired_ips_in_worker() -> int:
    """Thread-safe sync helper that owns its own SQLAlchemy Session inside `asyncio.to_thread`."""
    with SessionLocal() as db:
        return purge_expired_telemetry_ips(db, retention_days=config.TELEMETRY_IP_RETENTION_DAYS)


async def periodic_privacy_maintenance_loop(stop_event: asyncio.Event) -> None:
    """Periodically enforce 7-day telemetry IP anonymization/purge (preserving country_code)."""
    while not stop_event.is_set():
        try:
            purged = await asyncio.to_thread(_purge_expired_ips_in_worker)
            if purged:
                logger.info(
                    "Purged expired telemetry IPs for %d device(s) older than %d days (country_code retained).",
                    purged,
                    config.TELEMETRY_IP_RETENTION_DAYS,
                )
        except Exception as exc:
            logger.warning("Telemetry IP privacy purge loop error: %s", exc)

        try:
            await asyncio.wait_for(stop_event.wait(), timeout=6 * 3600)
        except asyncio.TimeoutError:
            continue


def _fetch_qmart_github_downloads() -> int:
    """Fetch cumulative release asset downloads for `config.QMART_SELF_REPO` (10m cache / 5m error backoff)."""
    global _GH_DL_CACHE
    now_mono = time.monotonic()
    with _GH_DL_LOCK:
        if _GH_DL_CACHE[0] > now_mono:
            return _GH_DL_CACHE[1]
        cached_total = _GH_DL_CACHE[1]

    raw_repo = (config.QMART_SELF_REPO or "llnode/qmart-open-core").strip()
    try:
        repo = normalize_github_repo(raw_repo)
    except GitHubCollectorError:
        logger.warning("Invalid QMART_SELF_REPO configured for GitHub download stats: %r", raw_repo)
        with _GH_DL_LOCK:
            _GH_DL_CACHE = (time.monotonic() + _GH_DL_ERROR_TTL_SEC, cached_total)
        return cached_total

    headers = {"User-Agent": "QmartOpenCore/0.2", "Accept": "application/vnd.github+json"}
    if config.GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {config.GITHUB_TOKEN}"

    total = cached_total
    try:
        req = urllib.request.Request(
            f"https://api.github.com/repos/{repo}/releases?per_page=30",
            headers=headers,
        )
        with urllib.request.urlopen(req, timeout=6) as resp:
            releases = json.loads(resp.read().decode("utf-8"))
        if isinstance(releases, list):
            count = 0
            for rel in releases:
                if not isinstance(rel, dict):
                    continue
                for asset in rel.get("assets", []) or []:
                    if isinstance(asset, dict):
                        count += int(asset.get("download_count", 0) or 0)
            total = count
            with _GH_DL_LOCK:
                _GH_DL_CACHE = (time.monotonic() + _GH_DL_SUCCESS_TTL_SEC, total)
        else:
            with _GH_DL_LOCK:
                _GH_DL_CACHE = (time.monotonic() + _GH_DL_ERROR_TTL_SEC, cached_total)
    except Exception:
        # Briefly cache upstream failures/403 rate limits so admin stats don't stall on every load.
        with _GH_DL_LOCK:
            _GH_DL_CACHE = (time.monotonic() + _GH_DL_ERROR_TTL_SEC, cached_total)
    return total


def _mask_client_id(cid: str) -> str:
    clean = (cid or "").strip()
    if len(clean) <= 10:
        return clean
    return f"{clean[:6]}…{clean[-4:]}"


def _format_version_label(app_version: str, version_code: int) -> str:
    ver = (app_version or "").strip()
    if ver:
        # Avoid ugly prefixes like "vopen-core-0.2.0" or "vv0.2.28" when version doesn't start with a digit.
        return f"v{ver}" if ver[0].isdigit() else ver
    if version_code:
        return f"build {version_code}"
    return "未知版本"


def _apply_heartbeat_update(
    row: ClientInstall,
    *,
    payload: ClientHeartbeatRequest,
    dev_type: str,
    client_ip: str,
    country_code: str,
    now: datetime,
) -> None:
    if dev_type != "unknown" or not row.device_type:
        row.device_type = dev_type
    if payload.device_name.strip():
        row.device_name = payload.device_name.strip()[:120]
    if payload.app_version.strip():
        row.app_version = payload.app_version.strip()[:32]
    if payload.version_code and payload.version_code > 0:
        row.version_code = int(payload.version_code)
    if payload.os_version.strip():
        row.os_version = payload.os_version.strip()[:64]
    if payload.locale.strip():
        row.locale = payload.locale.strip()[:32]
    if client_ip:
        row.last_ip = client_ip[:64]
        row.last_ip_recorded_at = now
    if country_code:
        row.country_code = country_code[:8]
    row.launch_count = (row.launch_count or 0) + 1
    row.last_seen_at = now


@router.post("/api/v1/telemetry/heartbeat", response_model=ClientHeartbeatResponse)
def record_client_heartbeat(
    payload: ClientHeartbeatRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> ClientHeartbeatResponse:
    """Record Qmart native app install/launch heartbeat with 7-day auto-expiring IP & country."""
    cid = payload.client_id.strip()[:128]
    dev_type = payload.device_type.strip().lower()
    if dev_type not in {"phone", "tablet", "pc_2in1", "unknown"}:
        dev_type = "unknown"

    # Never trust untrusted `payload.client_ip`; derive IP exclusively from trusted proxy headers / peer.
    client_ip = _extract_client_ip(request)
    country_code = _resolve_country_code(request, client_ip)

    now = utcnow()
    row = db.scalar(select(ClientInstall).where(ClientInstall.client_id == cid))
    if row is not None and bool(getattr(row, "opted_out", False)):
        # Honor persisted opt-out: never store IP or log telemetry on delayed retries.
        return ClientHeartbeatResponse(
            ok=True,
            recorded=False,
            launch_count=row.launch_count or 0,
            client_ip="",
            country_code="",
        )

    if row is None:
        row = ClientInstall(
            client_id=cid,
            device_type=dev_type,
            device_name=payload.device_name.strip()[:120],
            app_version=payload.app_version.strip()[:32],
            version_code=int(payload.version_code or 0),
            os_version=payload.os_version.strip()[:64],
            locale=payload.locale.strip()[:32] or "zh-Hans",
            last_ip=client_ip[:64],
            last_ip_recorded_at=now if client_ip else None,
            country_code=country_code[:8],
            opted_out=False,
            launch_count=1,
            first_seen_at=now,
            last_seen_at=now,
        )
        db.add(row)
        try:
            db.commit()
        except IntegrityError:
            # Handle concurrent first-seen heartbeat race cleanly.
            db.rollback()
            row = db.scalar(select(ClientInstall).where(ClientInstall.client_id == cid))
            if row is None:
                return ClientHeartbeatResponse(ok=True, recorded=False, launch_count=0, client_ip="", country_code="")
            if bool(getattr(row, "opted_out", False)):
                return ClientHeartbeatResponse(
                    ok=True,
                    recorded=False,
                    launch_count=row.launch_count or 0,
                    client_ip="",
                    country_code="",
                )
            _apply_heartbeat_update(
                row,
                payload=payload,
                dev_type=dev_type,
                client_ip=client_ip,
                country_code=country_code,
                now=now,
            )
            db.commit()
    else:
        _apply_heartbeat_update(
            row,
            payload=payload,
            dev_type=dev_type,
            client_ip=client_ip,
            country_code=country_code,
            now=now,
        )
        db.commit()

    # Never echo a previously stored `row.last_ip` or `row.country_code` if the current request
    # did not resolve them (prevents cross-device IDOR leakage via guessed `client_id`).
    return ClientHeartbeatResponse(
        ok=True,
        recorded=True,
        launch_count=row.launch_count,
        client_ip=client_ip,
        country_code=country_code,
    )


@router.post("/api/v1/telemetry/opt-out", response_model=TelemetryOptOutResponse)
def opt_out_client_telemetry(
    payload: TelemetryOptOutRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TelemetryOptOutResponse:
    """Scrub stored IP immediately and persist opt-out so future retries never re-record IP."""
    _enforce_telemetry_pref_rate_limit(request)
    cid = payload.client_id.strip()[:128]
    now = utcnow()
    row = db.scalar(select(ClientInstall).where(ClientInstall.client_id == cid))
    if row is None:
        # Persist an opted-out tombstone (`launch_count=0`) so delayed retries do not record IP.
        tombstone = ClientInstall(
            client_id=cid,
            device_type="unknown",
            device_name="",
            app_version="",
            version_code=0,
            os_version="",
            locale="zh-Hans",
            last_ip="",
            last_ip_recorded_at=None,
            country_code="",
            opted_out=True,
            launch_count=0,
            first_seen_at=now,
            last_seen_at=now,
        )
        db.add(tombstone)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            row = db.scalar(select(ClientInstall).where(ClientInstall.client_id == cid))
            if row is not None:
                had_ip = bool(row.last_ip)
                row.opted_out = True
                row.last_ip = ""
                row.last_ip_recorded_at = None
                db.commit()
                return TelemetryOptOutResponse(
                    ok=True,
                    scrubbed=had_ip,
                    detail="已清除该设备终端 IP 记录并生效匿名统计关闭设置",
                )
        return TelemetryOptOutResponse(
            ok=True,
            scrubbed=False,
            detail="已记录该设备的匿名统计关闭偏好，未发现历史遥测 IP 记录",
        )

    had_ip = bool(row.last_ip)
    row.opted_out = True
    row.last_ip = ""
    row.last_ip_recorded_at = None
    db.commit()
    return TelemetryOptOutResponse(
        ok=True,
        scrubbed=had_ip,
        detail="已清除该设备终端 IP 记录并生效匿名统计关闭设置",
    )


@router.post("/api/v1/telemetry/opt-in", response_model=TelemetryOptOutResponse)
def opt_in_client_telemetry(
    payload: TelemetryOptOutRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TelemetryOptOutResponse:
    """Re-enable anonymous telemetry for a previously opted-out device."""
    _enforce_telemetry_pref_rate_limit(request)
    cid = payload.client_id.strip()[:128]
    row = db.scalar(select(ClientInstall).where(ClientInstall.client_id == cid))
    if row is not None and bool(getattr(row, "opted_out", False)):
        row.opted_out = False
        db.commit()
        return TelemetryOptOutResponse(
            ok=True,
            scrubbed=False,
            detail="已重新开启该设备的匿名安装统计偏好",
        )
    return TelemetryOptOutResponse(
        ok=True,
        scrubbed=False,
        detail="该设备匿名安装统计已处于开启状态",
    )


@router.get("/api/v1/admin/stats/installs", response_model=AdminInstallStatsResponse)
def admin_install_stats(
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> AdminInstallStatsResponse:
    """Aggregate Qmart client installation, activity, version & device metrics for staff console."""
    purge_expired_telemetry_ips(db, retention_days=config.TELEMETRY_IP_RETENTION_DAYS)

    now = utcnow()
    today_cn = now.astimezone(SHANGHAI_TZ).date()
    cutoff_7d = now - timedelta(days=7)
    cutoff_30d = now - timedelta(days=30)

    # Lightweight column projection for aggregate analytics (excludes opted-out zero-launch tombstones).
    install_rows = db.execute(
        select(
            ClientInstall.client_id,
            ClientInstall.device_type,
            ClientInstall.app_version,
            ClientInstall.version_code,
            ClientInstall.country_code,
            ClientInstall.launch_count,
            ClientInstall.first_seen_at,
            ClientInstall.last_seen_at,
        ).where(ClientInstall.launch_count > 0)
    ).all()

    push_rows = db.execute(
        select(
            PushSubscription.client_id,
            PushSubscription.created_at,
            PushSubscription.updated_at,
        ).where(PushSubscription.channel == "native")
    ).all()

    install_cids = {r.client_id for r in install_rows}
    push_only = [p for p in push_rows if p.client_id not in install_cids]

    total_unique = len(install_rows) + len(push_only)
    active_today = 0
    active_7d = 0
    active_30d = 0
    total_launches = 0

    by_device: dict[str, int] = {"phone": 0, "tablet": 0, "pc_2in1": 0, "unknown": 0}
    version_counts: dict[str, int] = {}
    country_counts: dict[str, int] = {}
    country_active_7d: dict[str, int] = {}

    trend_days = [today_cn - timedelta(days=i) for i in range(13, -1, -1)]
    new_by_day: dict[str, int] = {d.isoformat(): 0 for d in trend_days}
    active_by_day: dict[str, int] = {d.isoformat(): 0 for d in trend_days}

    for r in install_rows:
        total_launches += int(r.launch_count or 1)
        dt_key = r.device_type if r.device_type in by_device else "unknown"
        by_device[dt_key] += 1

        v_label = _format_version_label(r.app_version or "", int(r.version_code or 0))
        version_counts[v_label] = version_counts.get(v_label, 0) + 1

        last_utc = _as_utc(r.last_seen_at) or now
        first_utc = _as_utc(r.first_seen_at) or last_utc
        last_day = last_utc.astimezone(SHANGHAI_TZ).date()
        first_day = first_utc.astimezone(SHANGHAI_TZ).date()

        cc = _normalize_country_code(r.country_code) or "UNKNOWN"
        country_counts[cc] = country_counts.get(cc, 0) + 1

        if last_day == today_cn:
            active_today += 1
        if last_utc >= cutoff_7d:
            active_7d += 1
            country_active_7d[cc] = country_active_7d.get(cc, 0) + 1
        if last_utc >= cutoff_30d:
            active_30d += 1

        f_iso = first_day.isoformat()
        if f_iso in new_by_day:
            new_by_day[f_iso] += 1
        l_iso = last_day.isoformat()
        if l_iso in active_by_day:
            active_by_day[l_iso] += 1

    for p in push_only:
        by_device["unknown"] += 1
        version_counts["旧版 / 推送注册"] = version_counts.get("旧版 / 推送注册", 0) + 1
        country_counts["UNKNOWN"] = country_counts.get("UNKNOWN", 0) + 1
        p_last = _as_utc(p.updated_at or p.created_at) or now
        p_first = _as_utc(p.created_at) or p_last
        if p_last.astimezone(SHANGHAI_TZ).date() == today_cn:
            active_today += 1
        if p_last >= cutoff_7d:
            active_7d += 1
            country_active_7d["UNKNOWN"] = country_active_7d.get("UNKNOWN", 0) + 1
        if p_last >= cutoff_30d:
            active_30d += 1
        f_iso = p_first.astimezone(SHANGHAI_TZ).date().isoformat()
        if f_iso in new_by_day:
            new_by_day[f_iso] += 1
        l_iso = p_last.astimezone(SHANGHAI_TZ).date().isoformat()
        if l_iso in active_by_day:
            active_by_day[l_iso] += 1

    store_downloads = int(
        db.scalar(select(func.coalesce(func.sum(AppListing.download_count), 0))) or 0
    )

    by_version = [
        {"version": ver, "count": cnt}
        for ver, cnt in sorted(version_counts.items(), key=lambda kv: (-kv[1], kv[0]))
    ]
    by_country = [
        CountryInstallStatItem(
            country_code=cc,
            count=cnt,
            active_7d=country_active_7d.get(cc, 0),
        )
        for cc, cnt in sorted(
            country_counts.items(),
            key=lambda kv: (kv[0] == "UNKNOWN", -kv[1], -country_active_7d.get(kv[0], 0), kv[0]),
        )
    ]
    known_country_count = sum(1 for cc in country_counts if cc != "UNKNOWN")
    daily_trend = [
        DailyInstallTrendItem(
            date=d.isoformat(),
            new_installs=new_by_day[d.isoformat()],
            active_devices=active_by_day[d.isoformat()],
        )
        for d in trend_days
    ]

    # Load only the top 30 most recent active devices for the detail list; redact raw IP for volunteers.
    recent_rows = db.scalars(
        select(ClientInstall)
        .where(ClientInstall.launch_count > 0)
        .order_by(desc(ClientInstall.last_seen_at), desc(ClientInstall.id))
        .limit(30)
    ).all()
    can_view_ip = staff_user.role == "admin"
    recent_devices = [
        ClientDeviceSummaryOut(
            client_id_masked=_mask_client_id(r.client_id),
            device_type=r.device_type,
            device_name=r.device_name or r.device_type,
            app_version=r.app_version or "-",
            version_code=r.version_code or 0,
            os_version=r.os_version or "-",
            locale=r.locale or "zh-Hans",
            last_ip=(r.last_ip or "") if can_view_ip else "",
            country_code=_normalize_country_code(r.country_code),
            launch_count=r.launch_count or 1,
            first_seen_at=_as_utc(r.first_seen_at) or now,
            last_seen_at=_as_utc(r.last_seen_at) or now,
        )
        for r in recent_rows
    ]

    return AdminInstallStatsResponse(
        total_unique_devices=total_unique,
        native_heartbeat_devices=len(install_rows),
        push_registered_devices=len(push_rows),
        active_today=active_today,
        active_7d=active_7d,
        active_30d=active_30d,
        total_launches=total_launches,
        store_total_app_downloads=store_downloads,
        qmart_github_downloads=_fetch_qmart_github_downloads(),
        known_country_count=known_country_count,
        by_device_type=by_device,
        by_version=by_version,
        by_country=by_country,
        daily_trend_14d=daily_trend,
        recent_devices=recent_devices,
    )

from __future__ import annotations

import asyncio
import json
import logging
import time
import urllib.request
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Request
from sqlalchemy import desc, func, or_, select
from sqlalchemy.orm import Session

from ..auth import require_staff
from ..config import TELEMETRY_IP_RETENTION_DAYS
from ..database import SessionLocal, get_db
from ..models import AppListing, ClientInstall, PushSubscription, User, utcnow
from ..region import (
    extract_client_ip as _extract_client_ip,
    is_global_ip as _is_global_ip,
    lookup_country_by_ip as _region_lookup_country_by_ip,
    normalize_country_code as _normalize_country_code,
    normalize_ip as _normalize_ip,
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
_GH_DL_CACHE: tuple[float, int] = (0.0, 0)


def _lookup_country_by_ip(ip_str: str) -> str:
    """Thin wrapper over region.lookup_country_by_ip (kept patchable for unit tests)."""
    return _region_lookup_country_by_ip(ip_str)


def _resolve_country_code(request: Request, client_ip: str) -> str:
    headers = request.headers
    for hdr in ("cf-ipcountry", "x-country-code", "x-vercel-ip-country"):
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
    retention_days: int = TELEMETRY_IP_RETENTION_DAYS,
    now_utc: datetime | None = None,
) -> int:
    """Scrub `last_ip` older than `retention_days` (default 7 days) while keeping `country_code`."""
    days = max(1, int(retention_days or 7))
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


async def periodic_privacy_maintenance_loop(stop_event: asyncio.Event) -> None:
    """Periodically enforce 7-day telemetry IP anonymization/purge (preserving country_code)."""
    while not stop_event.is_set():
        try:
            with SessionLocal() as db:
                purged = await asyncio.to_thread(purge_expired_telemetry_ips, db, retention_days=TELEMETRY_IP_RETENTION_DAYS)
                if purged:
                    logger.info(
                        "Purged expired telemetry IPs for %d device(s) older than %d days (country_code retained).",
                        purged,
                        TELEMETRY_IP_RETENTION_DAYS,
                    )
        except Exception as exc:
            logger.warning("Telemetry IP privacy purge loop error: %s", exc)

        try:
            await asyncio.wait_for(stop_event.wait(), timeout=6 * 3600)
        except asyncio.TimeoutError:
            continue


def _fetch_qmart_github_downloads() -> int:
    global _GH_DL_CACHE
    now_mono = time.monotonic()
    if _GH_DL_CACHE[0] > 0 and now_mono - _GH_DL_CACHE[0] < 600:
        return _GH_DL_CACHE[1]
    total = _GH_DL_CACHE[1]
    try:
        req = urllib.request.Request(
            "https://api.github.com/repos/llnode/qmart/releases?per_page=30",
            headers={"User-Agent": "QmartServer/0.2", "Accept": "application/vnd.github+json"},
        )
        with urllib.request.urlopen(req, timeout=6) as resp:
            releases = json.loads(resp.read().decode("utf-8"))
        if isinstance(releases, list):
            count = 0
            for rel in releases:
                for asset in rel.get("assets", []) or []:
                    count += int(asset.get("download_count", 0) or 0)
            total = count
            _GH_DL_CACHE = (now_mono, total)
    except Exception:
        pass
    return total


def _mask_client_id(cid: str) -> str:
    clean = (cid or "").strip()
    if len(clean) <= 10:
        return clean
    return f"{clean[:6]}…{clean[-4:]}"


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

    client_ip = _extract_client_ip(request, payload.client_ip)
    country_code = _resolve_country_code(request, client_ip)

    now = utcnow()
    row = db.scalar(select(ClientInstall).where(ClientInstall.client_id == cid))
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
            launch_count=1,
            first_seen_at=now,
            last_seen_at=now,
        )
        db.add(row)
    else:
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
    db.commit()
    return ClientHeartbeatResponse(
        ok=True,
        recorded=True,
        launch_count=row.launch_count,
        client_ip=row.last_ip or "",
        country_code=row.country_code or "",
    )


@router.post("/api/v1/telemetry/opt-out", response_model=TelemetryOptOutResponse)
def opt_out_client_telemetry(
    payload: TelemetryOptOutRequest,
    db: Session = Depends(get_db),
) -> TelemetryOptOutResponse:
    """Scrub stored IP immediately when a user turns off the in-app Anonymous Telemetry switch."""
    cid = payload.client_id.strip()[:128]
    row = db.scalar(select(ClientInstall).where(ClientInstall.client_id == cid))
    if row is None:
        return TelemetryOptOutResponse(
            ok=True,
            scrubbed=False,
            detail="未查询到该设备的遥测 IP 记录",
        )
    had_ip = bool(row.last_ip)
    row.last_ip = ""
    row.last_ip_recorded_at = None
    db.commit()
    return TelemetryOptOutResponse(
        ok=True,
        scrubbed=had_ip,
        detail="已清除该设备终端 IP 记录并生效匿名统计关闭设置",
    )


@router.get("/api/v1/admin/stats/installs", response_model=AdminInstallStatsResponse)
def admin_install_stats(
    _: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> AdminInstallStatsResponse:
    """Aggregate Qmart client installation, activity, version & device metrics for Admin console."""
    purge_expired_telemetry_ips(db, retention_days=TELEMETRY_IP_RETENTION_DAYS)

    now = utcnow()
    today_cn = now.astimezone(SHANGHAI_TZ).date()
    cutoff_7d = now - timedelta(days=7)
    cutoff_30d = now - timedelta(days=30)

    installs = db.scalars(
        select(ClientInstall).order_by(desc(ClientInstall.last_seen_at), desc(ClientInstall.id))
    ).all()
    native_push = db.scalars(
        select(PushSubscription).where(PushSubscription.channel == "native")
    ).all()

    install_cids = {r.client_id for r in installs}
    push_only = [p for p in native_push if p.client_id not in install_cids]

    total_unique = len(installs) + len(push_only)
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

    for r in installs:
        total_launches += int(r.launch_count or 1)
        dt_key = r.device_type if r.device_type in by_device else "unknown"
        by_device[dt_key] += 1

        v_label = f"v{r.app_version}" if r.app_version else (f"build {r.version_code}" if r.version_code else "未知版本")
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
    recent_devices = [
        ClientDeviceSummaryOut(
            client_id_masked=_mask_client_id(r.client_id),
            device_type=r.device_type,
            device_name=r.device_name or r.device_type,
            app_version=r.app_version or "-",
            version_code=r.version_code or 0,
            os_version=r.os_version or "-",
            locale=r.locale or "zh-Hans",
            last_ip=r.last_ip or "",
            country_code=_normalize_country_code(r.country_code),
            launch_count=r.launch_count or 1,
            first_seen_at=_as_utc(r.first_seen_at) or now,
            last_seen_at=_as_utc(r.last_seen_at) or now,
        )
        for r in installs[:30]
    ]

    return AdminInstallStatsResponse(
        total_unique_devices=total_unique,
        native_heartbeat_devices=len(installs),
        push_registered_devices=len(native_push),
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

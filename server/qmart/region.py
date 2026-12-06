"""IP-based country resolution and regional AppGallery / AppTest filtering for Qmart Open Core."""
from __future__ import annotations

import ipaddress
import json
import os
import time
import urllib.request
from typing import Iterable

from fastapi import APIRouter, Query, Request

from .config import QMART_EDITION
from .models import AppListing
from .schemas import RegionInfoOut

router = APIRouter(tags=["region"])

# Cache resolved IP -> (expires_at_monotonic, iso_alpha2_or_empty)
_IP_COUNTRY_CACHE: dict[str, tuple[float, str]] = {}
_IP_COUNTRY_CACHE_MAX = 4096

_SPECIAL_REGION_TOKENS = frozenset({"GLOBAL", "ALL", "OVERSEAS"})


def normalize_ip(raw: str | None) -> str:
    text = (raw or "").strip()
    if not text:
        return ""
    if text.startswith("[") and "]" in text:
        text = text[1 : text.index("]")]
    elif text.count(":") == 1 and "." in text:
        text = text.rsplit(":", 1)[0]
    try:
        addr = ipaddress.ip_address(text)
    except ValueError:
        return ""
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
        addr = addr.ipv4_mapped
    return str(addr)


def is_global_ip(ip_str: str) -> bool:
    if not ip_str:
        return False
    try:
        return bool(ipaddress.ip_address(ip_str).is_global)
    except ValueError:
        return False


def extract_client_ip(request: Request, fallback_ip: str = "") -> str:
    """Extract the terminal IP from Cloudflare / reverse-proxy headers."""
    headers = request.headers
    for hdr in ("cf-connecting-ip", "true-client-ip"):
        ip = normalize_ip(headers.get(hdr))
        if ip:
            return ip

    xff = (headers.get("x-forwarded-for") or "").strip()
    if xff:
        candidates = [normalize_ip(part) for part in xff.split(",")]
        candidates = [c for c in candidates if c]
        for c in candidates:
            if is_global_ip(c):
                return c
        if candidates:
            return candidates[0]

    for candidate in (
        headers.get("x-real-ip"),
        request.client.host if request.client else "",
    ):
        ip = normalize_ip(candidate)
        if ip and is_global_ip(ip):
            return ip

    fb = normalize_ip(fallback_ip)
    if fb:
        return fb

    for candidate in (
        headers.get("x-real-ip"),
        request.client.host if request.client else "",
    ):
        ip = normalize_ip(candidate)
        if ip:
            return ip
    return ""


def normalize_country_code(raw: str | None) -> str:
    code = (raw or "").strip().upper()
    if len(code) != 2 or not code.isalpha() or not code.isascii():
        return ""
    if code in {"XX", "T1"}:
        return ""
    return code


def lookup_country_by_ip(ip_str: str) -> str:
    """Best-effort cached IP -> ISO-3166-1 alpha-2 lookup when CF-IPCountry is absent."""
    if not is_global_ip(ip_str):
        return ""
    if os.getenv("QMART_DISABLE_REMOTE_GEOIP", "").strip() == "1":
        return ""

    now_mono = time.monotonic()
    cached = _IP_COUNTRY_CACHE.get(ip_str)
    if cached is not None and cached[0] > now_mono:
        return cached[1]

    country = ""
    try:
        req = urllib.request.Request(
            f"https://api.country.is/{ip_str}",
            headers={"User-Agent": "QmartServer/0.2", "Accept": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if isinstance(data, dict):
            country = normalize_country_code(str(data.get("country") or ""))
    except Exception:
        country = ""

    if len(_IP_COUNTRY_CACHE) >= _IP_COUNTRY_CACHE_MAX:
        _IP_COUNTRY_CACHE.clear()
    ttl = 86400.0 if country else 600.0
    _IP_COUNTRY_CACHE[ip_str] = (now_mono + ttl, country)
    return country


def resolve_country_code(request: Request, client_ip: str = "", explicit_region: str | None = None) -> str:
    """Resolve user's ISO-3166-1 alpha-2 country code from Cloudflare / IP headers."""
    headers = request.headers
    for hdr in ("cf-ipcountry", "x-country-code", "x-vercel-ip-country"):
        code = normalize_country_code(headers.get(hdr))
        if code:
            return code
    ip = client_ip or extract_client_ip(request)
    if ip:
        resolved = lookup_country_by_ip(ip)
        if resolved:
            return resolved
    return normalize_country_code(explicit_region)


def resolve_request_edition(request: Request, edition: str | None = None) -> str:
    raw = (edition or request.headers.get("x-qmart-edition") or QMART_EDITION or "qmart").strip().lower()
    if raw in ("open_core", "opencore", "open-core"):
        return "open_core"
    return "qmart"


def normalize_region_list(regions: Iterable[str] | str | None) -> list[str]:
    if regions is None:
        return []
    if isinstance(regions, str):
        raw_items = [p.strip() for p in regions.replace(";", ",").split(",")]
    else:
        raw_items = [str(p).strip() for p in regions]
    seen: list[str] = []
    for item in raw_items:
        up = item.upper()
        if not up:
            continue
        if up in _SPECIAL_REGION_TOKENS:
            if up not in seen:
                seen.append(up)
        else:
            cc = normalize_country_code(up)
            if cc and cc not in seen:
                seen.append(cc)
    return seen


def format_region_csv(regions: Iterable[str] | str | None) -> str:
    return ",".join(normalize_region_list(regions))[:255]


def is_link_available_in_country(url: str | None, regions_csv: str | None, country_code: str) -> bool:
    """Return True if an AppGallery or AppTest link is available in `country_code`.

    Rules:
    - Empty URL -> False.
    - Empty region list or GLOBAL/ALL -> available worldwide.
    - OVERSEAS -> available in any known country outside Mainland China (CN).
    - Explicit ISO country list (e.g. 'CN', 'CN,HK,TW,SG') -> available only when country_code matches.
    """
    if not (url or "").strip():
        return False
    tokens = normalize_region_list(regions_csv)
    if not tokens or "GLOBAL" in tokens or "ALL" in tokens:
        return True
    cc = normalize_country_code(country_code)
    if "OVERSEAS" in tokens:
        return bool(cc) and cc != "CN"
    return bool(cc) and cc in tokens


def evaluate_open_core_app(
    app: AppListing,
    country_code: str,
    *,
    os_family: str = "harmonyos",
) -> tuple[bool, str | None, str | None]:
    """Evaluate whether an app is loadable in Qmart Open Core for the user's detected region.

    Returns (visible, visible_appgallery_url, visible_apptest_url):
    - Commercial HarmonyOS (`os_family != 'openharmony'`): ONLY visible if at least one
      regionally valid AppGallery or AppTest URL exists for `country_code`.
    - OpenHarmony / Eclipse Oniro (`os_family == 'openharmony'`): ALSO visible if the app
      publishes a natively signed OpenHarmony/Oniro package (`is_signed == True`).
    """
    ag_ok = is_link_available_in_country(app.appgallery_url, getattr(app, "appgallery_regions_csv", ""), country_code)
    at_ok = is_link_available_in_country(app.apptest_url, getattr(app, "apptest_regions_csv", ""), country_code)
    ag_url = app.appgallery_url if ag_ok else None
    at_url = app.apptest_url if at_ok else None

    if ag_url or at_url:
        return True, ag_url, at_url

    if (os_family or "").strip().lower() in ("openharmony", "oniro"):
        has_signed = any(bool(r.is_signed) for r in (app.releases or []))
        if has_signed:
            return True, None, None

    return False, None, None


@router.get("/api/v1/region", response_model=RegionInfoOut)
def get_client_region(
    request: Request,
    edition: str | None = Query(default=None),
    region: str | None = Query(default=None, max_length=8),
) -> RegionInfoOut:
    """Resolve the caller's region from IP headers without persisting raw IP."""
    eff_edition = resolve_request_edition(request, edition)
    country_code = resolve_country_code(request, explicit_region=region)
    is_cn = country_code == "CN"
    if eff_edition == "open_core":
        return RegionInfoOut(
            edition="open_core",
            country_code=country_code or "UNKNOWN",
            service_available=True,
            mainland_china_restricted=False,
            notice="Qmart Open Core 面向全球提供合规开源应用目录服务，按当前区域匹配 AppGallery / AppTest 可用应用。",
        )
    return RegionInfoOut(
        edition="qmart",
        country_code=country_code or "UNKNOWN",
        service_available=not is_cn,
        mainland_china_restricted=is_cn,
        notice=(
            "Qmart 不向中国大陆地区用户提供服务。请改用面向全球的 Qmart Open Core 或华为官方应用市场。"
            if is_cn
            else "Qmart service is available in your region (not offered in Mainland China)."
        ),
    )

"""IP-based country resolution, edition locking, and regional AppGallery / AppTest filtering.

Open Core compliance matrix:
  1. Edition Lock (`resolve_request_edition`):
     - When `QMART_EDITION == "open_core"` (the default), client query parameters
       or headers (`?edition=qmart`, `X-Qmart-Edition: qmart`) CANNOT downgrade
       the server unless `QMART_ALLOW_EDITION_SWITCH=1` is explicitly enabled.
     - When running in `"qmart"` mode, clients may still opt UP into `"open_core"`.
  2. Proxy Trust (`extract_client_ip`, `resolve_country_code`):
     - Reverse-proxy headers (`CF-Connecting-IP`, `CF-IPCountry`, `X-Forwarded-For`,
       etc.) are trusted ONLY when `TRUST_PROXY_MODE != "none"` and the immediate peer
       is either a Unix domain socket (`request.client is None`), Starlette `testclient`,
       within explicitly configured `QMART_TRUSTED_PROXIES`, or (when `QMART_TRUSTED_PROXIES`
       is empty) loopback/RFC1918/link-local plus official Cloudflare edge ranges in
       `cloudflare` mode.
     - `extract_client_ip()` walks `X-Forwarded-For` right-to-left and returns the FIRST
       non-trusted hop (regardless of `is_global_ip`, preventing CGNAT `100.64.x.x` client
       spoofing). When `QMART_TRUSTED_PROXIES` is configured, only those CIDRs (plus
       Cloudflare edge ranges in `cloudflare` mode) are skipped as trusted hops.
     - Country headers are mode-pinned: `cloudflare` trusts ONLY `CF-IPCountry`, `vercel`
       trusts ONLY `X-Vercel-IP-Country`, and `xff` / `none` NEVER trust CDN country headers.
     - Untrusted `?region=` (`explicit_region`) is ignored (fail-closed `""`) unless
       `QMART_ALLOW_EXPLICIT_REGION=1` is explicitly enabled.
     - Remote GeoIP lookups (`api.country.is`) are disabled by default in Open
       Core (`QMART_DISABLE_REMOTE_GEOIP=1`) so visitor IPs are not sent to a
       third-party service without explicit operator opt-in.
  3. Regional Link Matching (`is_link_available_in_country`):
     - Empty URL or non-official Huawei URL -> False
     - Empty region list or `GLOBAL`/`ALL` -> True worldwide
     - Explicit ISO-3166-1 alpha-2 match (`cc in tokens`) -> True (checked BEFORE
       `OVERSEAS` so `"OVERSEAS,CN"` properly allows CN!)
     - `OVERSEAS` -> True for any resolved non-CN country (`bool(cc) and cc != "CN"`)
     - Unresolved country (`""`) on restricted links -> fail-closed (False).
  4. OS Family Visibility (`evaluate_open_core_app`):
     - Commercial HarmonyOS (`harmonyos`): visible ONLY if at least one regionally
       available official Huawei AppGallery or AppTest URL exists.
     - OpenHarmony / Eclipse Oniro (`openharmony`, `oniro`): ALSO visible if the
       app publishes at least one verified natively signed release (`is_signed=True`).
"""
from __future__ import annotations

import ipaddress
import json
import os
import threading
import time
import urllib.request
from typing import Iterable

from fastapi import APIRouter, Query, Request

from . import config as _config
from .models import AppListing
from .schemas import RegionInfoOut
from .serializers import normalize_huawei_store_url

router = APIRouter(tags=["region"])

# Thread-safe cache of resolved IP -> (expires_at_monotonic, iso_alpha2_or_empty)
_IP_COUNTRY_CACHE: dict[str, tuple[float, str]] = {}
_IP_COUNTRY_CACHE_LOCK = threading.Lock()
_IP_COUNTRY_CACHE_MAX = 4096

_SPECIAL_REGION_TOKENS = frozenset({"GLOBAL", "ALL", "OVERSEAS"})

# Official Cloudflare IPv4/IPv6 egress ranges so right-to-left X-Forwarded-For
# parsing skips Cloudflare edge hops when origin nginx sits behind Cloudflare.
_CLOUDFLARE_EDGE_NETS = tuple(
    ipaddress.ip_network(cidr)
    for cidr in (
        "173.245.48.0/20",
        "103.21.244.0/22",
        "103.22.200.0/22",
        "103.31.4.0/22",
        "141.101.64.0/18",
        "108.162.192.0/18",
        "190.93.240.0/20",
        "188.114.96.0/20",
        "197.234.240.0/22",
        "198.41.128.0/17",
        "162.158.0.0/15",
        "104.16.0.0/13",
        "104.24.0.0/14",
        "172.64.0.0/13",
        "131.0.72.0/22",
        "2400:cb00::/32",
        "2606:4700::/32",
        "2803:f800::/32",
        "2405:b500::/32",
        "2405:8100::/32",
        "2a06:98c0::/29",
        "2c0f:f248::/32",
    )
)


def _is_trusted_xff_hop(ip_str: str, mode: str) -> bool:
    """Return True if an X-Forwarded-For hop belongs to a trusted proxy/CDN tier."""
    try:
        addr = ipaddress.ip_address(ip_str)
    except ValueError:
        return True
    if _config.TRUSTED_PROXY_CIDRS:
        for cidr in _config.TRUSTED_PROXY_CIDRS:
            try:
                net = ipaddress.ip_network(cidr, strict=False)
                if addr.version == net.version and addr in net:
                    return True
            except ValueError:
                continue
    else:
        if addr.is_loopback or addr.is_private or addr.is_link_local:
            return True
    if mode == "cloudflare":
        for net in _CLOUDFLARE_EDGE_NETS:
            if addr.version == net.version and addr in net:
                return True
    return False


def normalize_ip(raw: str | None) -> str:
    """Normalize an IPv4/IPv6 address string (stripping brackets/ports and IPv4-mapped prefix)."""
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


def _is_trusted_proxy_peer(request: Request) -> bool:
    """Return True if the immediate TCP peer (or Unix domain socket) is authorized to supply proxy headers."""
    mode = (_config.TRUST_PROXY_MODE or "none").strip().lower()
    if mode == "none":
        return False

    # Unix domain socket deployments (`uvicorn --uds`) report `request.client is None`.
    if request.client is None:
        return True

    peer_raw = (request.client.host or "").strip()
    # FastAPI / Starlette TestClient uses literal host "testclient".
    if peer_raw == "testclient":
        return True

    peer_ip_str = normalize_ip(peer_raw)
    if not peer_ip_str:
        return False
    try:
        peer_addr = ipaddress.ip_address(peer_ip_str)
    except ValueError:
        return False

    # If the operator configured explicit proxy CIDRs, enforce them strictly.
    if _config.TRUSTED_PROXY_CIDRS:
        for cidr in _config.TRUSTED_PROXY_CIDRS:
            try:
                net = ipaddress.ip_network(cidr, strict=False)
                if peer_addr.version == net.version and peer_addr in net:
                    return True
            except ValueError:
                continue
        return False

    # Otherwise, trust local/private reverse-proxy hops (nginx/caddy/Docker/Cloudflared),
    # plus official Cloudflare edge egress ranges in `cloudflare` mode (direct Cloudflare-to-origin).
    if peer_addr.is_loopback or peer_addr.is_private or peer_addr.is_link_local:
        return True
    if mode == "cloudflare":
        for net in _CLOUDFLARE_EDGE_NETS:
            if peer_addr.version == net.version and peer_addr in net:
                return True
    return False


def extract_client_ip(request: Request, fallback_ip: str = "") -> str:
    """Extract the terminal IP safely, honoring proxy headers only from trusted proxy peers.

    `fallback_ip` is intentionally ignored for untrusted client payloads (retained
    only as a signature-compatible deprecated parameter).
    """
    _ = fallback_ip
    headers = request.headers
    peer_ip = normalize_ip(request.client.host if request.client else "")
    mode = (_config.TRUST_PROXY_MODE or "none").strip().lower()

    if _is_trusted_proxy_peer(request):
        if mode == "cloudflare":
            for hdr in ("cf-connecting-ip", "true-client-ip"):
                ip = normalize_ip(headers.get(hdr))
                if ip:
                    return ip

        # Walk X-Forwarded-For right-to-left and return the FIRST non-trusted hop
        # (regardless of `is_global_ip`, preventing CGNAT `100.64.x.x` client spoofing
        # while still skipping Cloudflare edge / trusted reverse-proxy hops).
        xff = (headers.get("x-forwarded-for") or "").strip()
        if xff:
            candidates = [normalize_ip(part) for part in xff.split(",")]
            candidates = [c for c in candidates if c]
            for c in reversed(candidates):
                if not _is_trusted_xff_hop(c, mode):
                    return c
            if candidates:
                return candidates[-1]

        real_ip = normalize_ip(headers.get("x-real-ip"))
        if real_ip:
            return real_ip

    return peer_ip


def normalize_country_code(raw: str | None) -> str:
    code = (raw or "").strip().upper()
    if len(code) != 2 or not code.isalpha() or not code.isascii():
        return ""
    if code in {"XX", "T1"}:
        return ""
    return code


def lookup_country_by_ip(ip_str: str) -> str:
    """Optional cached IP -> ISO-3166-1 alpha-2 lookup when proxy country header is absent.

    Disabled by default in Open Core (`QMART_DISABLE_REMOTE_GEOIP=1`) so end-user
    IPs are not forwarded to external services without explicit operator opt-in.
    """
    if not is_global_ip(ip_str):
        return ""
    env_override = os.getenv("QMART_DISABLE_REMOTE_GEOIP", "").strip().lower()
    if env_override in ("1", "true", "yes"):
        return ""
    if env_override not in ("0", "false", "no") and _config.DISABLE_REMOTE_GEOIP:
        return ""

    now_mono = time.monotonic()
    with _IP_COUNTRY_CACHE_LOCK:
        cached = _IP_COUNTRY_CACHE.get(ip_str)
        if cached is not None and cached[0] > now_mono:
            return cached[1]

    country = ""
    try:
        req = urllib.request.Request(
            f"https://api.country.is/{ip_str}",
            headers={"User-Agent": "QmartOpenCore/0.2", "Accept": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if isinstance(data, dict):
            country = normalize_country_code(str(data.get("country") or ""))
    except Exception:
        country = ""

    with _IP_COUNTRY_CACHE_LOCK:
        if len(_IP_COUNTRY_CACHE) >= _IP_COUNTRY_CACHE_MAX:
            _IP_COUNTRY_CACHE.clear()
        ttl = 86400.0 if country else 600.0
        _IP_COUNTRY_CACHE[ip_str] = (now_mono + ttl, country)
    return country


def resolve_country_code(request: Request, client_ip: str = "", explicit_region: str | None = None) -> str:
    """Resolve user's ISO-3166-1 alpha-2 country code from trusted proxy headers or IP."""
    headers = request.headers
    mode = (_config.TRUST_PROXY_MODE or "none").strip().lower()
    if _is_trusted_proxy_peer(request):
        trusted_country_headers: tuple[str, ...] = ()
        if mode == "cloudflare":
            trusted_country_headers = ("cf-ipcountry",)
        elif mode == "vercel":
            trusted_country_headers = ("x-vercel-ip-country",)
        elif mode == "xff":
            # Plain reverse proxies (nginx/Caddy) do not strip/authenticate CDN country headers.
            trusted_country_headers = ()
        for hdr in trusted_country_headers:
            code = normalize_country_code(headers.get(hdr))
            if code:
                return code

    ip = client_ip or extract_client_ip(request)
    if ip:
        resolved = lookup_country_by_ip(ip)
        if resolved:
            return resolved
    # Fail closed unless explicit `?region=` overrides are enabled for local testing.
    if _config.ALLOW_EXPLICIT_REGION and explicit_region:
        return normalize_country_code(explicit_region)
    return ""


def resolve_request_edition(request: Request, edition: str | None = None) -> str:
    """Resolve effective catalog edition (`open_core` or `qmart`).

    Security invariant: when the server runs in `QMART_EDITION=open_core`, client
    input CANNOT downgrade to `qmart` unless `ALLOW_CLIENT_EDITION_SWITCH=True`.
    """
    server_edition = (_config.QMART_EDITION or "open_core").strip().lower()
    server_is_open_core = server_edition in ("open_core", "opencore", "open-core")
    if server_is_open_core and not _config.ALLOW_CLIENT_EDITION_SWITCH:
        return "open_core"

    raw = (edition or request.headers.get("x-qmart-edition") or server_edition or "open_core").strip().lower()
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
    """Return True if an official AppGallery or AppTest link is available in `country_code`.

    Precedence:
      1. Empty or non-official Huawei URL -> False.
      2. Empty region list or GLOBAL/ALL -> available worldwide.
      3. Explicit ISO match (`cc in tokens`) -> True (evaluated BEFORE OVERSEAS so
         `OVERSEAS,CN` properly allows Mainland China as well).
      4. `OVERSEAS` -> available in any known country outside Mainland China (`CN`).
      5. Unknown country on restricted links -> fail-closed (False).
    """
    if not normalize_huawei_store_url(url, reject_placeholders=False):
        return False
    tokens = normalize_region_list(regions_csv)
    if not tokens or "GLOBAL" in tokens or "ALL" in tokens:
        return True
    cc = normalize_country_code(country_code)
    if not cc:
        return False
    if cc in tokens:
        return True
    if "OVERSEAS" in tokens:
        return cc != "CN"
    return False


def evaluate_open_core_app(
    app: AppListing,
    country_code: str,
    *,
    os_family: str = "harmonyos",
) -> tuple[bool, str | None, str | None]:
    """Evaluate whether an app is loadable in Qmart Open Core for the user's detected region.

    Returns `(visible, visible_appgallery_url, visible_apptest_url)`:
    - Commercial HarmonyOS (`os_family` not in `openharmony`/`oniro`): ONLY visible if
      at least one regionally valid official AppGallery or AppTest URL exists.
    - OpenHarmony / Eclipse Oniro (`os_family` in `openharmony`/`oniro`): ALSO visible
      if the app publishes a natively signed OpenHarmony/Oniro package (`is_signed=True`).
    """
    ag_clean = normalize_huawei_store_url(app.appgallery_url, reject_placeholders=False)
    at_clean = normalize_huawei_store_url(app.apptest_url, reject_placeholders=False)
    ag_ok = is_link_available_in_country(ag_clean, getattr(app, "appgallery_regions_csv", ""), country_code)
    at_ok = is_link_available_in_country(at_clean, getattr(app, "apptest_regions_csv", ""), country_code)
    ag_url = ag_clean if ag_ok else None
    at_url = at_clean if at_ok else None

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
    lang: str | None = Query(default=None, max_length=24),
) -> RegionInfoOut:
    """Resolve the caller's region from trusted IP headers without persisting raw IP."""
    eff_edition = resolve_request_edition(request, edition)
    country_code = resolve_country_code(request, explicit_region=region)
    is_cn = country_code == "CN"

    lang_clean = (lang or "").strip().lower()
    if not lang_clean:
        accept_lang = (request.headers.get("accept-language") or "").split(",", 1)[0].strip().lower()
        lang_clean = accept_lang
    is_zh = (not lang_clean) or lang_clean.startswith("zh")

    if eff_edition == "open_core":
        notice = (
            "Qmart Open Core 面向全球提供合规开源应用目录服务，按当前区域匹配 AppGallery / AppTest 可用应用。"
            if is_zh
            else "Qmart Open Core provides a compliant global open-source app catalog, matching Huawei AppGallery and AppTest availability to your region."
        )
        return RegionInfoOut(
            edition="open_core",
            country_code=country_code or "UNKNOWN",
            service_available=True,
            mainland_china_restricted=False,
            notice=notice,
        )

    if is_cn:
        notice = (
            "Qmart 不向中国大陆地区用户提供服务。请改用面向全球的 Qmart Open Core 或华为官方应用市场。"
            if is_zh
            else "Qmart is not offered in Mainland China. Please use the global Qmart Open Core edition or Huawei AppGallery."
        )
    else:
        notice = (
            "您当前所在区域可正常使用 Qmart 服务（中国大陆地区暂不提供该版本服务）。"
            if is_zh
            else "Qmart service is available in your region (not offered in Mainland China)."
        )
    return RegionInfoOut(
        edition="qmart",
        country_code=country_code or "UNKNOWN",
        service_available=not is_cn,
        mainland_china_restricted=is_cn,
        notice=notice,
    )

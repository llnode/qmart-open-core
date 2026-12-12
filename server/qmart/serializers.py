"""DTO serializers and official Huawei AppGallery / AppTest URL validators.

Security & Open Core invariants:
  - `normalize_huawei_store_url()` parses URLs via `urllib.parse.urlparse` and
    strictly allowlists official Huawei store hostnames (`appgallery.huawei.com`,
    `a.vmall.com`, `appmarket.huawei.com`, `developer.huawei.com`,
    `appgallery.cloud.huawei.com`, `consumer.huawei.com`). Plaintext `http://`
    on allowlisted hosts is normalized to `https://`; arbitrary external domains,
    `javascript:`, and template/placeholder URLs are rejected.
  - `to_app_detail()` forwards `strip_unsigned_releases` into `to_app_summary()`
    so commercial HarmonyOS Open Core responses never leak unsigned download
    versions in `latest_version`, while still exposing read-only freshness
    metadata (`latest_release_tag`, `latest_release_version`) so client-side
    crowdsourced GitHub release probes do not spam `/update-hint`.
"""
from __future__ import annotations

import html as _html
import json
import re
from urllib.parse import urlparse, urlunparse

from .config import DEVICE_TYPES, VIDEO_DEVICE_TYPES
from .hap_parser import describe_permission
from .i18n_apps import localize_app_fields, localize_release_notes
from .models import AppListing
from .schemas import AppDetailOut, AppMediaOut, AppReleaseOut, AppSummaryOut, PermissionItemOut

_URL_RE = re.compile(r"(?:https?://|store://)[^\s\)\"'\>\]\}`，。；！？、]+", re.I)
_BARE_HUAWEI_URL_RE = re.compile(
    r"(?<![A-Za-z0-9./@-])(?:appgallery\.huawei\.com|a\.vmall\.com|developer\.huawei\.com|appmarket\.huawei\.com|appgallery\.cloud\.huawei\.com|consumer\.huawei\.com)/[^\s\)\"'\>\]\}`，。；！？、]+",
    re.I,
)

# Exact official Huawei AppGallery / AppTest hostnames accepted by Open Core.
OFFICIAL_HUAWEI_STORE_HOSTS: frozenset[str] = frozenset(
    {
        "appgallery.huawei.com",
        "a.vmall.com",
        "appmarket.huawei.com",
        "developer.huawei.com",
        "appgallery.cloud.huawei.com",
        "consumer.huawei.com",
    }
)

_FENCED_CODE_RE = re.compile(r"```[\s\S]*?```|~~~[\s\S]*?~~~")
_UNSAFE_INLINE_SCHEME_RE = re.compile(r"\b(?:javascript|vbscript|data):[^\s<>]+", re.I)
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")
_APPGALLERY_CID_PATH_RE = re.compile(r"/app/c\d+", re.I)
_APPGALLERY_CID_FRAG_RE = re.compile(r"(?:^|/)app/c\d+", re.I)
_NON_STORE_PORTAL_SEGMENTS = ("/forum/", "/blog/", "/news/", "/community/", "/support/", "/doc/", "/docs/")
_REQUIRED_STORE_PORTAL_MARKERS = ("/app/", "/appgallery", "/apptest", "/invite-test", "/agc/", "/link/")
_PLACEHOLDER_URL_MARKERS = (
    "id=com.example.",
    "id=org.example.",
    "id=your.",
    "id=your_",
    "example.app",
    "...",
    "<",
    ">",
)


def _is_placeholder_store_url(url: str) -> bool:
    """Return True if `url` looks like a documentation/template placeholder."""
    low = url.lower()
    return any(marker in low for marker in _PLACEHOLDER_URL_MARKERS)


def _has_valid_huawei_portal_path(host: str, path: str, fragment: str) -> bool:
    """Require a store/app/apptest path on general Huawei portals (`developer`/`consumer`)."""
    if host not in ("developer.huawei.com", "consumer.huawei.com"):
        return True
    p = (path or "").strip().lower()
    frag = (fragment or "").strip().lower()
    if not p or p == "/":
        return False
    p_with_slash = p if p.endswith("/") else f"{p}/"
    if any(seg in p_with_slash for seg in _NON_STORE_PORTAL_SEGMENTS):
        return False
    if any(marker in p for marker in _REQUIRED_STORE_PORTAL_MARKERS):
        return True
    if _APPGALLERY_CID_FRAG_RE.search(frag) or "/app/" in frag:
        return True
    return False


def normalize_huawei_store_url(
    raw: str | None,
    *,
    reject_placeholders: bool = True,
) -> str | None:
    """Validate and normalize an official Huawei AppGallery / AppTest URL.

    Rejects non-Huawei domains, ASCII control characters, angle brackets, embedded
    userinfo (`@`), non-standard ports, non-store portal paths, invalid schemes, and
    (by default) documentation placeholder URLs.
    """
    if not raw:
        return None
    if _CONTROL_CHARS_RE.search(raw):
        return None
    text = _html.unescape(raw.strip())
    if not text or _CONTROL_CHARS_RE.search(text) or "<" in text or ">" in text:
        return None
    if text.lower().startswith(("javascript:", "vbscript:", "data:")):
        return None

    candidate: str | None = None
    m = _URL_RE.search(text)
    if m:
        candidate = m.group(0).rstrip("*.,;)>]}，。；！？、")
    else:
        m_bare = _BARE_HUAWEI_URL_RE.search(text)
        if m_bare:
            candidate = "https://" + m_bare.group(0).rstrip("*.,;)>]}，。；！？、")

    if not candidate or _CONTROL_CHARS_RE.search(candidate) or "<" in candidate or ">" in candidate:
        return None

    try:
        parsed = urlparse(candidate)
        port = parsed.port
    except ValueError:
        return None

    scheme = (parsed.scheme or "").lower()
    host = (parsed.hostname or "").lower()

    # Reject any embedded userinfo / `@` in netloc (`https://@appgallery.huawei.com/...`).
    if "@" in (parsed.netloc or "") or parsed.username is not None or parsed.password is not None:
        return None

    if scheme == "store":
        # Restrict Huawei native store:// deep links strictly to appgallery.huawei.com (no custom port).
        if host != "appgallery.huawei.com" or port is not None:
            return None
        normalized = urlunparse(parsed._replace(scheme="store", netloc=host))[:500]
    elif scheme in ("https", "http"):
        if host not in OFFICIAL_HUAWEI_STORE_HOSTS:
            return None
        if port not in (None, 80, 443):
            return None
        if not _has_valid_huawei_portal_path(host, parsed.path, parsed.fragment):
            return None
        # Upgrade official Huawei links to HTTPS and strip redundant :80/:443 ports from netloc.
        normalized = urlunparse(parsed._replace(scheme="https", netloc=host))[:500]
    else:
        return None

    if reject_placeholders and _is_placeholder_store_url(normalized):
        return None
    return normalized


def extract_huawei_store_links(text: str | None) -> tuple[str | None, str | None]:
    """Extract verified Huawei AppGallery detail URL and AppTest invite URL from README/body text."""
    if not text:
        return None, None
    # Strip fenced markdown code blocks (``` and ~~~) and unsafe inline script/data URIs so
    # examples or injected `javascript:` payloads are never scraped as live store channels.
    scrubbed = _FENCED_CODE_RE.sub("", text)
    scrubbed = _UNSAFE_INLINE_SCHEME_RE.sub("", scrubbed)
    appgallery_url: str | None = None
    apptest_url: str | None = None
    for match in _URL_RE.findall(scrubbed):
        cleaned = normalize_huawei_store_url(match, reject_placeholders=True)
        if not cleaned:
            continue
        parsed = urlparse(cleaned)
        host = (parsed.hostname or "").lower()
        if host != "appgallery.huawei.com":
            continue
        path_low = (parsed.path or "").lower()
        query_low = (parsed.query or "").lower()
        frag_low = (parsed.fragment or "").lower()
        if ("/apptest/" in path_low or "/link/invite-test" in path_low) and apptest_url is None:
            apptest_url = cleaned
        elif appgallery_url is None and (
            ("/app/detail" in path_low and "id=" in query_low)
            or _APPGALLERY_CID_PATH_RE.search(path_low)
            or _APPGALLERY_CID_FRAG_RE.search(frag_low)
        ):
            appgallery_url = cleaned
    return appgallery_url, apptest_url


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return slug or "app"


def split_devices(csv_text: str) -> list[str]:
    return [d.strip() for d in csv_text.split(",") if d.strip()]


def parse_permissions_json(raw: str | None) -> list[PermissionItemOut]:
    if not raw:
        return []
    try:
        items = json.loads(raw)
        if not isinstance(items, list):
            return []
        return [PermissionItemOut(name=str(p), label=describe_permission(str(p))) for p in items if p]
    except Exception:
        return []


def is_developer_owned_app(app: AppListing) -> bool:
    """True when the app is claimed by a developer or directly submitted by a developer account."""
    if app.is_claimed:
        return True
    if not app.is_curated and app.developer is not None and app.developer.role == "developer":
        return True
    return False


def resolve_developer_name(app: AppListing) -> str:
    """Return claimed/direct developer display_name, explicit override, or GitHub owner for OSS apps.

    Note: GitHub Actions OIDC claims verify repository ownership (`is_claimed=True`)
    without necessarily binding a Qmart `User` (`claimed_by_user_id is None`). In
    that case we keep using `developer_name_override` or the GitHub owner instead
    of displaying the curator/admin account name.
    """
    if app.is_claimed and app.developer and (
        app.claimed_by_user_id is not None
        or (not app.is_curated and app.developer.role == "developer")
    ):
        return app.developer.display_name or app.developer.username
    if not app.is_curated and app.developer and app.developer.role == "developer":
        return app.developer.display_name or app.developer.username
    if app.developer_name_override and app.developer_name_override.strip():
        return app.developer_name_override.strip()
    if app.github_repo and "/" in app.github_repo:
        owner = app.github_repo.split("/", 1)[0].strip()
        if owner:
            return owner
    return app.developer.display_name if app.developer else "Developer"


def split_regions(csv_text: str | None) -> list[str]:
    if not csv_text:
        return []
    return [p.strip().upper() for p in csv_text.split(",") if p.strip()]


def to_app_summary(
    app: AppListing,
    *,
    appgallery_url_override: str | None = None,
    apptest_url_override: str | None = None,
    use_url_overrides: bool = False,
    strip_unsigned_releases: bool = False,
    lang: str | None = None,
) -> AppSummaryOut:
    """Serialize an `AppListing` ORM model into a catalog summary DTO."""
    rel_pool = [r for r in app.releases if (r.is_signed or not strip_unsigned_releases)]
    latest_version = (
        rel_pool[0].version_name
        if rel_pool
        else (app.releases[0].version_name if (app.releases and not strip_unsigned_releases) else None)
    )
    owner_display_name = (
        (app.developer.display_name or app.developer.username)
        if app.developer is not None
        else None
    )
    owner_role = app.developer.role if app.developer is not None else None
    loc_subtitle, _ = localize_app_fields(app, lang)
    return AppSummaryOut(
        id=app.id,
        slug=app.slug,
        bundle_name=app.bundle_name,
        name=app.name,
        subtitle=loc_subtitle,
        category=app.category,
        icon_url=app.icon_url,
        hero_cover_url=app.hero_cover_url,
        hero_cover_source=app.hero_cover_source or "none",
        theme_color=app.theme_color,
        appgallery_url=appgallery_url_override if use_url_overrides else app.appgallery_url,
        apptest_url=apptest_url_override if use_url_overrides else app.apptest_url,
        appgallery_regions=split_regions(getattr(app, "appgallery_regions_csv", "")),
        apptest_regions=split_regions(getattr(app, "apptest_regions_csv", "")),
        source_type=app.source_type,
        github_repo=app.github_repo,
        release_tag_prefix=app.release_tag_prefix,
        supported_devices=split_devices(app.supported_devices_csv),
        min_api_version=app.min_api_version,
        auto_publish_github=app.auto_publish_github,
        is_curated=app.is_curated,
        is_claimed=app.is_claimed,
        claimed_at=app.claimed_at,
        killer_score=app.killer_score,
        is_killer_app=app.is_killer_app,
        github_stars=app.github_stars,
        github_forks=app.github_forks,
        community_rating=round(float(app.community_rating or 0.0), 1),
        user_rating_avg=round(float(app.user_rating_avg or 0.0), 1),
        user_rating_count=int(app.user_rating_count or 0),
        composite_rating=round(float(app.composite_rating or 0.0), 1),
        status=app.status,
        review_note=app.review_note,
        is_featured=app.is_featured,
        featured_rank=app.featured_rank,
        download_count=app.download_count,
        developer_id=app.developer_id,
        developer_name=resolve_developer_name(app),
        developer_name_override=app.developer_name_override,
        owner_display_name=owner_display_name,
        owner_role=owner_role,
        latest_version=latest_version,
        published_at=app.published_at,
        updated_at=app.updated_at,
    )


def to_app_detail(
    app: AppListing,
    *,
    featured_cover_url: str | None = None,
    is_recommended: bool = False,
    appgallery_url_override: str | None = None,
    apptest_url_override: str | None = None,
    use_url_overrides: bool = False,
    strip_unsigned_releases: bool = False,
    lang: str | None = None,
) -> AppDetailOut:
    """Serialize an `AppListing` into a full detail DTO respecting Open Core stripping rules."""
    summary = to_app_summary(
        app,
        appgallery_url_override=appgallery_url_override,
        apptest_url_override=apptest_url_override,
        use_url_overrides=use_url_overrides,
        strip_unsigned_releases=strip_unsigned_releases,
        lang=lang,
    )
    screenshots: dict[str, list[AppMediaOut]] = {d: [] for d in DEVICE_TYPES}
    videos: dict[str, list[AppMediaOut]] = {d: [] for d in VIDEO_DEVICE_TYPES}

    for item in app.media_items:
        out = AppMediaOut.model_validate(item)
        if item.media_kind == "image" and item.device_type in screenshots:
            screenshots[item.device_type].append(out)
        elif item.media_kind == "video" and item.device_type in videos:
            videos[item.device_type].append(out)

    rel_rows = [r for r in app.releases if (r.is_signed or not strip_unsigned_releases)]
    serialized_releases: list[AppReleaseOut] = []
    for r in rel_rows:
        ro = AppReleaseOut.model_validate(r)
        if lang:
            ro = ro.model_copy(update={"release_notes": localize_release_notes(r, lang)})
        serialized_releases.append(ro)
    # Expose non-downloadable release tag/version metadata so Web & Native crowdsourced
    # release freshness probes can recognize already-indexed tags even when unsigned
    # binary assets are stripped in Open Core commercial HarmonyOS mode.
    top_rel = app.releases[0] if app.releases else None
    _, loc_description = localize_app_fields(app, lang)
    return AppDetailOut(
        **summary.model_dump(),
        description=loc_description,
        include_prerelease=app.include_prerelease,
        is_recommended=is_recommended,
        featured_cover_url=featured_cover_url,
        latest_release_tag=top_rel.tag_name if top_rel else None,
        latest_release_version=top_rel.version_name if top_rel else None,
        permissions=parse_permissions_json(app.permissions_json),
        releases=serialized_releases,
        screenshots=screenshots,
        videos=videos,
    )

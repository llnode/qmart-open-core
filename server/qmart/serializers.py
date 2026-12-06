from __future__ import annotations

import html as _html
import json
import re

from .config import DEVICE_TYPES, VIDEO_DEVICE_TYPES
from .hap_parser import describe_permission
from .models import AppListing
from .schemas import AppDetailOut, AppMediaOut, AppReleaseOut, AppSummaryOut, PermissionItemOut

_URL_RE = re.compile(r"(?:https?://|store://)[^\s\)\"'\>\]\}`，。；！？、]+", re.I)
_BARE_HUAWEI_URL_RE = re.compile(
    r"(?:appgallery\.huawei\.com|a\.vmall\.com|developer\.huawei\.com|appmarket\.huawei\.com)/[^\s\)\"'\>\]\}`，。；！？、]+",
    re.I,
)


def normalize_huawei_store_url(raw: str | None) -> str | None:
    if not raw:
        return None
    text = _html.unescape(raw.strip())
    if not text:
        return None
    m = _URL_RE.search(text)
    if m:
        u = m.group(0).rstrip("*.,;)>]}，。；！？、")
        return u[:500]
    m_bare = _BARE_HUAWEI_URL_RE.search(text)
    if m_bare:
        u = "https://" + m_bare.group(0).rstrip("*.,;)>]}，。；！？、")
        return u[:500]
    return None


_FENCED_CODE_RE = re.compile(r"```.*?```", re.S)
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
    low = url.lower()
    return any(marker in low for marker in _PLACEHOLDER_URL_MARKERS)


def extract_huawei_store_links(text: str | None) -> tuple[str | None, str | None]:
    """Extract verified Huawei AppGallery detail URL and AppTest invite URL from app text."""
    if not text:
        return None, None
    # Ignore example/template URLs inside fenced markdown code blocks
    scrubbed = _FENCED_CODE_RE.sub("", text)
    appgallery_url: str | None = None
    apptest_url: str | None = None
    for match in _URL_RE.findall(scrubbed):
        cleaned = normalize_huawei_store_url(match)
        if not cleaned or _is_placeholder_store_url(cleaned):
            continue
        low = cleaned.lower()
        if "appgallery.huawei.com" not in low:
            continue
        if ("/apptest/" in low or "/link/invite-test" in low) and apptest_url is None:
            apptest_url = cleaned
        elif "/app/detail" in low and "id=" in low and appgallery_url is None:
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
    """Return claimed/direct developer display_name, explicit override, or GitHub username for OSS apps."""
    if app.is_claimed and app.developer:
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
) -> AppSummaryOut:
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
    return AppSummaryOut(
        id=app.id,
        slug=app.slug,
        bundle_name=app.bundle_name,
        name=app.name,
        subtitle=app.subtitle,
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
) -> AppDetailOut:
    summary = to_app_summary(
        app,
        appgallery_url_override=appgallery_url_override,
        apptest_url_override=apptest_url_override,
        use_url_overrides=use_url_overrides,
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
    return AppDetailOut(
        **summary.model_dump(),
        description=app.description,
        include_prerelease=app.include_prerelease,
        is_recommended=is_recommended,
        featured_cover_url=featured_cover_url,
        permissions=parse_permissions_json(app.permissions_json),
        releases=[AppReleaseOut.model_validate(r) for r in rel_rows],
        screenshots=screenshots,
        videos=videos,
    )

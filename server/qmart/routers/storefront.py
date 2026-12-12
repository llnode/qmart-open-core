"""Storefront discovery feeds, category hubs, related apps, and admin banner CRUD.

Security & Open Core invariants:
  - Banner leak prevention (`A2-06`, `A5-03`): public storefront endpoints never emit
    banners whose linked `AppListing` is missing, unpublished/taken down, incompatible
    with the requested `device`, or unavailable in the caller's region under Open Core.
  - Single-pass Open Core evaluation (`A2-22`): `get_apps_home` and `get_category_hub`
    load and regionally evaluate eligible published apps ONCE per request instead of
    running four redundant full-table eager queries.
  - Bounded moderated banner uploads (`A2-15`, `A2-24`): cover uploads stream with a
    hard 5 MB ceiling, run `moderate_image_bytes()`, validate category & target `app_id`,
    and safely clean up replaced/deleted local cover files strictly inside
    `STORAGE_DIR/banners/<banner_id>/`.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session, selectinload

from ..audit import record_staff_audit
from ..auth import require_staff
from ..config import STORAGE_DIR, SUPPORTED_CATEGORIES
from ..content_safety import moderate_image_bytes, record_moderation_event
from ..database import get_db
from ..i18n_apps import localize_banner_fields, resolve_request_lang
from ..media_validator import MediaValidationError, parse_image_bytes
from ..models import AppListing, ExploreCard, StoreBanner, User, utcnow
from ..region import evaluate_open_core_app, resolve_country_code, resolve_request_edition
from ..schemas import (
    AppRelatedResponse,
    AppsHomeResponse,
    AppSummaryOut,
    CategoryCountItem,
    CategoryHubResponse,
    StoreBannerCreateRequest,
    StoreBannerOut,
    StoreBannerUpdateRequest,
)
from ..serializers import is_developer_owned_app, resolve_developer_name, split_devices, to_app_summary
from .explore import _parse_app_ids, _serialize_card, is_explore_card_eligible_for_open_core

router = APIRouter(tags=["storefront"])

MIME_TO_EXT = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
}

BANNER_COVER_MAX_BYTES = 5 * 1024 * 1024

CATEGORY_ACCENTS: dict[str, str] = {
    "效率工具": "#0A59F7",
    "影音娱乐": "#7C3AED",
    "社交通讯": "#0284C7",
    "阅读资讯": "#059669",
    "开发调试": "#1E293B",
    "系统增强": "#2563EB",
    "生活服务": "#EA580C",
    "游戏": "#DC2626",
}


def _dt_sort_ts(dt: datetime | None) -> float:
    """Normalize optional aware/naive UTC datetimes into a comparable monotonic float."""
    if dt is None:
        return float("-inf")
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc).timestamp()
    return dt.timestamp()


def _escape_like_pattern(raw: str) -> str:
    return raw.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


async def _read_upload_bounded(file: UploadFile, max_bytes: int, error_detail: str) -> bytes:
    buf = bytearray()
    chunk_size = min(256 * 1024, max(4096, max_bytes))
    while True:
        chunk = await file.read(chunk_size)
        if not chunk:
            break
        if len(buf) + len(chunk) > max_bytes:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error_detail)
        buf.extend(chunk)
    return bytes(buf)


def _remove_banner_cover_file(cover_url: str | None, banner_id: int) -> None:
    """Safely remove a stored banner cover strictly inside STORAGE_DIR/banners/<banner_id>/."""
    if not cover_url or not cover_url.startswith("/media/banners/"):
        return
    rel = cover_url.removeprefix("/media/").lstrip("/")
    if not rel or ".." in rel:
        return
    storage_root = STORAGE_DIR.resolve()
    banner_dir = (storage_root / "banners" / str(int(banner_id))).resolve()
    target = (storage_root / rel).resolve()
    try:
        rel_inside = target.relative_to(banner_dir)
    except ValueError:
        return
    if rel_inside.parts and target.is_file():
        target.unlink(missing_ok=True)


def _summary_for_storefront(
    app: AppListing,
    *,
    is_open_core: bool = False,
    user_country: str = "",
    os_family: str = "harmonyos",
    allow_unpublished: bool = False,
    lang: str | None = None,
) -> AppSummaryOut | None:
    if not allow_unpublished and app.status != "published":
        return None
    if not is_open_core:
        return to_app_summary(app, lang=lang)
    visible, ag_url, at_url = evaluate_open_core_app(app, user_country, os_family=os_family)
    if not visible:
        return None
    strip_unsigned = os_family.strip().lower() not in ("openharmony", "oniro")
    return to_app_summary(
        app,
        appgallery_url_override=ag_url,
        apptest_url_override=at_url,
        use_url_overrides=True,
        strip_unsigned_releases=strip_unsigned,
        lang=lang,
    )


def _filter_apps_for_storefront(
    apps: list[AppListing],
    *,
    is_open_core: bool,
    user_country: str,
    os_family: str,
    limit: int | None = None,
    lang: str | None = None,
) -> tuple[list[AppListing], list[AppSummaryOut]]:
    filtered_models: list[AppListing] = []
    summaries: list[AppSummaryOut] = []
    for a in apps:
        s = _summary_for_storefront(a, is_open_core=is_open_core, user_country=user_country, os_family=os_family, lang=lang)
        if s is not None:
            filtered_models.append(a)
            summaries.append(s)
            if limit and len(summaries) >= limit:
                break
    return filtered_models, summaries


def _serialize_banner(
    banner: StoreBanner,
    *,
    is_open_core: bool = False,
    user_country: str = "",
    os_family: str = "harmonyos",
    dev_filter: str | None = None,
    allow_unpublished: bool = False,
    lang: str | None = None,
) -> StoreBannerOut | None:
    app_out: AppSummaryOut | None = None
    if banner.app_id is not None:
        # Public banner MUST NOT leak draft, rejected, unpublished, taken-down, or
        # device-incompatible linked apps (A2-06, A5-03).
        if not allow_unpublished:
            if banner.app is None or banner.app.status != "published":
                return None
            if dev_filter and dev_filter not in split_devices(banner.app.supported_devices_csv):
                return None
        if banner.app is not None:
            app_out = _summary_for_storefront(
                banner.app,
                is_open_core=is_open_core,
                user_country=user_country,
                os_family=os_family,
                allow_unpublished=allow_unpublished,
                lang=lang,
            )
        if not allow_unpublished and app_out is None:
            return None
    elif is_open_core and not allow_unpublished:
        return None
    cover = banner.cover_url
    if not cover and banner.app:
        imgs = [m for m in banner.app.media_items if m.media_kind == "image"]
        cover = imgs[0].url if imgs else banner.app.icon_url
    eyebrow, title, subtitle = (
        localize_banner_fields(banner, lang)
        if (lang and not allow_unpublished)
        else (banner.eyebrow, banner.title, banner.subtitle)
    )
    return StoreBannerOut(
        id=banner.id,
        scope=banner.scope,
        category=banner.category,
        eyebrow=eyebrow,
        title=title,
        subtitle=subtitle,
        cover_url=cover,
        accent_color=banner.accent_color,
        app_id=banner.app_id,
        app=app_out,
        sort_order=banner.sort_order,
        is_published=banner.is_published,
        created_at=banner.created_at,
        updated_at=banner.updated_at,
    )


def _auto_banners_from_apps(
    apps: list[AppListing],
    scope: str,
    category: str | None = None,
    limit: int = 4,
    *,
    is_open_core: bool = False,
    user_country: str = "",
    os_family: str = "harmonyos",
    lang: str | None = None,
) -> list[StoreBannerOut]:
    now = datetime.now(timezone.utc)
    palette = ["#0A59F7", "#1D4ED8", "#0F766E", "#6D28D9", "#C2410C"]
    out: list[StoreBannerOut] = []
    for idx, app in enumerate(apps[:limit]):
        summary = _summary_for_storefront(
            app,
            is_open_core=is_open_core,
            user_country=user_country,
            os_family=os_family,
            lang=lang,
        )
        if summary is None:
            continue
        imgs = [m for m in app.media_items if m.media_kind == "image"]
        cover = imgs[0].url if imgs else app.icon_url
        out.append(
            StoreBannerOut(
                id=-(idx + 1),
                scope=scope,
                category=category,
                eyebrow="重磅精选" if scope == "apps_top" else f"{category or app.category} · 重磅推荐",
                title=app.name,
                subtitle=summary.subtitle or f"{app.category} · 原生鸿蒙精选推荐",
                cover_url=cover,
                accent_color=CATEGORY_ACCENTS.get(category or app.category, palette[idx % len(palette)]),
                app_id=app.id,
                app=summary,
                sort_order=(idx + 1) * 10,
                is_published=True,
                created_at=now,
                updated_at=now,
            )
        )
    return out


def _base_published_query(device: str | None = None):
    stmt = (
        select(AppListing)
        .options(
            selectinload(AppListing.developer),
            selectinload(AppListing.releases),
            selectinload(AppListing.media_items),
        )
        .where(AppListing.status == "published")
    )
    if device:
        stmt = stmt.where(AppListing.supported_devices_csv.ilike(f"%{device}%"))
    return stmt


@router.get("/api/v1/store/apps-home", response_model=AppsHomeResponse)
def get_apps_home(
    request: Request,
    device: str = Query(default="", pattern="^(|all|phone|tablet|pc_2in1)$"),
    edition: str | None = Query(default=None, max_length=24),
    region: str | None = Query(default=None, max_length=8),
    os_family: str = Query(default="harmonyos", pattern="^(harmonyos|openharmony|oniro)$"),
    lang: str | None = Query(default=None, max_length=24),
    db: Session = Depends(get_db),
) -> AppsHomeResponse:
    dev_filter = None if device in ("", "all") else device
    is_open_core = resolve_request_edition(request, edition) == "open_core"
    user_country = resolve_country_code(request, explicit_region=region) if is_open_core else ""
    loc = resolve_request_lang(request, lang)

    # 1. Admin-configured multi-hero banners (apps_top)
    db_banners = db.scalars(
        select(StoreBanner)
        .options(
            selectinload(StoreBanner.app).selectinload(AppListing.developer),
            selectinload(StoreBanner.app).selectinload(AppListing.releases),
            selectinload(StoreBanner.app).selectinload(AppListing.media_items),
        )
        .where(StoreBanner.scope == "apps_top")
        .where(StoreBanner.is_published.is_(True))
        .order_by(asc(StoreBanner.sort_order), desc(StoreBanner.id))
    ).all()

    if is_open_core:
        # Single-pass load & regional eligibility evaluation (eliminates 4x redundant eager queries).
        all_pub = list(db.scalars(_base_published_query(dev_filter)).all())
        eligible_pairs: list[tuple[AppListing, AppSummaryOut]] = []
        raw_counts: dict[str, int] = {}
        for a in all_pub:
            summary = _summary_for_storefront(
                a,
                is_open_core=True,
                user_country=user_country,
                os_family=os_family,
                lang=loc,
            )
            if summary is not None:
                eligible_pairs.append((a, summary))
                raw_counts[a.category] = raw_counts.get(a.category, 0) + 1

        worth_sorted = sorted(
            eligible_pairs,
            key=lambda p: (
                not bool(p[0].is_featured),
                int(p[0].featured_rank or 100),
                -int(p[0].killer_score or 0),
                -float(p[0].composite_rating or 0.0),
                -int(p[0].github_stars or 0),
                -p[0].id,
            ),
        )[:15]
        worth_models = [p[0] for p in worth_sorted]
        worth_summaries = [p[1] for p in worth_sorted]

        fresh_sorted = sorted(
            eligible_pairs,
            key=lambda p: (_dt_sort_ts(p[0].published_at), p[0].id),
            reverse=True,
        )[:15]
        fresh_summaries = [p[1] for p in fresh_sorted]

        popular_sorted = sorted(
            eligible_pairs,
            key=lambda p: (
                int(p[0].download_count or 0),
                int(p[0].github_stars or 0),
                float(p[0].composite_rating or 0.0),
                int(p[0].killer_score or 0),
                p[0].id,
            ),
            reverse=True,
        )[:15]
        popular_summaries = [p[1] for p in popular_sorted]
    else:
        # 2. Worth trying
        worth_stmt = (
            _base_published_query(dev_filter)
            .order_by(
                desc(AppListing.is_featured),
                AppListing.featured_rank.asc(),
                desc(AppListing.killer_score),
                desc(AppListing.composite_rating),
                desc(AppListing.github_stars),
            )
            .limit(15)
        )
        worth_models, worth_summaries = _filter_apps_for_storefront(
            list(db.scalars(worth_stmt).all()),
            is_open_core=False,
            user_country="",
            os_family=os_family,
            limit=15,
            lang=loc,
        )

        # 3. Fresh apps
        fresh_stmt = (
            _base_published_query(dev_filter)
            .order_by(desc(AppListing.published_at), desc(AppListing.id))
            .limit(15)
        )
        _, fresh_summaries = _filter_apps_for_storefront(
            list(db.scalars(fresh_stmt).all()),
            is_open_core=False,
            user_country="",
            os_family=os_family,
            limit=15,
            lang=loc,
        )

        # 4. Popular apps
        popular_stmt = (
            _base_published_query(dev_filter)
            .order_by(
                desc(AppListing.download_count),
                desc(AppListing.github_stars),
                desc(AppListing.composite_rating),
                desc(AppListing.killer_score),
            )
            .limit(15)
        )
        _, popular_summaries = _filter_apps_for_storefront(
            list(db.scalars(popular_stmt).all()),
            is_open_core=False,
            user_country="",
            os_family=os_family,
            limit=15,
            lang=loc,
        )

        cat_stmt = (
            select(AppListing.category, func.count(AppListing.id))
            .where(AppListing.status == "published")
            .group_by(AppListing.category)
        )
        if dev_filter:
            cat_stmt = cat_stmt.where(AppListing.supported_devices_csv.ilike(f"%{dev_filter}%"))
        raw_counts = dict(db.execute(cat_stmt).all())

    serialized_banners = [
        sb
        for b in db_banners
        if (
            sb := _serialize_banner(
                b,
                is_open_core=is_open_core,
                user_country=user_country,
                os_family=os_family,
                dev_filter=dev_filter,
                lang=loc,
            )
        )
        is not None
    ]
    hero_banners = (
        serialized_banners
        if serialized_banners
        else _auto_banners_from_apps(
            worth_models,
            "apps_top",
            limit=5,
            is_open_core=is_open_core,
            user_country=user_country,
            os_family=os_family,
            lang=loc,
        )
    )

    categories = [CategoryCountItem(name=c, count=int(raw_counts.get(c, 0))) for c in SUPPORTED_CATEGORIES]

    return AppsHomeResponse(
        device=device or "all",
        hero_banners=hero_banners,
        worth_trying=worth_summaries,
        fresh_apps=fresh_summaries,
        popular_apps=popular_summaries,
        categories=categories,
    )


@router.get("/api/v1/store/categories/{category}", response_model=CategoryHubResponse)
def get_category_hub(
    category: str,
    request: Request,
    device: str = Query(default="", pattern="^(|all|phone|tablet|pc_2in1)$"),
    edition: str | None = Query(default=None, max_length=24),
    region: str | None = Query(default=None, max_length=8),
    os_family: str = Query(default="harmonyos", pattern="^(harmonyos|openharmony|oniro)$"),
    lang: str | None = Query(default=None, max_length=24),
    db: Session = Depends(get_db),
) -> CategoryHubResponse:
    cat = category.strip()
    dev_filter = None if device in ("", "all") else device
    is_open_core = resolve_request_edition(request, edition) == "open_core"
    user_country = resolve_country_code(request, explicit_region=region) if is_open_core else ""
    loc = resolve_request_lang(request, lang)

    db_banners = db.scalars(
        select(StoreBanner)
        .options(
            selectinload(StoreBanner.app).selectinload(AppListing.developer),
            selectinload(StoreBanner.app).selectinload(AppListing.releases),
            selectinload(StoreBanner.app).selectinload(AppListing.media_items),
        )
        .where(StoreBanner.scope == "category_top")
        .where(StoreBanner.category == cat)
        .where(StoreBanner.is_published.is_(True))
        .order_by(asc(StoreBanner.sort_order), desc(StoreBanner.id))
    ).all()

    if is_open_core:
        # Single-pass load & regional eligibility evaluation for the category hub.
        all_cat = list(db.scalars(_base_published_query(dev_filter).where(AppListing.category == cat)).all())
        eligible_pairs: list[tuple[AppListing, AppSummaryOut]] = []
        for a in all_cat:
            summary = _summary_for_storefront(
                a,
                is_open_core=True,
                user_country=user_country,
                os_family=os_family,
                lang=loc,
            )
            if summary is not None:
                eligible_pairs.append((a, summary))
        total_count = len(eligible_pairs)

        fresh_sorted = sorted(
            eligible_pairs,
            key=lambda p: (_dt_sort_ts(p[0].published_at), p[0].id),
            reverse=True,
        )[:15]
        fresh_models = [p[0] for p in fresh_sorted]
        fresh_summaries = [p[1] for p in fresh_sorted]

        downloads_sorted = sorted(
            eligible_pairs,
            key=lambda p: (
                int(p[0].download_count or 0),
                int(p[0].github_stars or 0),
                int(p[0].killer_score or 0),
                p[0].id,
            ),
            reverse=True,
        )[:15]
        downloads_models = [p[0] for p in downloads_sorted]
        downloads_summaries = [p[1] for p in downloads_sorted]

        rated_sorted = sorted(
            eligible_pairs,
            key=lambda p: (
                float(p[0].composite_rating or 0.0),
                int(p[0].user_rating_count or 0),
                int(p[0].github_stars or 0),
                p[0].id,
            ),
            reverse=True,
        )[:15]
        rated_models = [p[0] for p in rated_sorted]
        rated_summaries = [p[1] for p in rated_sorted]
    else:
        fresh_stmt = (
            _base_published_query(dev_filter)
            .where(AppListing.category == cat)
            .order_by(desc(AppListing.published_at), desc(AppListing.id))
            .limit(15)
        )
        downloads_stmt = (
            _base_published_query(dev_filter)
            .where(AppListing.category == cat)
            .order_by(desc(AppListing.download_count), desc(AppListing.github_stars), desc(AppListing.killer_score))
            .limit(15)
        )
        rated_stmt = (
            _base_published_query(dev_filter)
            .where(AppListing.category == cat)
            .order_by(desc(AppListing.composite_rating), desc(AppListing.user_rating_count), desc(AppListing.github_stars))
            .limit(15)
        )

        fresh_models, fresh_summaries = _filter_apps_for_storefront(
            list(db.scalars(fresh_stmt).all()), is_open_core=False, user_country="", os_family=os_family, limit=15, lang=loc
        )
        downloads_models, downloads_summaries = _filter_apps_for_storefront(
            list(db.scalars(downloads_stmt).all()), is_open_core=False, user_country="", os_family=os_family, limit=15, lang=loc
        )
        rated_models, rated_summaries = _filter_apps_for_storefront(
            list(db.scalars(rated_stmt).all()), is_open_core=False, user_country="", os_family=os_family, limit=15, lang=loc
        )

        total_stmt = (
            select(func.count(AppListing.id))
            .where(AppListing.status == "published")
            .where(AppListing.category == cat)
        )
        if dev_filter:
            total_stmt = total_stmt.where(AppListing.supported_devices_csv.ilike(f"%{dev_filter}%"))
        total_count = int(db.scalar(total_stmt) or 0)

    serialized_banners = [
        sb
        for b in db_banners
        if (
            sb := _serialize_banner(
                b,
                is_open_core=is_open_core,
                user_country=user_country,
                os_family=os_family,
                dev_filter=dev_filter,
                lang=loc,
            )
        )
        is not None
    ]
    hero_banners = (
        serialized_banners
        if serialized_banners
        else _auto_banners_from_apps(
            rated_models or downloads_models or fresh_models,
            "category_top",
            category=cat,
            limit=4,
            is_open_core=is_open_core,
            user_country=user_country,
            os_family=os_family,
            lang=loc,
        )
    )

    return CategoryHubResponse(
        category=cat,
        device=device or "all",
        total_count=total_count,
        hero_banners=hero_banners,
        fresh_apps=fresh_summaries,
        top_downloads=downloads_summaries,
        top_rated=rated_summaries,
    )


@router.get("/api/v1/store/categories/{category}/ranking", response_model=list[AppSummaryOut])
def get_category_ranking(
    category: str,
    request: Request,
    by: str = Query(default="downloads", pattern="^(downloads|rating|latest)$"),
    device: str = Query(default="", pattern="^(|all|phone|tablet|pc_2in1)$"),
    limit: int = Query(default=100, ge=1, le=500),
    edition: str | None = Query(default=None, max_length=24),
    region: str | None = Query(default=None, max_length=8),
    os_family: str = Query(default="harmonyos", pattern="^(harmonyos|openharmony|oniro)$"),
    lang: str | None = Query(default=None, max_length=24),
    db: Session = Depends(get_db),
) -> list[AppSummaryOut]:
    cat = category.strip()
    dev_filter = None if device in ("", "all") else device
    is_open_core = resolve_request_edition(request, edition) == "open_core"
    user_country = resolve_country_code(request, explicit_region=region) if is_open_core else ""
    loc = resolve_request_lang(request, lang)
    stmt = (
        select(AppListing)
        .options(selectinload(AppListing.developer), selectinload(AppListing.releases))
        .where(AppListing.status == "published")
    )
    if cat and cat != "全部":
        stmt = stmt.where(AppListing.category == cat)
    if dev_filter:
        stmt = stmt.where(AppListing.supported_devices_csv.ilike(f"%{dev_filter}%"))

    if by == "rating":
        stmt = stmt.order_by(
            desc(AppListing.composite_rating),
            desc(AppListing.user_rating_count),
            desc(AppListing.github_stars),
            desc(AppListing.id),
        )
    elif by == "latest":
        stmt = stmt.order_by(desc(AppListing.published_at), desc(AppListing.id))
    else:
        stmt = stmt.order_by(
            desc(AppListing.download_count),
            desc(AppListing.github_stars),
            desc(AppListing.composite_rating),
            desc(AppListing.id),
        )

    if not is_open_core:
        stmt = stmt.limit(limit)
    rows = list(db.scalars(stmt).all())
    _, summaries = _filter_apps_for_storefront(
        rows,
        is_open_core=is_open_core,
        user_country=user_country,
        os_family=os_family,
        limit=limit,
        lang=loc,
    )
    return summaries


@router.get("/api/v1/apps/{slug_or_id}/related", response_model=AppRelatedResponse)
def get_app_related(
    slug_or_id: str,
    request: Request,
    device: str = Query(default="phone", pattern="^(|all|phone|tablet|pc_2in1)$"),
    lang: str | None = Query(default=None, max_length=24),
    edition: str | None = Query(default=None, max_length=24),
    region: str | None = Query(default=None, max_length=8),
    os_family: str = Query(default="harmonyos", pattern="^(harmonyos|openharmony|oniro)$"),
    db: Session = Depends(get_db),
) -> AppRelatedResponse:
    dev_filter = None if device in ("", "all") else device
    card_device = "phone" if device in ("", "all") else device
    is_open_core = resolve_request_edition(request, edition) == "open_core"
    user_country = resolve_country_code(request, explicit_region=region) if is_open_core else ""
    loc = resolve_request_lang(request, lang)
    stmt = (
        select(AppListing)
        .options(selectinload(AppListing.developer), selectinload(AppListing.releases), selectinload(AppListing.media_items))
        .where(AppListing.status == "published")
    )
    if slug_or_id.isdigit():
        stmt = stmt.where(AppListing.id == int(slug_or_id))
    else:
        stmt = stmt.where(AppListing.slug == slug_or_id)
    app = db.scalar(stmt)
    if app is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="未找到已发布的应用")
    if is_open_core and not evaluate_open_core_app(app, user_country, os_family=os_family)[0]:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="该应用在当前区域暂无可用的 AppGallery / AppTest 渠道",
        )

    dev_name = resolve_developer_name(app)

    # 1. Related Explore collections containing this app_id (respecting target_devices_csv and lang)
    all_cards = db.scalars(
        select(ExploreCard).where(ExploreCard.is_published.is_(True)).order_by(asc(ExploreCard.sort_order))
    ).all()
    matching_cards = [
        c
        for c in all_cards
        if app.id in _parse_app_ids(c.app_ids_json)
        and (dev_filter is None or dev_filter in split_devices(c.target_devices_csv))
    ]
    related_collections = []
    if matching_cards:
        needed_ids: set[int] = set()
        for c in matching_cards:
            needed_ids.update(_parse_app_ids(c.app_ids_json))
        ref_apps = db.scalars(
            select(AppListing)
            .options(selectinload(AppListing.developer), selectinload(AppListing.releases), selectinload(AppListing.media_items))
            .where(AppListing.id.in_(needed_ids or {-1}))
            .where(AppListing.status == "published")
        ).all()
        if is_open_core:
            ref_apps = [a for a in ref_apps if evaluate_open_core_app(a, user_country, os_family=os_family)[0]]
        apps_by_id = {a.id: a for a in ref_apps}
        if is_open_core:
            matching_cards = [c for c in matching_cards if is_explore_card_eligible_for_open_core(c, apps_by_id)]
        related_collections = [
            _serialize_card(
                c,
                apps_by_id,
                card_device,
                lang=loc,
                is_open_core=is_open_core,
                user_country=user_country,
                os_family=os_family,
                include_story_html=False,
            )
            for c in matching_cards[:4]
        ]

    # 2. More apps by the same GitHub owner / claimed developer / unclaimed direct developer
    more_by_dev: list[AppListing] = []
    if app.github_repo and "/" in app.github_repo:
        owner = app.github_repo.split("/", 1)[0].strip()
        escaped_owner = _escape_like_pattern(owner)
        more_stmt = (
            select(AppListing)
            .options(selectinload(AppListing.developer), selectinload(AppListing.releases))
            .where(AppListing.status == "published")
            .where(AppListing.id != app.id)
            .where(AppListing.github_repo.ilike(f"{escaped_owner}/%", escape="\\"))
            .order_by(desc(AppListing.composite_rating), desc(AppListing.github_stars))
        )
        # Skip pre-filter SQL LIMIT in Open Core mode so regional filtering does not truncate eligible apps.
        if not is_open_core:
            more_stmt = more_stmt.limit(12)
        more_by_dev = list(db.scalars(more_stmt).all())
    elif is_developer_owned_app(app):
        more_stmt = (
            select(AppListing)
            .options(selectinload(AppListing.developer), selectinload(AppListing.releases))
            .where(AppListing.status == "published")
            .where(AppListing.id != app.id)
            .where(
                or_(
                    AppListing.developer_id == app.developer_id,
                    AppListing.claimed_by_user_id == app.developer_id,
                )
            )
            .order_by(desc(AppListing.composite_rating), desc(AppListing.download_count))
        )
        if not is_open_core:
            more_stmt = more_stmt.limit(12)
        more_by_dev = list(db.scalars(more_stmt).all())

    # 3. Similar apps in same category ("试试更多 App")
    similar_stmt = (
        select(AppListing)
        .options(selectinload(AppListing.developer), selectinload(AppListing.releases))
        .where(AppListing.status == "published")
        .where(AppListing.category == app.category)
        .where(AppListing.id != app.id)
        .order_by(desc(AppListing.composite_rating), desc(AppListing.github_stars), desc(AppListing.download_count))
    )
    if not is_open_core:
        similar_stmt = similar_stmt.limit(12)
    similar_rows = list(db.scalars(similar_stmt).all())

    _, more_summaries = _filter_apps_for_storefront(more_by_dev, is_open_core=is_open_core, user_country=user_country, os_family=os_family, limit=12, lang=loc)
    _, similar_summaries = _filter_apps_for_storefront(similar_rows, is_open_core=is_open_core, user_country=user_country, os_family=os_family, limit=12, lang=loc)

    return AppRelatedResponse(
        app_id=app.id,
        developer_name=dev_name,
        related_collections=related_collections,
        more_by_developer=more_summaries,
        similar_apps=similar_summaries,
    )


# ===== Admin Store Banners CRUD (Apps Top Hero + Per-Category Top Hero) =====


def _load_banner(db: Session, banner_id: int) -> StoreBanner:
    banner = db.scalar(
        select(StoreBanner)
        .options(
            selectinload(StoreBanner.app).selectinload(AppListing.developer),
            selectinload(StoreBanner.app).selectinload(AppListing.releases),
            selectinload(StoreBanner.app).selectinload(AppListing.media_items),
        )
        .where(StoreBanner.id == banner_id)
    )
    if banner is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="横幅推荐位不存在")
    return banner


@router.get("/api/v1/admin/banners", response_model=list[StoreBannerOut])
def admin_list_banners(
    scope: str | None = Query(default=None, pattern="^(apps_top|category_top)$"),
    category: str | None = Query(default=None, max_length=64),
    _: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> list[StoreBannerOut]:
    stmt = (
        select(StoreBanner)
        .options(
            selectinload(StoreBanner.app).selectinload(AppListing.developer),
            selectinload(StoreBanner.app).selectinload(AppListing.releases),
            selectinload(StoreBanner.app).selectinload(AppListing.media_items),
        )
        .order_by(asc(StoreBanner.scope), asc(StoreBanner.sort_order), desc(StoreBanner.id))
    )
    if scope:
        stmt = stmt.where(StoreBanner.scope == scope)
    if category:
        stmt = stmt.where(StoreBanner.category == category)
    return [
        out
        for b in db.scalars(stmt).all()
        if (out := _serialize_banner(b, allow_unpublished=True)) is not None
    ]


@router.post("/api/v1/admin/banners", response_model=StoreBannerOut, status_code=status.HTTP_201_CREATED)
def admin_create_banner(
    payload: StoreBannerCreateRequest,
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> StoreBannerOut:
    cat = (payload.category or "").strip() or None
    if payload.scope == "category_top" and cat not in SUPPORTED_CATEGORIES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="分类横幅必须指定有效的应用分类")
    if payload.app_id is not None and db.get(AppListing, payload.app_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="关联的应用不存在")
    banner = StoreBanner(
        scope=payload.scope,
        category=cat if payload.scope == "category_top" else None,
        eyebrow=payload.eyebrow.strip() or ("重磅精选" if payload.scope == "apps_top" else f"{cat} · 重磅推荐"),
        title=payload.title.strip(),
        subtitle=payload.subtitle.strip(),
        cover_url=payload.cover_url.strip() if payload.cover_url else None,
        accent_color=payload.accent_color.strip() or "#0A59F7",
        app_id=payload.app_id,
        sort_order=payload.sort_order,
        is_published=payload.is_published,
    )
    db.add(banner)
    db.flush()
    record_staff_audit(
        db,
        staff_user,
        action="banner_create",
        target_type="banner",
        target_id=banner.id,
        summary=f"新建横幅「{banner.title}」({banner.scope})",
    )
    db.commit()
    out = _serialize_banner(_load_banner(db, banner.id), allow_unpublished=True)
    assert out is not None
    return out


@router.patch("/api/v1/admin/banners/{banner_id}", response_model=StoreBannerOut)
def admin_update_banner(
    banner_id: int,
    payload: StoreBannerUpdateRequest,
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> StoreBannerOut:
    banner = _load_banner(db, banner_id)
    old_cover_url = banner.cover_url
    data = payload.model_dump(exclude_unset=True)
    if "app_id" in data and data["app_id"] is not None:
        if db.get(AppListing, data["app_id"]) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="关联的应用不存在")
    for f in ("scope", "category", "eyebrow", "title", "subtitle", "cover_url", "accent_color", "app_id", "sort_order", "is_published"):
        if f in data:
            v = data[f]
            if isinstance(v, str):
                v = v.strip()
                if f in ("category", "cover_url") and not v:
                    v = None
            setattr(banner, f, v)
    if banner.scope == "apps_top":
        banner.category = None
    elif banner.scope == "category_top" and banner.category not in SUPPORTED_CATEGORIES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="分类横幅必须指定有效的应用分类")
    banner.updated_at = utcnow()
    record_staff_audit(
        db,
        staff_user,
        action="banner_update",
        target_type="banner",
        target_id=banner.id,
        summary=f"更新横幅「{banner.title}」",
    )
    db.commit()
    if old_cover_url and old_cover_url != banner.cover_url:
        _remove_banner_cover_file(old_cover_url, banner.id)
    out = _serialize_banner(_load_banner(db, banner.id), allow_unpublished=True)
    assert out is not None
    return out


@router.post("/api/v1/admin/banners/{banner_id}/cover", response_model=StoreBannerOut)
async def admin_upload_banner_cover(
    banner_id: int,
    file: UploadFile = File(...),
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> StoreBannerOut:
    banner = _load_banner(db, banner_id)
    raw = await _read_upload_bounded(file, BANNER_COVER_MAX_BYTES, "封面图不能超过 5 MB")
    try:
        info = parse_image_bytes(raw)
    except MediaValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    img_safety = moderate_image_bytes(raw, filename=file.filename or "banner_cover.jpg", is_icon=False)
    if not img_safety.allowed:
        record_moderation_event(
            db,
            app_id=banner.app_id,
            app_slug=banner.app.slug if banner.app else f"banner-{banner.id}",
            app_name=banner.title,
            github_repo=banner.app.github_repo if banner.app else None,
            verdict=img_safety,
            trigger_source="banner_cover_upload",
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"横幅封面图未通过图片安全审核：{img_safety.reason}",
        )
    ext = MIME_TO_EXT[info.mime_type]
    rel_path = Path("banners") / str(banner.id) / f"{uuid.uuid4().hex}{ext}"
    abs_path = STORAGE_DIR / rel_path
    abs_path.parent.mkdir(parents=True, exist_ok=True)
    abs_path.write_bytes(raw)
    old_cover_url = banner.cover_url
    banner.cover_url = f"/media/{rel_path.as_posix()}"
    banner.updated_at = utcnow()
    record_staff_audit(
        db,
        staff_user,
        action="banner_cover_upload",
        target_type="banner",
        target_id=banner.id,
        summary=f"上传横幅「{banner.title}」封面图",
    )
    db.commit()
    if old_cover_url and old_cover_url != banner.cover_url:
        _remove_banner_cover_file(old_cover_url, banner.id)
    out = _serialize_banner(_load_banner(db, banner.id), allow_unpublished=True)
    assert out is not None
    return out


@router.delete("/api/v1/admin/banners/{banner_id}", status_code=status.HTTP_204_NO_CONTENT)
def admin_delete_banner(
    banner_id: int,
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> None:
    banner = db.get(StoreBanner, banner_id)
    if banner is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="横幅推荐位不存在")
    title = banner.title
    old_cover_url = banner.cover_url
    db.delete(banner)
    record_staff_audit(
        db,
        staff_user,
        action="banner_delete",
        target_type="banner",
        target_id=banner_id,
        summary=f"删除横幅「{title}」",
    )
    db.commit()
    _remove_banner_cover_file(old_cover_url, banner_id)

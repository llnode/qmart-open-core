"""Public catalog listing, search, bundle manifest, detail, update checks, and downloads.

Open Core compliance & security invariants:
  - Every SQL `ILIKE` query escapes `%`, `_`, and `\\` so user search queries or device
    filters (`pc_2in1`) cannot inject wildcard patterns.
  - Two-stage precision search evaluates Open Core regional visibility BEFORE deciding
    whether Stage-2 description fallback is needed, preventing hidden apps from masking
    valid regional matches.
  - `check_app_update_now` and `report_app_update_hint` enforce Open Core regional
    visibility BEFORE issuing any upstream GitHub check, and `check_app_update_now`
    downgrades unauthenticated `force=True` requests to `force=False` to protect GitHub
    rate-limit quotas and cooldowns.
  - `record_download` uses atomic SQL `UPDATE ... SET download_count = download_count + 1`
    to prevent lost updates under concurrent downloads.
"""
from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import desc, or_, select, update
from sqlalchemy.orm import Session, selectinload

from ..auth import get_optional_current_user
from ..config import MEDIA_SPEC, SUPPORTED_CATEGORIES
from ..database import get_db
from ..i18n_apps import resolve_request_lang
from ..models import AppListing, ExploreCard, StoreBanner, User
from ..region import evaluate_open_core_app, resolve_country_code, resolve_request_edition
from ..schemas import (
    AppCheckUpdateResponse,
    AppDetailOut,
    AppReleaseOut,
    AppSummaryOut,
    AppUpdateHintRequest,
)
from ..serializers import to_app_detail, to_app_summary
from ..update_checker import check_single_app_update, validate_observed_tag

router = APIRouter(prefix="/api/v1", tags=["store"])


def _escape_like(value: str) -> str:
    """Escape SQL LIKE wildcard characters (`\\`, `%`, `_`) for literal substring matching."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@router.get("/config/media-spec")
def get_media_spec() -> dict[str, Any]:
    return {
        "categories": SUPPORTED_CATEGORIES,
        "media_spec": MEDIA_SPEC,
    }


def _search_relevance_key(app: AppListing, q_low: str) -> tuple[int, int, int, float, int]:
    """Deterministic relevance sort key: exact name/slug > prefix > substring > subtitle > bundle/repo > description."""
    name_low = (app.name or "").strip().lower()
    slug_low = (app.slug or "").strip().lower()
    sub_low = (app.subtitle or "").strip().lower()
    bundle_low = (app.bundle_name or "").strip().lower()
    repo_low = (app.github_repo or "").strip().lower()

    if name_low == q_low or slug_low == q_low:
        tier = 0
    elif name_low.startswith(q_low) or slug_low.startswith(q_low):
        tier = 1
    elif q_low in name_low or q_low in slug_low:
        tier = 2
    elif q_low in sub_low:
        tier = 3
    elif q_low in bundle_low or q_low in repo_low:
        tier = 4
    else:
        tier = 5

    return (
        tier,
        len(name_low) if tier <= 2 else 999,
        -(app.download_count or 0),
        -(app.composite_rating or 0.0),
        0 if app.is_featured else 1,
    )


def _summary_for_request(
    app: AppListing,
    *,
    is_open_core: bool,
    user_country: str,
    os_family: str,
    lang: str | None = None,
) -> AppSummaryOut | None:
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


def _ensure_open_core_visible(
    app: AppListing,
    *,
    is_open_core: bool,
    user_country: str,
    os_family: str,
) -> tuple[str | None, str | None]:
    """Verify an app is visible in the caller's Open Core region/OS family or raise HTTP 404."""
    if not is_open_core:
        return app.appgallery_url, app.apptest_url
    visible, ag_url, at_url = evaluate_open_core_app(app, user_country, os_family=os_family)
    if not visible:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="该应用在您当前所在区域暂无可用的 AppGallery / AppTest 官方渠道",
        )
    return ag_url, at_url


def _detail_for_request(
    app: AppListing,
    *,
    is_open_core: bool,
    user_country: str,
    os_family: str,
    featured_cover_url: str | None = None,
    is_recommended: bool = False,
    lang: str | None = None,
) -> AppDetailOut:
    if not is_open_core:
        return to_app_detail(app, featured_cover_url=featured_cover_url, is_recommended=is_recommended, lang=lang)
    ag_url, at_url = _ensure_open_core_visible(
        app,
        is_open_core=True,
        user_country=user_country,
        os_family=os_family,
    )
    strip_unsigned = os_family.strip().lower() not in ("openharmony", "oniro")
    return to_app_detail(
        app,
        featured_cover_url=featured_cover_url,
        is_recommended=is_recommended,
        appgallery_url_override=ag_url,
        apptest_url_override=at_url,
        use_url_overrides=True,
        strip_unsigned_releases=strip_unsigned,
        lang=lang,
    )


@router.get("/apps", response_model=list[AppSummaryOut])
def list_published_apps(
    request: Request,
    q: str | None = Query(default=None, max_length=120),
    category: str | None = Query(default=None, max_length=64),
    device: str | None = Query(default=None, pattern="^(|all|phone|tablet|pc_2in1)$"),
    featured: bool | None = Query(default=None),
    sort: str = Query(default="featured", pattern="^(featured|latest|downloads|rating)$"),
    limit: int | None = Query(default=None, ge=1, le=2000),
    edition: str | None = Query(default=None, max_length=24),
    region: str | None = Query(default=None, max_length=8),
    os_family: str = Query(default="harmonyos", pattern="^(harmonyos|openharmony|oniro)$"),
    lang: str | None = Query(default=None, max_length=24),
    db: Session = Depends(get_db),
) -> list[AppSummaryOut]:
    is_open_core = resolve_request_edition(request, edition) == "open_core"
    user_country = resolve_country_code(request, explicit_region=region) if is_open_core else ""
    loc = resolve_request_lang(request, lang)

    base_stmt = (
        select(AppListing)
        .options(selectinload(AppListing.developer), selectinload(AppListing.releases))
        .where(AppListing.status == "published")
    )
    if category:
        base_stmt = base_stmt.where(AppListing.category == category)
    if device and device != "all":
        dev_pattern = f"%{_escape_like(device)}%"
        base_stmt = base_stmt.where(AppListing.supported_devices_csv.ilike(dev_pattern, escape="\\"))
    if featured is not None:
        base_stmt = base_stmt.where(AppListing.is_featured == featured)

    q_clean = q.strip() if q else ""
    if q_clean:
        pattern = f"%{_escape_like(q_clean)}%"
        q_low = q_clean.lower()

        # Stage 1: high-precision match against structured identity fields.
        primary_stmt = base_stmt.where(
            or_(
                AppListing.name.ilike(pattern, escape="\\"),
                AppListing.subtitle.ilike(pattern, escape="\\"),
                AppListing.slug.ilike(pattern, escape="\\"),
                AppListing.bundle_name.ilike(pattern, escape="\\"),
                AppListing.github_repo.ilike(pattern, escape="\\"),
            )
        )
        primary_apps = list(db.scalars(primary_stmt).all())
        primary_apps.sort(key=lambda a: _search_relevance_key(a, q_low))

        results: list[AppSummaryOut] = []
        for a in primary_apps:
            item = _summary_for_request(a, is_open_core=is_open_core, user_country=user_country, os_family=os_family, lang=loc)
            if item is not None:
                results.append(item)
                if limit and len(results) >= limit:
                    break

        # Stage 2 fallback: run whenever no visible Stage-1 results remain (including when
        # Stage-1 only matched apps filtered out by Open Core regional rules).
        if not results:
            fallback_stmt = base_stmt.where(AppListing.description.ilike(pattern, escape="\\"))
            fallback_apps = list(db.scalars(fallback_stmt).all())
            fallback_apps.sort(key=lambda a: _search_relevance_key(a, q_low))
            for a in fallback_apps:
                item = _summary_for_request(a, is_open_core=is_open_core, user_country=user_country, os_family=os_family, lang=loc)
                if item is not None:
                    results.append(item)
                    if limit and len(results) >= limit:
                        break
        return results

    stmt = base_stmt
    if sort == "downloads":
        stmt = stmt.order_by(desc(AppListing.download_count), desc(AppListing.github_stars), desc(AppListing.published_at))
    elif sort == "rating":
        stmt = stmt.order_by(desc(AppListing.composite_rating), desc(AppListing.user_rating_count), desc(AppListing.github_stars))
    elif sort == "latest":
        stmt = stmt.order_by(desc(AppListing.published_at), desc(AppListing.id))
    else:
        stmt = stmt.order_by(
            desc(AppListing.is_featured),
            AppListing.featured_rank.asc(),
            desc(AppListing.composite_rating),
            desc(AppListing.published_at),
        )

    if limit and not is_open_core:
        stmt = stmt.limit(limit)

    apps = db.scalars(stmt).all()
    results = []
    for a in apps:
        item = _summary_for_request(a, is_open_core=is_open_core, user_country=user_country, os_family=os_family, lang=loc)
        if item is not None:
            results.append(item)
            if limit and len(results) >= limit:
                break
    return results


@router.get("/apps/bundle-manifest")
def get_published_bundle_manifest(
    request: Request,
    edition: str | None = Query(default=None, max_length=24),
    region: str | None = Query(default=None, max_length=8),
    os_family: str = Query(default="harmonyos", pattern="^(harmonyos|openharmony|oniro)$"),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    """Ultra-compact published app manifest for low-power crowdsourced release-freshness probes.

    Open Core note: only apps passing `evaluate_open_core_app()` for the caller's region/OS are
    returned. Entries carry read-only version metadata (`latest_version`, `github_repo`,
    `release_tag_prefix`) and intentionally omit all `asset_url` download links so native clients
    can compare against GitHub `releases.atom` without exposing commercial sideload binaries.
    """
    is_open_core = resolve_request_edition(request, edition) == "open_core"
    user_country = resolve_country_code(request, explicit_region=region) if is_open_core else ""

    stmt = (
        select(AppListing)
        .options(selectinload(AppListing.releases))
        .where(AppListing.status == "published")
        .order_by(desc(AppListing.is_featured), AppListing.featured_rank.asc(), desc(AppListing.download_count))
    )
    apps = db.scalars(stmt).all()
    out: list[dict[str, Any]] = []
    for a in apps:
        bn = (a.bundle_name or "").strip()
        if not bn:
            continue
        if is_open_core:
            visible, _, _ = evaluate_open_core_app(a, user_country, os_family=os_family)
            if not visible:
                continue
        latest_ver = ""
        if a.releases:
            latest_ver = (a.releases[0].version_name or "").strip()
        out.append(
            {
                "slug": a.slug,
                "bundle_name": bn,
                "github_repo": (a.github_repo or "").strip() or None,
                "release_tag_prefix": (a.release_tag_prefix or "").strip() or None,
                "latest_version": latest_ver or None,
            }
        )
    return out


def _resolve_published_app(db: Session, slug_or_id: str) -> AppListing:
    stmt = (
        select(AppListing)
        .options(
            selectinload(AppListing.developer),
            selectinload(AppListing.releases),
            selectinload(AppListing.media_items),
        )
        .where(AppListing.status == "published")
    )
    if slug_or_id.isdigit():
        stmt = stmt.where(AppListing.id == int(slug_or_id))
    else:
        stmt = stmt.where(AppListing.slug == slug_or_id)
    app = db.scalar(stmt)
    if app is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="未找到已发布的应用")
    return app


def _resolve_featured_cover(db: Session, app: AppListing) -> tuple[bool, str | None]:
    """Determine `(is_recommended, featured_cover_url)` for an App Detail header.

    Auto-generated covers (`hero_cover_source == "generated"`) are visual backdrops only and
    must NOT inflate `is_recommended=True` unless the app has a custom cover, is explicitly
    featured, or is linked by a published `StoreBanner` or `ExploreCard`.
    """
    if app.hero_cover_url and app.hero_cover_source == "custom":
        return True, app.hero_cover_url

    banner = db.scalar(
        select(StoreBanner)
        .where(StoreBanner.app_id == app.id)
        .where(StoreBanner.is_published.is_(True))
        .order_by(StoreBanner.sort_order.asc(), desc(StoreBanner.id))
    )
    if banner is not None:
        if banner.cover_url and "/icon/" not in banner.cover_url:
            return True, banner.cover_url
        if app.hero_cover_url:
            return True, app.hero_cover_url

    cards = db.scalars(
        select(ExploreCard)
        .where(ExploreCard.is_published.is_(True))
        .order_by(ExploreCard.sort_order.asc(), desc(ExploreCard.id))
    ).all()
    id_token = f"{app.id}"
    for card in cards:
        raw_ids = (card.app_ids_json or "").strip()
        if id_token not in raw_ids:
            continue
        try:
            parsed = [int(x) for x in json.loads(raw_ids or "[]") if str(x).isdigit()]
        except Exception:
            continue
        if app.id in parsed:
            if card.cover_url and "/icon/" not in card.cover_url:
                return True, card.cover_url
            if app.hero_cover_url:
                return True, app.hero_cover_url
            return True, None

    if app.is_featured:
        if app.hero_cover_url:
            return True, app.hero_cover_url
        imgs = [m for m in app.media_items if m.media_kind == "image"]
        if imgs:
            landscape = [m for m in imgs if m.width > m.height]
            return True, (landscape[0].url if landscape else imgs[0].url)
        return True, app.icon_url

    return False, None


@router.get("/apps/{slug_or_id}", response_model=AppDetailOut)
def get_published_app(
    slug_or_id: str,
    request: Request,
    edition: str | None = Query(default=None, max_length=24),
    region: str | None = Query(default=None, max_length=8),
    os_family: str = Query(default="harmonyos", pattern="^(harmonyos|openharmony|oniro)$"),
    lang: str | None = Query(default=None, max_length=24),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    is_open_core = resolve_request_edition(request, edition) == "open_core"
    user_country = resolve_country_code(request, explicit_region=region) if is_open_core else ""
    loc = resolve_request_lang(request, lang)
    app = _resolve_published_app(db, slug_or_id)
    _ensure_open_core_visible(app, is_open_core=is_open_core, user_country=user_country, os_family=os_family)
    is_rec, cover = _resolve_featured_cover(db, app)
    return _detail_for_request(
        app,
        is_open_core=is_open_core,
        user_country=user_country,
        os_family=os_family,
        featured_cover_url=cover,
        is_recommended=is_rec,
        lang=loc,
    )


@router.post("/apps/{slug_or_id}/check-update", response_model=AppCheckUpdateResponse)
def check_app_update_now(
    slug_or_id: str,
    request: Request,
    force: bool = Query(default=False),
    edition: str | None = Query(default=None, max_length=24),
    region: str | None = Query(default=None, max_length=8),
    os_family: str = Query(default="harmonyos", pattern="^(harmonyos|openharmony|oniro)$"),
    lang: str | None = Query(default=None, max_length=24),
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> AppCheckUpdateResponse:
    """Single-app live refresh check triggered when pulling-to-refresh an App Detail page."""
    is_open_core = resolve_request_edition(request, edition) == "open_core"
    user_country = resolve_country_code(request, explicit_region=region) if is_open_core else ""
    loc = resolve_request_lang(request, lang)
    app = _resolve_published_app(db, slug_or_id)
    # Enforce regional visibility BEFORE triggering any upstream GitHub network call.
    _ensure_open_core_visible(app, is_open_core=is_open_core, user_country=user_country, os_family=os_family)

    # Prevent unauthenticated callers from bypassing cooldowns / ETags via `?force=true`.
    can_force = bool(
        current_user is not None
        and (current_user.role in {"admin", "volunteer"} or app.developer_id == current_user.id)
    )
    effective_force = bool(force and can_force)

    res = check_single_app_update(db, app, force=effective_force)
    if res.get("reason") == "auto_takedown_safety":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="该应用因最新上游内容触发防投毒安全规则，已自动下架",
        )
    refreshed = _resolve_published_app(db, str(app.id))
    is_rec, cover = _resolve_featured_cover(db, refreshed)
    return AppCheckUpdateResponse(
        checked=bool(res["checked"]),
        updated=bool(res["updated"]),
        reason=str(res["reason"]),
        latest_version=str(res["latest_version"] or ""),
        latest_version_code=int(res["latest_version_code"] or 0),
        new_releases_count=int(res["new_releases_count"] or 0),
        notified_count=int(res["notified_count"] or 0),
        app=_detail_for_request(
            refreshed,
            is_open_core=is_open_core,
            user_country=user_country,
            os_family=os_family,
            featured_cover_url=cover,
            is_recommended=is_rec,
            lang=loc,
        ),
    )


@router.post("/apps/{slug_or_id}/update-hint", response_model=AppCheckUpdateResponse)
def report_app_update_hint(
    slug_or_id: str,
    payload: AppUpdateHintRequest,
    request: Request,
    edition: str | None = Query(default=None, max_length=24),
    region: str | None = Query(default=None, max_length=8),
    os_family: str = Query(default="harmonyos", pattern="^(harmonyos|openharmony|oniro)$"),
    lang: str | None = Query(default=None, max_length=24),
    db: Session = Depends(get_db),
) -> AppCheckUpdateResponse:
    """Crowdsourced update hint reported by clients after observing a newer GitHub tag via their own IP."""
    is_open_core = resolve_request_edition(request, edition) == "open_core"
    user_country = resolve_country_code(request, explicit_region=region) if is_open_core else ""
    loc = resolve_request_lang(request, lang)
    try:
        observed_tag = validate_observed_tag(payload.observed_tag)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    app = _resolve_published_app(db, slug_or_id)
    # Enforce regional visibility BEFORE probing GitHub on behalf of the hint.
    _ensure_open_core_visible(app, is_open_core=is_open_core, user_country=user_country, os_family=os_family)

    res = check_single_app_update(db, app, force=False, hint_tag=observed_tag)
    if res.get("reason") == "auto_takedown_safety":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="该应用因最新上游内容触发防投毒安全规则，已自动下架",
        )
    refreshed = _resolve_published_app(db, str(app.id))
    is_rec, cover = _resolve_featured_cover(db, refreshed)
    return AppCheckUpdateResponse(
        checked=bool(res["checked"]),
        updated=bool(res["updated"]),
        reason=str(res["reason"]),
        latest_version=str(res["latest_version"] or ""),
        latest_version_code=int(res["latest_version_code"] or 0),
        new_releases_count=int(res["new_releases_count"] or 0),
        notified_count=int(res["notified_count"] or 0),
        app=_detail_for_request(
            refreshed,
            is_open_core=is_open_core,
            user_country=user_country,
            os_family=os_family,
            featured_cover_url=cover,
            is_recommended=is_rec,
            lang=loc,
        ),
    )


@router.post("/apps/{slug_or_id}/download", response_model=AppReleaseOut)
def record_download(
    slug_or_id: str,
    request: Request,
    edition: str | None = Query(default=None, max_length=24),
    os_family: str = Query(default="harmonyos", pattern="^(harmonyos|openharmony|oniro)$"),
    db: Session = Depends(get_db),
) -> AppReleaseOut:
    is_open_core = resolve_request_edition(request, edition) == "open_core"
    app = _resolve_published_app(db, slug_or_id)
    if is_open_core and os_family.strip().lower() not in ("openharmony", "oniro"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Qmart Open Core 商用鸿蒙版不支持侧载包下载，请通过华为 AppGallery / AppTest 获取",
        )
    if not app.releases:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="该应用暂无可下载版本")

    if is_open_core:
        selected_rel = next((r for r in app.releases if bool(r.is_signed)), None)
        if selected_rel is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="该应用暂无已签名的 OpenHarmony / Oniro 原生发布包",
            )
    else:
        selected_rel = app.releases[0]

    # Atomic SQL increment avoids lost counts under concurrent download requests.
    db.execute(
        update(AppListing)
        .where(AppListing.id == app.id)
        .values(download_count=AppListing.download_count + 1)
    )
    db.commit()
    return AppReleaseOut.model_validate(selected_rel)

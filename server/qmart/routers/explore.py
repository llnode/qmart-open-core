"""Explore discovery feed, HTML5 editorial stories, and admin curation endpoints.

Security & Open Core invariants:
  - Draft & disabled card isolation (`A2-14`): unpublished curated cards and
    disabled algorithmic slots (`ExploreAlgoCardConfig.is_enabled == False`) always
    return HTTP 404 on `/story` and `/story.html`, never falling back to raw algo
    cards or client-supplied `slugs`.
  - Strict CSP on `/story.html` (`A2-04`): served with `default-src 'none'`,
    `base-uri 'none'`, `form-action 'none'`, and `X-Content-Type-Options: nosniff`.
  - Regional URL filtering (`A2-10`): passes regionally evaluated `(ag_url, at_url)`
    maps and `strip_unsigned_releases` to `build_explore_story_html()` so restricted
    links and unsigned sideload metadata never leak in Open Core stories.
  - Bounded moderated cover uploads (`A2-15`): streaming 5 MB ceiling + image safety
    moderation + scoped cleanup under `STORAGE_DIR/explore/<card_id>/`.
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import HTMLResponse
from sqlalchemy import asc, desc, select
from sqlalchemy.orm import Session, selectinload

from ..audit import record_staff_audit
from ..auth import require_staff
from ..config import STORAGE_DIR, SUPPORTED_CATEGORIES
from ..content_safety import moderate_image_bytes, record_moderation_event
from ..database import get_db
from ..explore_engine import ALGO_DEFAULT_SORT_ORDERS, build_algorithmic_explore_cards
from ..i18n_apps import localize_explore_card_i18n, resolve_request_lang
from ..i18n_explore import localize_curated_card_fields, localize_eyebrow, normalize_lang, ui_t
from ..media_validator import MediaValidationError, parse_image_bytes
from ..models import AppListing, ExploreAlgoCardConfig, ExploreCard, StoreBanner, User, utcnow
from ..region import evaluate_open_core_app, resolve_country_code, resolve_request_edition
from ..schemas import (
    AppMediaOut,
    ExploreCardAppPreview,
    ExploreCardCreateRequest,
    ExploreCardOut,
    ExploreCardsReorderRequest,
    ExploreCardStoryOut,
    ExploreCardUpdateRequest,
    ExploreFeedBucket,
    ExploreFeedResponse,
)
from ..serializers import split_devices, to_app_summary
from ..story_builder import build_explore_story_html

router = APIRouter(tags=["explore"])

SHANGHAI_TZ = timezone(timedelta(hours=8))
HISTORY_WINDOW_DAYS = 7
EXPLORE_COVER_MAX_BYTES = 5 * 1024 * 1024

MIME_TO_EXT = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
}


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


def _remove_explore_cover_file(cover_url: str | None, card_id: int) -> None:
    """Safely remove a stored Explore cover strictly inside STORAGE_DIR/explore/<card_id>/."""
    if not cover_url or not cover_url.startswith("/media/explore/"):
        return
    rel = cover_url.removeprefix("/media/").lstrip("/")
    if not rel or ".." in rel:
        return
    storage_root = STORAGE_DIR.resolve()
    card_dir = (storage_root / "explore" / str(int(card_id))).resolve()
    target = (storage_root / rel).resolve()
    try:
        rel_inside = target.relative_to(card_dir)
    except ValueError:
        return
    if rel_inside.parts and target.is_file():
        target.unlink(missing_ok=True)


def _sanitize_open_core_action_label(label: str, loc: str) -> str:
    """Rewrite commercial sideload 'Install' CTAs to localized 'View' in Open Core."""
    raw = (label or "").strip()
    if raw in {"安装", "安裝", "Install", ui_t("install", loc)}:
        return ui_t("view", loc)
    return raw


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _card_lifecycle(card: ExploreCard, now_utc: datetime | None = None) -> tuple[int, ExploreFeedBucket, datetime | None]:
    """Compute (age_days, feed_bucket, effective_published_at) in Asia/Shanghai calendar days.

    Rules:
    - Unpublished cards -> bucket 'unpublished' (hidden from app feed, preserved in Admin)
    - Published today (age_days == 0) -> bucket 'today' (sorted by sort_order ASC)
    - Published 1..7 days ago -> bucket 'history_7d' (historical recommendations)
    - Published >7 days ago -> bucket 'archived' (hidden from app feed, preserved in DB & Admin)
    """
    now = _as_utc(now_utc) or datetime.now(timezone.utc)
    pub = _as_utc(card.published_at) or (_as_utc(card.created_at) if card.is_published else None)
    if not card.is_published:
        return 0, "unpublished", pub
    effective_pub = pub or now
    today_cn = now.astimezone(SHANGHAI_TZ).date()
    pub_cn = effective_pub.astimezone(SHANGHAI_TZ).date()
    age_days = max(0, (today_cn - pub_cn).days)
    if age_days == 0:
        return 0, "today", effective_pub
    if age_days <= HISTORY_WINDOW_DAYS:
        return age_days, "history_7d", effective_pub
    return age_days, "archived", effective_pub


def _parse_app_ids(raw: str) -> list[int]:
    try:
        vals = json.loads(raw or "[]")
        return [int(x) for x in vals if str(x).isdigit()]
    except Exception:
        return []


def _to_app_preview(
    app: AppListing,
    preferred_device: str,
    *,
    is_open_core: bool = False,
    user_country: str = "",
    os_family: str = "harmonyos",
    lang: str | None = None,
) -> ExploreCardAppPreview:
    if is_open_core:
        _, ag_url, at_url = evaluate_open_core_app(app, user_country, os_family=os_family)
        strip_unsigned = os_family.strip().lower() not in ("openharmony", "oniro")
        summary = to_app_summary(
            app,
            appgallery_url_override=ag_url,
            apptest_url_override=at_url,
            use_url_overrides=True,
            strip_unsigned_releases=strip_unsigned,
            lang=lang,
        )
    else:
        summary = to_app_summary(app, lang=lang)
    images = [m for m in app.media_items if m.media_kind == "image"]
    device_shots = [m for m in images if m.device_type == preferred_device]
    if not device_shots:
        device_shots = images
    return ExploreCardAppPreview(
        **summary.model_dump(),
        preview_screenshots=[AppMediaOut.model_validate(m) for m in device_shots[:5]],
    )


APP_REQUIRED_CARD_TYPES = {
    "hero_story",
    "hero_multi_dock",
    "video_spotlight",
    "compact_app_card",
    "spotlight_app",
    "screenshot_showcase",
    "app_list_shelf",
    "collection_grid",
    "horizontal_carousel",
    "two_column_pair",
    "rank_chart",
}


def is_explore_card_eligible_for_open_core(
    card: ExploreCard,
    apps_by_id: dict[int, AppListing],
) -> bool:
    """Return True iff a curated Explore card only references regionally available Open Core apps.

    `apps_by_id` must already be filtered by `evaluate_open_core_app` (requiring regionally
    available AppGallery / AppTest URLs on commercial HarmonyOS). Cards with no associated apps
    (e.g. empty editorial banners) or with any missing/ineligible app are hidden in Open Core so
    apps without AppGallery / AppTest never leak into Open Core Explore cards or stories.
    """
    raw_app_ids = _parse_app_ids(card.app_ids_json)
    if not raw_app_ids:
        return False
    if any(aid not in apps_by_id for aid in raw_app_ids):
        return False
    if card.card_type == "two_column_pair" and len(raw_app_ids) < 2:
        return False
    return True


def _serialize_card(
    card: ExploreCard,
    apps_by_id: dict[int, AppListing],
    preferred_device: str,
    fallback_apps: list[AppListing] | None = None,
    now_utc: datetime | None = None,
    lang: str = "zh-Hans",
    *,
    is_open_core: bool = False,
    user_country: str = "",
    os_family: str = "harmonyos",
    include_story_html: bool = True,
) -> ExploreCardOut:
    loc = normalize_lang(lang)
    raw_app_ids = _parse_app_ids(card.app_ids_json)
    app_ids = list(raw_app_ids)
    resolved_apps = [
        _to_app_preview(
            apps_by_id[aid],
            preferred_device,
            is_open_core=is_open_core,
            user_country=user_country,
            os_family=os_family,
            lang=loc,
        )
        for aid in app_ids
        if aid in apps_by_id
    ]
    if is_open_core:
        app_ids = [a.id for a in resolved_apps]
    # Only substitute fallback_apps when the curated card has NO explicit app_ids;
    # if explicit app_ids were set and all of them were unpublished/taken down, never
    # silently substitute unrelated apps (A2-21).
    if not raw_app_ids and not resolved_apps and card.card_type in APP_REQUIRED_CARD_TYPES and fallback_apps and not is_open_core:
        if card.card_type in {"video_spotlight", "compact_app_card", "spotlight_app", "screenshot_showcase"}:
            limit = 1
        elif card.card_type == "two_column_pair":
            limit = 2
        else:
            limit = 5
        resolved_apps = [_to_app_preview(a, preferred_device, lang=loc) for a in fallback_apps[:limit]]
        app_ids = [a.id for a in fallback_apps[:limit]]

    cover_url = card.cover_url
    if not cover_url and resolved_apps and card.card_type in {"hero_story", "hero_multi_dock", "video_spotlight", "compact_app_card", "spotlight_app"}:
        first_shots = resolved_apps[0].preview_screenshots
        cover_url = first_shots[0].url if first_shots else resolved_apps[0].icon_url

    video_url = getattr(card, "video_url", None)
    if not video_url and card.card_type == "video_spotlight" and app_ids:
        primary_listing = apps_by_id.get(app_ids[0])
        if primary_listing is not None:
            vids = [m for m in (primary_listing.media_items or []) if m.media_kind == "video"]
            vids.sort(key=lambda m: (0 if m.device_type in (preferred_device, "universal") else 1, m.sort_order, m.id))
            if vids:
                video_url = vids[0].url

    action_target = card.action_target
    if is_open_core:
        allowed_slugs = {a.slug for a in resolved_apps}
        if action_target and action_target not in ("apps", "downloads") and action_target not in allowed_slugs:
            action_target = resolved_apps[0].slug if resolved_apps else ""
    if not action_target and resolved_apps:
        action_target = resolved_apps[0].slug

    age_days, feed_bucket, effective_pub = _card_lifecycle(card, now_utc=now_utc)
    resolved_slugs = [a.slug for a in resolved_apps]
    db_i18n = localize_explore_card_i18n(card, loc)
    if db_i18n is not None:
        loc_eyebrow, loc_title, loc_subtitle, loc_action = db_i18n
    else:
        loc_title, loc_subtitle, loc_action, _ = localize_curated_card_fields(
            card.id,
            card.title,
            card.subtitle,
            card.action_label,
            loc,
            app_slugs=resolved_slugs,
        )
        loc_eyebrow = localize_eyebrow(card.eyebrow, loc, card_id=card.id, app_slugs=resolved_slugs)
    if is_open_core:
        loc_action = _sanitize_open_core_action_label(loc_action, loc)

    eff_sort_order = (
        card.history_sort_order
        if (feed_bucket == "history_7d" and card.history_sort_order is not None)
        else card.sort_order
    )
    return ExploreCardOut(
        id=card.id,
        card_type=card.card_type,
        eyebrow=loc_eyebrow,
        title=loc_title,
        subtitle=loc_subtitle,
        cover_url=cover_url,
        video_url=video_url,
        accent_color=card.accent_color,
        target_devices=split_devices(card.target_devices_csv),
        app_ids=app_ids,
        apps=resolved_apps,
        action_label=loc_action,
        action_target=action_target,
        story_html=card.story_html if include_story_html else None,
        sort_order=eff_sort_order,
        is_published=card.is_published,
        published_at=effective_pub,
        age_days=age_days,
        feed_bucket=feed_bucket,
        source="curated",
        has_manual_order=bool(feed_bucket == "history_7d" and card.history_sort_order is not None),
        created_at=card.created_at,
        updated_at=card.updated_at,
    )


def _fallback_app_ids_for_card(card: ExploreCard, published_apps: list[AppListing]) -> list[int]:
    app_ids = _parse_app_ids(card.app_ids_json)
    if app_ids:
        return app_ids
    if card.card_type in APP_REQUIRED_CARD_TYPES and published_apps:
        if card.card_type in {"video_spotlight", "compact_app_card", "spotlight_app", "screenshot_showcase"}:
            limit = 1
        elif card.card_type == "two_column_pair":
            limit = 2
        else:
            limit = 5
        return [a.id for a in published_apps[:limit]]
    return []


def _assemble_explore_sections(
    db: Session,
    *,
    device: str = "phone",
    lang: str = "zh-Hans",
    now_utc: datetime | None = None,
    include_non_live: bool = False,
    include_algorithmic: bool = True,
    filter_device: bool = True,
    is_open_core: bool = False,
    user_country: str = "",
    os_family: str = "harmonyos",
) -> tuple[
    list[ExploreCardOut],
    list[ExploreCardOut],
    list[ExploreCardOut],
    list[ExploreCardOut],
    list[ExploreCardOut],
]:
    """Single source of truth for Explore feed ordering (used by both Public Feed and Admin Console).

    Returns (today_cards, history_cards, archived_cards, unpublished_cards, all_raw_algo_cards).
    """
    loc = normalize_lang(lang)
    now = _as_utc(now_utc) or utcnow()

    published_apps = list(
        db.scalars(
            select(AppListing)
            .options(
                selectinload(AppListing.developer),
                selectinload(AppListing.releases),
                selectinload(AppListing.media_items),
            )
            .where(AppListing.status == "published")
            .order_by(desc(AppListing.is_featured), AppListing.featured_rank.asc(), desc(AppListing.published_at))
        ).all()
    )
    if is_open_core:
        published_apps = [
            a for a in published_apps if evaluate_open_core_app(a, user_country, os_family=os_family)[0]
        ]

    if include_non_live:
        all_apps = db.scalars(
            select(AppListing).options(
                selectinload(AppListing.developer),
                selectinload(AppListing.releases),
                selectinload(AppListing.media_items),
            )
        ).all()
        apps_by_id = {a.id: a for a in all_apps}
    else:
        apps_by_id = {a.id: a for a in published_apps}

    active_banners = db.scalars(
        select(StoreBanner)
        .where(StoreBanner.is_published.is_(True))
        .order_by(asc(StoreBanner.sort_order), desc(StoreBanner.id))
    ).all()
    if is_open_core:
        active_banners = [b for b in active_banners if b.app_id is not None and b.app_id in apps_by_id]

    algo_configs: dict[int, ExploreAlgoCardConfig] = {
        row.slot_id: row for row in db.scalars(select(ExploreAlgoCardConfig)).all()
    }

    stmt = select(ExploreCard)
    if not include_non_live:
        stmt = stmt.where(ExploreCard.is_published.is_(True))
    if filter_device:
        stmt = stmt.where(ExploreCard.target_devices_csv.ilike(f"%{device}%"))
    db_cards = db.scalars(stmt).all()

    # Sort-key tuple legends (ascending sort; smaller keys appear earlier):
    # - today_entries:       (tier[0=curated/manual-algo, 1=default-algo], sort_order, source[0=curated, 1=algo], id_tiebreak)
    # - history_entries:     (tier[0=pinned-history/manual-algo, 1=by-date/default-algo], primary[sort_order|-day_ord], secondary[0|1|sort_order], id_tiebreak)
    # - archived_entries:    (-day_ord, sort_order, card_id)
    # - unpublished_entries: (source[0=curated, 1=disabled-algo], sort_order, id_tiebreak)
    today_entries: list[tuple[tuple[int, int, int, int], ExploreCardOut]] = []
    history_entries: list[tuple[tuple[int, int, int, int], ExploreCardOut]] = []
    archived_entries: list[tuple[tuple[int, int, int], ExploreCardOut]] = []
    unpublished_entries: list[tuple[tuple[int, int, int], ExploreCardOut]] = []
    pinned_app_ids: set[int] = set()

    fallback_apps = None if include_non_live else published_apps

    for card in db_cards:
        if is_open_core and not is_explore_card_eligible_for_open_core(card, apps_by_id):
            continue
        raw_card_app_ids = _parse_app_ids(card.app_ids_json)
        serialized = _serialize_card(
            card,
            apps_by_id,
            device,
            fallback_apps=fallback_apps,
            now_utc=now,
            lang=loc,
            is_open_core=is_open_core,
            user_country=user_country,
            os_family=os_family,
            include_story_html=include_non_live,
        )
        if not include_non_live and raw_card_app_ids and not serialized.apps:
            # Hide curated cards whose explicitly linked apps are all unpublished/taken down.
            continue
        if is_open_core and not serialized.apps:
            continue
        pub_ts = _as_utc(serialized.published_at) or now
        day_ord = pub_ts.astimezone(SHANGHAI_TZ).date().toordinal()

        if serialized.feed_bucket == "today":
            today_entries.append(((0, card.sort_order, 0, card.id), serialized))
            pinned_app_ids.update(_fallback_app_ids_for_card(card, published_apps))
        elif serialized.feed_bucket == "history_7d":
            if card.history_sort_order is not None:
                h_key = (0, card.history_sort_order, 0, card.id)
            else:
                h_key = (1, -day_ord, card.sort_order, card.id)
            history_entries.append((h_key, serialized))
        elif serialized.feed_bucket == "archived" and include_non_live:
            archived_entries.append(((-day_ord, card.sort_order, card.id), serialized))
        elif serialized.feed_bucket == "unpublished" and include_non_live:
            unpublished_entries.append(((0, card.sort_order, card.id), serialized))

    raw_algo_cards: list[ExploreCardOut] = []
    if include_algorithmic and published_apps:
        generated_algo_cards = build_algorithmic_explore_cards(
            published_apps,
            device,
            banners=active_banners,
            existing_app_ids=pinned_app_ids,
            now_utc=now,
            lang=loc,
        )
        for ac in generated_algo_cards:
            if is_open_core:
                sanitized_apps: list[ExploreCardAppPreview] = []
                for preview in ac.apps:
                    model_app = apps_by_id.get(preview.id)
                    if model_app is not None:
                        sanitized_apps.append(
                            _to_app_preview(
                                model_app,
                                device,
                                is_open_core=True,
                                user_country=user_country,
                                os_family=os_family,
                                lang=loc,
                            )
                        )
                if not sanitized_apps or (ac.card_type == "two_column_pair" and len(sanitized_apps) < 2):
                    continue
                action_target = ac.action_target
                allowed_slugs = {a.slug for a in sanitized_apps}
                if action_target and action_target not in ("apps", "downloads") and action_target not in allowed_slugs:
                    action_target = sanitized_apps[0].slug
                sanitized_action_label = _sanitize_open_core_action_label(ac.action_label, loc)
                ac = ac.model_copy(
                    update={
                        "apps": sanitized_apps,
                        "app_ids": [a.id for a in sanitized_apps],
                        "action_label": sanitized_action_label,
                        "action_target": action_target,
                    }
                )
            raw_algo_cards.append(ac)
            cfg = algo_configs.get(ac.id)
            default_ord = ALGO_DEFAULT_SORT_ORDERS.get(ac.id, ac.sort_order)
            if cfg is not None and not cfg.is_enabled:
                if include_non_live:
                    hidden_card = ac.model_copy(
                        update={
                            "is_published": False,
                            "feed_bucket": "unpublished",
                            "sort_order": cfg.sort_order if cfg.has_custom_order else default_ord,
                            "has_manual_order": cfg.has_custom_order,
                            "source": "algorithmic",
                        }
                    )
                    unpublished_entries.append(((1, hidden_card.sort_order, abs(ac.id)), hidden_card))
                continue

            target_section = cfg.feed_section if (cfg is not None and cfg.feed_section in ("today", "history_7d")) else "today"
            has_custom = bool(cfg is not None and cfg.has_custom_order)
            eff_sort = cfg.sort_order if has_custom and cfg is not None else default_ord
            tier = 0 if has_custom else 1

            placed_card = ac.model_copy(
                update={
                    "is_published": True,
                    "feed_bucket": "history_7d" if target_section == "history_7d" else "today",
                    "sort_order": eff_sort,
                    "has_manual_order": has_custom,
                    "source": "algorithmic",
                }
            )
            if target_section == "history_7d":
                history_entries.append(((tier, eff_sort, 1, abs(ac.id)), placed_card))
            else:
                today_entries.append(((tier, eff_sort, 1, abs(ac.id)), placed_card))

    today_entries.sort(key=lambda item: item[0])
    history_entries.sort(key=lambda item: item[0])
    archived_entries.sort(key=lambda item: item[0])
    unpublished_entries.sort(key=lambda item: item[0])

    today_cards: list[ExploreCardOut] = []
    history_cards: list[ExploreCardOut] = []
    overall_pos = 1

    for sec_pos, (_, card_out) in enumerate(today_entries, start=1):
        today_cards.append(
            card_out.model_copy(
                update={"display_position": overall_pos, "section_position": sec_pos}
            )
        )
        overall_pos += 1

    for sec_pos, (_, card_out) in enumerate(history_entries, start=1):
        history_cards.append(
            card_out.model_copy(
                update={"display_position": overall_pos, "section_position": sec_pos}
            )
        )
        overall_pos += 1

    archived_cards = [
        card_out.model_copy(update={"display_position": None, "section_position": None})
        for _, card_out in archived_entries
    ]
    unpublished_cards = [
        card_out.model_copy(update={"display_position": None, "section_position": None})
        for _, card_out in unpublished_entries
    ]
    return today_cards, history_cards, archived_cards, unpublished_cards, raw_algo_cards


@router.get("/api/v1/explore/feed", response_model=ExploreFeedResponse)
def get_explore_feed(
    request: Request,
    device: str = Query(default="phone", pattern="^(phone|tablet|pc_2in1)$"),
    lang: str | None = Query(default=None, max_length=24),
    edition: str | None = Query(default=None, max_length=24),
    region: str | None = Query(default=None, max_length=8),
    os_family: str = Query(default="harmonyos", pattern="^(harmonyos|openharmony|oniro)$"),
    db: Session = Depends(get_db),
) -> ExploreFeedResponse:
    is_open_core = resolve_request_edition(request, edition) == "open_core"
    user_country = resolve_country_code(request, explicit_region=region) if is_open_core else ""
    loc = resolve_request_lang(request, lang)
    today_cards, history_cards, _, _, _ = _assemble_explore_sections(
        db,
        device=device,
        lang=loc,
        now_utc=utcnow(),
        include_non_live=False,
        include_algorithmic=True,
        filter_device=True,
        is_open_core=is_open_core,
        user_country=user_country,
        os_family=os_family,
    )
    cards = today_cards + history_cards

    return ExploreFeedResponse(
        device=device,
        cards=cards,
        today_cards=today_cards,
        history_cards=history_cards,
        categories=SUPPORTED_CATEGORIES,
    )


@router.get("/api/v1/explore/cards/{card_id}/story", response_model=ExploreCardStoryOut)
def get_explore_card_story(
    card_id: int,
    request: Request,
    device: str = Query(default="phone", pattern="^(phone|tablet|pc_2in1)$"),
    theme: str = Query(default="light", pattern="^(light|dark)$"),
    mode: str = Query(default="native", pattern="^(native|web)$"),
    lang: str | None = Query(default=None, max_length=24),
    slugs: str | None = Query(default=None, max_length=600),
    title: str | None = Query(default=None, max_length=160),
    edition: str | None = Query(default=None, max_length=24),
    region: str | None = Query(default=None, max_length=8),
    os_family: str = Query(default="harmonyos", pattern="^(harmonyos|openharmony|oniro)$"),
    db: Session = Depends(get_db),
) -> ExploreCardStoryOut:
    """Return a rich editorial HTML story for an Explore card (DB card or algorithmic card)."""
    loc = resolve_request_lang(request, lang)
    now_utc = utcnow()
    is_open_core = resolve_request_edition(request, edition) == "open_core"
    user_country = resolve_country_code(request, explicit_region=region) if is_open_core else ""
    published_apps = list(
        db.scalars(
            select(AppListing)
            .options(
                selectinload(AppListing.developer),
                selectinload(AppListing.releases),
                selectinload(AppListing.media_items),
            )
            .where(AppListing.status == "published")
        ).all()
    )
    if is_open_core:
        published_apps = [
            a for a in published_apps if evaluate_open_core_app(a, user_country, os_family=os_family)[0]
        ]
    apps_by_id = {a.id: a for a in published_apps}
    apps_by_slug = {a.slug: a for a in published_apps}

    target_card: ExploreCardOut | None = None
    custom_story_html: str | None = None

    if card_id > 0:
        db_card = db.get(ExploreCard, card_id)
        if db_card is not None:
            # Unconditionally refuse unpublished draft stories (A2-14).
            if not db_card.is_published:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Explore story not found",
                )
            if is_open_core and not is_explore_card_eligible_for_open_core(db_card, apps_by_id):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Explore story not available in Open Core for this region",
                )
            raw_card_app_ids = _parse_app_ids(db_card.app_ids_json)
            target_card = _serialize_card(
                db_card,
                apps_by_id,
                device,
                fallback_apps=published_apps,
                now_utc=now_utc,
                lang=loc,
                is_open_core=is_open_core,
                user_country=user_country,
                os_family=os_family,
            )
            if raw_card_app_ids and not target_card.apps:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Explore story not found",
                )
            custom_story_html = db_card.story_html
    else:
        # Honor admin-disabled algorithmic slots strictly: never fall back to raw_algo_cards
        # or client-supplied slugs when the slot is explicitly disabled (A2-14).
        algo_cfg = db.get(ExploreAlgoCardConfig, card_id)
        if algo_cfg is not None and not algo_cfg.is_enabled:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Explore story not found")
        today_cards, history_cards, _, _, _ = _assemble_explore_sections(
            db,
            device=device,
            lang=loc,
            now_utc=now_utc,
            include_non_live=False,
            include_algorithmic=True,
            filter_device=True,
            is_open_core=is_open_core,
            user_country=user_country,
            os_family=os_family,
        )
        target_card = next((c for c in (today_cards + history_cards) if c.id == card_id), None)

    # Graceful fallback ONLY for negative algorithmic card IDs when an algorithmic slot rotated;
    # never synthesize a story for nonexistent positive curated IDs (prevents client title spoofing).
    if target_card is None and card_id < 0 and slugs:
        slug_list = [s.strip() for s in slugs.split(",") if s.strip()]
        matched_apps = [apps_by_slug[s] for s in slug_list if s in apps_by_slug]
        if matched_apps and (not is_open_core or len(matched_apps) == len(slug_list)):
            first_img_url = next(
                (m.url for m in matched_apps[0].media_items if m.media_kind == "image"),
                None,
            )
            target_card = ExploreCardOut(
                id=card_id,
                card_type="hero_story" if len(matched_apps) == 1 else "app_list_shelf",
                eyebrow="",
                title=(title or matched_apps[0].name).strip(),
                subtitle=matched_apps[0].subtitle or ui_t("qmart_story", loc),
                cover_url=matched_apps[0].hero_cover_url or first_img_url or matched_apps[0].icon_url,
                accent_color=matched_apps[0].theme_color or "#0A59F7",
                target_devices=["phone", "tablet", "pc_2in1"],
                app_ids=[a.id for a in matched_apps],
                apps=[
                    _to_app_preview(
                        a,
                        device,
                        is_open_core=is_open_core,
                        user_country=user_country,
                        os_family=os_family,
                        lang=loc,
                    )
                    for a in matched_apps
                ],
                action_label=ui_t("view", loc) if is_open_core else ui_t("install", loc),
                action_target=matched_apps[0].slug,
                sort_order=10,
                is_published=True,
                published_at=now_utc,
                created_at=now_utc,
                updated_at=now_utc,
            )

    if target_card is None or (is_open_core and not target_card.apps):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Explore story not found")

    ordered_apps: list[AppListing] = [apps_by_id[aid] for aid in target_card.app_ids if aid in apps_by_id]
    if not ordered_apps and target_card.apps:
        ordered_apps = [apps_by_slug[a.slug] for a in target_card.apps if a.slug in apps_by_slug]
    if is_open_core and not ordered_apps:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Explore story not found")

    app_store_links: dict[int, tuple[str | None, str | None]] | None = None
    strip_unsigned = False
    if is_open_core:
        app_store_links = {}
        for app_item in ordered_apps:
            _, vis_ag, vis_at = evaluate_open_core_app(app_item, user_country, os_family=os_family)
            app_store_links[app_item.id] = (vis_ag, vis_at)
        strip_unsigned = os_family.strip().lower() not in ("openharmony", "oniro")

    payload = build_explore_story_html(
        target_card,
        ordered_apps,
        custom_story_html=custom_story_html,
        theme=theme,
        mode=mode,
        lang=loc,
        open_core=is_open_core,
        app_store_links=app_store_links,
        strip_unsigned_releases=strip_unsigned,
    )
    return ExploreCardStoryOut(**payload)


@router.get("/api/v1/explore/cards/{card_id}/story.html", response_class=HTMLResponse)
def get_explore_card_story_html(
    card_id: int,
    request: Request,
    device: str = Query(default="phone", pattern="^(phone|tablet|pc_2in1)$"),
    theme: str = Query(default="light", pattern="^(light|dark)$"),
    mode: str = Query(default="native", pattern="^(native|web)$"),
    lang: str | None = Query(default=None, max_length=24),
    slugs: str | None = Query(default=None, max_length=600),
    title: str | None = Query(default=None, max_length=160),
    edition: str | None = Query(default=None, max_length=24),
    region: str | None = Query(default=None, max_length=8),
    os_family: str = Query(default="harmonyos", pattern="^(harmonyos|openharmony|oniro)$"),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    """Direct HTML5 endpoint for native HarmonyOS ArkWeb `Web({ src })` zero-race loading."""
    story = get_explore_card_story(
        card_id=card_id,
        request=request,
        device=device,
        theme=theme,
        mode=mode,
        lang=lang,
        slugs=slugs,
        title=title,
        edition=edition,
        region=region,
        os_family=os_family,
        db=db,
    )
    return HTMLResponse(
        content=story.story_html,
        media_type="text/html; charset=utf-8",
        headers={
            "Cache-Control": "no-store",
            "Content-Security-Policy": (
                "default-src 'none'; img-src 'self' https:; "
                "style-src 'self' 'unsafe-inline'; font-src 'self'; "
                "base-uri 'none'; form-action 'none';"
            ),
            "X-Content-Type-Options": "nosniff",
        },
    )


def _upsert_algo_config(db: Session, slot_id: int, now_utc: datetime) -> ExploreAlgoCardConfig:
    cfg = db.get(ExploreAlgoCardConfig, slot_id)
    if cfg is None:
        cfg = ExploreAlgoCardConfig(
            slot_id=slot_id,
            sort_order=ALGO_DEFAULT_SORT_ORDERS.get(slot_id, 1000),
            feed_section="today",
            is_enabled=True,
            has_custom_order=False,
            updated_at=now_utc,
        )
        db.add(cfg)
    return cfg


def _snapshot_unranked_history_cards(db: Session, now_utc: datetime) -> None:
    """Materialize current history_7d order into history_sort_order for unranked DB cards before single-card edits."""
    db_cards = db.scalars(select(ExploreCard).where(ExploreCard.is_published.is_(True))).all()
    hist_items: list[tuple[tuple[int, int, int, int], ExploreCard]] = []
    has_unranked = False
    for c in db_cards:
        _, bucket, eff_pub = _card_lifecycle(c, now_utc=now_utc)
        if bucket != "history_7d":
            continue
        pub_ts = _as_utc(eff_pub) or now_utc
        day_ord = pub_ts.astimezone(SHANGHAI_TZ).date().toordinal()
        if c.history_sort_order is None:
            has_unranked = True
            key = (1, -day_ord, c.sort_order, c.id)
        else:
            key = (0, c.history_sort_order, 0, c.id)
        hist_items.append((key, c))
    if not has_unranked:
        return
    hist_items.sort(key=lambda item: item[0])
    for idx, (_, c) in enumerate(hist_items, start=1):
        if c.history_sort_order is None:
            c.history_sort_order = idx * 10


@router.get("/api/v1/admin/explore/cards", response_model=list[ExploreCardOut])
def admin_list_explore_cards(
    bucket: str | None = Query(default=None, pattern="^(live|today|history_7d|archived|unpublished)$"),
    include_algorithmic: bool = Query(default=True),
    device: str = Query(default="phone", pattern="^(phone|tablet|pc_2in1)$"),
    lang: str = Query(default="zh-Hans", max_length=24),
    _: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> list[ExploreCardOut]:
    today_cards, history_cards, archived_cards, unpublished_cards, _ = _assemble_explore_sections(
        db,
        device=device,
        lang=lang,
        now_utc=utcnow(),
        include_non_live=True,
        include_algorithmic=include_algorithmic,
        filter_device=False,
    )
    if bucket == "live":
        return today_cards + history_cards
    if bucket == "today":
        return today_cards
    if bucket == "history_7d":
        return history_cards
    if bucket == "archived":
        return archived_cards
    if bucket == "unpublished":
        return unpublished_cards
    return today_cards + history_cards + archived_cards + unpublished_cards


@router.post("/api/v1/admin/explore/reorder", response_model=list[ExploreCardOut])
def admin_reorder_explore_cards(
    payload: ExploreCardsReorderRequest,
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> list[ExploreCardOut]:
    """Atomically reorder all live Explore cards (curated + algorithmic + historical) and optionally move across Today <-> History."""
    now_utc = utcnow()
    cur_today, cur_history, _, _, _ = _assemble_explore_sections(
        db,
        device="phone",
        lang=payload.lang,
        now_utc=now_utc,
        include_non_live=True,
        include_algorithmic=True,
        filter_device=False,
    )

    today_req = list(dict.fromkeys(payload.today_ids)) if payload.today_ids is not None else None
    today_set = set(today_req or [])
    history_req = (
        [cid for cid in dict.fromkeys(payload.history_ids) if cid not in today_set]
        if payload.history_ids is not None
        else None
    )
    history_set = set(history_req or [])

    if today_req is not None:
        final_today = list(today_req)
        for existing in cur_today:
            if existing.id not in today_set and existing.id not in history_set:
                final_today.append(existing.id)
        for rank, cid in enumerate(final_today, start=1):
            if cid > 0:
                card = db.get(ExploreCard, cid)
                if card is None:
                    continue
                _, prev_bucket, _ = _card_lifecycle(card, now_utc=now_utc)
                card.sort_order = rank
                card.history_sort_order = None
                card.is_published = True
                if prev_bucket != "today":
                    card.published_at = now_utc
                card.updated_at = now_utc
            elif cid in ALGO_DEFAULT_SORT_ORDERS:
                cfg = _upsert_algo_config(db, cid, now_utc)
                cfg.sort_order = rank
                cfg.feed_section = "today"
                cfg.is_enabled = True
                cfg.has_custom_order = True
                cfg.updated_at = now_utc

    if history_req is not None:
        final_history = list(history_req)
        for existing in cur_history:
            if existing.id not in history_set and existing.id not in today_set:
                final_history.append(existing.id)
        for rank, cid in enumerate(final_history, start=1):
            if cid > 0:
                card = db.get(ExploreCard, cid)
                if card is None:
                    continue
                _, prev_bucket, _ = _card_lifecycle(card, now_utc=now_utc)
                card.sort_order = rank
                card.history_sort_order = rank
                card.is_published = True
                if prev_bucket != "history_7d":
                    card.published_at = now_utc - timedelta(days=1)
                card.updated_at = now_utc
            elif cid in ALGO_DEFAULT_SORT_ORDERS:
                cfg = _upsert_algo_config(db, cid, now_utc)
                cfg.sort_order = rank
                cfg.feed_section = "history_7d"
                cfg.is_enabled = True
                cfg.has_custom_order = True
                cfg.updated_at = now_utc

    record_staff_audit(
        db,
        staff_user,
        action="explore_cards_reorder",
        target_type="explore_card",
        target_id=0,
        summary=f"批量调整探索页顺序（今日 {len(today_req or [])} 张，历史 {len(history_req or [])} 张）",
    )
    db.commit()

    today_cards, history_cards, archived_cards, unpublished_cards, _ = _assemble_explore_sections(
        db,
        device="phone",
        lang=payload.lang,
        now_utc=utcnow(),
        include_non_live=True,
        include_algorithmic=True,
        filter_device=False,
    )
    return today_cards + history_cards + archived_cards + unpublished_cards


@router.post("/api/v1/admin/explore/algo-slots/reset", response_model=list[ExploreCardOut])
def admin_reset_explore_algo_slots(
    reset_history_order: bool = Query(default=False),
    lang: str = Query(default="zh-Hans", max_length=24),
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> list[ExploreCardOut]:
    """Reset all algorithmic Explore slot overrides back to default visibility & ordering."""
    db.query(ExploreAlgoCardConfig).delete()
    if reset_history_order:
        for card in db.scalars(select(ExploreCard).where(ExploreCard.history_sort_order.is_not(None))).all():
            card.history_sort_order = None
    record_staff_audit(
        db,
        staff_user,
        action="explore_algo_reset",
        target_type="explore_card",
        target_id=0,
        summary="恢复系统自动探索卡片默认顺序与显示状态",
    )
    db.commit()
    today_cards, history_cards, archived_cards, unpublished_cards, _ = _assemble_explore_sections(
        db,
        device="phone",
        lang=lang,
        now_utc=utcnow(),
        include_non_live=True,
        include_algorithmic=True,
        filter_device=False,
    )
    return today_cards + history_cards + archived_cards + unpublished_cards


@router.post("/api/v1/admin/explore/cards", response_model=ExploreCardOut, status_code=status.HTTP_201_CREATED)
def admin_create_explore_card(
    payload: ExploreCardCreateRequest,
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> ExploreCardOut:
    now_utc = utcnow()
    published_at = _as_utc(payload.published_at) if payload.published_at else (now_utc if payload.is_published else None)
    card = ExploreCard(
        card_type=payload.card_type,
        eyebrow=payload.eyebrow.strip(),
        title=payload.title.strip(),
        subtitle=payload.subtitle.strip(),
        cover_url=payload.cover_url.strip() if payload.cover_url else None,
        video_url=payload.video_url.strip() if payload.video_url else None,
        accent_color=payload.accent_color.strip() or "#0A59F7",
        target_devices_csv=",".join(dict.fromkeys(payload.target_devices)),
        app_ids_json=json.dumps(payload.app_ids),
        action_label=payload.action_label.strip(),
        action_target=payload.action_target.strip(),
        story_html=payload.story_html.strip() if payload.story_html else None,
        sort_order=payload.sort_order,
        is_published=payload.is_published,
        published_at=published_at,
    )
    db.add(card)
    db.flush()
    record_staff_audit(
        db,
        staff_user,
        action="explore_card_create",
        target_type="explore_card",
        target_id=card.id,
        summary=f"新建探索卡片「{card.title}」",
    )
    db.commit()
    db.refresh(card)

    apps = db.scalars(
        select(AppListing)
        .options(selectinload(AppListing.developer), selectinload(AppListing.releases), selectinload(AppListing.media_items))
        .where(AppListing.id.in_(payload.app_ids or [-1]))
    ).all()
    return _serialize_card(card, {a.id: a for a in apps}, "phone", now_utc=now_utc)


@router.patch("/api/v1/admin/explore/cards/{card_id}", response_model=ExploreCardOut)
def admin_update_explore_card(
    card_id: int,
    payload: ExploreCardUpdateRequest,
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> ExploreCardOut:
    now_utc = utcnow()
    data = payload.model_dump(exclude_unset=True)

    # Support toggling visibility, section placement, and sort_order for algorithmic Explore slots (id < 0)
    if card_id < 0:
        if card_id not in ALGO_DEFAULT_SORT_ORDERS:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="系统探索推荐卡片不存在")
        cfg = _upsert_algo_config(db, card_id, now_utc)
        if "is_published" in data and data["is_published"] is not None:
            cfg.is_enabled = bool(data["is_published"])
        if "sort_order" in data and data["sort_order"] is not None:
            cfg.sort_order = int(data["sort_order"])
            cfg.has_custom_order = True
        if "feed_section" in data and data["feed_section"] is not None:
            cfg.feed_section = data["feed_section"]
            # Honor explicit is_published=False even when feed_section is also supplied.
            if "is_published" not in data or data["is_published"] is None:
                cfg.is_enabled = True
        cfg.updated_at = now_utc
        record_staff_audit(
            db,
            staff_user,
            action="explore_algo_update",
            target_type="explore_card",
            target_id=card_id,
            summary=f"更新系统探索卡片 {card_id}（enabled={cfg.is_enabled}, section={cfg.feed_section}, sort={cfg.sort_order}）",
        )
        db.commit()
        today_cards, history_cards, archived_cards, unpublished_cards, _ = _assemble_explore_sections(
            db,
            device="phone",
            lang="zh-Hans",
            now_utc=now_utc,
            include_non_live=True,
            include_algorithmic=True,
            filter_device=False,
        )
        found = next((c for c in (today_cards + history_cards + archived_cards + unpublished_cards) if c.id == card_id), None)
        if found is not None:
            return found
        return ExploreCardOut(
            id=card_id,
            card_type="editorial_banner",
            eyebrow="",
            title=f"Algorithmic Slot {card_id}",
            subtitle="",
            accent_color="#0A59F7",
            target_devices=["phone", "tablet", "pc_2in1"],
            app_ids=[],
            apps=[],
            sort_order=cfg.sort_order,
            is_published=cfg.is_enabled,
            published_at=now_utc if cfg.is_enabled else None,
            feed_bucket=(cfg.feed_section if cfg.is_enabled else "unpublished"),  # type: ignore[arg-type]
            source="algorithmic",
            has_manual_order=cfg.has_custom_order,
            created_at=now_utc,
            updated_at=now_utc,
        )

    card = db.get(ExploreCard, card_id)
    if card is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="探索推荐卡片不存在")

    old_cover_url = card.cover_url
    was_published = card.is_published
    _, prev_bucket, _ = _card_lifecycle(card, now_utc=now_utc)

    if "target_devices" in data and data["target_devices"] is not None:
        card.target_devices_csv = ",".join(dict.fromkeys(data["target_devices"]))
    if "app_ids" in data and data["app_ids"] is not None:
        card.app_ids_json = json.dumps(data["app_ids"])
    for f in ("card_type", "eyebrow", "title", "subtitle", "cover_url", "video_url", "accent_color", "action_label", "action_target", "story_html", "sort_order", "is_published"):
        if f in data:
            v = data[f]
            setattr(card, f, v.strip() if isinstance(v, str) else v)

    if "published_at" in data:
        card.published_at = _as_utc(data["published_at"])
    elif "feed_section" in data and data["feed_section"] is not None:
        # Honor explicit is_published=False even when feed_section is also supplied.
        if "is_published" not in data or data["is_published"] is None:
            card.is_published = True
        if data["feed_section"] == "today":
            card.history_sort_order = None
            if prev_bucket != "today":
                card.published_at = now_utc
        elif data["feed_section"] == "history_7d":
            if prev_bucket != "history_7d":
                card.published_at = now_utc - timedelta(days=1)
    elif card.is_published and (not was_published or card.published_at is None):
        card.published_at = now_utc
        card.history_sort_order = None

    _, next_bucket, _ = _card_lifecycle(card, now_utc=now_utc)
    if next_bucket == "history_7d" and "sort_order" in data and data["sort_order"] is not None:
        _snapshot_unranked_history_cards(db, now_utc)
        card.history_sort_order = card.sort_order
    elif next_bucket == "today":
        card.history_sort_order = None

    card.updated_at = now_utc
    record_staff_audit(
        db,
        staff_user,
        action="explore_card_update",
        target_type="explore_card",
        target_id=card.id,
        summary=f"编辑探索卡片「{card.title}」",
    )
    db.commit()
    db.refresh(card)
    if old_cover_url and old_cover_url != card.cover_url:
        _remove_explore_cover_file(old_cover_url, card.id)

    app_ids = _parse_app_ids(card.app_ids_json)
    apps = db.scalars(
        select(AppListing)
        .options(selectinload(AppListing.developer), selectinload(AppListing.releases), selectinload(AppListing.media_items))
        .where(AppListing.id.in_(app_ids or [-1]))
    ).all()
    return _serialize_card(card, {a.id: a for a in apps}, "phone", now_utc=now_utc)


@router.post("/api/v1/admin/explore/cards/{card_id}/republish-today", response_model=ExploreCardOut)
def admin_republish_explore_card_today(
    card_id: int,
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> ExploreCardOut:
    """Re-publish an unpublished, historical, archived, or algorithmic card to Today's Explore feed."""
    now_utc = utcnow()
    if card_id < 0:
        if card_id not in ALGO_DEFAULT_SORT_ORDERS:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="系统探索推荐卡片不存在")
        cfg = _upsert_algo_config(db, card_id, now_utc)
        cfg.is_enabled = True
        cfg.feed_section = "today"
        cfg.updated_at = now_utc
        record_staff_audit(
            db,
            staff_user,
            action="explore_card_republish",
            target_type="explore_card",
            target_id=card_id,
            summary=f"恢复系统探索卡片 {card_id} 到今日推荐",
        )
        db.commit()
        today_cards, history_cards, archived_cards, unpublished_cards, _ = _assemble_explore_sections(
            db,
            device="phone",
            lang="zh-Hans",
            now_utc=now_utc,
            include_non_live=True,
            include_algorithmic=True,
            filter_device=False,
        )
        found = next((c for c in (today_cards + history_cards + archived_cards + unpublished_cards) if c.id == card_id), None)
        if found is not None:
            return found
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="系统探索推荐卡片不存在")

    card = db.get(ExploreCard, card_id)
    if card is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="探索推荐卡片不存在")
    card.is_published = True
    card.published_at = now_utc
    card.history_sort_order = None
    card.updated_at = now_utc
    record_staff_audit(
        db,
        staff_user,
        action="explore_card_republish",
        target_type="explore_card",
        target_id=card.id,
        summary=f"重新置顶发布探索卡片「{card.title}」到今日推荐",
    )
    db.commit()
    db.refresh(card)

    app_ids = _parse_app_ids(card.app_ids_json)
    apps = db.scalars(
        select(AppListing)
        .options(selectinload(AppListing.developer), selectinload(AppListing.releases), selectinload(AppListing.media_items))
        .where(AppListing.id.in_(app_ids or [-1]))
    ).all()
    return _serialize_card(card, {a.id: a for a in apps}, "phone", now_utc=now_utc)


@router.post("/api/v1/admin/explore/cards/{card_id}/cover", response_model=ExploreCardOut)
async def admin_upload_explore_cover(
    card_id: int,
    file: UploadFile = File(...),
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> ExploreCardOut:
    card = db.get(ExploreCard, card_id)
    if card is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="探索推荐卡片不存在")

    raw = await _read_upload_bounded(file, EXPLORE_COVER_MAX_BYTES, "封面图不能超过 5 MB")
    try:
        info = parse_image_bytes(raw)
    except MediaValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    img_safety = moderate_image_bytes(raw, filename=file.filename or "explore_cover.jpg", is_icon=False)
    if not img_safety.allowed:
        record_moderation_event(
            db,
            app_id=None,
            app_slug=f"explore-card-{card.id}",
            app_name=card.title,
            github_repo=None,
            verdict=img_safety,
            trigger_source="explore_cover_upload",
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"探索封面图未通过图片安全审核：{img_safety.reason}",
        )

    ext = MIME_TO_EXT[info.mime_type]
    rel_path = Path("explore") / str(card.id) / f"{uuid.uuid4().hex}{ext}"
    abs_path = STORAGE_DIR / rel_path
    abs_path.parent.mkdir(parents=True, exist_ok=True)
    abs_path.write_bytes(raw)

    old_cover_url = card.cover_url
    card.cover_url = f"/media/{rel_path.as_posix()}"
    card.updated_at = utcnow()
    record_staff_audit(
        db,
        staff_user,
        action="explore_card_cover_upload",
        target_type="explore_card",
        target_id=card.id,
        summary=f"上传探索卡片「{card.title}」封面图",
    )
    db.commit()
    db.refresh(card)
    if old_cover_url and old_cover_url != card.cover_url:
        _remove_explore_cover_file(old_cover_url, card.id)
    app_ids = _parse_app_ids(card.app_ids_json)
    apps = db.scalars(
        select(AppListing)
        .options(selectinload(AppListing.developer), selectinload(AppListing.releases), selectinload(AppListing.media_items))
        .where(AppListing.id.in_(app_ids or [-1]))
    ).all()
    return _serialize_card(card, {a.id: a for a in apps}, "phone")


@router.delete("/api/v1/admin/explore/cards/{card_id}", status_code=status.HTTP_204_NO_CONTENT)
def admin_delete_explore_card(
    card_id: int,
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> None:
    card = db.get(ExploreCard, card_id)
    if card is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="探索推荐卡片不存在")
    title = card.title
    old_cover_url = card.cover_url
    db.delete(card)
    record_staff_audit(
        db,
        staff_user,
        action="explore_card_delete",
        target_type="explore_card",
        target_id=card_id,
        summary=f"删除探索卡片「{title}」",
    )
    db.commit()
    _remove_explore_cover_file(old_cover_url, card_id)

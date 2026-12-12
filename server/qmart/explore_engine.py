"""Algorithmic Explore feed curation engine for Qmart Open Core.

Generates a diverse, AppGallery-style Explore feed from the entire published catalog:
- Multi-signal scoring: composite rating, GitHub community traction, downloads,
  multi-device coverage (Phone/Tablet/PC 2in1), freshness, media & icon richness.
- Strict developer/series diversity caps so Q-series or any single owner never monopolizes Explore.
- Daily rotation seeded by Asia/Shanghai calendar date so recommendations stay fresh yet stable per day.
- Pairs each recommendation slot with the most suitable visual component
  (`hero_story`, `spotlight_app`, `two_column_pair`, `app_list_shelf`, `collection_grid`,
   `horizontal_carousel`, `rank_chart`).
- Self-hosted asset safety (`A2-17`): editorial category cover paths (`/media/explore/covers/cat_*.jpg`)
  are checked on disk under `STORAGE_DIR`; when absent on fresh deployments, slots automatically
  fall back to the lead app's `hero_cover_url` or first screenshot so clients never hit 404 images.
"""
from __future__ import annotations

import hashlib
import math
from datetime import datetime, timedelta, timezone

from . import config as _config
from .models import AppListing, StoreBanner
from .schemas import AppMediaOut, ExploreCardAppPreview, ExploreCardOut
from .serializers import resolve_developer_name, to_app_summary
from .i18n_explore import normalize_lang, t_category, t_category_tagline, ui_t

SHANGHAI_TZ = timezone(timedelta(hours=8))

# Apps intentionally excluded from algorithmic Explore feed recommendations (remain searchable in Catalog)
EXCLUDED_EXPLORE_SLUGS: set[str] = {
    "servo-shell",
    "anich",
}

ALGO_DEFAULT_SORT_ORDERS: dict[int, int] = {
    -101: 1010,
    -102: 1020,
    -103: 1030,
    -104: 1040,
    -105: 1050,
    -106: 1060,
    -107: 1070,
    -108: 1080,
}

CATEGORY_PALETTE: dict[str, str] = {
    "效率工具": "#0A59F7",
    "影音娱乐": "#7C3AED",
    "社交通讯": "#0284C7",
    "阅读资讯": "#059669",
    "开发调试": "#1E293B",
    "系统增强": "#2563EB",
    "生活服务": "#EA580C",
    "游戏": "#DC2626",
}

CATEGORY_EDITORIAL_COVERS: dict[str, str] = {
    "效率工具": "/media/explore/covers/cat_productivity.jpg",
    "影音娱乐": "/media/explore/covers/cat_media.jpg",
    "社交通讯": "/media/explore/covers/cat_social.jpg",
    "阅读资讯": "/media/explore/covers/cat_reading.jpg",
    "开发调试": "/media/explore/covers/cat_dev.jpg",
    "系统增强": "/media/explore/covers/cat_system.jpg",
    "生活服务": "/media/explore/covers/cat_lifestyle.jpg",
    "游戏": "/media/explore/covers/cat_games.jpg",
}
CHARTS_EDITORIAL_COVER = "/media/explore/covers/cat_charts.jpg"
SLOT_DUAL_GEMS_COVER = "/media/explore/covers/slot_dual_gems.jpg"
SLOT_DAILY_PICKS_COVER = "/media/explore/covers/slot_daily_picks.jpg"
SLOT_FRESH_UPDATES_COVER = "/media/explore/covers/slot_fresh_updates.jpg"

CATEGORY_TAGLINES: dict[str, tuple[str, str]] = {
    "效率工具": ("效率进阶 · 鸿蒙生产力精选", "覆盖文档、同步、传输与跨设备协同的高分效率应用"),
    "影音娱乐": ("视听盛宴 · 音乐与视频精品", "专为鸿蒙全场景优化的影音播放、播客与流媒体客户端"),
    "社交通讯": ("即时互联 · 社区与通讯工具", "轻量流畅的开源通讯、社区浏览与跨平台连接体验"),
    "阅读资讯": ("沉浸阅读 · 电子书与资讯合集", "清爽排版与高口碑的 RSS、漫画及电子书阅读器"),
    "开发调试": ("极客工具箱 · 开发与网络利器", "终端、抓包、远控与系统调试必备原生鸿蒙工具"),
    "系统增强": ("系统进阶 · 桌面与实用扩展", "补齐鸿蒙手机、平板与 PC 生产力细节的宝藏小工具"),
    "生活服务": ("智慧生活 · 日常实用精选", "贴心好用的日常记录、出行与个人管理工具"),
    "游戏": ("精选游戏 · 模拟器与休闲佳作", "流畅适配鸿蒙大屏与触控的热门开源游戏与模拟器"),
}


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _is_q_series(app: AppListing) -> bool:
    slug = (app.slug or "").lower()
    name = (app.name or "").strip().lower()
    repo = (app.github_repo or "").lower()
    if slug in {"qly", "qodex", "qtube", "qflick", "qilo", "qwitter", "quitter", "qsay", "qyo", "qmart", "safehouse"}:
        return True
    if repo.startswith(("llnode/", "qiaoli")):
        return True
    if name in {"qly", "qodex", "qtube", "qflick", "qilo", "qwitter", "quitter", "qsay", "qyo", "qmart", "safehouse"}:
        return True
    return False


def _owner_key(app: AppListing) -> str:
    if _is_q_series(app):
        return "__q_series__"
    if app.github_repo and "/" in app.github_repo:
        return app.github_repo.split("/", 1)[0].strip().lower()
    return resolve_developer_name(app).strip().lower() or f"dev-{app.developer_id}"


def _daily_jitter(app_id: int, day_key: str) -> float:
    h = hashlib.sha256(f"{day_key}:{app_id}".encode("utf-8")).digest()
    val = int.from_bytes(h[:4], "big") / 0xFFFFFFFF
    return val * 14.0


def _editorial_score(app: AppListing, now_utc: datetime, day_key: str, device: str) -> float:
    rating = float(app.composite_rating or app.community_rating or 4.0)
    stars = max(0, int(app.github_stars or 0))
    downloads = max(0, int(app.download_count or 0))
    killer = max(0, int(app.killer_score or 0))

    score = rating * 18.0 + math.log1p(stars) * 9.5 + math.log1p(downloads) * 7.0 + killer * 0.35

    # Visual & metadata completeness bonuses
    if app.icon_url:
        score += 14.0
    else:
        score -= 25.0

    imgs = [m for m in app.media_items if m.media_kind == "image"]
    if imgs:
        score += min(16.0, 7.0 + len(imgs) * 2.5)
    if any(m.device_type == device for m in imgs):
        score += 5.0

    # Multi-device HarmonyOS bonus
    devs = [d.strip() for d in (app.supported_devices_csv or "").split(",") if d.strip()]
    if device in devs:
        score += 8.0
    if len(devs) >= 3:
        score += 6.0

    # Freshness boost based on latest release publish date
    latest_ts = None
    if app.releases:
        latest_ts = _as_utc(app.releases[0].published_at or app.releases[0].created_at)
    if latest_ts is None:
        latest_ts = _as_utc(app.published_at or app.updated_at)
    if latest_ts is not None:
        age_days = max(0.0, (now_utc - latest_ts).total_seconds() / 86400.0)
        if age_days <= 7:
            score += 14.0
        elif age_days <= 30:
            score += 8.0
        elif age_days <= 90:
            score += 3.0

    # Subtitle & description richness
    if app.subtitle and len(app.subtitle.strip()) >= 8:
        score += 4.0
    if app.is_claimed:
        score += 5.0

    score += _daily_jitter(app.id, day_key)
    return score


def _to_preview(app: AppListing, preferred_device: str, lang: str = "zh-Hans") -> ExploreCardAppPreview:
    summary = to_app_summary(app, lang=lang)
    images = [m for m in app.media_items if m.media_kind == "image"]
    device_shots = [m for m in images if m.device_type == preferred_device] or images
    return ExploreCardAppPreview(
        **summary.model_dump(),
        preview_screenshots=[AppMediaOut.model_validate(m) for m in device_shots[:5]],
    )


def _pick_diverse(
    pool: list[AppListing],
    count: int,
    *,
    used_ids: set[int],
    owner_counts: dict[str, int],
    max_per_owner: int = 1,
    max_q_series: int = 1,
    require_icon: bool = True,
) -> list[AppListing]:
    picked: list[AppListing] = []
    passes = [True, False] if require_icon else [False]
    for must_have_icon in passes:
        for app in pool:
            if len(picked) >= count:
                break
            if app.id in used_ids:
                continue
            if must_have_icon and not app.icon_url:
                continue
            owner = _owner_key(app)
            cap = max_q_series if owner == "__q_series__" else max_per_owner
            if owner_counts.get(owner, 0) >= cap:
                continue
            picked.append(app)
            used_ids.add(app.id)
            owner_counts[owner] = owner_counts.get(owner, 0) + 1
        if len(picked) >= count:
            break
    return picked


def _resolve_editorial_cover(cover_path: str, lead_app: AppListing | None = None) -> str | None:
    """Return `cover_path` when it exists under STORAGE_DIR; else fall back to lead app's hero cover."""
    if cover_path.startswith("/media/"):
        rel = cover_path.removeprefix("/media/").lstrip("/")
        if rel and ".." not in rel and (_config.STORAGE_DIR / rel).is_file():
            return cover_path
    if lead_app is not None:
        if lead_app.hero_cover_url and "/icon/" not in lead_app.hero_cover_url:
            return lead_app.hero_cover_url
        imgs = [m for m in lead_app.media_items if m.media_kind == "image" and "/icon/" not in (m.url or "")]
        if imgs:
            return imgs[0].url
    return None


def _best_cover_for_app(
    app: AppListing,
    banner_by_app_id: dict[int, StoreBanner],
    preferred_device: str,
) -> tuple[str | None, str]:
    banner = banner_by_app_id.get(app.id)
    accent = app.theme_color or (banner.accent_color if banner else None) or CATEGORY_PALETTE.get(app.category, "#0A59F7")
    if banner and banner.cover_url and "/icon/" not in banner.cover_url:
        return banner.cover_url, accent
    if app.hero_cover_url and "/icon/" not in app.hero_cover_url and app.hero_cover_source in ("custom", "ai"):
        return app.hero_cover_url, accent
    imgs = [m for m in app.media_items if m.media_kind == "image" and "/icon/" not in (m.url or "")]
    # Prefer landscape showcase covers on full-bleed cards when available
    landscape = [m for m in imgs if m.width > m.height]
    if landscape:
        return landscape[0].url, accent
    dev_imgs = [m for m in imgs if m.device_type == preferred_device] or imgs
    if dev_imgs:
        return dev_imgs[0].url, accent
    # Never stretch a square app icon into a full-bleed hero artwork; use editorial category art
    # when present on disk, otherwise fall back to the app's auto-generated hero cover!
    cat_cover = CATEGORY_EDITORIAL_COVERS.get(app.category, "/media/explore/covers/cat_productivity.jpg")
    return _resolve_editorial_cover(cat_cover, app), accent


def build_algorithmic_explore_cards(
    published_apps: list[AppListing],
    device: str,
    *,
    banners: list[StoreBanner] | None = None,
    existing_app_ids: set[int] | None = None,
    now_utc: datetime | None = None,
    lang: str = "zh-Hans",
) -> list[ExploreCardOut]:
    """Generate a rich, multi-component algorithmic Explore feed across the full catalog."""
    loc = normalize_lang(lang)
    now = _as_utc(now_utc) or datetime.now(timezone.utc)
    if not published_apps:
        return []

    day_cn = now.astimezone(SHANGHAI_TZ).date()
    day_key = day_cn.isoformat()
    day_ordinal = day_cn.toordinal()

    banner_by_app_id: dict[int, StoreBanner] = {}
    for b in banners or []:
        if b.app_id and b.is_published and b.cover_url and b.app_id not in banner_by_app_id:
            banner_by_app_id[b.app_id] = b

    # Exclude apps explicitly hidden from algorithmic Explore feed
    eligible_apps = [
        a for a in published_apps
        if (a.slug or "").strip().lower() not in EXCLUDED_EXPLORE_SLUGS
        and (a.name or "").strip().lower() not in {"servo shell", "anich"}
    ]
    if not eligible_apps:
        return []

    # Filter to device-compatible apps when possible, fallback to all
    device_apps = [a for a in eligible_apps if device in (a.supported_devices_csv or "")]
    catalog = device_apps if len(device_apps) >= 12 else eligible_apps

    scored = sorted(
        catalog,
        key=lambda a: _editorial_score(a, now, day_key, device),
        reverse=True,
    )
    non_q_scored = [a for a in scored if not _is_q_series(a)]

    used_ids: set[int] = set(existing_app_ids or set())
    owner_counts: dict[str, int] = {}
    cards: list[ExploreCardOut] = []

    # 1. Hero Story #1: Best community (non-Q) standout app with rich icon/visuals
    community_hero_pool = [
        a for a in non_q_scored
        if a.icon_url and (a.id in banner_by_app_id or len(a.media_items) > 0 or a.github_stars >= 50)
    ] or non_q_scored or scored
    hero_picks = _pick_diverse(
        community_hero_pool,
        2,
        used_ids=used_ids,
        owner_counts=owner_counts,
        max_per_owner=1,
        max_q_series=0,
    )
    for idx, h_app in enumerate(hero_picks):
        cover_url, accent = _best_cover_for_app(h_app, banner_by_app_id, device)
        fallback_sub = ui_t("single_sub_tpl", loc, category=t_category(h_app.category, loc))
        slot_id = -(101 + idx)
        app_videos = [m for m in (h_app.media_items or []) if m.media_kind == "video"]
        app_videos.sort(key=lambda m: (0 if m.device_type in (device, "universal") else 1, m.sort_order, m.id))
        slot_video_url = app_videos[0].url if (idx == 0 and app_videos) else None
        slot_card_type = (
            "video_spotlight" if (idx == 0 and slot_video_url)
            else "hero_story" if idx == 0
            else ("spotlight_app" if device in ("tablet", "pc_2in1") else "compact_app_card")
        )
        cards.append(
            ExploreCardOut(
                id=slot_id,
                card_type=slot_card_type,
                eyebrow="",
                title=h_app.name,
                subtitle=(h_app.subtitle or fallback_sub) if loc == "zh-Hans" else fallback_sub,
                cover_url=cover_url,
                video_url=slot_video_url,
                accent_color=accent,
                target_devices=["phone", "tablet", "pc_2in1"],
                app_ids=[h_app.id],
                apps=[_to_preview(h_app, device, lang=loc)],
                action_label=ui_t("install", loc) if slot_card_type == "compact_app_card" else ui_t("get", loc),
                action_target=h_app.slug,
                sort_order=ALGO_DEFAULT_SORT_ORDERS.get(slot_id, 1010 + idx * 10),
                is_published=True,
                published_at=now,
                age_days=0,
                feed_bucket="today",
                source="algorithmic",
                created_at=now,
                updated_at=now,
            )
        )

    # 2. Two-Column Pair: 2 high-rated apps from distinct categories (great compact visual card)
    pair_candidates = sorted(
        [a for a in non_q_scored if a.icon_url and a.id not in used_ids],
        key=lambda a: (float(a.composite_rating or 0.0), a.github_stars, _daily_jitter(a.id, day_key + ":pair")),
        reverse=True,
    )
    pair_apps: list[AppListing] = []
    pair_cats: set[str] = set()
    for a in pair_candidates:
        if len(pair_apps) >= 2:
            break
        if a.category in pair_cats:
            continue
        owner = _owner_key(a)
        if owner_counts.get(owner, 0) >= 1:
            continue
        pair_apps.append(a)
        pair_cats.add(a.category)
        used_ids.add(a.id)
        owner_counts[owner] = owner_counts.get(owner, 0) + 1

    if len(pair_apps) == 2:
        cards.append(
            ExploreCardOut(
                id=-103,
                card_type="two_column_pair",
                eyebrow="",
                title=ui_t("card_dual_title", loc),
                subtitle=ui_t("card_dual_sub", loc),
                cover_url=_resolve_editorial_cover(
                    SLOT_DUAL_GEMS_COVER,
                    pair_apps[0],
                ),
                accent_color=pair_apps[0].theme_color or "#0A59F7",
                target_devices=["phone", "tablet", "pc_2in1"],
                app_ids=[a.id for a in pair_apps],
                apps=[_to_preview(a, device, lang=loc) for a in pair_apps],
                action_label=ui_t("view", loc),
                action_target=pair_apps[0].slug,
                sort_order=ALGO_DEFAULT_SORT_ORDERS[-103],
                is_published=True,
                published_at=now,
                age_days=0,
                feed_bucket="today",
                source="algorithmic",
                created_at=now,
                updated_at=now,
            )
        )

    # 3. 3-App Curated Card (`app_list_shelf`): Diverse high-score picks across developers (at most 1 Q-series)
    shelf_picks = _pick_diverse(
        scored,
        3,
        used_ids=used_ids,
        owner_counts=owner_counts,
        max_per_owner=1,
        max_q_series=1,
    )
    if shelf_picks:
        cards.append(
            ExploreCardOut(
                id=-104,
                card_type="app_list_shelf",
                eyebrow="",
                title=ui_t("card_picks_title", loc),
                subtitle=ui_t("card_picks_sub", loc),
                cover_url=_resolve_editorial_cover(
                    SLOT_DAILY_PICKS_COVER,
                    shelf_picks[0],
                ),
                accent_color="#0A59F7",
                target_devices=["phone", "tablet", "pc_2in1"],
                app_ids=[a.id for a in shelf_picks],
                apps=[_to_preview(a, device, lang=loc) for a in shelf_picks],
                action_label=ui_t("install", loc),
                action_target=shelf_picks[0].slug,
                sort_order=ALGO_DEFAULT_SORT_ORDERS[-104],
                is_published=True,
                published_at=now,
                age_days=0,
                feed_bucket="today",
                source="algorithmic",
                created_at=now,
                updated_at=now,
            )
        )

    # 4. Daily Rotating Category Spotlight (`collection_grid` with 4 apps)
    cats_with_apps: dict[str, list[AppListing]] = {}
    for a in non_q_scored:
        if a.icon_url and a.id not in used_ids:
            cats_with_apps.setdefault(a.category, []).append(a)
    eligible_cats = sorted([c for c, items in cats_with_apps.items() if len(items) >= 3])
    if eligible_cats:
        chosen_cat = eligible_cats[day_ordinal % len(eligible_cats)]
        cat_picks = _pick_diverse(
            cats_with_apps[chosen_cat],
            4,
            used_ids=used_ids,
            owner_counts=owner_counts,
            max_per_owner=1,
            max_q_series=1,
        )
        if cat_picks:
            c_title, c_sub = t_category_tagline(chosen_cat, loc)
            cards.append(
                ExploreCardOut(
                    id=-105,
                    card_type="collection_grid",
                    eyebrow="",
                    title=c_title,
                    subtitle=c_sub,
                    cover_url=_resolve_editorial_cover(
                        CATEGORY_EDITORIAL_COVERS.get(chosen_cat, "/media/explore/covers/cat_games.jpg"),
                        cat_picks[0],
                    ),
                    accent_color=CATEGORY_PALETTE.get(chosen_cat, "#0A59F7"),
                    target_devices=["phone", "tablet", "pc_2in1"],
                    app_ids=[a.id for a in cat_picks],
                    apps=[_to_preview(a, device, lang=loc) for a in cat_picks],
                    action_label=ui_t("all", loc),
                    action_target=cat_picks[0].slug,
                    sort_order=ALGO_DEFAULT_SORT_ORDERS[-105],
                    is_published=True,
                    published_at=now,
                    age_days=0,
                    feed_bucket="today",
                    source="algorithmic",
                    created_at=now,
                    updated_at=now,
                )
            )

    # 5. Recently Updated / Fresh Gems Horizontal Carousel (`horizontal_carousel`)
    fresh_pool = sorted(
        [a for a in catalog if a.icon_url],
        key=lambda a: (
            (_as_utc(a.releases[0].published_at or a.releases[0].created_at) if a.releases else _as_utc(a.published_at))
            or datetime(2020, 1, 1, tzinfo=timezone.utc),
            float(a.composite_rating or 0.0),
        ),
        reverse=True,
    )
    fresh_owner_counts: dict[str, int] = {}
    fresh_picks = _pick_diverse(
        fresh_pool,
        8,
        used_ids=set(used_ids),
        owner_counts=fresh_owner_counts,
        max_per_owner=1,
        max_q_series=2,
    )
    if fresh_picks:
        cards.append(
            ExploreCardOut(
                id=-106,
                card_type="horizontal_carousel",
                eyebrow="",
                title=ui_t("card_fresh_title", loc),
                subtitle=ui_t("card_fresh_sub", loc),
                cover_url=_resolve_editorial_cover(
                    SLOT_FRESH_UPDATES_COVER,
                    fresh_picks[0],
                ),
                accent_color="#0284C7",
                target_devices=["phone", "tablet", "pc_2in1"],
                app_ids=[a.id for a in fresh_picks],
                apps=[_to_preview(a, device, lang=loc) for a in fresh_picks],
                action_label=ui_t("more", loc),
                action_target="apps",
                sort_order=ALGO_DEFAULT_SORT_ORDERS[-106],
                is_published=True,
                published_at=now,
                age_days=0,
                feed_bucket="today",
                source="algorithmic",
                created_at=now,
                updated_at=now,
            )
        )

    # 6. Community Leaderboard (`rank_chart`, top 5 diverse hot apps across the ecosystem)
    hot_pool = sorted(
        [a for a in catalog if a.icon_url],
        key=lambda a: (a.download_count * 5 + a.github_stars, float(a.composite_rating or 0.0)),
        reverse=True,
    )
    hot_owner_counts: dict[str, int] = {}
    hot_picks = _pick_diverse(
        hot_pool,
        5,
        used_ids=set(),
        owner_counts=hot_owner_counts,
        max_per_owner=1,
        max_q_series=1,
    )
    if hot_picks:
        cards.append(
            ExploreCardOut(
                id=-107,
                card_type="rank_chart",
                eyebrow="",
                title=ui_t("card_charts_title", loc),
                subtitle=ui_t("card_charts_sub", loc),
                cover_url=_resolve_editorial_cover(CHARTS_EDITORIAL_COVER, hot_picks[0]),
                accent_color="#182431",
                target_devices=["phone", "tablet", "pc_2in1"],
                app_ids=[a.id for a in hot_picks],
                apps=[_to_preview(a, device, lang=loc) for a in hot_picks],
                action_label=ui_t("view_all_charts", loc),
                action_target="apps",
                sort_order=ALGO_DEFAULT_SORT_ORDERS[-107],
                is_published=True,
                published_at=now,
                age_days=0,
                feed_bucket="today",
                source="algorithmic",
                created_at=now,
                updated_at=now,
            )
        )

    # 7. Second Rotating Category Shelf (3 apps, e.g., Developer / Reading / Media)
    if len(eligible_cats) >= 2:
        second_cat = eligible_cats[(day_ordinal + 1) % len(eligible_cats)]
        sec_picks = _pick_diverse(
            cats_with_apps[second_cat],
            3,
            used_ids=used_ids,
            owner_counts=owner_counts,
            max_per_owner=1,
            max_q_series=1,
        )
        if sec_picks:
            s_title, s_sub = t_category_tagline(second_cat, loc)
            cards.append(
                ExploreCardOut(
                    id=-108,
                    card_type="app_list_shelf",
                    eyebrow="",
                    title=s_title,
                    subtitle=s_sub,
                    cover_url=_resolve_editorial_cover(
                        CATEGORY_EDITORIAL_COVERS.get(second_cat, "/media/explore/covers/cat_lifestyle.jpg"),
                        sec_picks[0],
                    ),
                    accent_color=CATEGORY_PALETTE.get(second_cat, "#7C3AED"),
                    target_devices=["phone", "tablet", "pc_2in1"],
                    app_ids=[a.id for a in sec_picks],
                    apps=[_to_preview(a, device, lang=loc) for a in sec_picks],
                    action_label=ui_t("install", loc),
                    action_target=sec_picks[0].slug,
                    sort_order=ALGO_DEFAULT_SORT_ORDERS[-108],
                    is_published=True,
                    published_at=now,
                    age_days=0,
                    feed_bucket="today",
                    source="algorithmic",
                    created_at=now,
                    updated_at=now,
                )
            )

    return cards

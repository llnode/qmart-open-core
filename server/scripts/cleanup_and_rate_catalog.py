#!/usr/bin/env python3
"""One-shot live catalog hygiene & rating backfill on Qmart server DB.

1. Strips redundant '> 开源鸿蒙原生应用 · 仓库：...' and '> 包名：...' header lines from description.
2. Re-extracts concise, functional one-line subtitles (removing '由xxx开发' / '开源自...' boilerplate)
   for unclaimed auto-crawled apps (never clobbering claimed apps or original 6 curated apps id <= 7).
3. Computes & stores composite_rating & community_rating for ALL published apps.
4. Seeds multi-hero StoreBanners for apps_top (5 banners) and each of the 8 categories (2 banners each)
   if not already present.
"""
from __future__ import annotations

import sys
from pathlib import Path

SERVER_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SERVER_DIR))

from sqlalchemy import desc, select
from sqlalchemy.orm import selectinload

from qmart.config import SUPPORTED_CATEGORIES
from qmart.database import Base, SessionLocal, engine, ensure_schema_columns
from qmart.models import AppListing, StoreBanner
from qmart.rating_engine import (
    extract_concise_subtitle,
    recalculate_app_rating,
    strip_redundant_description_header,
)
from qmart.routers.storefront import CATEGORY_ACCENTS

PROTECTED_COPY_IDS = {1, 2, 3, 4, 5, 6, 7}


def main() -> None:
    Base.metadata.create_all(bind=engine)
    ensure_schema_columns()

    cleaned_desc = 0
    cleaned_sub = 0
    rated = 0

    with SessionLocal() as db:
        apps = db.scalars(
            select(AppListing).options(
                selectinload(AppListing.releases),
                selectinload(AppListing.media_items),
            )
        ).all()

        for app in apps:
            if app.id not in PROTECTED_COPY_IDS and not app.is_claimed:
                new_desc = strip_redundant_description_header(app.description or "")
                if new_desc != (app.description or ""):
                    app.description = new_desc
                    cleaned_desc += 1
                new_sub = extract_concise_subtitle(
                    name=app.name,
                    raw_subtitle=app.subtitle or "",
                    raw_description=app.description or "",
                    category=app.category,
                )
                if new_sub and new_sub != (app.subtitle or ""):
                    app.subtitle = new_sub[:200]
                    cleaned_sub += 1

            recalculate_app_rating(db, app)
            rated += 1

        # Seed default multi-hero StoreBanners if table is empty
        existing_banners = db.scalars(select(StoreBanner)).all()
        seeded_banners = 0
        if not existing_banners:
            # Top 5 apps_top banners: curated flagship apps + top killer apps
            published = db.scalars(
                select(AppListing)
                .options(selectinload(AppListing.media_items))
                .where(AppListing.status == "published")
                .order_by(
                    desc(AppListing.is_featured),
                    AppListing.featured_rank.asc(),
                    desc(AppListing.composite_rating),
                    desc(AppListing.github_stars),
                )
            ).all()

            def pick_cover(a: AppListing) -> str | None:
                imgs = [m for m in a.media_items if m.media_kind == "image"]
                return imgs[0].url if imgs else a.icon_url

            # Pick 5 diverse apps for Apps Home Top Multi-Hero
            chosen_top: list[AppListing] = []
            seen_ids: set[int] = set()
            for a in published:
                if a.id in seen_ids:
                    continue
                if a.id in {2, 3, 5, 7} or a.is_killer_app:
                    chosen_top.append(a)
                    seen_ids.add(a.id)
                if len(chosen_top) >= 5:
                    break

            for idx, a in enumerate(chosen_top):
                db.add(
                    StoreBanner(
                        scope="apps_top",
                        category=None,
                        eyebrow="重磅精选" if idx == 0 else "编辑力荐",
                        title=a.name,
                        subtitle=a.subtitle or f"{a.category}精选鸿蒙应用",
                        cover_url=pick_cover(a),
                        accent_color=CATEGORY_ACCENTS.get(a.category, "#0A59F7"),
                        app_id=a.id,
                        sort_order=(idx + 1) * 10,
                        is_published=True,
                    )
                )
                seeded_banners += 1

            # Seed 2 top banners per category
            for cat in SUPPORTED_CATEGORIES:
                cat_apps = [a for a in published if a.category == cat][:2]
                for idx, a in enumerate(cat_apps):
                    db.add(
                        StoreBanner(
                            scope="category_top",
                            category=cat,
                            eyebrow=f"{cat} · 重磅推荐",
                            title=a.name,
                            subtitle=a.subtitle or f"{cat}人气鸿蒙应用",
                            cover_url=pick_cover(a),
                            accent_color=CATEGORY_ACCENTS.get(cat, "#0A59F7"),
                            app_id=a.id,
                            sort_order=(idx + 1) * 10,
                            is_published=True,
                        )
                    )
                    seeded_banners += 1

        db.commit()

    print(
        f"CLEANUP_COMPLETE: total_rated={rated}, cleaned_desc={cleaned_desc}, "
        f"cleaned_sub={cleaned_sub}, seeded_banners={seeded_banners}"
    )


if __name__ == "__main__":
    main()

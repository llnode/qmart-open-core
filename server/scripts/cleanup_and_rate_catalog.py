#!/usr/bin/env python3
"""Catalog hygiene & rating backfill script for Qmart Open Core.

1. Strips redundant header quote lines and re-extracts concise functional one-line subtitles
   ONLY for published, non-developer-owned (curated/unclaimed) listings so developer-authored
   copy is never overwritten.
2. Recalculates `composite_rating` & `community_rating` for all published apps.
3. Seeds default multi-hero `StoreBanner` entries dynamically from top published apps when
   the `store_banners` table is empty (zero hardcoded production primary keys).
"""
from __future__ import annotations

import sys
from pathlib import Path

SERVER_DIR = Path(__file__).resolve().parent.parent
if str(SERVER_DIR) not in sys.path:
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
from qmart.serializers import is_developer_owned_app


def main() -> None:
    Base.metadata.create_all(bind=engine, checkfirst=True)
    ensure_schema_columns()

    cleaned_desc = 0
    cleaned_sub = 0
    rated = 0

    with SessionLocal() as db:
        apps = db.scalars(
            select(AppListing).options(
                selectinload(AppListing.developer),
                selectinload(AppListing.releases),
                selectinload(AppListing.media_items),
            )
        ).all()

        for app in apps:
            # Never overwrite copy on developer-submitted/claimed listings or unpublished drafts.
            if app.status == "published" and not is_developer_owned_app(app):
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

            if app.status == "published":
                recalculate_app_rating(db, app)
                rated += 1

        # Seed default multi-hero StoreBanners dynamically when the table is empty.
        existing_banners = db.scalars(select(StoreBanner)).all()
        seeded_banners = 0
        if not existing_banners:
            published = db.scalars(
                select(AppListing)
                .options(selectinload(AppListing.media_items))
                .where(AppListing.status == "published")
                .order_by(
                    desc(AppListing.is_featured),
                    desc(AppListing.is_killer_app),
                    AppListing.featured_rank.asc(),
                    desc(AppListing.composite_rating),
                    desc(AppListing.github_stars),
                )
            ).all()

            def pick_cover(a: AppListing) -> str | None:
                if a.hero_cover_url:
                    return a.hero_cover_url
                imgs = [m for m in a.media_items if m.media_kind == "image"]
                return imgs[0].url if imgs else a.icon_url

            # Pick top 5 published apps dynamically (featured/killer/top-rated first).
            chosen_top = published[:5]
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

            # Seed up to 2 top banners per category.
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

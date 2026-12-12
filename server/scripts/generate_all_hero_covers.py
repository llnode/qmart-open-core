#!/usr/bin/env python3
"""Backfill tailored App Detail top background images (`hero_cover_url`) for apps in Qmart Open Core.

Usage (from `server/`):
    python3 scripts/generate_all_hero_covers.py
    python3 scripts/generate_all_hero_covers.py --force-generated

Safety invariant:
  - Previous cover files on disk are unlinked ONLY AFTER `db.commit()` succeeds so an
    interrupted batch or DB error never deletes still-referenced media assets.
"""
from __future__ import annotations

import argparse
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

SERVER_DIR = Path(__file__).resolve().parents[1]
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

from sqlalchemy import select

from qmart.database import Base, SessionLocal, engine, ensure_schema_columns
from qmart.hero_cover_generator import (
    _resolve_local_icon_bytes,
    remove_stored_media_file,
    render_app_hero_cover_bytes,
    save_hero_cover_bytes,
)
from qmart.models import AppListing, utcnow


def _render_job(row: tuple[int, str, str, str, str, str, str | None, str | None]) -> tuple[int, bytes, str, str]:
    app_id, slug, name, subtitle, description, category, theme_color, icon_url = row
    icon_bytes = _resolve_local_icon_bytes(icon_url)
    jpeg_bytes, domain, resolved_theme = render_app_hero_cover_bytes(
        app_id=app_id,
        slug=slug,
        name=name,
        subtitle=subtitle,
        description=description,
        category=category,
        theme_color=theme_color,
        icon_bytes=icon_bytes,
    )
    return app_id, jpeg_bytes, domain, resolved_theme


def _flush_pending_removals(urls: list[str]) -> None:
    for old_url in urls:
        remove_stored_media_file(old_url)
    urls.clear()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate bespoke hero cover images for Qmart apps.")
    parser.add_argument(
        "--force-generated",
        action="store_true",
        help="Regenerate even if an auto-generated cover already exists (never overwrites custom uploads).",
    )
    parser.add_argument("--workers", type=int, default=4, help="Parallel Pillow render worker threads.")
    args = parser.parse_args()

    Base.metadata.create_all(bind=engine, checkfirst=True)
    ensure_schema_columns()

    t0 = time.perf_counter()
    with SessionLocal() as db:
        apps = db.scalars(select(AppListing).order_by(AppListing.id.asc())).all()
        total = len(apps)
        skipped_custom = 0
        skipped_existing = 0
        jobs: list[tuple[int, str, str, str, str, str, str | None, str | None]] = []
        by_id: dict[int, AppListing] = {}

        for app in apps:
            by_id[app.id] = app
            if app.hero_cover_source in {"custom", "ai"} and app.hero_cover_url:
                skipped_custom += 1
                continue
            if not args.force_generated and app.hero_cover_source == "generated" and app.hero_cover_url:
                skipped_existing += 1
                continue
            jobs.append(
                (
                    app.id,
                    app.slug,
                    app.name,
                    app.subtitle or "",
                    app.description or "",
                    app.category or "效率工具",
                    app.theme_color,
                    app.icon_url,
                )
            )

        print(
            f"[hero-backfill] total_apps={total} to_generate={len(jobs)} "
            f"skipped_custom={skipped_custom} skipped_existing={skipped_existing}"
        )

        domain_counts: dict[str, int] = {}
        generated = 0
        failed = 0
        now = utcnow()
        pending_removals: list[str] = []

        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
            futs = [pool.submit(_render_job, job) for job in jobs]
            for fut in as_completed(futs):
                try:
                    app_id, jpeg_bytes, domain, resolved_theme = fut.result()
                    app = by_id[app_id]
                    old_url = app.hero_cover_url
                    app.hero_cover_url = save_hero_cover_bytes(app_id, jpeg_bytes, ".jpg")
                    app.hero_cover_source = "generated"
                    if resolved_theme and (not app.theme_color or app.theme_color.upper() == "#0A59F7"):
                        app.theme_color = resolved_theme
                    app.updated_at = now
                    if old_url and old_url != app.hero_cover_url:
                        pending_removals.append(old_url)
                    domain_counts[domain] = domain_counts.get(domain, 0) + 1
                    generated += 1
                    if generated % 50 == 0 or generated == len(jobs):
                        db.commit()
                        # Unlink superseded covers ONLY after DB commit succeeds.
                        _flush_pending_removals(pending_removals)
                        print(f"[hero-backfill] progress {generated}/{len(jobs)} ({time.perf_counter() - t0:.1f}s)")
                except Exception as exc:
                    db.rollback()
                    pending_removals.clear()
                    failed += 1
                    print(f"[hero-backfill] ERROR: {exc}")

        db.commit()
        _flush_pending_removals(pending_removals)

    elapsed = time.perf_counter() - t0
    print(f"[hero-backfill] DONE generated={generated} failed={failed} elapsed={elapsed:.1f}s")
    print("[hero-backfill] domain distribution:", dict(sorted(domain_counts.items(), key=lambda kv: -kv[1])))


if __name__ == "__main__":
    main()

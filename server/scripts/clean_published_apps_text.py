"""Safe retroactive text cleaner for published Qmart apps and releases.

Cleans raw GitHub HTML tags, comments, style/script blocks, and badge/analytics
noise from published AppListing descriptions/subtitles and AppRelease release notes.
Defaults to --dry-run (no DB mutations); pass --apply to persist changes.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from qmart.database import Base, SessionLocal, engine, ensure_schema_columns
from qmart.models import AppListing
from qmart.text_cleaner import (
    clean_github_markdown_for_reading,
    clean_plain_subtitle,
    contains_raw_html,
    needs_subtitle_cleaning,
)


def clean_published_apps_text(db: Session, *, apply: bool = False) -> dict[str, int | bool]:
    """Clean description, polluted subtitles, and release_notes across all published apps."""
    apps = db.scalars(
        select(AppListing)
        .options(selectinload(AppListing.releases))
        .where(AppListing.status == "published")
        .order_by(AppListing.id.asc())
    ).all()

    apps_checked = 0
    apps_updated = 0
    subtitles_updated = 0
    releases_checked = 0
    releases_updated = 0
    remaining_html_apps = 0
    remaining_html_releases = 0

    for app in apps:
        apps_checked += 1

        orig_desc = app.description or ""
        new_desc = orig_desc
        if orig_desc.strip():
            cleaned_desc = clean_github_markdown_for_reading(orig_desc)
            if len(cleaned_desc.strip()) < 5:
                cleaned_desc = orig_desc.strip()
            new_desc = cleaned_desc

        orig_sub = app.subtitle or ""
        new_sub = orig_sub
        subtitle_changed = False
        if orig_sub.strip() and needs_subtitle_cleaning(orig_sub):
            cleaned_sub = clean_plain_subtitle(orig_sub, max_length=200)
            if cleaned_sub and cleaned_sub != orig_sub:
                new_sub = cleaned_sub
                subtitle_changed = True

        desc_changed = new_desc != orig_desc
        if desc_changed or subtitle_changed:
            apps_updated += 1
            if subtitle_changed:
                subtitles_updated += 1
            if apply:
                if desc_changed:
                    app.description = new_desc
                if subtitle_changed:
                    app.subtitle = new_sub

        if contains_raw_html(new_desc) or contains_raw_html(new_sub):
            remaining_html_apps += 1

        for rel in app.releases:
            releases_checked += 1
            orig_notes = rel.release_notes or ""
            new_notes = orig_notes
            if orig_notes.strip():
                new_notes = clean_github_markdown_for_reading(orig_notes)
            if new_notes != orig_notes:
                releases_updated += 1
                if apply:
                    rel.release_notes = new_notes
            if contains_raw_html(new_notes):
                remaining_html_releases += 1

    if apply:
        db.commit()

    return {
        "applied": apply,
        "apps_checked": apps_checked,
        "apps_updated": apps_updated,
        "subtitles_updated": subtitles_updated,
        "releases_checked": releases_checked,
        "releases_updated": releases_updated,
        "remaining_html_apps": remaining_html_apps,
        "remaining_html_releases": remaining_html_releases,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Clean raw GitHub HTML/badges in published Qmart apps and releases"
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument("--dry-run", action="store_true", help="Preview updates without committing (default)")
    mode_group.add_argument("--apply", action="store_true", help="Persist cleaned updates to the database")
    args = parser.parse_args()

    Base.metadata.create_all(bind=engine)
    ensure_schema_columns()

    with SessionLocal() as db:
        summary = clean_published_apps_text(db, apply=bool(args.apply))
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

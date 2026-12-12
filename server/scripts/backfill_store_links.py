"""Scan app descriptions and optional JSON overrides to backfill verified Huawei AppGallery & AppTest URLs.

Usage:
    python3 scripts/backfill_store_links.py
    python3 scripts/backfill_store_links.py --links-json ./data/verified_store_links.json

Optional JSON file schema (or set `QMART_VERIFIED_LINKS_JSON`):
    {
      "my-app-slug": {
        "appgallery_url": "https://appgallery.huawei.com/app/detail?id=com.example.app",
        "apptest_url": "https://appgallery.huawei.com/apptest/..."
      }
    }
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sqlalchemy import select

from qmart.database import Base, SessionLocal, engine, ensure_schema_columns
from qmart.models import AppListing
from qmart.serializers import extract_huawei_store_links, normalize_huawei_store_url


def _load_verified_links(json_path: str | None) -> dict[str, tuple[str | None, str | None]]:
    """Load optional operator-supplied official store URL overrides from a local JSON file."""
    path_str = (json_path or os.getenv("QMART_VERIFIED_LINKS_JSON", "")).strip()
    if not path_str:
        return {}
    p = Path(path_str).expanduser().resolve()
    if not p.is_file():
        raise FileNotFoundError(f"Verified store links JSON file not found: {p}")

    raw = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Verified store links JSON root must be an object mapping slug -> link entry")

    out: dict[str, tuple[str | None, str | None]] = {}
    for slug, entry in raw.items():
        slug_key = str(slug).strip().lower()
        if not slug_key:
            continue
        if isinstance(entry, dict):
            ag = normalize_huawei_store_url(entry.get("appgallery_url"), reject_placeholders=True)
            at = normalize_huawei_store_url(entry.get("apptest_url"), reject_placeholders=True)
            out[slug_key] = (ag, at)
        elif isinstance(entry, (list, tuple)) and len(entry) == 2:
            ag = normalize_huawei_store_url(str(entry[0]) if entry[0] else None, reject_placeholders=True)
            at = normalize_huawei_store_url(str(entry[1]) if entry[1] else None, reject_placeholders=True)
            out[slug_key] = (ag, at)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Backfill verified Huawei AppGallery & AppTest links.")
    parser.add_argument(
        "--links-json",
        default=None,
        help="Optional JSON file mapping app slugs to verified AppGallery / AppTest URLs (or set QMART_VERIFIED_LINKS_JSON).",
    )
    args = parser.parse_args()

    Base.metadata.create_all(bind=engine, checkfirst=True)
    ensure_schema_columns()

    verified_overrides = _load_verified_links(args.links_json)
    ag_count = 0
    at_count = 0

    with SessionLocal() as db:
        apps = db.scalars(select(AppListing).order_by(AppListing.id.asc())).all()
        for app in apps:
            ag, at = extract_huawei_store_links(app.description)
            known = verified_overrides.get((app.slug or "").lower())
            if known:
                ag = known[0] or ag
                at = known[1] or at
            changed = False
            if ag and not app.appgallery_url:
                app.appgallery_url = ag
                changed = True
            if at and not app.apptest_url:
                app.apptest_url = at
                changed = True
            if app.appgallery_url:
                ag_count += 1
            if app.apptest_url:
                at_count += 1
            if changed:
                print(
                    f"[LINKED] #{app.id:03d} {app.slug}: "
                    f"appgallery={app.appgallery_url!r} apptest={app.apptest_url!r}"
                )
        db.commit()
    print(f"Done: total apps with appgallery_url={ag_count}, apptest_url={at_count}")


if __name__ == "__main__":
    main()

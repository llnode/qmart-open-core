"""Scan all app descriptions and backfill verified Huawei AppGallery & AppTest URLs."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sqlalchemy import select

from qmart.database import SessionLocal, ensure_schema_columns
from qmart.models import AppListing
from qmart.serializers import extract_huawei_store_links

# Explicitly verified store / AppTest links for first-party apps
KNOWN_VERIFIED_LINKS: dict[str, tuple[str | None, str | None]] = {
    "qly": (None, "https://appgallery.huawei.com/apptest/join/af6890c9b87e86b81b95e25669651875"),
}


def main() -> None:
    ensure_schema_columns()
    ag_count = 0
    at_count = 0
    with SessionLocal() as db:
        apps = db.scalars(select(AppListing).order_by(AppListing.id.asc())).all()
        for app in apps:
            ag, at = extract_huawei_store_links(app.description)
            known = KNOWN_VERIFIED_LINKS.get((app.slug or "").lower())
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
                print(f"[LINKED] #{app.id:03d} {app.slug}: appgallery={app.appgallery_url!r} apptest={app.apptest_url!r}")
        db.commit()
    print(f"Done: total apps with appgallery_url={ag_count}, apptest_url={at_count}")


if __name__ == "__main__":
    main()

"""Live catalog safety & authenticity audit script.

Runs anti-poisoning text moderation, image moderation, and anti-forgery checks across all
published apps in Qmart's database. Defaults to --dry-run so findings can be reviewed before
applying automated takedowns (--apply).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from qmart.content_safety import audit_existing_app
from qmart.database import Base, SessionLocal, engine, ensure_schema_columns
from qmart.models import AppListing


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit published Qmart catalog for poisoning/NSFW/forgery")
    parser.add_argument("--apply", action="store_true", help="Actually unpublish violating apps and log events")
    args = parser.parse_args()

    Base.metadata.create_all(bind=engine)
    ensure_schema_columns()

    findings: list[dict[str, object]] = []
    with SessionLocal() as db:
        apps = db.scalars(
            select(AppListing)
            .options(selectinload(AppListing.releases), selectinload(AppListing.media_items))
            .where(AppListing.status == "published")
            .order_by(AppListing.id.asc())
        ).all()
        for app in apps:
            verdict = audit_existing_app(
                db,
                app,
                apply_takedown=args.apply,
                trigger_source="cli_catalog_audit",
            )
            if not verdict.allowed:
                findings.append(
                    {
                        "id": app.id,
                        "slug": app.slug,
                        "name": app.name,
                        "bundle_name": app.bundle_name,
                        "github_repo": app.github_repo,
                        "category": verdict.category,
                        "action": verdict.action,
                        "score": verdict.score,
                        "reason": verdict.reason,
                        "evidence": verdict.evidence,
                    }
                )
        if args.apply:
            db.commit()

        print(
            json.dumps(
                {
                    "scanned": len(apps),
                    "flagged": len(findings),
                    "applied": args.apply,
                    "findings": findings,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

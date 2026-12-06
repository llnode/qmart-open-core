#!/usr/bin/env python3
"""Repair blank-in-light-mode app icons across the live Qmart catalog and backfill `theme_color`.

Strategy (fast, safe, idempotent):
1. Scans every published AppListing in DB.
2. Evaluates existing stored icon on Light Mode (white background):
   - If icon is missing, 100% transparent, or >90% near-white on white background (e.g., uncomposited
     HarmonyOS `layered-image` white foreground extracted without Pillow):
     a) Downloads the latest release HAP/APP/ZIP (up to 80 MB) and re-parses with the upgraded
        `hap_parser.inspect_package_file` (which composites `background` + `foreground` via Pillow,
        resolves `$color:...`, prefers `resources/base/media/`, and checks Light Mode visibility).
     b) If download fails or HAP truly only ships a white-on-transparent glyph, composites the
        existing white glyph onto a crisp dark-slate HarmonyOS backdrop so it is NEVER blank in Light Mode.
3. Extracts dominant `theme_color` (#RRGGBB) from every valid icon and stores it on `app_listings.theme_color`.
"""
from __future__ import annotations

import concurrent.futures
import sys
import tempfile
import uuid
from pathlib import Path

import httpx
from sqlalchemy import select
from sqlalchemy.orm import selectinload

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from qmart.config import STORAGE_DIR
from qmart.database import SessionLocal, ensure_schema_columns
from qmart.hap_parser import (
    _compose_white_fg_backdrop,
    _icon_light_visibility,
    extract_theme_color,
    inspect_package_file,
)
from qmart.models import AppListing, utcnow

MIME_TO_EXT = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
}

MAX_DOWNLOAD_BYTES = 95 * 1024 * 1024


def _load_existing_icon_bytes(icon_url: str | None) -> bytes | None:
    if not icon_url:
        return None
    if icon_url.startswith("/media/"):
        rel = icon_url[len("/media/") :]
        p = STORAGE_DIR / rel
        if p.is_file():
            try:
                return p.read_bytes()
            except OSError:
                return None
    return None


def _needs_icon_repair(raw: bytes | None) -> tuple[bool, str]:
    if not raw:
        return True, "missing"
    non_white, opaque, white_fg = _icon_light_visibility(raw)
    if opaque < 0.03:
        return True, f"empty_transparent(opaque={opaque:.2f})"
    if non_white < 0.12 and (opaque < 0.65 or white_fg > 0.02):
        return True, f"blank_in_light(non_white={non_white:.2f},opaque={opaque:.2f},white_fg={white_fg:.2f})"
    return False, "ok"


def _download_and_extract(app_id: int, slug: str, asset_url: str, asset_name: str) -> tuple[int, str, bytes | None, str | None, str]:
    if not asset_url or not asset_url.startswith(("http://", "https://")):
        return app_id, slug, None, None, "no_url"
    try:
        with tempfile.TemporaryDirectory(prefix="qmart-fix-icon-") as tmp:
            dest = Path(tmp) / (asset_name or "pkg.hap")
            total = 0
            with httpx.Client(timeout=25.0, follow_redirects=True) as client:
                with client.stream("GET", asset_url, headers={"User-Agent": "Qmart-IconRepair/1.0"}) as resp:
                    if resp.status_code != 200:
                        return app_id, slug, None, None, f"http_{resp.status_code}"
                    cl = resp.headers.get("content-length")
                    if cl and cl.isdigit() and int(cl) > MAX_DOWNLOAD_BYTES:
                        return app_id, slug, None, None, "too_large"
                    with dest.open("wb") as fh:
                        for chunk in resp.iter_bytes(256 * 1024):
                            total += len(chunk)
                            if total > MAX_DOWNLOAD_BYTES:
                                return app_id, slug, None, None, "too_large"
                            fh.write(chunk)
            parsed = inspect_package_file(dest, filename_hint=asset_name or dest.name)
            if parsed.icon_bytes:
                return app_id, slug, parsed.icon_bytes, parsed.icon_mime or "image/png", "re_extracted"
            return app_id, slug, None, None, "no_icon_in_hap"
    except Exception as exc:
        return app_id, slug, None, None, f"err:{str(exc)[:60]}"


def main() -> None:
    ensure_schema_columns()
    with SessionLocal() as db:
        apps = db.scalars(
            select(AppListing)
            .options(selectinload(AppListing.releases))
            .where(AppListing.status == "published")
            .order_by(AppListing.is_featured.desc(), AppListing.download_count.desc(), AppListing.id.asc())
        ).all()

        to_repair: list[tuple[int, str, str, str, bytes | None, str]] = []
        color_updated = 0
        already_ok = 0

        for app in apps:
            existing_raw = _load_existing_icon_bytes(app.icon_url)
            needs, reason = _needs_icon_repair(existing_raw)
            if needs:
                rel0 = app.releases[0] if app.releases else None
                to_repair.append(
                    (
                        app.id,
                        app.slug,
                        rel0.asset_url if rel0 else "",
                        rel0.asset_name if rel0 else "",
                        existing_raw,
                        reason,
                    )
                )
            else:
                already_ok += 1
                if existing_raw and not app.theme_color:
                    app.theme_color = extract_theme_color(existing_raw)
                    color_updated += 1

        db.commit()
        print(f"Scanned {len(apps)} published apps: ok={already_ok}, needs_repair={len(to_repair)}, colors_backfilled={color_updated}", flush=True)

        re_extracted_ok = 0
        backdrop_fixed = 0
        still_missing = 0

        # Parallel download + re-extract (bounded to 8 workers so GitHub doesn't throttle)
        results: dict[int, tuple[bytes | None, str | None, str]] = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            futs = [
                pool.submit(_download_and_extract, aid, slug, url, aname)
                for aid, slug, url, aname, _, _ in to_repair
            ]
            for fut in concurrent.futures.as_completed(futs):
                aid, slug, ibytes, imime, status = fut.result()
                results[aid] = (ibytes, imime, status)

        app_by_id = {a.id: a for a in apps}
        for aid, slug, _url, _aname, old_raw, reason in to_repair:
            app = app_by_id[aid]
            ibytes, imime, status = results.get(aid, (None, None, "skipped"))

            final_bytes: bytes | None = None
            final_mime = "image/png"
            if ibytes:
                nw, op, _ = _icon_light_visibility(ibytes)
                if nw >= 0.08 and op >= 0.05:
                    final_bytes = ibytes
                    final_mime = imime or "image/png"
                    re_extracted_ok += 1

            # Fallback: if HAP download failed or still white-on-transparent, synthesize crisp dark backdrop behind existing glyph
            if final_bytes is None and old_raw:
                _nw, op, wf = _icon_light_visibility(old_raw)
                if op >= 0.02 and wf >= 0.01:
                    backed = _compose_white_fg_backdrop(old_raw)
                    if backed:
                        final_bytes = backed
                        final_mime = "image/png"
                        backdrop_fixed += 1

            if final_bytes:
                ext = MIME_TO_EXT.get(final_mime, ".png")
                rel_path = Path("icons") / str(app.id) / f"repaired_{uuid.uuid4().hex[:10]}{ext}"
                abs_path = STORAGE_DIR / rel_path
                abs_path.parent.mkdir(parents=True, exist_ok=True)
                abs_path.write_bytes(final_bytes)
                app.icon_url = f"/media/{rel_path.as_posix()}"
                app.theme_color = extract_theme_color(final_bytes)
                app.updated_at = utcnow()
            else:
                still_missing += 1
                if not app.theme_color:
                    app.theme_color = "#0A59F7"

        db.commit()
        print(
            f"Repair complete: re_extracted_from_hap={re_extracted_ok}, backdrop_fixed={backdrop_fixed}, still_unresolved={still_missing}",
            flush=True,
        )


if __name__ == "__main__":
    main()

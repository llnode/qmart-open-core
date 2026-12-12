"""Upstream GitHub release freshness checker & Qmart self-update feed.

4-Tier Zero-Quota Release Probe Ladder (`check_single_app_update`):
  - Tier 1 (Zero network calls):
      * Refuse unpublished/taken-down apps immediately (`app.status != "published"`).
      * Short-circuit already-known `hint_tag`s (`already_known`).
      * Deduplicate identical `(app_id, tag)` hints for 60 s and cap distinct unauthenticated
        novel hints per app (max 3 per 60 s) so random-tag floods cannot burn server quota.
      * Enforce 15 s per-app cooldown on routine checks unless staff/owner passes `force=True`.
  - Tier 2 (Zero REST API quota — github.com HTML/Atom):
      * `HEAD https://github.com/{repo}/releases/latest` (302 Location -> tag) or
        `GET https://github.com/{repo}/releases.atom` (supports prereleases & tag prefixes).
      * If the observed latest tag is already indexed, mark checked and stop without calling
        `api.github.com`.
  - Tier 3 (Conditional GitHub REST API):
      * `GET https://api.github.com/repos/{repo}/releases?per_page=10` with `If-None-Match` ETag
        (304 Not Modified does not consume authenticated GitHub REST quota).
  - Tier 4 (Rate-limit-free authoritative web fallback):
      * If `api.github.com` returns 403/429 (or network error) while we have a verified candidate
        tag, fetch `github.com/{repo}/releases/tag/{tag}` + `/releases/expanded_assets/{tag}` and
        verify prerelease status strictly from GitHub's release-header badge.

Notification & safety invariants:
  - Newly discovered release notes pass `moderate_text_fields()` BEFORE insertion; poisoned
    upstream content triggers immediate `enforce_app_takedown()`.
  - `AppUpdateEvent` and push notifications are emitted ONLY when `newest.version_code > old_code`
    (historical backfills or lower version codes are stored silently without false update alerts).
"""
from __future__ import annotations

import asyncio
import logging
import re
import threading
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from typing import Any
from urllib.parse import quote, unquote

import httpx
from sqlalchemy import asc, desc, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from . import config
from .content_safety import enforce_app_takedown, moderate_text_fields
from .database import SessionLocal
from .github_collector import (
    GitHubCollectorError,
    _github_headers,
    derive_version_code,
    normalize_github_repo,
    parse_github_releases_payload,
)
from .models import AppListing, AppRelease, AppUpdateEvent, PushSubscription, utcnow
from .push_service import notify_subscribers_of_app_update, parse_watched_bundles

logger = logging.getLogger("qmart.updater")

# Module-level flag kept patchable for unit tests while tracking `config.UPDATE_CHECK_ENABLED`.
UPDATE_CHECK_ENABLED = config.UPDATE_CHECK_ENABLED

_qmart_latest_lock = threading.Lock()
_qmart_latest_cache: tuple[float, dict[str, Any]] | None = None

_PER_APP_MIN_COOLDOWN_SEC = 15
_HINT_DEDUP_COOLDOWN_SEC = 60
_HINT_MAX_DISTINCT_PER_APP_WINDOW = 3
_hint_lock = threading.Lock()
_hint_seen_monotonic: dict[tuple[int, str], float] = {}

_INVALID_TAG_RE = re.compile(r"[/\\?#\s\x00-\x1f\x7f]")
_WEB_UA_HEADERS = {
    "User-Agent": "QmartUpdateMonitor/1.0",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


def validate_observed_tag(raw: str) -> str:
    tag = (raw or "").strip()
    if not tag or len(tag) > 128 or ".." in tag or _INVALID_TAG_RE.search(tag):
        raise ValueError("无效的 Release Tag 格式")
    return tag


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _probe_github_latest_tag_zero_quota(
    repo: str,
    *,
    include_prerelease: bool = False,
    tag_prefix: str = "",
    timeout: float = 10.0,
) -> str | None:
    """Tier 2: Zero-API-quota check for the latest GitHub release tag via /releases/latest 302 or releases.atom."""
    try:
        safe_repo = normalize_github_repo(repo)
    except GitHubCollectorError:
        return None

    prefix_clean = (tag_prefix or "").strip().lower()
    try:
        with httpx.Client(timeout=timeout, follow_redirects=False) as client:
            if not include_prerelease and not prefix_clean:
                resp = client.head(f"https://github.com/{safe_repo}/releases/latest", headers=_WEB_UA_HEADERS)
                loc = resp.headers.get("location") or ""
                m = re.search(r"/releases/tag/([^/?#]+)", loc)
                if m:
                    return unquote(m.group(1)).strip()

            # Atom feed supports prereleases & tag prefixes while consuming zero GitHub REST quota.
            atom = client.get(
                f"https://github.com/{safe_repo}/releases.atom",
                headers=_WEB_UA_HEADERS,
                follow_redirects=True,
            )
            if atom.status_code == 200 and atom.text:
                matches = re.findall(r'/releases/tag/([^"\'<>?#\s]+)', atom.text)
                for raw_tag in matches:
                    tag = unquote(raw_tag).strip()
                    if not tag:
                        continue
                    if prefix_clean and not tag.lower().startswith(prefix_clean):
                        continue
                    return tag
    except httpx.HTTPError as exc:
        logger.debug("Zero-quota GitHub probe failed for %s: %s", safe_repo, exc)
    except Exception as exc:
        logger.debug("Zero-quota GitHub probe unexpected error for %s: %s", safe_repo, exc)
    return None


class _MarkdownBodyExtractor(HTMLParser):
    """Extract plain text from GitHub's `<div class="...markdown-body...">` tracking nested `<div>` depth."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._div_depth = 0
        self._done = False
        self._skip_depth = 0
        self._parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self._done:
            return
        t = tag.lower()
        if self._div_depth == 0:
            if t == "div":
                attr_map = {k.lower(): (v or "") for k, v in attrs}
                classes = attr_map.get("class", "").split()
                if "markdown-body" in classes:
                    self._div_depth = 1
            return
        if t == "div":
            self._div_depth += 1
        if t in ("script", "style"):
            self._skip_depth += 1
            return
        if self._skip_depth > 0:
            return
        if t == "li":
            self._parts.append("\n- ")
        elif t == "br":
            self._parts.append("\n")

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self._done or self._div_depth == 0 or self._skip_depth > 0:
            return
        if tag.lower() == "br":
            self._parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if self._done or self._div_depth == 0:
            return
        t = tag.lower()
        if t in ("script", "style") and self._skip_depth > 0:
            self._skip_depth -= 1
            return
        if t == "div":
            self._div_depth -= 1
            if self._div_depth == 0:
                self._done = True
                return
            if self._skip_depth == 0:
                self._parts.append("\n")
        elif self._skip_depth == 0 and t in ("p", "li", "h1", "h2", "h3", "h4", "h5", "h6", "pre", "blockquote", "tr"):
            self._parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._div_depth > 0 and self._skip_depth == 0:
            self._parts.append(data)

    def get_text(self) -> str:
        raw = "".join(self._parts)
        return re.sub(r"\n{3,}", "\n\n", raw).strip()


def _extract_markdown_body_text(page_html: str) -> str:
    """Safely extract full text of GitHub's `markdown-body` container without nested-`</div>` truncation."""
    parser = _MarkdownBodyExtractor()
    try:
        parser.feed(page_html)
        parser.close()
    except Exception:
        pass
    return parser.get_text()


def _verify_github_tag_exists_zero_quota(
    repo: str,
    tag: str,
    *,
    timeout: float = 10.0,
) -> bool:
    """Tier 2b: Validate an unauthenticated hint tag via zero-quota `HEAD /releases/tag/{tag}`."""
    try:
        safe_repo = normalize_github_repo(repo)
    except GitHubCollectorError:
        return False

    clean_tag = (tag or "").strip()
    if not clean_tag:
        return False
    enc_tag = quote(clean_tag, safe="")
    try:
        with httpx.Client(timeout=timeout, follow_redirects=True) as client:
            resp = client.head(
                f"https://github.com/{safe_repo}/releases/tag/{enc_tag}",
                headers=_WEB_UA_HEADERS,
            )
            if resp.status_code == 404:
                return False
            return True
    except httpx.HTTPError as exc:
        logger.debug("Zero-quota GitHub tag HEAD check failed for %s@%s: %s", safe_repo, clean_tag, exc)
        return True
    except Exception as exc:
        logger.debug("Zero-quota GitHub tag HEAD unexpected error for %s@%s: %s", safe_repo, clean_tag, exc)
        return True


def _fetch_github_release_via_web_fallback(
    repo: str,
    tag: str,
    *,
    timeout: float = 12.0,
) -> list[dict[str, Any]] | None:
    """Tier 4: Rate-limit-free authoritative fallback fetching a single verified tag from github.com HTML."""
    try:
        safe_repo = normalize_github_repo(repo)
    except GitHubCollectorError:
        return None

    clean_tag = (tag or "").strip()
    if not clean_tag:
        return None
    enc_tag = quote(clean_tag, safe="")
    try:
        with httpx.Client(timeout=timeout, follow_redirects=True) as client:
            page = client.get(f"https://github.com/{safe_repo}/releases/tag/{enc_tag}", headers=_WEB_UA_HEADERS)
            if page.status_code != 200:
                return None
            page_html = page.text

            # Detect prerelease ONLY via GitHub's release-header warning badge (never arbitrary
            # occurrences of "Pre-release" inside release changelog prose).
            body_idx = page_html.find("markdown-body")
            header_html = page_html[:body_idx] if body_idx > 0 else page_html[:25000]
            is_pre = bool(
                re.search(
                    r'<span[^>]*class="[^"]*\bLabel--warning\b[^"]*"[^>]*>\s*Pre-release\s*</span>',
                    header_html,
                    re.I,
                )
                or re.search(r'data-test-selector="prerelease-badge"', header_html, re.I)
            )

            body_text = _extract_markdown_body_text(page_html)

            pub_match = re.search(r'<relative-time[^>]*datetime="([^"]+)"', page_html, re.I)
            published_at = pub_match.group(1).strip() if pub_match else None

            exp = client.get(f"https://github.com/{safe_repo}/releases/expanded_assets/{enc_tag}", headers=_WEB_UA_HEADERS)
            if exp.status_code != 200:
                return None
            href_pat = re.compile(
                r'href="(/' + re.escape(safe_repo) + r'/releases/download/[^"]+/([^"/]+))"',
                re.I,
            )
            seen_urls: set[str] = set()
            assets: list[dict[str, Any]] = []
            for rel_href, raw_name in href_pat.findall(exp.text):
                full_url = f"https://github.com{rel_href}"
                if full_url in seen_urls:
                    continue
                seen_urls.add(full_url)
                assets.append(
                    {
                        "name": unquote(raw_name),
                        "browser_download_url": full_url,
                        "size": 0,
                    }
                )
            if not assets:
                return None
            return [
                {
                    "id": None,
                    "tag_name": clean_tag,
                    "name": clean_tag,
                    "body": body_text,
                    "draft": False,
                    "prerelease": is_pre,
                    "published_at": published_at,
                    "assets": assets,
                }
            ]
    except Exception as exc:
        logger.debug("Web fallback release fetch failed for %s@%s: %s", safe_repo, clean_tag, exc)
        return None


def _fetch_github_releases_conditional(
    repo: str,
    etag: str | None = None,
    timeout: float = 15.0,
) -> tuple[int, list[dict[str, Any]] | None, str | None]:
    """Tier 3: Conditional GitHub REST API fetch using `If-None-Match` ETag."""
    try:
        safe_repo = normalize_github_repo(repo)
    except GitHubCollectorError:
        return 0, None, etag

    headers = _github_headers()
    if etag:
        headers["If-None-Match"] = etag
    try:
        with httpx.Client(timeout=timeout, follow_redirects=True) as client:
            resp = client.get(
                f"https://api.github.com/repos/{safe_repo}/releases?per_page=10",
                headers=headers,
            )
    except httpx.HTTPError as exc:
        logger.debug("GitHub release check HTTP error for %s: %s", safe_repo, exc)
        return 0, None, etag

    if resp.status_code == 304:
        return 304, None, resp.headers.get("ETag") or etag
    if resp.status_code != 200:
        return resp.status_code, None, etag
    try:
        data = resp.json()
        if not isinstance(data, list):
            return resp.status_code, None, etag
        return 200, data, resp.headers.get("ETag") or etag
    except Exception:
        return resp.status_code, None, etag


def check_single_app_update(
    db: Session,
    app: AppListing,
    *,
    force: bool = False,
    hint_tag: str | None = None,
) -> dict[str, Any]:
    """Run the 4-tier zero-quota probe ladder for one published GitHub-backed app."""
    now = utcnow()
    latest_existing = app.releases[0] if app.releases else None
    old_version = latest_existing.version_name if latest_existing else ""
    old_code = latest_existing.version_code if latest_existing else 0
    existing_tags = {r.tag_name.strip() for r in app.releases if r.tag_name}

    # Tier 1a: Never fetch upstream releases for unpublished, draft, or taken-down listings.
    if app.status != "published":
        return {
            "checked": False,
            "updated": False,
            "reason": "app_not_published",
            "latest_version": old_version,
            "latest_version_code": old_code,
            "new_releases_count": 0,
            "notified_count": 0,
        }

    if not app.github_repo or "/" not in app.github_repo:
        return {
            "checked": False,
            "updated": False,
            "reason": "no_github_repo",
            "latest_version": old_version,
            "latest_version_code": old_code,
            "new_releases_count": 0,
            "notified_count": 0,
        }

    try:
        safe_repo = normalize_github_repo(app.github_repo)
    except GitHubCollectorError:
        return {
            "checked": False,
            "updated": False,
            "reason": "invalid_github_repo",
            "latest_version": old_version,
            "latest_version_code": old_code,
            "new_releases_count": 0,
            "notified_count": 0,
        }

    # Tier 1b: Validate, short-circuit, deduplicate, and throttle crowdsourced `hint_tag`s.
    clean_hint: str | None = None
    if hint_tag is not None:
        clean_hint = validate_observed_tag(hint_tag)
        if clean_hint in existing_tags:
            return {
                "checked": True,
                "updated": False,
                "reason": "already_known",
                "latest_version": old_version,
                "latest_version_code": old_code,
                "new_releases_count": 0,
                "notified_count": 0,
            }
        now_mono = time.monotonic()
        hint_key = (app.id, clean_hint)
        with _hint_lock:
            prev_hint_ts = _hint_seen_monotonic.get(hint_key)
            if not force and prev_hint_ts is not None and (now_mono - prev_hint_ts) < _HINT_DEDUP_COOLDOWN_SEC:
                return {
                    "checked": True,
                    "updated": False,
                    "reason": "hint_recently_checked",
                    "latest_version": old_version,
                    "latest_version_code": old_code,
                    "new_releases_count": 0,
                    "notified_count": 0,
                }
            # Cap distinct unauthenticated novel hints per app in the 60s window to block random-tag DoS.
            if not force:
                recent_for_app = sum(
                    1
                    for (aid, _), ts in _hint_seen_monotonic.items()
                    if aid == app.id and (now_mono - ts) < _HINT_DEDUP_COOLDOWN_SEC
                )
                if recent_for_app >= _HINT_MAX_DISTINCT_PER_APP_WINDOW:
                    return {
                        "checked": True,
                        "updated": False,
                        "reason": "hint_rate_limited",
                        "latest_version": old_version,
                        "latest_version_code": old_code,
                        "new_releases_count": 0,
                        "notified_count": 0,
                    }
            _hint_seen_monotonic[hint_key] = now_mono
            if len(_hint_seen_monotonic) > 1000:
                cutoff = now_mono - _HINT_DEDUP_COOLDOWN_SEC * 2
                stale = [k for k, ts in _hint_seen_monotonic.items() if ts < cutoff]
                for k in stale:
                    _hint_seen_monotonic.pop(k, None)

    # Tier 1c: Per-app cooldown on routine checks (bypassed only by authorized force or novel hint).
    last_chk = _as_utc(app.last_checked_at)
    if (
        not force
        and clean_hint is None
        and last_chk is not None
        and (now - last_chk).total_seconds() < _PER_APP_MIN_COOLDOWN_SEC
    ):
        return {
            "checked": True,
            "updated": False,
            "reason": "recently_checked",
            "latest_version": old_version,
            "latest_version_code": old_code,
            "new_releases_count": 0,
            "notified_count": 0,
        }

    # Tier 2: Zero-quota lightweight tag pre-check before touching api.github.com.
    target_tag: str | None = clean_hint
    if target_tag is None and (not config.GITHUB_TOKEN or not force):
        probed = _probe_github_latest_tag_zero_quota(
            safe_repo,
            include_prerelease=app.include_prerelease,
            tag_prefix=app.release_tag_prefix or "",
        )
        if probed and probed in existing_tags:
            app.last_checked_at = now
            db.commit()
            return {
                "checked": True,
                "updated": False,
                "reason": "not_modified_zero_quota",
                "latest_version": old_version,
                "latest_version_code": old_code,
                "new_releases_count": 0,
                "notified_count": 0,
            }
        if probed:
            target_tag = probed

    # Tier 2b: Validate unauthenticated hint tags via zero-quota HEAD before consuming REST quota.
    if not force and clean_hint is not None:
        if not _verify_github_tag_exists_zero_quota(safe_repo, clean_hint):
            return {
                "checked": True,
                "updated": False,
                "reason": "hint_tag_not_found",
                "latest_version": old_version,
                "latest_version_code": old_code,
                "new_releases_count": 0,
                "notified_count": 0,
            }

    # Tier 3: Conditional REST API check with ETag (preserve ETag whenever not forced).
    status_code, raw_releases, new_etag = _fetch_github_releases_conditional(
        safe_repo,
        etag=None if force else app.github_etag,
    )
    app.last_checked_at = now
    if new_etag:
        app.github_etag = new_etag

    # Tier 4: Authoritative github.com web fallback when REST API is rate-limited (403/429) or fails.
    if (status_code in (0, 403, 429) or (status_code != 304 and not raw_releases)) and target_tag:
        web_releases = _fetch_github_release_via_web_fallback(safe_repo, target_tag)
        if web_releases:
            status_code = 200
            raw_releases = web_releases

    if status_code == 304 or not raw_releases:
        db.commit()
        return {
            "checked": status_code in (200, 304),
            "updated": False,
            "reason": "not_modified" if status_code == 304 else f"http_{status_code}",
            "latest_version": old_version,
            "latest_version_code": old_code,
            "new_releases_count": 0,
            "notified_count": 0,
        }

    collected = parse_github_releases_payload(
        raw_releases,
        include_prerelease=app.include_prerelease,
        tag_or_asset_prefix=app.release_tag_prefix or "",
        limit=10,
    )

    # Anti-poisoning guard on incoming upstream GitHub release notes (auto-takedown if poisoned).
    release_text_fields: dict[str, str | None] = {
        "name": app.name,
        "subtitle": app.subtitle,
        "description": app.description,
    }
    for idx, item in enumerate(collected[:10]):
        release_text_fields[f"release_{idx}_{item.tag_name}"] = f"{item.tag_name}\n{item.release_notes}"
    safety = moderate_text_fields(release_text_fields)
    if not safety.allowed:
        enforce_app_takedown(db, app, safety, trigger_source="periodic_update_check", commit=True)
        return {
            "checked": True,
            "updated": False,
            "reason": "auto_takedown_safety",
            "latest_version": old_version,
            "latest_version_code": old_code,
            "new_releases_count": 0,
            "notified_count": 0,
        }

    existing_keys = {(r.tag_name, r.asset_name) for r in app.releases}
    added: list[AppRelease] = []

    for item in collected:
        key = (item.tag_name, item.asset_name)
        if key in existing_keys:
            continue
        existing_keys.add(key)
        low_name = item.asset_name.lower()
        pkg_kind = (
            "app"
            if low_name.endswith(".app")
            else "zip"
            if low_name.endswith(".zip")
            else "hsp"
            if low_name.endswith(".hsp")
            else "hap"
        )
        rel = AppRelease(
            app_id=app.id,
            github_release_id=item.github_release_id,
            tag_name=item.tag_name,
            version_name=item.version_name,
            version_code=item.version_code,
            release_notes=item.release_notes,
            is_prerelease=item.is_prerelease,
            asset_name=item.asset_name,
            asset_url=item.asset_url,
            asset_size=item.asset_size,
            package_kind=pkg_kind,
            is_signed=False,
            source="github_release",
            published_at=item.published_at,
        )
        db.add(rel)
        added.append(rel)

    notified = 0
    newest_ver = old_version
    newest_code = old_code
    is_upgrade = False

    if added:
        app.updated_at = now
        try:
            db.flush()
        except IntegrityError:
            db.rollback()
            return {
                "checked": True,
                "updated": False,
                "reason": "concurrent_release_sync",
                "latest_version": old_version,
                "latest_version_code": old_code,
                "new_releases_count": 0,
                "notified_count": 0,
            }
        db.refresh(app)
        newest = max(added, key=lambda r: (r.version_code, r.id or 0))

        # Only emit update events & broadcast push alerts for strictly newer version codes
        # (never notify users on historical backfills or downgrades).
        if newest.version_code > old_code:
            is_upgrade = True
            newest_ver = newest.version_name
            newest_code = newest.version_code
            db.add(
                AppUpdateEvent(
                    app_id=app.id,
                    slug=app.slug,
                    app_name=app.name,
                    bundle_name=app.bundle_name,
                    old_version=old_version,
                    new_version=newest.version_name,
                    version_code=newest.version_code,
                    tag_name=newest.tag_name,
                )
            )
            db.commit()
            notified = notify_subscribers_of_app_update(
                db,
                app,
                new_version=newest.version_name,
                version_code=newest.version_code,
                tag_name=newest.tag_name,
            )
        else:
            db.commit()
    else:
        db.commit()

    return {
        "checked": True,
        "updated": len(added) > 0,
        "reason": "new_release_found" if is_upgrade else ("historical_release_backfilled" if added else "up_to_date"),
        "latest_version": newest_ver,
        "latest_version_code": newest_code,
        "new_releases_count": len(added),
        "notified_count": notified,
    }


def run_update_check_batch(batch_size: int | None = None) -> dict[str, int]:
    """Check one rate-limit-safe batch of published GitHub apps, prioritizing watched & featured apps."""
    eff_batch_size = max(1, int(batch_size if batch_size is not None else config.UPDATE_CHECK_BATCH_SIZE))
    checked = 0
    updated = 0
    notified = 0
    with SessionLocal() as db:
        watched_bundles: set[str] = set()
        subs = db.scalars(select(PushSubscription).where(PushSubscription.enabled.is_(True))).all()
        for s in subs:
            watched_bundles.update(parse_watched_bundles(s.watched_bundles_json).keys())

        candidates = db.scalars(
            select(AppListing)
            .options(selectinload(AppListing.releases))
            .where(AppListing.status == "published")
            .where(AppListing.github_repo.is_not(None))
            .where(AppListing.github_repo != "")
            .order_by(asc(AppListing.last_checked_at), desc(AppListing.is_featured), desc(AppListing.download_count))
            .limit(eff_batch_size * 3)
        ).all()

        prioritized = sorted(
            candidates,
            key=lambda a: (
                0 if a.bundle_name in watched_bundles else (1 if a.is_featured else 2),
                _as_utc(a.last_checked_at) or datetime(2000, 1, 1, tzinfo=timezone.utc),
            ),
        )[:eff_batch_size]

        for app in prioritized:
            try:
                res = check_single_app_update(db, app, force=False)
                if res["checked"]:
                    checked += 1
                if res["updated"]:
                    updated += 1
                    notified += int(res.get("notified_count") or 0)
            except Exception as exc:
                logger.warning("Update check failed for %s: %s", app.slug, exc)
    return {"checked": checked, "updated": updated, "notified": notified}


async def periodic_update_loop(stop_event: asyncio.Event) -> None:
    """Optional background asyncio task polling upstream GitHub releases when explicitly enabled."""
    if not (UPDATE_CHECK_ENABLED or config.UPDATE_CHECK_ENABLED):
        return
    try:
        await asyncio.wait_for(stop_event.wait(), timeout=90.0)
        return
    except asyncio.TimeoutError:
        pass

    while not stop_event.is_set():
        try:
            summary = await asyncio.to_thread(run_update_check_batch, config.UPDATE_CHECK_BATCH_SIZE)
            logger.info("Periodic update check batch complete: %s", summary)
        except Exception as exc:
            logger.warning("Periodic update check batch error: %s", exc)
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=float(config.UPDATE_CHECK_INTERVAL_SEC))
        except asyncio.TimeoutError:
            continue


def _derive_qmart_version_code(version_name: str, body: str) -> int:
    """Derive a strictly monotonic versionCode for Qmart self-update releases.

    Uses `100000 + minor * 100 + patch` for `0.<minor>.<patch>` so `0.3.0` (`100300`) is
    strictly greater than `0.2.28` (`100228`).
    """
    vc_match = re.search(r"versionCode[:\s=]+(\d+)", body, re.I)
    if vc_match:
        return int(vc_match.group(1))
    parts = [int(p) for p in re.findall(r"\d+", version_name)[:3]]
    if len(parts) >= 3 and parts[0] == 0 and parts[1] < 100 and parts[2] < 100:
        return 100000 + parts[1] * 100 + parts[2]
    return derive_version_code(version_name)


def _fetch_qmart_latest_via_web(client: httpx.Client, self_repo: str) -> dict[str, Any] | None:
    """Rate-limit-free self-update fallback using github.com/releases/latest redirect + expanded_assets."""
    web_headers = {
        "User-Agent": "QmartUpdateMonitor/1.0",
        "Accept": "text/html,application/xhtml+xml",
    }
    resp = client.get(
        f"https://github.com/{self_repo}/releases/latest?_={int(time.time())}",
        headers=web_headers,
    )
    if resp.status_code != 200:
        return None
    final_url = str(resp.url)
    m_tag = re.search(r"/releases/tag/([^/?#]+)", final_url)
    if not m_tag:
        return None
    tag = m_tag.group(1).strip()
    page_html = resp.text
    version_name = tag.lstrip("vV") or "0.2.0"

    body_text = _extract_markdown_body_text(page_html)

    asset_name = ""
    asset_url = ""
    exp = client.get(f"https://github.com/{self_repo}/releases/expanded_assets/{tag}", headers=web_headers)
    if exp.status_code == 200:
        matches = re.findall(
            r'href="(/' + re.escape(self_repo) + r'/releases/download/[^"]+\.(?:hap|app))"',
            exp.text,
            re.I,
        )
        if matches:
            rel_href = matches[0]
            asset_url = f"https://github.com{rel_href}"
            asset_name = rel_href.rsplit("/", 1)[-1]

    # Open Core never synthesizes an unsigned sideload binary fallback URL.
    if not asset_url and config.QMART_EDITION != "open_core":
        asset_name = f"Qmart-{version_name}-unsigned.hap"
        asset_url = f"https://github.com/{self_repo}/releases/download/{tag}/{asset_name}"

    sha_match = re.search(r"([a-fA-F0-9]{64})", body_text or page_html)
    version_code = _derive_qmart_version_code(version_name, body_text or page_html)
    return {
        "repo": self_repo,
        "tag_name": tag,
        "version_name": version_name,
        "version_code": version_code,
        "release_notes": body_text,
        "html_url": final_url,
        "asset_name": asset_name,
        "asset_url": asset_url,
        "asset_size": 0,
        "sha256": sha_match.group(1).lower() if sha_match else None,
        "published_at": None,
        "source": "github_web",
    }


def get_qmart_latest_release(db: Session, *, force_refresh: bool = False) -> dict[str, Any]:
    """Fetch latest Qmart self-update release from `config.QMART_SELF_REPO` with 5-min TTL cache."""
    global _qmart_latest_cache
    self_repo = (config.QMART_SELF_REPO or "llnode/qmart-open-core").strip()
    self_bundle = (config.QMART_SELF_BUNDLE_NAME or "org.qmart.opencore").strip()

    now_mono = time.monotonic()
    with _qmart_latest_lock:
        if (
            not force_refresh
            and _qmart_latest_cache
            and _qmart_latest_cache[1].get("repo") == self_repo
            and (now_mono - _qmart_latest_cache[0]) < 300.0
        ):
            return _qmart_latest_cache[1]

    headers = _github_headers()
    try:
        with httpx.Client(timeout=12.0, follow_redirects=True) as client:
            resp = client.get(f"https://api.github.com/repos/{self_repo}/releases/latest", headers=headers)
            if resp.status_code == 200:
                rel = resp.json()
                tag = str(rel.get("tag_name") or "").strip()
                body = str(rel.get("body") or "").strip()
                assets = rel.get("assets") or []
                hap_asset = next(
                    (a for a in assets if str(a.get("name", "")).lower().endswith((".hap", ".app"))),
                    assets[0] if assets else None,
                )
                version_name = tag.lstrip("vV") or "0.2.0"
                version_code = _derive_qmart_version_code(version_name, body)
                sha_match = re.search(r"([a-fA-F0-9]{64})", body)
                result = {
                    "repo": self_repo,
                    "tag_name": tag,
                    "version_name": version_name,
                    "version_code": version_code,
                    "release_notes": body,
                    "html_url": str(rel.get("html_url") or f"https://github.com/{self_repo}/releases"),
                    "asset_name": str(hap_asset.get("name") or "") if hap_asset else "",
                    "asset_url": str(hap_asset.get("browser_download_url") or "") if hap_asset else "",
                    "asset_size": int(hap_asset.get("size") or 0) if hap_asset else 0,
                    "sha256": sha_match.group(1).lower() if sha_match else None,
                    "published_at": rel.get("published_at") or rel.get("created_at"),
                    "source": "github",
                }
                with _qmart_latest_lock:
                    _qmart_latest_cache = (time.monotonic(), result)
                return result

            web_result = _fetch_qmart_latest_via_web(client, self_repo)
            if web_result:
                with _qmart_latest_lock:
                    _qmart_latest_cache = (time.monotonic(), web_result)
                return web_result
    except Exception as exc:
        logger.debug("GitHub self-update fetch failed for %s: %s", self_repo, exc)

    with _qmart_latest_lock:
        if _qmart_latest_cache and _qmart_latest_cache[1].get("repo") == self_repo:
            return _qmart_latest_cache[1]

    # Fallback: check local DB for `config.QMART_SELF_BUNDLE_NAME` if seeded.
    qmart_app = db.scalar(
        select(AppListing)
        .options(selectinload(AppListing.releases))
        .where(AppListing.bundle_name == self_bundle)
    )
    if qmart_app and qmart_app.releases:
        r0 = qmart_app.releases[0]
        return {
            "repo": self_repo,
            "tag_name": r0.tag_name,
            "version_name": r0.version_name,
            "version_code": r0.version_code,
            "release_notes": r0.release_notes,
            "html_url": f"https://github.com/{self_repo}/releases",
            "asset_name": r0.asset_name,
            "asset_url": r0.asset_url,
            "asset_size": r0.asset_size,
            "sha256": r0.sha256,
            "published_at": (r0.published_at or r0.created_at).isoformat(),
            "source": "catalog_fallback",
        }

    return {
        "repo": self_repo,
        "tag_name": "v1.0.22",
        "version_name": "1.0.22",
        "version_code": 1002200,
        "release_notes": "",
        "html_url": f"https://github.com/{self_repo}/releases",
        "asset_name": "",
        "asset_url": "",
        "asset_size": 0,
        "sha256": None,
        "published_at": None,
        "source": "default",
    }

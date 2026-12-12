"""Developer self-service & staff-assisted app publishing router for Qmart Open Core.

Security & RBAC invariants enforced here:
  - Cross-app file deletion defense (`A2-03`): `/media/apps/...` hero cover URLs are
    strictly scoped to the owning `app.id`, and every deletion passes `expected_app_id=app.id`.
  - Bounded streaming uploads (`A2-15`): icon, hero cover, screenshot, video, and
    package endpoints enforce hard byte ceilings while streaming chunks so memory
    cannot be exhausted before validation.
  - Content safety & DMCA lock (`A2-07`): text and image moderation runs across manual
    creates, package uploads, manual releases, and GitHub syncs; apps under an active
    upheld DMCA/compliance takedown (`TakedownRequest.status == "taken_down"`) cannot
    self-resubmit, and `[TD-...]` legal review notes are never cleared.
  - Regional Open Core persistence (`A2-11`, `A5-14`): `appgallery_regions` and
    `apptest_regions` are normalized and stored across GitHub import, package upload,
    app creation/edit, and ArkTS store-link updates.
  - Volunteer boundary: community volunteers may assist with listing edits/media, but
    only admins or the owning developer may inject manual external release URLs.
"""
from __future__ import annotations

import json
import logging
import mmap
import os
import posixpath
import re
import uuid
from pathlib import Path
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import and_, desc, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from ..audit import record_staff_audit
from ..auth import require_developer
from ..config import (
    DEVICE_TYPES,
    MAX_PACKAGE_UPLOAD_BYTES,
    MEDIA_SPEC,
    STORAGE_DIR,
    SUPPORTED_CATEGORIES,
    VIDEO_DEVICE_TYPES,
)
from ..content_safety import (
    enforce_app_takedown,
    evaluate_repo_authenticity,
    moderate_image_bytes,
    moderate_text_fields,
    record_moderation_event,
)
from ..database import get_db
from ..github_collector import (
    GitHubCollectorError,
    download_and_inspect_github_asset,
    fetch_github_releases,
    fetch_github_repo_overview,
    normalize_github_repo,
)
from ..hap_parser import PackageParseError, ParsedPackage, extract_theme_color, inspect_package_file
from ..hero_cover_generator import ensure_app_hero_cover, remove_stored_media_file, save_hero_cover_bytes
from ..media_validator import (
    MediaValidationError,
    parse_image_bytes,
    validate_image_for_device,
    validate_video_for_device,
)
from ..models import AppListing, AppMedia, AppRelease, TakedownRequest, User, utcnow
from ..push_service import _is_newer_release, _semver_tuple, notify_subscribers_of_app_update
from ..region import format_region_csv
from ..schemas import (
    AppCreateRequest,
    AppDetailOut,
    AppMediaOut,
    AppReleaseOut,
    AppSummaryOut,
    AppUpdateRequest,
    GitHubImportRequest,
    GitHubSyncResponse,
    ManualReleaseCreateRequest,
    MediaReorderRequest,
)
from ..serializers import (
    extract_huawei_store_links,
    is_developer_owned_app,
    normalize_huawei_store_url,
    slugify,
    to_app_detail,
    to_app_summary,
)

router = APIRouter(prefix="/api/v1/developer", tags=["developer"])
logger = logging.getLogger("qmart.developer")

MIME_TO_EXT = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
    "video/mp4": ".mp4",
}

ALLOWED_PKG_EXTS = (".hap", ".app", ".hsp", ".zip")


async def _read_upload_bounded(file: UploadFile, max_bytes: int, error_detail: str) -> bytes:
    """Read an uploaded file in bounded chunks, aborting immediately on size overflow."""
    buf = bytearray()
    chunk_size = min(256 * 1024, max(4096, max_bytes))
    while True:
        chunk = await file.read(chunk_size)
        if not chunk:
            break
        if len(buf) + len(chunk) > max_bytes:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error_detail)
        buf.extend(chunk)
    return bytes(buf)


def _validate_category(raw: str | None, *, allow_empty_default: bool = False) -> str:
    cleaned = (raw or "").strip()
    if not cleaned and allow_empty_default:
        return "效率工具"
    if cleaned not in SUPPORTED_CATEGORIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的应用分类「{cleaned}」，请从支持列表中选择：{', '.join(SUPPORTED_CATEGORIES)}",
        )
    return cleaned


def _validate_media_or_http_url(
    raw: str | None,
    *,
    app_id: int | None,
    field_label: str,
) -> str | None:
    """Validate an app icon or hero cover URL, normalizing duplicate slashes and blocking cross-app paths."""
    if raw is None:
        return None
    cleaned = raw.strip()
    if not cleaned:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in cleaned) or "\\" in cleaned or ".." in cleaned:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"{field_label}路径无效")

    if cleaned.startswith("/"):
        if cleaned.startswith("//") or "?" in cleaned or "#" in cleaned:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"{field_label}路径无效")
        # Collapse duplicate slashes (e.g. `/media//apps/99/...`) before checking app-scoped prefixes.
        norm = posixpath.normpath(re.sub(r"/+", "/", cleaned))
        if not norm.startswith("/media/"):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"{field_label}本地路径必须位于 /media/ 下")
        if norm.startswith("/media/apps/"):
            if app_id is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"新建应用时不能直接引用本地 /media/apps/ 路径，请创建后再上传{field_label}",
                )
            rel = norm.removeprefix("/media/").lstrip("/")
            if not norm.startswith(f"/media/apps/{int(app_id)}/"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"{field_label}路径不属于当前应用",
                )
            storage_root = STORAGE_DIR.resolve()
            app_root = (storage_root / "apps" / str(int(app_id))).resolve()
            target = (storage_root / rel).resolve()
            try:
                rel_inside = target.relative_to(app_root)
            except ValueError as exc:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"{field_label}路径不属于当前应用",
                ) from exc
            if not rel_inside.parts:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"{field_label}路径无效",
                )
            return norm
        return norm

    try:
        parsed = urlparse(cleaned)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"{field_label} URL 格式无效") from exc
    if parsed.scheme.lower() not in {"https", "http"} or not parsed.netloc or parsed.username or parsed.password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"{field_label} URL 格式无效")
    return cleaned


def _validate_hero_cover_url(raw: str | None, *, app_id: int | None) -> str | None:
    """Reject cross-app `/media/apps/...` references, duplicate-slash bypasses, and unsafe URL schemes."""
    return _validate_media_or_http_url(raw, app_id=app_id, field_label="顶部背景图")


def _validate_icon_url(raw: str | None, *, app_id: int | None) -> str | None:
    """Validate app icon URLs against cross-app local paths and unsafe URI schemes."""
    return _validate_media_or_http_url(raw, app_id=app_id, field_label="应用图标")


def _is_user_own_app(app: AppListing, user: User) -> bool:
    """Return True iff `user` is the direct owner of `app`.

    Regular developers (including offboarded volunteers) never retain owner control over
    `is_curated=True` listings they imported while serving as staff — even after the
    upstream repo verifies via GitHub Actions OIDC (`is_claimed=True, claimed_by_user_id=None`).
    """
    if app.claimed_by_user_id == user.id:
        return True
    if app.is_claimed:
        return app.claimed_by_user_id is None and not app.is_curated and app.developer_id == user.id
    if user.role == "developer":
        return app.developer_id == user.id and not app.is_curated
    return app.developer_id == user.id


def _has_active_takedown_for_app(
    db: Session,
    *,
    app_id: int | None = None,
    bundle_name: str | None = None,
    github_repo: str | None = None,
) -> bool:
    """Return True if an active upheld DMCA/compliance takedown locks this app, bundle, or GitHub repo."""
    if app_id is not None:
        direct = db.scalar(
            select(TakedownRequest.id)
            .where(
                TakedownRequest.app_id == app_id,
                TakedownRequest.status == "taken_down",
            )
            .limit(1)
        )
        if direct is not None:
            return True

    match_clauses = []
    clean_bundle = (bundle_name or "").strip()
    if clean_bundle:
        match_clauses.append(func.lower(AppListing.bundle_name) == clean_bundle.lower())
    clean_repo = (github_repo or "").strip()
    if clean_repo:
        match_clauses.append(func.lower(AppListing.github_repo) == clean_repo.lower())

    if not match_clauses:
        return False

    linked = db.scalar(
        select(TakedownRequest.id)
        .join(AppListing, TakedownRequest.app_id == AppListing.id)
        .where(TakedownRequest.status == "taken_down")
        .where(or_(*match_clauses))
        .limit(1)
    )
    return linked is not None


def _release_baseline(releases: list[AppRelease]) -> tuple[int, str, bool]:
    """Return `(max_version_code, max_version_name, has_releases)` for update comparison."""
    if not releases:
        return 0, "", False
    best = max(
        releases,
        key=lambda r: (int(r.version_code or 0), _semver_tuple(r.version_name or "")),
    )
    return int(best.version_code or 0), (best.version_name or "").strip(), True


def _maybe_notify_app_update(
    db: Session,
    app: AppListing,
    new_release: AppRelease,
    prev_code: int,
    prev_name: str,
    had_prev_releases: bool,
) -> None:
    """Dispatch push notifications when a strictly newer release is added to a published app."""
    if app.status != "published":
        return
    is_newer = (not had_prev_releases) or _is_newer_release(
        prev_code,
        prev_name,
        int(new_release.version_code or 0),
        new_release.version_name or "",
    )
    if not is_newer:
        return
    try:
        notify_subscribers_of_app_update(
            db,
            app,
            new_version=new_release.version_name,
            version_code=int(new_release.version_code or 0),
            tag_name=new_release.tag_name,
        )
    except Exception as exc:
        logger.warning("Failed notifying subscribers for app %s update (%s): %s", app.id, new_release.tag_name, exc)


def _validate_manual_asset_url(raw: str) -> str:
    """Ensure manual release URLs strictly use HTTPS without embedded credentials."""
    cleaned = raw.strip()
    parsed = urlparse(cleaned)
    if parsed.scheme.lower() != "https" or not parsed.netloc or parsed.username or parsed.password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="手动发布的安装包链接必须为有效的 https:// 地址",
        )
    return cleaned


def _unlink_local_media_url(media_url: str | None) -> None:
    """Safely remove a newly created /media/ file on transaction rollback."""
    if not media_url or not media_url.startswith("/media/"):
        return
    rel = media_url.removeprefix("/media/").lstrip("/")
    if not rel or ".." in rel:
        return
    storage_root = STORAGE_DIR.resolve()
    target = (storage_root / rel).resolve()
    try:
        target.relative_to(storage_root)
    except ValueError:
        return
    if target.is_file():
        target.unlink(missing_ok=True)


def _load_owned_app(
    db: Session,
    app_id: int,
    user: User,
    *,
    allow_volunteer: bool = True,
) -> AppListing:
    stmt = (
        select(AppListing)
        .options(
            selectinload(AppListing.developer),
            selectinload(AppListing.releases),
            selectinload(AppListing.media_items),
        )
        .where(AppListing.id == app_id)
    )
    app = db.scalar(stmt)
    if app is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="应用不存在")
    if user.role == "admin":
        return app
    if user.role == "volunteer":
        if allow_volunteer or _is_user_own_app(app, user):
            return app
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权操作该应用")
    if _is_user_own_app(app, user):
        return app
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权操作该应用")


def _unique_slug(db: Session, base_name: str) -> str:
    base = slugify(base_name)
    candidate = base
    idx = 2
    while db.scalar(select(AppListing.id).where(AppListing.slug == candidate)) is not None:
        candidate = f"{base}-{idx}"
        idx += 1
    return candidate


def _save_icon_bytes(app_id: int, icon_bytes: bytes, icon_mime: str | None) -> str:
    ext = MIME_TO_EXT.get(icon_mime or "image/png", ".png")
    rel_path = Path("apps") / str(app_id) / "icon" / f"{uuid.uuid4().hex}{ext}"
    abs_path = STORAGE_DIR / rel_path
    abs_path.parent.mkdir(parents=True, exist_ok=True)
    abs_path.write_bytes(icon_bytes)
    return f"/media/{rel_path.as_posix()}"


def _apply_parsed_metadata(app: AppListing, parsed: ParsedPackage, *, overwrite_icon: bool = False) -> None:
    app.bundle_name = parsed.bundle_name
    if parsed.min_api_version is not None:
        app.min_api_version = parsed.min_api_version
    if parsed.device_types:
        app.supported_devices_csv = ",".join(dict.fromkeys(parsed.device_types))
    app.permissions_json = json.dumps(parsed.permissions, ensure_ascii=False)
    if parsed.icon_bytes and (overwrite_icon or not app.icon_url):
        app.icon_url = _save_icon_bytes(app.id, parsed.icon_bytes, parsed.icon_mime)
        app.theme_color = extract_theme_color(parsed.icon_bytes)


def import_app_from_github(
    db: Session,
    user: User,
    payload: GitHubImportRequest,
    *,
    is_curated: bool = False,
) -> AppDetailOut:
    """Step 1 Wizard (GitHub): scrape repo README + Releases + inspect latest HAP/APP/ZIP."""
    resolved_category = _validate_category(payload.category, allow_empty_default=True)
    prefix = (payload.release_tag_prefix or "").strip() or None
    try:
        repo = normalize_github_repo(payload.github_repo)
    except GitHubCollectorError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    # RBAC boundary: when targeting an explicit app_id, only admin or the owning developer
    # may mutate github_repo or attach new releases via GitHub import (matching add_manual_release).
    if payload.app_id is not None:
        _load_owned_app(db, payload.app_id, user, allow_volunteer=False)

    # Legal/DMCA lock: block non-admin re-import of taken-down app/repo before fetching external assets.
    if user.role != "admin" and _has_active_takedown_for_app(
        db,
        app_id=payload.app_id,
        github_repo=repo,
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="该应用或 GitHub 仓库因 DMCA/合规下架处于锁定状态，需管理员处理申诉后方可重新导入",
        )

    try:
        overview = fetch_github_repo_overview(repo)
        collected = fetch_github_releases(
            repo,
            include_prerelease=payload.include_prerelease,
            tag_or_asset_prefix=prefix or "",
            limit=10,
        )
    except GitHubCollectorError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if not collected:
        hint = f"（前缀过滤: {prefix}）" if prefix else ""
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"仓库 {repo}{hint} 的 Release 中未找到 .hap / .app / .hsp / .zip 安装包",
        )

    latest = collected[0]
    parsed: ParsedPackage | None = None
    try:
        parsed = download_and_inspect_github_asset(latest.asset_url, latest.asset_name)
    except GitHubCollectorError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    app_name = parsed.display_name or overview.name
    description = overview.readme_markdown or overview.description or latest.release_notes

    # Anti-poisoning text check across repo description, README, and fetched release notes
    text_fields: dict[str, str | None] = {
        "github_repo": repo,
        "name": app_name,
        "subtitle": overview.description,
        "description": description,
    }
    for idx, item in enumerate(collected[:10]):
        text_fields[f"release_{idx}_{item.tag_name}"] = f"{item.tag_name}\n{item.release_notes}"
    safety = moderate_text_fields(text_fields)
    if not safety.allowed:
        record_moderation_event(
            db,
            app_id=None,
            app_slug=slugify(app_name),
            app_name=app_name,
            github_repo=repo,
            verdict=safety,
            trigger_source="github_import",
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"触发防投毒内容安全拦截，禁止录入：{safety.reason}",
        )

    # Determine whether this import targets an existing app so staff edits never create
    # an admin-owned duplicate or overwrite the original developer's ownership.
    existing: AppListing | None = None
    if payload.app_id is not None:
        existing = _load_owned_app(db, payload.app_id, user, allow_volunteer=False)
    elif user.role in {"admin", "volunteer"}:
        existing = db.scalar(
            select(AppListing)
            .options(
                selectinload(AppListing.developer),
                selectinload(AppListing.releases),
                selectinload(AppListing.media_items),
            )
            .where(func.lower(AppListing.github_repo) == repo.lower())
            .where(func.coalesce(AppListing.release_tag_prefix, "") == (prefix or ""))
            .where(AppListing.status != "rejected")
            .order_by(desc(AppListing.is_claimed), desc(AppListing.id))
        )
        if existing is None and not prefix:
            candidates = db.scalars(
                select(AppListing)
                .options(
                    selectinload(AppListing.developer),
                    selectinload(AppListing.releases),
                    selectinload(AppListing.media_items),
                )
                .where(AppListing.bundle_name == parsed.bundle_name)
                .where(AppListing.status.notin_(["rejected", "unpublished"]))
                .order_by(desc(AppListing.is_claimed), desc(AppListing.id))
            ).all()
            existing = next((c for c in candidates if is_developer_owned_app(c)), None)

    # P0 Volunteer cross-app lock: block volunteers from mutating github_repo or attaching
    # new releases onto another developer's app (require admin or owning developer).
    if existing is not None and user.role != "admin" and not _is_user_own_app(existing, user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="仅超级管理员或应用归属开发者可修改该应用的 GitHub 仓库绑定或导入新版本",
        )

    # Legal/DMCA lock: block non-admin re-import of taken-down bundles/repos.
    if user.role != "admin" and _has_active_takedown_for_app(
        db,
        app_id=existing.id if existing is not None else None,
        bundle_name=parsed.bundle_name,
        github_repo=repo,
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="该应用包名或 GitHub 仓库因 DMCA/合规下架处于锁定状态，需管理员处理申诉后方可重新导入",
        )

    # Anti-forgery / non-original developer guard (release-only original repos remain allowed!)
    auth_check = evaluate_repo_authenticity(
        db,
        github_repo=repo,
        bundle_name=parsed.bundle_name,
        app_name=app_name,
        description=overview.description,
        readme=overview.readme_markdown,
        hap_sha256=parsed.sha256,
        is_fork=overview.is_fork,
        github_stars=overview.stars,
        existing_app_id=existing.id if existing is not None else None,
    )
    if not auth_check.allowed:
        record_moderation_event(
            db,
            app_id=None,
            app_slug=slugify(app_name),
            app_name=app_name,
            github_repo=repo,
            verdict=auth_check,
            trigger_source="github_import",
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"仓库原创性校验未通过，不予录入：{auth_check.reason}",
        )

    # Icon image moderation
    if parsed.icon_bytes:
        icon_verdict = moderate_image_bytes(parsed.icon_bytes, filename="app_icon.png", is_icon=True)
        if not icon_verdict.allowed:
            record_moderation_event(
                db,
                app_id=None,
                app_slug=slugify(app_name),
                app_name=app_name,
                github_repo=repo,
                verdict=icon_verdict,
                trigger_source="github_import",
            )
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"应用图标未通过图片安全审核：{icon_verdict.reason}",
            )

    auto_ag, auto_at = extract_huawei_store_links(description)
    explicit_ag = normalize_huawei_store_url(payload.appgallery_url) if payload.appgallery_url else None
    explicit_at = normalize_huawei_store_url(payload.apptest_url) if payload.apptest_url else None
    resolved_ag = explicit_ag or auto_ag
    resolved_at = explicit_at or auto_at

    if existing is not None:
        # Update existing app in-place while STRICTLY preserving ownership & claim state
        app = existing
        orig_ownership = (
            app.developer_id,
            app.is_claimed,
            app.claimed_at,
            app.claimed_by_user_id,
            app.is_curated,
            app.developer_name_override,
        )
        app.github_repo = repo
        app.release_tag_prefix = prefix
        app.include_prerelease = payload.include_prerelease
        if user.role == "admin" and payload.auto_publish_github:
            app.auto_publish_github = True
        if not app.bundle_name:
            app.bundle_name = parsed.bundle_name
        if parsed.min_api_version is not None:
            app.min_api_version = parsed.min_api_version
        if parsed.device_types and not app.supported_devices_csv:
            app.supported_devices_csv = ",".join(dict.fromkeys(parsed.device_types))
        if parsed.permissions:
            app.permissions_json = json.dumps(parsed.permissions, ensure_ascii=False)
        if explicit_ag:
            app.appgallery_url = explicit_ag
        elif resolved_ag and not app.appgallery_url:
            app.appgallery_url = resolved_ag
        if explicit_at:
            app.apptest_url = explicit_at
        elif resolved_at and not app.apptest_url:
            app.apptest_url = resolved_at
        if payload.appgallery_regions is not None:
            app.appgallery_regions_csv = format_region_csv(payload.appgallery_regions)
        if payload.apptest_regions is not None:
            app.apptest_regions_csv = format_region_csv(payload.apptest_regions)
        if parsed.icon_bytes and not app.icon_url:
            app.icon_url = _save_icon_bytes(app.id, parsed.icon_bytes, parsed.icon_mime)
            app.theme_color = extract_theme_color(parsed.icon_bytes)
        ensure_app_hero_cover(app, icon_bytes=parsed.icon_bytes)
        app.updated_at = utcnow()
        (
            app.developer_id,
            app.is_claimed,
            app.claimed_at,
            app.claimed_by_user_id,
            app.is_curated,
            app.developer_name_override,
        ) = orig_ownership
        existing_keys = {(r.tag_name, r.asset_name) for r in app.releases}
    else:
        app = AppListing(
            developer_id=user.id,
            slug=_unique_slug(db, app_name),
            bundle_name=parsed.bundle_name,
            name=app_name,
            subtitle=(overview.description or f"来自 GitHub · {repo}")[:200],
            description=description[:20000],
            category=resolved_category,
            appgallery_url=resolved_ag,
            apptest_url=resolved_at,
            appgallery_regions_csv=format_region_csv(payload.appgallery_regions),
            apptest_regions_csv=format_region_csv(payload.apptest_regions),
            source_type="github_release",
            github_repo=repo,
            release_tag_prefix=prefix,
            include_prerelease=payload.include_prerelease,
            supported_devices_csv=",".join(dict.fromkeys(parsed.device_types)),
            permissions_json=json.dumps(parsed.permissions, ensure_ascii=False),
            min_api_version=parsed.min_api_version,
            auto_publish_github=(payload.auto_publish_github if user.role == "admin" else False),
            is_curated=is_curated,
            status="draft",
        )
        db.add(app)
        db.flush()

        if parsed.icon_bytes:
            app.icon_url = _save_icon_bytes(app.id, parsed.icon_bytes, parsed.icon_mime)
            app.theme_color = extract_theme_color(parsed.icon_bytes)
        ensure_app_hero_cover(app, icon_bytes=parsed.icon_bytes)
        existing_keys = set()

    for idx, item in enumerate(collected):
        key = (item.tag_name, item.asset_name)
        if key in existing_keys:
            continue
        is_latest = idx == 0
        rel = AppRelease(
            app_id=app.id,
            github_release_id=item.github_release_id,
            tag_name=item.tag_name,
            version_name=parsed.version_name if is_latest and parsed.version_name else item.version_name,
            version_code=parsed.version_code if is_latest and parsed.version_code else item.version_code,
            release_notes=item.release_notes,
            is_prerelease=item.is_prerelease,
            asset_name=item.asset_name,
            asset_url=item.asset_url,
            asset_size=parsed.file_size if is_latest else item.asset_size,
            sha256=parsed.sha256 if is_latest else None,
            min_api_version=parsed.min_api_version if is_latest else None,
            package_kind=parsed.package_kind if is_latest else Path(item.asset_name).suffix.lstrip(".").lower() or "hap",
            is_signed=parsed.is_signed if is_latest else False,
            source="github_release",
            published_at=item.published_at,
        )
        db.add(rel)
        existing_keys.add(key)

    app_id_final = app.id
    db.commit()
    db.expire_all()
    return to_app_detail(_load_owned_app(db, app_id_final, user))



def sync_github_releases_for_app(db: Session, app: AppListing) -> GitHubSyncResponse:
    if not app.github_repo:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该应用尚未绑定 GitHub 仓库")
    try:
        repo = normalize_github_repo(app.github_repo)
        collected = fetch_github_releases(
            repo,
            include_prerelease=app.include_prerelease,
            tag_or_asset_prefix=app.release_tag_prefix or "",
        )
    except GitHubCollectorError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    prev_code, prev_name, had_prev_releases = _release_baseline(list(app.releases))
    existing_keys = {(r.tag_name, r.asset_name): r for r in app.releases}
    synced_count = 0
    newest_added: AppRelease | None = None
    added_releases: list[AppRelease] = []

    # Anti-poisoning check on synced release notes (auto-takedown if poisoned!)
    rel_text_fields: dict[str, str | None] = {
        "name": app.name,
        "description": app.description,
    }
    for idx, item in enumerate(collected[:10]):
        rel_text_fields[f"release_{idx}_{item.tag_name}"] = f"{item.tag_name}\n{item.release_notes}"
    sync_safety = moderate_text_fields(rel_text_fields)
    if not sync_safety.allowed:
        enforce_app_takedown(db, app, sync_safety, trigger_source="github_sync", commit=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"同步的版本说明触发防投毒安全规则，该应用已自动下架：{sync_safety.reason}",
        )

    for item in collected:
        key = (item.tag_name, item.asset_name)
        if key in existing_keys:
            rel = existing_keys[key]
            rel.release_notes = item.release_notes
            rel.asset_url = item.asset_url
            rel.asset_size = item.asset_size
            rel.is_prerelease = item.is_prerelease
            rel.published_at = item.published_at
        else:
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
                package_kind=Path(item.asset_name).suffix.lstrip(".").lower() or "hap",
                source="github_release",
                published_at=item.published_at,
            )
            db.add(rel)
            added_releases.append(rel)
            if newest_added is None:
                newest_added = rel
            synced_count += 1

    # Inspect the newest newly-synced package to keep icon/permissions/SHA-256 fresh
    if newest_added is not None:
        try:
            parsed = download_and_inspect_github_asset(newest_added.asset_url, newest_added.asset_name)
            if parsed.icon_bytes:
                icon_verdict = moderate_image_bytes(parsed.icon_bytes, filename="app_icon.png", is_icon=True)
                if not icon_verdict.allowed:
                    app_id_val = app.id
                    db.rollback()
                    fresh_app = db.get(AppListing, app_id_val)
                    if fresh_app is not None:
                        if fresh_app.status == "published":
                            enforce_app_takedown(db, fresh_app, icon_verdict, trigger_source="github_sync", commit=True)
                        else:
                            record_moderation_event(
                                db,
                                app_id=fresh_app.id,
                                app_slug=fresh_app.slug,
                                app_name=fresh_app.name,
                                github_repo=fresh_app.github_repo,
                                verdict=icon_verdict,
                                trigger_source="github_sync",
                            )
                            db.commit()
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"同步包内应用图标未通过图片安全审核：{icon_verdict.reason}",
                    )
            newest_added.sha256 = parsed.sha256
            newest_added.version_name = parsed.version_name or newest_added.version_name
            newest_added.version_code = parsed.version_code or newest_added.version_code
            newest_added.min_api_version = parsed.min_api_version
            newest_added.package_kind = parsed.package_kind
            newest_added.is_signed = parsed.is_signed
            _apply_parsed_metadata(app, parsed, overwrite_icon=False)
        except GitHubCollectorError:
            pass

    auto_published = bool(app.status == "published" and app.auto_publish_github and synced_count > 0)
    app.github_repo = repo
    app.updated_at = utcnow()
    db.commit()
    db.refresh(app)
    if app.status == "published" and added_releases:
        best_new = max(
            added_releases,
            key=lambda r: (int(r.version_code or 0), _semver_tuple(r.version_name or "")),
        )
        _maybe_notify_app_update(db, app, best_new, prev_code, prev_name, had_prev_releases)
    releases = db.scalars(
        select(AppRelease).where(AppRelease.app_id == app.id).order_by(desc(AppRelease.published_at), desc(AppRelease.id))
    ).all()
    return GitHubSyncResponse(
        repo=repo,
        synced_count=synced_count,
        auto_published=auto_published,
        releases=[AppReleaseOut.model_validate(r) for r in releases],
    )


@router.get("/apps", response_model=list[AppSummaryOut])
def list_my_apps(
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> list[AppSummaryOut]:
    if user.role == "developer":
        owner_clause = or_(
            AppListing.claimed_by_user_id == user.id,
            and_(
                AppListing.developer_id == user.id,
                AppListing.is_curated.is_(False),
                AppListing.claimed_by_user_id.is_(None),
            ),
        )
    else:
        owner_clause = or_(
            AppListing.claimed_by_user_id == user.id,
            and_(
                AppListing.developer_id == user.id,
                or_(
                    AppListing.is_claimed.is_(False),
                    and_(
                        AppListing.is_curated.is_(False),
                        AppListing.claimed_by_user_id.is_(None),
                    ),
                ),
            ),
        )
    stmt = (
        select(AppListing)
        .options(selectinload(AppListing.developer), selectinload(AppListing.releases))
        .where(owner_clause)
        .order_by(desc(AppListing.updated_at))
    )
    return [to_app_summary(a) for a in db.scalars(stmt).all()]


@router.post("/apps/import-github", response_model=AppDetailOut, status_code=status.HTTP_201_CREATED)
def developer_import_github(
    payload: GitHubImportRequest,
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    return import_app_from_github(db, user, payload, is_curated=(user.role in {"admin", "volunteer"}))


@router.post("/apps/upload-package", response_model=AppDetailOut, status_code=status.HTTP_201_CREATED)
async def upload_package(
    file: UploadFile = File(...),
    app_id: int | None = Form(default=None),
    name: str | None = Form(default=None),
    subtitle: str | None = Form(default=None),
    description: str | None = Form(default=None),
    category: str = Form(default="效率工具"),
    release_notes: str = Form(default=""),
    appgallery_url: str | None = Form(default=None),
    apptest_url: str | None = Form(default=None),
    appgallery_regions: str | None = Form(default=None),
    apptest_regions: str | None = Form(default=None),
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    """Step 1 Wizard (Manual): upload .hap / .app / .hsp / .zip, auto-parse metadata/icon/permissions."""
    resolved_category = _validate_category(category, allow_empty_default=True)
    filename = Path(file.filename or "package.hap").name
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_PKG_EXTS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="仅支持上传 .hap、.app、.hsp 或包含安装包的 .zip 压缩包",
        )

    # RBAC boundary: when targeting an explicit app_id, require admin or owning developer
    # (volunteers cannot attach/upload new release packages onto another developer's app).
    target_existing: AppListing | None = None
    if app_id is not None:
        target_existing = _load_owned_app(db, app_id, user, allow_volunteer=False)

    rel_pkg = Path("packages") / f"{uuid.uuid4().hex}{ext}"
    abs_pkg = STORAGE_DIR / rel_pkg
    abs_pkg.parent.mkdir(parents=True, exist_ok=True)

    committed = False
    created_media_urls: list[str] = []
    prev_code, prev_name, had_prev_releases = (0, "", False)
    app_id_final: int = 0
    new_rel: AppRelease | None = None

    try:
        total = 0
        try:
            with abs_pkg.open("wb") as out_fh:
                while True:
                    chunk = await file.read(1024 * 1024)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > MAX_PACKAGE_UPLOAD_BYTES:
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail=f"安装包体积超过 {MAX_PACKAGE_UPLOAD_BYTES // (1024 * 1024)} MB 上限",
                        )
                    out_fh.write(chunk)
            parsed = inspect_package_file(abs_pkg, filename_hint=filename)
        except PackageParseError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

        if target_existing is None and user.role in {"admin", "volunteer"}:
            # If staff uploads a package for a bundle already owned by a developer, attach to that
            # developer's existing app instead of creating an admin-owned duplicate.
            candidates = db.scalars(
                select(AppListing)
                .options(
                    selectinload(AppListing.developer),
                    selectinload(AppListing.releases),
                    selectinload(AppListing.media_items),
                )
                .where(AppListing.bundle_name == parsed.bundle_name)
                .where(AppListing.status.notin_(["rejected", "unpublished"]))
                .order_by(desc(AppListing.is_claimed), desc(AppListing.id))
            ).all()
            target_existing = next((c for c in candidates if is_developer_owned_app(c)), None)

        # P0 Volunteer cross-app lock: reject volunteer package uploads onto another developer's app.
        if target_existing is not None and user.role != "admin" and not _is_user_own_app(target_existing, user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="仅超级管理员或应用归属开发者可向该应用上传新安装包版本",
            )

        # Legal/DMCA lock: block non-admin re-upload of taken-down bundles/apps.
        if user.role != "admin" and _has_active_takedown_for_app(
            db,
            app_id=target_existing.id if target_existing is not None else None,
            bundle_name=parsed.bundle_name,
            github_repo=target_existing.github_repo if target_existing is not None else None,
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="该应用包名因 DMCA/合规下架处于锁定状态，需管理员处理申诉后方可重新上传",
            )

        # Moderate embedded package icon BEFORE persisting any files or DB records.
        if parsed.icon_bytes:
            icon_verdict = moderate_image_bytes(parsed.icon_bytes, filename="app_icon.png", is_icon=True)
            if not icon_verdict.allowed:
                if target_existing is not None and target_existing.status == "published":
                    enforce_app_takedown(db, target_existing, icon_verdict, trigger_source="package_upload", commit=True)
                else:
                    fallback_name = (name or "").strip() or parsed.display_name
                    record_moderation_event(
                        db,
                        app_id=target_existing.id if target_existing is not None else None,
                        app_slug=target_existing.slug if target_existing is not None else slugify(fallback_name),
                        app_name=target_existing.name if target_existing is not None else fallback_name,
                        github_repo=target_existing.github_repo if target_existing is not None else None,
                        verdict=icon_verdict,
                        trigger_source="package_upload",
                    )
                    db.commit()
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"安装包内应用图标未通过图片安全审核：{icon_verdict.reason}",
                )

        if target_existing is not None:
            app = target_existing
            prev_code, prev_name, had_prev_releases = _release_baseline(list(app.releases))
            if app.bundle_name and app.bundle_name != parsed.bundle_name:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"上传包的 bundleName ({parsed.bundle_name}) 与当前应用 ({app.bundle_name}) 不一致",
                )
            prev_icon_url = app.icon_url
            _apply_parsed_metadata(app, parsed, overwrite_icon=False)
            if app.icon_url and app.icon_url != prev_icon_url:
                created_media_urls.append(app.icon_url)
            if name and name.strip():
                app.name = name.strip()
            if subtitle is not None and subtitle.strip():
                app.subtitle = subtitle.strip()
            if description is not None and description.strip():
                app.description = description.strip()
            if appgallery_url is not None and appgallery_url.strip():
                cleaned_ag = normalize_huawei_store_url(appgallery_url)
                if cleaned_ag is None:
                    db.rollback()
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="商店/邀测链接格式无效，请粘贴包含 https://appgallery.huawei.com/... 的链接",
                    )
                app.appgallery_url = cleaned_ag
            if apptest_url is not None and apptest_url.strip():
                cleaned_at = normalize_huawei_store_url(apptest_url)
                if cleaned_at is None:
                    db.rollback()
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="商店/邀测链接格式无效，请粘贴包含 https://appgallery.huawei.com/... 的链接",
                    )
                app.apptest_url = cleaned_at
            if appgallery_regions is not None:
                app.appgallery_regions_csv = format_region_csv(appgallery_regions)
            if apptest_regions is not None:
                app.apptest_regions_csv = format_region_csv(apptest_regions)
            if user.role in {"admin", "volunteer"}:
                record_staff_audit(
                    db,
                    user,
                    action="app_package_upload",
                    target_type="app",
                    target_id=app.id,
                    summary=f"协助上传应用「{app.name}」安装包 {filename}（保留原归属）",
                )
        else:
            resolved_name = (name or "").strip() or parsed.display_name
            auto_ag, auto_at = extract_huawei_store_links(description)
            app = AppListing(
                developer_id=user.id,
                slug=_unique_slug(db, resolved_name),
                bundle_name=parsed.bundle_name,
                name=resolved_name,
                subtitle=(subtitle or "").strip()[:200],
                description=(description or "").strip()[:20000],
                category=resolved_category,
                appgallery_url=normalize_huawei_store_url(appgallery_url) or auto_ag,
                apptest_url=normalize_huawei_store_url(apptest_url) or auto_at,
                appgallery_regions_csv=format_region_csv(appgallery_regions),
                apptest_regions_csv=format_region_csv(apptest_regions),
                source_type="manual_upload",
                supported_devices_csv=",".join(dict.fromkeys(parsed.device_types)),
                permissions_json=json.dumps(parsed.permissions, ensure_ascii=False),
                min_api_version=parsed.min_api_version,
                is_curated=(user.role in {"admin", "volunteer"}),
                status="draft",
            )
            db.add(app)
            db.flush()
            if parsed.icon_bytes:
                app.icon_url = _save_icon_bytes(app.id, parsed.icon_bytes, parsed.icon_mime)
                app.theme_color = extract_theme_color(parsed.icon_bytes)
                created_media_urls.append(app.icon_url)
            if ensure_app_hero_cover(app, icon_bytes=parsed.icon_bytes) and app.hero_cover_url:
                created_media_urls.append(app.hero_cover_url)

        tag_name = f"v{parsed.version_name}"
        existing_same = db.scalar(
            select(AppRelease).where(
                AppRelease.app_id == app.id,
                AppRelease.tag_name == tag_name,
                AppRelease.asset_name == filename,
            )
        )
        if existing_same is not None:
            tag_name = f"v{parsed.version_name}-{parsed.version_code}"

        rel = AppRelease(
            app_id=app.id,
            tag_name=tag_name,
            version_name=parsed.version_name,
            version_code=parsed.version_code,
            release_notes=release_notes.strip(),
            is_prerelease=False,
            asset_name=filename,
            asset_url=f"/media/{rel_pkg.as_posix()}",
            asset_size=parsed.file_size,
            sha256=parsed.sha256,
            min_api_version=parsed.min_api_version,
            package_kind=parsed.package_kind,
            is_signed=parsed.is_signed,
            local_file_path=rel_pkg.as_posix(),
            source="manual_upload",
            published_at=utcnow(),
        )
        db.add(rel)
        new_rel = rel
        app.updated_at = utcnow()
        pkg_safety = moderate_text_fields(
            {
                "name": app.name,
                "subtitle": app.subtitle,
                "description": app.description,
                "release_notes": release_notes,
            }
        )
        if not pkg_safety.allowed:
            target_existing_id = target_existing.id if target_existing is not None else app_id
            db.rollback()
            if target_existing_id is not None:
                fresh_app = _load_owned_app(db, target_existing_id, user, allow_volunteer=False)
                if fresh_app.status == "published":
                    enforce_app_takedown(db, fresh_app, pkg_safety, trigger_source="package_upload", commit=True)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"安装包文案触发防投毒安全规则：{pkg_safety.reason}",
            )
        app_id_final = app.id
        try:
            db.commit()
            committed = True
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"版本 {tag_name} ({filename}) 已存在，请勿重复上传相同版本包",
            ) from exc
    except Exception:
        if not committed:
            db.rollback()
        raise
    finally:
        if not committed:
            abs_pkg.unlink(missing_ok=True)
            for m_url in created_media_urls:
                _unlink_local_media_url(m_url)

    if new_rel is not None:
        db.refresh(new_rel)
    loaded = _load_owned_app(db, app_id_final, user)
    if new_rel is not None:
        _maybe_notify_app_update(db, loaded, new_rel, prev_code, prev_name, had_prev_releases)
    db.expire_all()
    return to_app_detail(_load_owned_app(db, app_id_final, user))



@router.post("/apps", response_model=AppDetailOut, status_code=status.HTTP_201_CREATED)
def create_app(
    payload: AppCreateRequest,
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    resolved_category = _validate_category(payload.category)
    if not payload.supported_devices:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="至少需要选择一个支持的设备形态",
        )
    cleaned_hero_cover = _validate_hero_cover_url(payload.hero_cover_url, app_id=None)
    cleaned_icon_url = _validate_icon_url(payload.icon_url, app_id=None)

    github_repo: str | None = None
    if payload.github_repo:
        try:
            github_repo = normalize_github_repo(payload.github_repo)
        except GitHubCollectorError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    # Legal/DMCA lock: block non-admin re-creation of taken-down bundles or GitHub repos.
    if user.role != "admin" and _has_active_takedown_for_app(
        db,
        bundle_name=payload.bundle_name,
        github_repo=github_repo,
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="该应用包名或 GitHub 仓库因 DMCA/合规下架处于锁定状态，需管理员处理申诉后方可重新创建",
        )

    create_safety = moderate_text_fields(
        {
            "name": payload.name,
            "subtitle": payload.subtitle,
            "description": payload.description,
            "github_repo": github_repo,
        }
    )
    if not create_safety.allowed:
        record_moderation_event(
            db,
            app_id=None,
            app_slug=slugify(payload.name),
            app_name=payload.name.strip(),
            github_repo=github_repo,
            verdict=create_safety,
            trigger_source="app_create",
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"应用文案触发防投毒安全规则：{create_safety.reason}",
        )

    auto_ag, auto_at = extract_huawei_store_links(payload.description)
    app = AppListing(
        developer_id=user.id,
        slug=_unique_slug(db, payload.name),
        bundle_name=payload.bundle_name.strip(),
        name=payload.name.strip(),
        subtitle=payload.subtitle.strip(),
        description=payload.description.strip(),
        category=resolved_category,
        icon_url=cleaned_icon_url,
        hero_cover_url=cleaned_hero_cover,
        hero_cover_source="custom" if cleaned_hero_cover else "none",
        appgallery_url=normalize_huawei_store_url(payload.appgallery_url) or auto_ag,
        apptest_url=normalize_huawei_store_url(payload.apptest_url) or auto_at,
        appgallery_regions_csv=format_region_csv(payload.appgallery_regions),
        apptest_regions_csv=format_region_csv(payload.apptest_regions),
        source_type="github_release" if github_repo else "manual_upload",
        github_repo=github_repo,
        include_prerelease=payload.include_prerelease,
        supported_devices_csv=",".join(dict.fromkeys(payload.supported_devices)),
        status="draft",
    )
    db.add(app)
    db.flush()
    ensure_app_hero_cover(app)
    db.commit()
    loaded = _load_owned_app(db, app.id, user)
    return to_app_detail(loaded)


@router.get("/apps/{app_id}", response_model=AppDetailOut)
def get_my_app(
    app_id: int,
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    app = _load_owned_app(db, app_id, user)
    return to_app_detail(app)


@router.patch("/apps/{app_id}", response_model=AppDetailOut)
def update_my_app(
    app_id: int,
    payload: AppUpdateRequest,
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    app = _load_owned_app(db, app_id, user)
    old_github_repo = app.github_repo
    old_hero_url = app.hero_cover_url
    data = payload.model_dump(exclude_unset=True)

    # P0 Volunteer cross-app lock: volunteers cannot alter github_repo on another developer's app.
    if user.role != "admin" and not _is_user_own_app(app, user) and "github_repo" in data:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="仅超级管理员或应用归属开发者可修改该应用的 GitHub 仓库绑定",
        )

    if "github_repo" in data:
        if data["github_repo"]:
            try:
                new_repo = normalize_github_repo(data["github_repo"])
            except GitHubCollectorError as exc:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
            if (old_github_repo or "").strip().lower() != new_repo.lower():
                app.github_repo_id = None
            app.github_repo = new_repo
        else:
            if old_github_repo:
                app.github_repo_id = None
            app.github_repo = None
    if "supported_devices" in data and data["supported_devices"] is not None:
        if len(data["supported_devices"]) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="至少需要选择一个支持的设备形态",
            )
        app.supported_devices_csv = ",".join(dict.fromkeys(data["supported_devices"]))
    if "appgallery_regions" in data:
        app.appgallery_regions_csv = format_region_csv(data["appgallery_regions"])
    if "apptest_regions" in data:
        app.apptest_regions_csv = format_region_csv(data["apptest_regions"])

    hero_cover_updated = False
    hero_cover_cleaned: str | None = None
    for field in ("name", "subtitle", "description", "category", "icon_url", "hero_cover_url", "appgallery_url", "apptest_url", "include_prerelease", "release_tag_prefix"):
        if field in data:
            val = data[field]
            if field == "category":
                app.category = _validate_category(val if isinstance(val, str) else "")
            elif field == "icon_url":
                app.icon_url = _validate_icon_url(val if isinstance(val, str) else None, app_id=app.id)
            elif field in ("appgallery_url", "apptest_url"):
                if isinstance(val, str) and val.strip():
                    cleaned_url = normalize_huawei_store_url(val)
                    if cleaned_url is None:
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail="商店/邀测链接格式无效，请粘贴包含 https://appgallery.huawei.com/... 的链接",
                        )
                    setattr(app, field, cleaned_url)
                else:
                    setattr(app, field, None)
            elif field == "hero_cover_url":
                hero_cover_cleaned = _validate_hero_cover_url(val if isinstance(val, str) else None, app_id=app.id)
                hero_cover_updated = True
            elif field == "release_tag_prefix" and isinstance(val, str):
                setattr(app, field, val.strip() or None)
            else:
                setattr(app, field, val.strip() if isinstance(val, str) else val)

    # When github_repo changes on an already published app, re-verify repo authenticity
    # to block post-publish repo-swapping / forgery attacks.
    if (
        app.status == "published"
        and app.github_repo
        and (old_github_repo or "").lower() != app.github_repo.lower()
    ):
        auth_check = evaluate_repo_authenticity(
            db,
            github_repo=app.github_repo,
            bundle_name=app.bundle_name,
            app_name=app.name,
            description=app.subtitle,
            readme=app.description,
            hap_sha256=app.releases[0].sha256 if app.releases else None,
            is_fork=False,
            github_stars=app.github_stars,
            existing_app_id=app.id,
        )
        if not auth_check.allowed:
            bad_repo = app.github_repo
            db.rollback()
            fresh_app = _load_owned_app(db, app_id, user)
            record_moderation_event(
                db,
                app_id=fresh_app.id,
                app_slug=fresh_app.slug,
                app_name=fresh_app.name,
                github_repo=bad_repo,
                verdict=auth_check,
                trigger_source="app_edit",
            )
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"仓库原创性校验未通过，拒绝修改绑定仓库：{auth_check.reason}",
            )

    # Run text moderation strictly BEFORE mutating or writing any hero cover files on disk.
    edit_safety = moderate_text_fields(
        {
            "name": app.name,
            "subtitle": app.subtitle,
            "description": app.description,
            "github_repo": app.github_repo,
        }
    )
    if not edit_safety.allowed:
        was_published = app.status == "published"
        db.rollback()
        if was_published:
            fresh_app = _load_owned_app(db, app_id, user)
            enforce_app_takedown(db, fresh_app, edit_safety, trigger_source="app_edit", commit=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"应用文案触发防投毒安全规则：{edit_safety.reason}",
        )

    if hero_cover_updated:
        if hero_cover_cleaned:
            app.hero_cover_url = hero_cover_cleaned
            app.hero_cover_source = "custom"
        else:
            app.hero_cover_url = None
            app.hero_cover_source = "none"
            ensure_app_hero_cover(app, force=True)

    app.updated_at = utcnow()
    if user.role in {"admin", "volunteer"}:
        record_staff_audit(
            db,
            user,
            action="app_update",
            target_type="app",
            target_id=app.id,
            summary=f"协助编辑应用「{app.name}」资料（保留原归属）",
        )
    db.commit()
    if old_hero_url and old_hero_url != app.hero_cover_url:
        remove_stored_media_file(old_hero_url, expected_app_id=app.id)
    return to_app_detail(_load_owned_app(db, app.id, user))



@router.post("/apps/{app_id}/icon", response_model=AppDetailOut)
async def upload_app_icon(
    app_id: int,
    file: UploadFile = File(...),
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    app = _load_owned_app(db, app_id, user)
    icon_max_bytes = int(MEDIA_SPEC["icon"]["max_bytes"])
    raw = await _read_upload_bounded(file, icon_max_bytes, "应用图标不能超过 2 MB")
    try:
        info = parse_image_bytes(raw)
    except MediaValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if info.width < 128 or info.height < 128:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="应用图标分辨率至少为 128x128")

    img_safety = moderate_image_bytes(raw, filename=file.filename or "icon.png", is_icon=True)
    if not img_safety.allowed:
        if app.status == "published":
            enforce_app_takedown(db, app, img_safety, trigger_source="icon_upload", commit=True)
        else:
            record_moderation_event(
                db,
                app_id=app.id,
                app_slug=app.slug,
                app_name=app.name,
                github_repo=app.github_repo,
                verdict=img_safety,
                trigger_source="icon_upload",
            )
            db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"图片触发合规拦截：{img_safety.reason}",
        )

    app.icon_url = _save_icon_bytes(app.id, raw, info.mime_type)
    app.theme_color = extract_theme_color(raw)
    if app.hero_cover_source != "custom":
        ensure_app_hero_cover(app, force=True, icon_bytes=raw)
    if user.role in {"admin", "volunteer"}:
        record_staff_audit(
            db,
            user,
            action="app_icon_upload",
            target_type="app",
            target_id=app.id,
            summary=f"更新应用「{app.name}」图标",
        )
    app.updated_at = utcnow()
    db.commit()
    return to_app_detail(_load_owned_app(db, app.id, user))



async def apply_hero_cover_upload(
    db: Session,
    app: AppListing,
    file: UploadFile,
    *,
    actor: User,
    trigger_source: str,
) -> AppListing:
    """Validate, moderate, save, and attach a custom top background image to an app."""
    raw = await _read_upload_bounded(file, 5 * 1024 * 1024, "顶部背景图不能超过 5 MB")
    try:
        info = parse_image_bytes(raw)
    except MediaValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if info.width < 480 or info.height < 240:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="顶部背景图分辨率至少为 480×240（推荐 1280×720 横图）")

    img_safety = moderate_image_bytes(raw, filename=file.filename or "hero_cover.jpg", is_icon=False)
    if not img_safety.allowed:
        if app.status == "published":
            enforce_app_takedown(db, app, img_safety, trigger_source=trigger_source, commit=True)
        else:
            record_moderation_event(
                db,
                app_id=app.id,
                app_slug=app.slug,
                app_name=app.name,
                github_repo=app.github_repo,
                verdict=img_safety,
                trigger_source=trigger_source,
            )
            db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"顶部背景图未通过图片安全审核：{img_safety.reason}",
        )

    ext = MIME_TO_EXT.get(info.mime_type, ".jpg")
    old_url = app.hero_cover_url
    app.hero_cover_url = save_hero_cover_bytes(app.id, raw, ext)
    app.hero_cover_source = "custom"
    app.updated_at = utcnow()
    if old_url and old_url != app.hero_cover_url:
        remove_stored_media_file(old_url, expected_app_id=app.id)
    if actor.role in {"admin", "volunteer"}:
        record_staff_audit(
            db,
            actor,
            action="app_hero_cover_upload",
            target_type="app",
            target_id=app.id,
            summary=f"上传应用「{app.name}」自定义顶部背景图",
        )
    db.commit()
    return app


@router.post("/apps/{app_id}/hero-cover", response_model=AppDetailOut)
async def upload_app_hero_cover(
    app_id: int,
    file: UploadFile = File(...),
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    """Optionally upload a custom top background image for the App Detail page."""
    app = _load_owned_app(db, app_id, user)
    await apply_hero_cover_upload(db, app, file, actor=user, trigger_source="hero_cover_upload")
    return to_app_detail(_load_owned_app(db, app.id, user))


@router.post("/apps/{app_id}/hero-cover/regenerate", response_model=AppDetailOut)
def regenerate_app_hero_cover(
    app_id: int,
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    """Regenerate the automatic top background image from the app's functionality and icon palette."""
    app = _load_owned_app(db, app_id, user)
    ensure_app_hero_cover(app, force=True)
    app.updated_at = utcnow()
    if user.role in {"admin", "volunteer"}:
        record_staff_audit(
            db,
            user,
            action="app_hero_cover_regenerate",
            target_type="app",
            target_id=app.id,
            summary=f"重新自动生成应用「{app.name}」顶部背景图",
        )
    db.commit()
    return to_app_detail(_load_owned_app(db, app.id, user))



@router.delete("/apps/{app_id}/hero-cover", response_model=AppDetailOut)
def reset_app_hero_cover(
    app_id: int,
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    """Clear custom top background image and fall back to a freshly generated system backdrop."""
    app = _load_owned_app(db, app_id, user)
    ensure_app_hero_cover(app, force=True)
    app.updated_at = utcnow()
    if user.role in {"admin", "volunteer"}:
        record_staff_audit(
            db,
            user,
            action="app_hero_cover_reset",
            target_type="app",
            target_id=app.id,
            summary=f"重置应用「{app.name}」顶部背景图为自动生成",
        )
    db.commit()
    return to_app_detail(_load_owned_app(db, app.id, user))



@router.post("/apps/{app_id}/media/image", response_model=AppMediaOut, status_code=status.HTTP_201_CREATED)
async def upload_screenshot(
    app_id: int,
    device_type: str = Form(...),
    file: UploadFile = File(...),
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> AppMediaOut:
    if device_type not in DEVICE_TYPES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"device_type 必须为 {DEVICE_TYPES}")

    app = _load_owned_app(db, app_id, user)
    existing_same = [m for m in app.media_items if m.media_kind == "image" and m.device_type == device_type]
    max_per_device = MEDIA_SPEC["images"]["max_per_device"]
    if len(existing_same) >= max_per_device:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{device_type} 形态最多上传 {max_per_device} 张介绍图片",
        )

    img_max_bytes = int(MEDIA_SPEC["images"]["max_bytes"])
    raw = await _read_upload_bounded(
        file,
        img_max_bytes,
        f"单张介绍图片不能超过 {img_max_bytes // (1024 * 1024)} MB",
    )
    try:
        info = validate_image_for_device(raw, device_type)
    except MediaValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    img_safety = moderate_image_bytes(raw, filename=file.filename or "screenshot.png", is_icon=False)
    if not img_safety.allowed:
        if app.status == "published":
            enforce_app_takedown(db, app, img_safety, trigger_source="screenshot_upload", commit=True)
        else:
            record_moderation_event(
                db,
                app_id=app.id,
                app_slug=app.slug,
                app_name=app.name,
                github_repo=app.github_repo,
                verdict=img_safety,
                trigger_source="screenshot_upload",
            )
            db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"截图触发图片安全监管拦截：{img_safety.reason}",
        )
    if img_safety.action == "review_needed":
        record_moderation_event(
            db,
            app_id=app.id,
            app_slug=app.slug,
            app_name=app.name,
            github_repo=app.github_repo,
            verdict=img_safety,
            trigger_source="screenshot_upload",
        )

    ext = MIME_TO_EXT[info.mime_type]
    rel_path = Path("apps") / str(app.id) / "images" / device_type / f"{uuid.uuid4().hex}{ext}"
    abs_path = STORAGE_DIR / rel_path
    abs_path.parent.mkdir(parents=True, exist_ok=True)
    abs_path.write_bytes(raw)

    media = AppMedia(
        app_id=app.id,
        media_kind="image",
        device_type=device_type,
        file_path=rel_path.as_posix(),
        url=f"/media/{rel_path.as_posix()}",
        mime_type=info.mime_type,
        file_size=info.file_size,
        width=info.width,
        height=info.height,
        sort_order=len(existing_same),
    )
    db.add(media)
    app.updated_at = utcnow()
    if user.role in {"admin", "volunteer"}:
        record_staff_audit(
            db,
            user,
            action="app_screenshot_upload",
            target_type="app",
            target_id=app.id,
            summary=f"为应用「{app.name}」上传 {device_type} 介绍截图",
        )
    db.commit()
    db.refresh(media)
    return AppMediaOut.model_validate(media)


@router.post("/apps/{app_id}/media/video", response_model=AppMediaOut, status_code=status.HTTP_201_CREATED)
async def upload_video(
    app_id: int,
    device_type: str = Form("universal"),
    file: UploadFile = File(...),
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> AppMediaOut:
    if device_type not in VIDEO_DEVICE_TYPES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"device_type 必须为 {VIDEO_DEVICE_TYPES}")

    app = _load_owned_app(db, app_id, user)
    existing_same = [m for m in app.media_items if m.media_kind == "video" and m.device_type == device_type]
    max_per_device = MEDIA_SPEC["videos"]["max_per_device"]
    if len(existing_same) >= max_per_device:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{device_type} 形态最多上传 {max_per_device} 个演示视频，请先删除旧视频后再上传",
        )

    vid_max_bytes = int(MEDIA_SPEC["videos"]["max_bytes"])
    rel_path = Path("apps") / str(app.id) / "videos" / device_type / f"{uuid.uuid4().hex}.mp4"
    abs_path = STORAGE_DIR / rel_path
    abs_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = abs_path.with_suffix(".mp4.tmp")

    committed = False
    moved_final = False
    try:
        # Stream chunks directly to disk (checking max size per chunk) instead of buffering 100 MB in RAM.
        total = 0
        with tmp_path.open("wb") as out_fh:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > vid_max_bytes:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"演示视频不能超过 {vid_max_bytes // (1024 * 1024)} MB",
                    )
                out_fh.write(chunk)
        if total < 32:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="视频文件过小或不是有效的 MP4")

        try:
            with tmp_path.open("rb") as in_fh:
                with mmap.mmap(in_fh.fileno(), 0, access=mmap.ACCESS_READ) as mm:
                    info = validate_video_for_device(mm, device_type)  # type: ignore[arg-type]
        except MediaValidationError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

        os.replace(tmp_path, abs_path)
        moved_final = True

        media = AppMedia(
            app_id=app.id,
            media_kind="video",
            device_type=device_type,
            file_path=rel_path.as_posix(),
            url=f"/media/{rel_path.as_posix()}",
            mime_type=info.mime_type,
            file_size=info.file_size,
            width=info.width,
            height=info.height,
            duration_sec=info.duration_sec,
            sort_order=0,
        )
        db.add(media)
        app.updated_at = utcnow()
        if user.role in {"admin", "volunteer"}:
            record_staff_audit(
                db,
                user,
                action="app_video_upload",
                target_type="app",
                target_id=app.id,
                summary=f"为应用「{app.name}」上传 {device_type} 宣传视频",
            )
        db.commit()
        committed = True
        db.refresh(media)
        return AppMediaOut.model_validate(media)
    except Exception:
        if not committed:
            db.rollback()
        raise
    finally:
        if not committed:
            tmp_path.unlink(missing_ok=True)
            if moved_final:
                abs_path.unlink(missing_ok=True)


@router.patch("/apps/{app_id}/media/reorder", response_model=AppDetailOut)
def reorder_media(
    app_id: int,
    payload: MediaReorderRequest,
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    app = _load_owned_app(db, app_id, user)
    by_id = {m.id: m for m in app.media_items}
    for idx, media_id in enumerate(payload.media_ids):
        if media_id in by_id:
            by_id[media_id].sort_order = idx
    app.updated_at = utcnow()
    db.commit()
    return to_app_detail(_load_owned_app(db, app.id, user))



@router.delete("/apps/{app_id}/media/{media_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_media(
    app_id: int,
    media_id: int,
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> None:
    app = _load_owned_app(db, app_id, user)
    target = next((m for m in app.media_items if m.id == media_id), None)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="媒体文件不存在")
    disk_file = STORAGE_DIR / target.file_path
    if disk_file.exists():
        disk_file.unlink(missing_ok=True)
    db.delete(target)
    app.updated_at = utcnow()
    if user.role in {"admin", "volunteer"}:
        record_staff_audit(
            db,
            user,
            action="app_media_delete",
            target_type="app",
            target_id=app.id,
            summary=f"删除应用「{app.name}」媒体素材 #{media_id}",
        )
    db.commit()


@router.post("/apps/{app_id}/sync-github", response_model=GitHubSyncResponse)
def sync_github(
    app_id: int,
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> GitHubSyncResponse:
    app = _load_owned_app(db, app_id, user)
    return sync_github_releases_for_app(db, app)


@router.post("/apps/{app_id}/releases", response_model=AppReleaseOut, status_code=status.HTTP_201_CREATED)
def add_manual_release(
    app_id: int,
    payload: ManualReleaseCreateRequest,
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> AppReleaseOut:
    """Attach a manual external release URL (restricted to admin or owning developer, not volunteers)."""
    app = _load_owned_app(db, app_id, user, allow_volunteer=False)
    safe_asset_url = _validate_manual_asset_url(payload.asset_url)
    rel_safety = moderate_text_fields(
        {
            "name": app.name,
            "tag_name": payload.tag_name,
            "version_name": payload.version_name,
            "asset_name": payload.asset_name,
            "release_notes": payload.release_notes,
        }
    )
    if not rel_safety.allowed:
        if app.status == "published":
            enforce_app_takedown(db, app, rel_safety, trigger_source="manual_release", commit=True)
        else:
            record_moderation_event(
                db,
                app_id=app.id,
                app_slug=app.slug,
                app_name=app.name,
                github_repo=app.github_repo,
                verdict=rel_safety,
                trigger_source="manual_release",
            )
            db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"版本文案触发防投毒安全规则：{rel_safety.reason}",
        )

    prev_code, prev_name, had_prev_releases = _release_baseline(list(app.releases))
    rel = AppRelease(
        app_id=app.id,
        tag_name=payload.tag_name.strip(),
        version_name=payload.version_name.strip(),
        version_code=payload.version_code,
        release_notes=payload.release_notes.strip(),
        is_prerelease=payload.is_prerelease,
        asset_name=payload.asset_name.strip(),
        asset_url=safe_asset_url,
        asset_size=payload.asset_size,
        sha256=payload.sha256.strip() if payload.sha256 else None,
        min_api_version=payload.min_api_version,
        source="manual_upload",
        published_at=utcnow(),
    )
    db.add(rel)
    app.updated_at = utcnow()
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"版本标签 {payload.tag_name.strip()} 与资产 {payload.asset_name.strip()} 已存在",
        ) from exc
    db.refresh(rel)
    _maybe_notify_app_update(db, app, rel, prev_code, prev_name, had_prev_releases)
    return AppReleaseOut.model_validate(rel)


@router.post("/apps/{app_id}/submit", response_model=AppDetailOut)
def submit_for_review(
    app_id: int,
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    app = _load_owned_app(db, app_id, user)
    if app.status == "published":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该应用已正式上架，无需重复提交审核",
        )
    # Legal/DMCA lock: block non-admin re-submission while an upheld takedown locks this app/bundle/repo.
    if user.role != "admin" and _has_active_takedown_for_app(
        db,
        app_id=app.id,
        bundle_name=app.bundle_name,
        github_repo=app.github_repo,
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="该应用因 DMCA/合规下架处于锁定状态，需管理员处理申诉后方可重新提交",
        )
    if not app.releases:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="提交审核前请先从 GitHub Release 抓取或上传至少一个有效安装包版本",
        )
    has_images = any(m.media_kind == "image" for m in app.media_items)
    if not has_images:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="提交审核前请至少上传 1 张应用介绍图片",
        )
    ensure_app_hero_cover(app)
    app.status = "pending_review"
    # Preserve legal takedown audit notes ([TD-...]) across resubmission attempts.
    if not (app.review_note and "[TD-" in app.review_note):
        app.review_note = None
    app.updated_at = utcnow()
    edit_safety = moderate_text_fields(
        {
            "name": app.name,
            "subtitle": app.subtitle,
            "description": app.description,
            "github_repo": app.github_repo,
        }
    )
    if not edit_safety.allowed:
        db.rollback()
        if app.status == "published":
            fresh_app = _load_owned_app(db, app_id, user)
            enforce_app_takedown(db, fresh_app, edit_safety, trigger_source="app_edit", commit=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"应用文案触发防投毒安全规则：{edit_safety.reason}",
        )
    db.commit()
    return to_app_detail(_load_owned_app(db, app.id, user))


@router.post("/apps/{app_id}/store-links", response_model=AppDetailOut)
def update_app_store_links(
    app_id: int,
    payload: AppUpdateRequest,
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    """Allow app owner, admin, or volunteer to update AppGallery / AppTest store links via POST (ArkTS compatible)."""
    if user.role in {"admin", "volunteer"}:
        stmt = (
            select(AppListing)
            .options(
                selectinload(AppListing.developer),
                selectinload(AppListing.releases),
                selectinload(AppListing.media_items),
            )
            .where(AppListing.id == app_id)
        )
        app = db.scalar(stmt)
        if app is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="应用不存在")
    else:
        app = _load_owned_app(db, app_id, user)

    data = payload.model_dump(exclude_unset=True)
    for field in ("appgallery_url", "apptest_url"):
        if field in data:
            val = data[field]
            if isinstance(val, str) and val.strip():
                cleaned_url = normalize_huawei_store_url(val)
                if cleaned_url is None:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="商店/邀测链接格式无效，请粘贴包含 https://appgallery.huawei.com/... 的链接",
                    )
                setattr(app, field, cleaned_url)
            else:
                setattr(app, field, None)
    if "appgallery_regions" in data:
        app.appgallery_regions_csv = format_region_csv(data["appgallery_regions"])
    if "apptest_regions" in data:
        app.apptest_regions_csv = format_region_csv(data["apptest_regions"])
    app.updated_at = utcnow()
    if user.role in {"admin", "volunteer"}:
        record_staff_audit(
            db,
            user,
            action="app_store_links_update",
            target_type="app",
            target_id=app.id,
            summary=f"更新应用「{app.name}」商店 / AppTest 链接",
        )
    db.commit()
    db.refresh(app)
    return to_app_detail(app)

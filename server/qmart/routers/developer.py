from __future__ import annotations

import json
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import desc, func, or_, select
from sqlalchemy.orm import Session, selectinload

from ..audit import record_staff_audit
from ..auth import require_developer
from ..config import (
    DEVICE_TYPES,
    MAX_PACKAGE_UPLOAD_BYTES,
    MEDIA_SPEC,
    STORAGE_DIR,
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
from ..models import AppListing, AppMedia, AppRelease, User, utcnow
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

MIME_TO_EXT = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
    "video/mp4": ".mp4",
}

ALLOWED_PKG_EXTS = (".hap", ".app", ".hsp", ".zip")


def _load_owned_app(db: Session, app_id: int, user: User) -> AppListing:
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
    if (
        user.role not in {"admin", "volunteer"}
        and app.developer_id != user.id
        and app.claimed_by_user_id != user.id
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权操作该应用")
    return app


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
    prefix = (payload.release_tag_prefix or "").strip() or None
    try:
        repo = normalize_github_repo(payload.github_repo)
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
        existing = _load_owned_app(db, payload.app_id, user)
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
    resolved_ag = normalize_huawei_store_url(payload.appgallery_url) or auto_ag
    resolved_at = normalize_huawei_store_url(payload.apptest_url) or auto_at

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
        if user.role in {"admin", "volunteer"} and payload.auto_publish_github:
            app.auto_publish_github = True
        if not app.bundle_name:
            app.bundle_name = parsed.bundle_name
        if parsed.min_api_version is not None:
            app.min_api_version = parsed.min_api_version
        if parsed.device_types and not app.supported_devices_csv:
            app.supported_devices_csv = ",".join(dict.fromkeys(parsed.device_types))
        if parsed.permissions:
            app.permissions_json = json.dumps(parsed.permissions, ensure_ascii=False)
        if resolved_ag and not app.appgallery_url:
            app.appgallery_url = resolved_ag
        if resolved_at and not app.apptest_url:
            app.apptest_url = resolved_at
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
            category=payload.category.strip() or "效率工具",
            appgallery_url=resolved_ag,
            apptest_url=resolved_at,
            source_type="github_release",
            github_repo=repo,
            release_tag_prefix=prefix,
            include_prerelease=payload.include_prerelease,
            supported_devices_csv=",".join(dict.fromkeys(parsed.device_types)),
            permissions_json=json.dumps(parsed.permissions, ensure_ascii=False),
            min_api_version=parsed.min_api_version,
            auto_publish_github=(payload.auto_publish_github if user.role in {"admin", "volunteer"} else False),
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

    existing_keys = {(r.tag_name, r.asset_name): r for r in app.releases}
    synced_count = 0
    newest_added: AppRelease | None = None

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
            if newest_added is None:
                newest_added = rel
            synced_count += 1

    # Inspect the newest newly-synced package to keep icon/permissions/SHA-256 fresh
    if newest_added is not None:
        try:
            parsed = download_and_inspect_github_asset(newest_added.asset_url, newest_added.asset_name)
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
    stmt = (
        select(AppListing)
        .options(selectinload(AppListing.developer), selectinload(AppListing.releases))
        .where(or_(AppListing.developer_id == user.id, AppListing.claimed_by_user_id == user.id))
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
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    """Step 1 Wizard (Manual): upload .hap / .app / .hsp / .zip, auto-parse metadata/icon/permissions."""
    filename = Path(file.filename or "package.hap").name
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_PKG_EXTS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="仅支持上传 .hap、.app、.hsp 或包含安装包的 .zip 压缩包",
        )

    rel_pkg = Path("packages") / f"{uuid.uuid4().hex}{ext}"
    abs_pkg = STORAGE_DIR / rel_pkg
    abs_pkg.parent.mkdir(parents=True, exist_ok=True)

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
        abs_pkg.unlink(missing_ok=True)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except HTTPException:
        abs_pkg.unlink(missing_ok=True)
        raise

    target_existing: AppListing | None = None
    if app_id is not None:
        target_existing = _load_owned_app(db, app_id, user)
    elif user.role in {"admin", "volunteer"}:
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

    if target_existing is not None:
        app = target_existing
        if app.bundle_name and app.bundle_name != parsed.bundle_name:
            abs_pkg.unlink(missing_ok=True)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"上传包的 bundleName ({parsed.bundle_name}) 与当前应用 ({app.bundle_name}) 不一致",
            )
        _apply_parsed_metadata(app, parsed, overwrite_icon=False)
        if name and name.strip():
            app.name = name.strip()
        if subtitle is not None and subtitle.strip():
            app.subtitle = subtitle.strip()
        if description is not None and description.strip():
            app.description = description.strip()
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
        app = AppListing(
            developer_id=user.id,
            slug=_unique_slug(db, resolved_name),
            bundle_name=parsed.bundle_name,
            name=resolved_name,
            subtitle=(subtitle or "").strip()[:200],
            description=(description or "").strip()[:20000],
            category=category.strip() or "效率工具",
            appgallery_url=normalize_huawei_store_url(appgallery_url) or extract_huawei_store_links(description)[0],
            apptest_url=normalize_huawei_store_url(apptest_url) or extract_huawei_store_links(description)[1],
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
        ensure_app_hero_cover(app, icon_bytes=parsed.icon_bytes)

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
        abs_pkg.unlink(missing_ok=True)
        if target_existing_id is not None:
            fresh_app = _load_owned_app(db, target_existing_id, user)
            if fresh_app.status == "published":
                enforce_app_takedown(db, fresh_app, pkg_safety, trigger_source="package_upload", commit=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"安装包文案触发防投毒安全规则：{pkg_safety.reason}",
        )
    app_id_final = app.id
    db.commit()
    db.expire_all()
    return to_app_detail(_load_owned_app(db, app_id_final, user))



@router.post("/apps", response_model=AppDetailOut, status_code=status.HTTP_201_CREATED)
def create_app(
    payload: AppCreateRequest,
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    github_repo: str | None = None
    if payload.github_repo:
        try:
            github_repo = normalize_github_repo(payload.github_repo)
        except GitHubCollectorError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    auto_ag, auto_at = extract_huawei_store_links(payload.description)
    app = AppListing(
        developer_id=user.id,
        slug=_unique_slug(db, payload.name),
        bundle_name=payload.bundle_name.strip(),
        name=payload.name.strip(),
        subtitle=payload.subtitle.strip(),
        description=payload.description.strip(),
        category=payload.category.strip(),
        icon_url=payload.icon_url.strip() if payload.icon_url else None,
        hero_cover_url=payload.hero_cover_url.strip() if payload.hero_cover_url else None,
        hero_cover_source="custom" if (payload.hero_cover_url and payload.hero_cover_url.strip()) else "none",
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
    data = payload.model_dump(exclude_unset=True)
    if "github_repo" in data:
        if data["github_repo"]:
            try:
                app.github_repo = normalize_github_repo(data["github_repo"])
            except GitHubCollectorError as exc:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
        else:
            app.github_repo = None
    if "supported_devices" in data and data["supported_devices"] is not None:
        app.supported_devices_csv = ",".join(dict.fromkeys(data["supported_devices"]))
    if "appgallery_regions" in data:
        app.appgallery_regions_csv = format_region_csv(data["appgallery_regions"])
    if "apptest_regions" in data:
        app.apptest_regions_csv = format_region_csv(data["apptest_regions"])
    for field in ("name", "subtitle", "description", "category", "icon_url", "hero_cover_url", "appgallery_url", "apptest_url", "include_prerelease", "release_tag_prefix"):
        if field in data:
            val = data[field]
            if field in ("appgallery_url", "apptest_url"):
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
                cleaned_hc = val.strip() if isinstance(val, str) else ""
                if cleaned_hc:
                    app.hero_cover_url = cleaned_hc
                    app.hero_cover_source = "custom"
                else:
                    app.hero_cover_url = None
                    app.hero_cover_source = "none"
                    ensure_app_hero_cover(app, force=True)
            elif field == "release_tag_prefix" and isinstance(val, str):
                setattr(app, field, val.strip() or None)
            else:
                setattr(app, field, val.strip() if isinstance(val, str) else val)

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
    return to_app_detail(_load_owned_app(db, app.id, user))



@router.post("/apps/{app_id}/icon", response_model=AppDetailOut)
async def upload_app_icon(
    app_id: int,
    file: UploadFile = File(...),
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    app = _load_owned_app(db, app_id, user)
    raw = await file.read()
    if len(raw) > 2 * 1024 * 1024:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="应用图标不能超过 2 MB")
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
    raw = await file.read()
    if len(raw) > 5 * 1024 * 1024:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="顶部背景图不能超过 5 MB")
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
        remove_stored_media_file(old_url)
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

    raw = await file.read()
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

    raw = await file.read()
    try:
        info = validate_video_for_device(raw, device_type)
    except MediaValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    rel_path = Path("apps") / str(app.id) / "videos" / device_type / f"{uuid.uuid4().hex}.mp4"
    abs_path = STORAGE_DIR / rel_path
    abs_path.parent.mkdir(parents=True, exist_ok=True)
    abs_path.write_bytes(raw)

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
    db.refresh(media)
    return AppMediaOut.model_validate(media)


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
    app = _load_owned_app(db, app_id, user)
    rel = AppRelease(
        app_id=app.id,
        tag_name=payload.tag_name.strip(),
        version_name=payload.version_name.strip(),
        version_code=payload.version_code,
        release_notes=payload.release_notes.strip(),
        is_prerelease=payload.is_prerelease,
        asset_name=payload.asset_name.strip(),
        asset_url=payload.asset_url.strip(),
        asset_size=payload.asset_size,
        sha256=payload.sha256.strip() if payload.sha256 else None,
        min_api_version=payload.min_api_version,
        source="manual_upload",
        published_at=utcnow(),
    )
    db.add(rel)
    app.updated_at = utcnow()
    db.commit()
    db.refresh(rel)
    return AppReleaseOut.model_validate(rel)


@router.post("/apps/{app_id}/submit", response_model=AppDetailOut)
def submit_for_review(
    app_id: int,
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    app = _load_owned_app(db, app_id, user)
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

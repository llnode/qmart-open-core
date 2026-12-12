"""Admin and Qmart Community Volunteer operational console router.

RBAC boundaries (`A2-08`, `A6-11`):
  - `require_staff` (admin + active community volunteers): app review & publication,
    listing metadata/media editing (preserving original developer ownership), review
    queue summaries, moderation event resolution, flagged review triage (with
    reviewer emails masked for volunteers), and email template preview.
  - `require_admin` (super admin ONLY): developer directory & PII (`GET/PATCH /admin/developers*`),
    Cloudflare email settings & test send (`/admin/email-settings*`), trusted GitHub
    auto-publish toggle (`/admin/apps/{id}/trusted-source`), editing `auto_publish_github` /
    `github_stars` / `github_forks` / `github_repo` on another developer's app, catalog-wide
    safety scans, and overriding active DMCA/legal takedown locks.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import and_, desc, func, or_, select
from sqlalchemy.orm import Session, selectinload

from .. import config as _config
from ..audit import record_staff_audit
from ..auth import require_admin, require_staff
from ..config import (
    CF_EMAIL_FROM_ADDRESS,
    CF_EMAIL_FROM_NAME,
    MEDIA_SPEC,
    PUBLIC_BASE_URL,
    SUPPORTED_CATEGORIES,
)
from ..content_safety import (
    audit_existing_app,
    moderate_image_bytes,
    moderate_text_fields,
    record_moderation_event,
)
from ..database import get_db
from ..email_service import (
    _resolve_effective_account_id,
    _resolve_effective_token,
    get_or_init_email_settings,
    is_deliverable_email,
    list_recent_email_logs,
    mask_secret_token,
    maybe_send_app_published_email,
    send_cloudflare_email,
    verify_cloudflare_token,
)
from ..email_templates import (
    list_email_locale_options,
    normalize_email_locale,
    render_app_claimed_email,
    render_app_published_email,
)
from ..github_collector import GitHubCollectorError, normalize_github_repo
from ..hap_parser import extract_theme_color
from ..hero_cover_generator import ensure_app_hero_cover, remove_stored_media_file
from ..media_validator import MediaValidationError, parse_image_bytes
from ..models import (
    AppClaimRequest,
    AppListing,
    AppModerationEvent,
    AppReview,
    EmailDeliveryLog,
    EmailNotificationSettings,
    StaffAuditLog,
    TakedownRequest,
    User,
    VolunteerMembership,
    utcnow,
)
from ..rating_engine import recalculate_app_rating
from ..region import format_region_csv
from ..schemas import (
    AdminAppUpdateRequest,
    AdminDeveloperClaimSummaryOut,
    AdminDeveloperDetailOut,
    AdminDeveloperItemOut,
    AdminDeveloperRegistrationDayOut,
    AdminDevelopersOverviewOut,
    AdminDeveloperUpdateRequest,
    AdminEmailDeliveryLogOut,
    AdminEmailPreviewOut,
    AdminEmailPreviewRequest,
    AdminEmailSettingsOut,
    AdminEmailSettingsUpdateRequest,
    AdminEmailTestOut,
    AdminEmailTestRequest,
    AdminEmailVerifyOut,
    AdminFlaggedReviewOut,
    AdminPublishRequest,
    AdminRejectRequest,
    AdminReviewHistoryItemOut,
    AdminReviewHistoryOut,
    AdminReviewModerateRequest,
    AdminReviewQueuesSummaryOut,
    AdminTrustedSourceRequest,
    AdminUnpublishRequest,
    AppDetailOut,
    AppSummaryOut,
    EmailLocaleOptionOut,
    GitHubImportRequest,
    GitHubSyncResponse,
    ModerationEventOut,
    ModerationEventResolveRequest,
    ModerationScanResponse,
)
from ..serializers import (
    is_developer_owned_app,
    normalize_huawei_store_url,
    to_app_detail,
    to_app_summary,
)
from .developer import (
    _is_user_own_app,
    _read_upload_bounded,
    _save_icon_bytes,
    _validate_hero_cover_url,
    _validate_icon_url,
    apply_hero_cover_upload,
    import_app_from_github,
    sync_github_releases_for_app,
)

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])

_CF_ACCOUNT_ID_RE = re.compile(r"^[0-9a-fA-F]{32}$")
# Strictly super-admin-only fields (forbidden for volunteers EVEN on their own apps).
_STRICT_ADMIN_ONLY_FIELDS = frozenset({"auto_publish_github", "github_stars", "github_forks"})
_REVIEW_HISTORY_IN_CHUNK = 500


def _mask_staff_email(email: str | None) -> str:
    raw = (email or "").strip()
    if "@" not in raw:
        return ""
    local, domain = raw.rsplit("@", 1)
    if len(local) <= 2:
        masked = f"{local[:1]}*"
    else:
        masked = f"{local[:2]}{'*' * min(4, len(local) - 2)}"
    return f"{masked}@{domain}"


def _escape_like(raw: str) -> str:
    return raw.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _enforce_td_note_immutability(
    staff_user: User,
    existing_note: str | None,
    next_note: str | None,
) -> None:
    """Prevent non-admin staff from modifying or erasing a `[TD-...]` legal takedown note."""
    if staff_user.role == "admin":
        return
    if existing_note and "[TD-" in existing_note:
        if (next_note or "").strip() != existing_note.strip():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="仅超级管理员可修改或清除包含法律下架编号 ([TD-...]) 的审核备注",
            )


def _find_active_takedown(
    db: Session,
    app: AppListing,
    *,
    bundle_name: str | None = None,
    github_repo: str | None = None,
) -> TakedownRequest | None:
    """Return an active upheld DMCA/legal takedown matching this app, bundle_name, or github_repo.

    Checking `bundle_name` and `github_repo` in addition to `app.id` ensures a volunteer
    cannot bypass a legal takedown by publishing a pre-existing duplicate draft listing.
    """
    direct = db.scalar(
        select(TakedownRequest)
        .where(
            TakedownRequest.app_id == app.id,
            TakedownRequest.status == "taken_down",
        )
        .order_by(desc(TakedownRequest.id))
        .limit(1)
    )
    if direct is not None:
        return direct

    match_clauses = []
    bundle_candidates = {
        b.strip().lower()
        for b in (app.bundle_name, bundle_name)
        if isinstance(b, str) and b.strip()
    }
    if bundle_candidates:
        match_clauses.append(func.lower(AppListing.bundle_name).in_(bundle_candidates))
    repo_candidates = {
        r.strip().lower()
        for r in (app.github_repo, github_repo)
        if isinstance(r, str) and r.strip()
    }
    if repo_candidates:
        match_clauses.append(func.lower(AppListing.github_repo).in_(repo_candidates))
    if not match_clauses:
        return None

    return db.scalar(
        select(TakedownRequest)
        .join(AppListing, AppListing.id == TakedownRequest.app_id)
        .where(
            TakedownRequest.status == "taken_down",
            or_(*match_clauses),
        )
        .order_by(desc(TakedownRequest.id))
        .limit(1)
    )


def _load_app_for_admin(db: Session, app_id: int) -> AppListing:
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
    return app


@router.get("/apps", response_model=list[AppSummaryOut])
def list_all_apps(
    status_filter: str | None = Query(
        default=None,
        alias="status",
        pattern="^(draft|pending_review|published|rejected|unpublished)$",
    ),
    q: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=500, ge=1, le=2000),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> list[AppSummaryOut]:
    stmt = (
        select(AppListing)
        .options(selectinload(AppListing.developer), selectinload(AppListing.releases))
        .order_by(desc(AppListing.updated_at), desc(AppListing.id))
    )
    if status_filter:
        stmt = stmt.where(AppListing.status == status_filter)
    q_clean = (q or "").strip()
    if q_clean:
        pat = f"%{_escape_like(q_clean)}%"
        stmt = stmt.where(
            or_(
                AppListing.name.ilike(pat, escape="\\"),
                AppListing.slug.ilike(pat, escape="\\"),
                AppListing.bundle_name.ilike(pat, escape="\\"),
                AppListing.github_repo.ilike(pat, escape="\\"),
                AppListing.subtitle.ilike(pat, escape="\\"),
            )
        )
    stmt = stmt.offset(offset).limit(limit)
    return [to_app_summary(a) for a in db.scalars(stmt).all()]


@router.post("/apps/import-github", response_model=AppDetailOut, status_code=status.HTTP_201_CREATED)
def admin_import_github(
    payload: GitHubImportRequest,
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    """Admin or Community Volunteer curates an open-source HarmonyOS app directly from GitHub Release."""
    created = import_app_from_github(db, staff_user, payload, is_curated=True)
    record_staff_audit(
        db,
        staff_user,
        action="app_import_github",
        target_type="app",
        target_id=created.id,
        summary=f"从 GitHub 收录应用「{created.name}」({created.github_repo or ''})",
    )
    db.commit()
    return created


# Crawler batch-ingest endpoint (/api/v1/admin/apps/ingest) has been removed.
# New apps enter via developer submissions, staff curated import, or GitHub Actions OIDC publish.



@router.get("/apps/{app_id}", response_model=AppDetailOut)
def get_app_for_admin(
    app_id: int,
    _: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    return to_app_detail(_load_app_for_admin(db, app_id))


@router.patch("/apps/{app_id}", response_model=AppDetailOut)
def admin_update_app(
    app_id: int,
    payload: AdminAppUpdateRequest,
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    """Admin or Community Volunteer can edit any app's details without ever altering ownership."""
    app = _load_app_for_admin(db, app_id)
    prev_status = app.status
    old_github_repo = app.github_repo
    old_hero_url = app.hero_cover_url
    orig_ownership = (
        app.developer_id,
        app.is_claimed,
        app.claimed_at,
        app.claimed_by_user_id,
        app.is_curated,
    )
    developer_owned = is_developer_owned_app(app)
    data = payload.model_dump(exclude_unset=True)

    # RBAC boundary (A2-08):
    # - `auto_publish_github`, `github_stars`, `github_forks` are strictly super-admin-only EVEN on own apps.
    # - `github_repo` cannot be changed by volunteers on another developer's app.
    is_own_app = _is_user_own_app(app, staff_user)
    if staff_user.role != "admin":
        if _STRICT_ADMIN_ONLY_FIELDS.intersection(data.keys()):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="仅超级管理员可修改可信自动同步或社区热度指标",
            )
        if not is_own_app and "github_repo" in data:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="仅超级管理员可修改他人应用的 GitHub 仓库绑定",
            )
        # Forbid volunteers from modifying or clearing a `[TD-...]` legal takedown audit note.
        if "review_note" in data:
            _enforce_td_note_immutability(
                staff_user,
                app.review_note,
                data["review_note"] if isinstance(data["review_note"], str) else None,
            )

    # Normalize incoming `github_repo` BEFORE checking active DMCA takedown locks so
    # non-canonical forms (`https://github.com/org/repo`, `org/repo.git`, `org/repo/`)
    # cannot evade duplicate-repo takedown matching.
    normalized_repo_update: str | None = None
    has_repo_update = "github_repo" in data
    if has_repo_update:
        raw_repo = (data["github_repo"] or "").strip()
        if raw_repo:
            try:
                normalized_repo_update = normalize_github_repo(raw_repo)
            except GitHubCollectorError as exc:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
        else:
            normalized_repo_update = None

    # Active DMCA / compliance takedown lock check (including duplicate bundle/repo drafts
    # and rebinding an already-published listing onto a taken-down repository/bundle).
    incoming_bundle = data.get("bundle_name") if isinstance(data.get("bundle_name"), str) else None
    takedown_override_ref: str | None = None
    active_td = _find_active_takedown(
        db,
        app,
        bundle_name=incoming_bundle,
        github_repo=normalized_repo_update,
    )
    if active_td is not None:
        effective_next_status = data.get("status") or prev_status
        rebound_identity = (
            has_repo_update
            and (old_github_repo or "").strip().lower() != (normalized_repo_update or "").strip().lower()
        ) or (
            incoming_bundle is not None
            and (app.bundle_name or "").strip().lower() != incoming_bundle.strip().lower()
        )
        if (data.get("status") == "published" and prev_status != "published") or (
            effective_next_status == "published" and rebound_identity
        ):
            if staff_user.role != "admin":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="该应用处于 DMCA/合规下架锁定状态，仅超级管理员处理申诉后方可重新上架或绑定该仓库",
                )
            takedown_override_ref = active_td.reference_id
        elif (
            staff_user.role != "admin"
            and "status" in data
            and data["status"] is not None
            and data["status"] != prev_status
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="该应用处于 DMCA/合规下架锁定状态，仅超级管理员可变更其审核状态",
            )

    if "supported_devices" in data and data["supported_devices"] is not None:
        app.supported_devices_csv = ",".join(dict.fromkeys(data["supported_devices"])) or "phone"
    if "appgallery_regions" in data:
        app.appgallery_regions_csv = format_region_csv(data["appgallery_regions"])
    if "apptest_regions" in data:
        app.apptest_regions_csv = format_region_csv(data["apptest_regions"])
    if has_repo_update:
        if (old_github_repo or "").strip().lower() != (normalized_repo_update or "").strip().lower():
            # Reset pinned OIDC numeric repo ID whenever the bound GitHub repository changes.
            app.github_repo_id = None
        app.github_repo = normalized_repo_update
    if "category" in data and data["category"] is not None:
        cat = data["category"].strip()
        if cat not in SUPPORTED_CATEGORIES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"不支持的应用分类「{cat}」，请从支持列表中选择：{', '.join(SUPPORTED_CATEGORIES)}",
            )
        app.category = cat

    hero_cover_updated = False
    hero_cover_cleaned: str | None = None
    for field in (
        "name",
        "subtitle",
        "description",
        "icon_url",
        "hero_cover_url",
        "appgallery_url",
        "apptest_url",
        "release_tag_prefix",
        "include_prerelease",
        "developer_name_override",
        "is_featured",
        "featured_rank",
        "auto_publish_github",
        "status",
        "review_note",
        "github_stars",
        "github_forks",
    ):
        if field in data:
            if field == "developer_name_override" and developer_owned:
                # Never overwrite developer attribution on claimed or developer-submitted apps.
                continue
            val = data[field]
            if field == "icon_url":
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
            elif isinstance(val, str) and field != "description":
                val = val.strip()
                if field in ("release_tag_prefix", "developer_name_override", "review_note") and not val:
                    val = None
                setattr(app, field, val)
            else:
                setattr(app, field, val)

    # Run content safety moderation on volunteer edits BEFORE writing any hero cover files or committing.
    if staff_user.role != "admin":
        vol_safety = moderate_text_fields(
            {
                "name": app.name,
                "subtitle": app.subtitle,
                "description": app.description,
                "github_repo": app.github_repo,
            }
        )
        if not vol_safety.allowed:
            db.rollback()
            fresh_app = _load_app_for_admin(db, app_id)
            record_moderation_event(
                db,
                app_id=fresh_app.id,
                app_slug=fresh_app.slug,
                app_name=fresh_app.name,
                github_repo=fresh_app.github_repo,
                verdict=vol_safety,
                trigger_source="volunteer_admin_edit",
            )
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"应用文案触发防投毒安全规则：{vol_safety.reason}",
            )

    if hero_cover_updated:
        if hero_cover_cleaned:
            app.hero_cover_url = hero_cover_cleaned
            app.hero_cover_source = "custom"
        else:
            app.hero_cover_url = None
            app.hero_cover_source = "none"
            ensure_app_hero_cover(app, force=True)

    # Explicitly guarantee staff edits never alter app ownership or claim metadata
    (
        app.developer_id,
        app.is_claimed,
        app.claimed_at,
        app.claimed_by_user_id,
        app.is_curated,
    ) = orig_ownership

    if app.status == "published" and app.published_at is None:
        app.published_at = utcnow()
    ensure_app_hero_cover(app)
    app.updated_at = utcnow()
    recalculate_app_rating(db, app)
    audit_action = "app_update"
    audit_summary = f"编辑应用「{app.name}」信息（状态：{app.status}）"
    if app.status != prev_status:
        if app.status == "rejected":
            audit_action = "app_reject"
            audit_summary = f"驳回应用「{app.name}」{('：' + app.review_note) if app.review_note else ''}"
        elif app.status == "unpublished":
            audit_action = "app_unpublish"
            audit_summary = f"下架应用「{app.name}」{('：' + app.review_note) if app.review_note else ''}"
        elif app.status == "published":
            audit_action = "app_publish"
            audit_summary = f"审核通过并上架应用「{app.name}」"
            if takedown_override_ref:
                audit_summary += f"（超级管理员覆写下架锁定 {takedown_override_ref}）"
    record_staff_audit(
        db,
        staff_user,
        action=audit_action,
        target_type="app",
        target_id=app.id,
        summary=audit_summary,
    )
    if takedown_override_ref:
        record_staff_audit(
            db,
            staff_user,
            action="takedown_override_publish",
            target_type="app",
            target_id=app.id,
            summary=f"超级管理员覆写生效中的下架工单 {takedown_override_ref} 并重新上架应用「{app.name}」",
        )
    db.commit()
    if old_hero_url and old_hero_url != app.hero_cover_url:
        remove_stored_media_file(old_hero_url, expected_app_id=app.id)
    refreshed = _load_app_for_admin(db, app.id)
    if prev_status != "published" and refreshed.status == "published":
        if maybe_send_app_published_email(db, refreshed) is not None:
            db.commit()
    return to_app_detail(refreshed)


@router.post("/apps/{app_id}/icon", response_model=AppDetailOut)
async def admin_upload_app_icon(
    app_id: int,
    file: UploadFile = File(...),
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    """Admin or Community Volunteer uploads/replaces an app's icon."""
    app = _load_app_for_admin(db, app_id)
    icon_max_bytes = int(MEDIA_SPEC["icon"]["max_bytes"])
    raw = await _read_upload_bounded(file, icon_max_bytes, "应用图标不能超过 2 MB")
    try:
        info = parse_image_bytes(raw)
    except MediaValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    if info.width < 128 or info.height < 128:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="应用图标分辨率至少为 128×128")

    img_safety = moderate_image_bytes(raw, filename=file.filename or "icon.png", is_icon=True)
    if not img_safety.allowed:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"图标触发图片安全拦截：{img_safety.reason}")

    app.icon_url = _save_icon_bytes(app.id, raw, info.mime_type)
    app.theme_color = extract_theme_color(raw)
    if app.hero_cover_source != "custom":
        ensure_app_hero_cover(app, force=True, icon_bytes=raw)
    app.updated_at = utcnow()
    record_staff_audit(
        db,
        staff_user,
        action="app_icon_upload",
        target_type="app",
        target_id=app.id,
        summary=f"更新应用「{app.name}」图标",
    )
    db.commit()
    return to_app_detail(_load_app_for_admin(db, app.id))


@router.post("/apps/{app_id}/hero-cover", response_model=AppDetailOut)
async def admin_upload_app_hero_cover(
    app_id: int,
    file: UploadFile = File(...),
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    """Admin or Community Volunteer uploads a custom App Detail top background image."""
    app = _load_app_for_admin(db, app_id)
    await apply_hero_cover_upload(db, app, file, actor=staff_user, trigger_source="admin_hero_cover_upload")
    return to_app_detail(_load_app_for_admin(db, app.id))


@router.post("/apps/{app_id}/hero-cover/regenerate", response_model=AppDetailOut)
def admin_regenerate_app_hero_cover(
    app_id: int,
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    """Admin or Community Volunteer regenerates an automatic tailored top background image."""
    app = _load_app_for_admin(db, app_id)
    ensure_app_hero_cover(app, force=True)
    app.updated_at = utcnow()
    record_staff_audit(
        db,
        staff_user,
        action="app_hero_cover_regenerate",
        target_type="app",
        target_id=app.id,
        summary=f"重新生成应用「{app.name}」顶部背景图",
    )
    db.commit()
    return to_app_detail(_load_app_for_admin(db, app.id))


@router.post("/apps/{app_id}/publish", response_model=AppDetailOut)
def publish_app(
    app_id: int,
    payload: AdminPublishRequest | None = None,
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    app = _load_app_for_admin(db, app_id)
    # Active DMCA / compliance takedown lock: volunteers cannot bypass; admin override is audited.
    active_td = _find_active_takedown(db, app)
    if active_td is not None and staff_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="该应用处于 DMCA/合规下架锁定状态，仅超级管理员处理申诉后方可重新上架",
        )
    if payload and payload.auto_publish_github is not None and staff_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="仅超级管理员可配置可信 GitHub 自动同步",
        )
    if payload and payload.review_note is not None:
        _enforce_td_note_immutability(staff_user, app.review_note, payload.review_note)
    prev_status = app.status
    ensure_app_hero_cover(app)
    app.status = "published"
    app.published_at = utcnow()
    app.updated_at = utcnow()
    if payload:
        if payload.is_featured is not None:
            app.is_featured = payload.is_featured
        if payload.featured_rank is not None:
            app.featured_rank = payload.featured_rank
        if payload.auto_publish_github is not None:
            app.auto_publish_github = payload.auto_publish_github
        if payload.review_note is not None:
            app.review_note = payload.review_note.strip() or None
    summary = f"审核通过并上架应用「{app.name}」{'（设为精选）' if app.is_featured else ''}"
    if active_td is not None:
        summary += f"（超级管理员覆写下架锁定 {active_td.reference_id}）"
    record_staff_audit(
        db,
        staff_user,
        action="app_publish",
        target_type="app",
        target_id=app.id,
        summary=summary,
    )
    if active_td is not None:
        record_staff_audit(
            db,
            staff_user,
            action="takedown_override_publish",
            target_type="app",
            target_id=app.id,
            summary=f"超级管理员覆写生效中的下架工单 {active_td.reference_id} 并重新上架应用「{app.name}」",
        )
    db.commit()
    refreshed = _load_app_for_admin(db, app.id)
    if prev_status != "published":
        if maybe_send_app_published_email(db, refreshed) is not None:
            db.commit()
    return to_app_detail(refreshed)


@router.patch("/apps/{app_id}/trusted-source", response_model=AppDetailOut)
def update_trusted_source(
    app_id: int,
    payload: AdminTrustedSourceRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    """Super Admin only: toggle trusted GitHub auto-publish synchronization."""
    app = _load_app_for_admin(db, app_id)
    app.auto_publish_github = payload.auto_publish_github
    app.updated_at = utcnow()
    record_staff_audit(
        db,
        admin_user,
        action="app_trusted_source",
        target_type="app",
        target_id=app.id,
        summary=f"{'开启' if app.auto_publish_github else '关闭'}应用「{app.name}」可信 GitHub 自动同步",
    )
    db.commit()
    return to_app_detail(_load_app_for_admin(db, app.id))


@router.post("/apps/{app_id}/reject", response_model=AppDetailOut)
def reject_app(
    app_id: int,
    payload: AdminRejectRequest,
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    app = _load_app_for_admin(db, app_id)
    cleaned_note = payload.review_note.strip()
    if staff_user.role != "admin":
        if _find_active_takedown(db, app) is not None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="该应用处于 DMCA/合规下架锁定状态，仅超级管理员可变更状态或备注",
            )
    _enforce_td_note_immutability(staff_user, app.review_note, cleaned_note)
    app.status = "rejected"
    app.review_note = cleaned_note
    app.updated_at = utcnow()
    record_staff_audit(
        db,
        staff_user,
        action="app_reject",
        target_type="app",
        target_id=app.id,
        summary=f"驳回应用「{app.name}」：{app.review_note}",
    )
    db.commit()
    return to_app_detail(_load_app_for_admin(db, app.id))


@router.post("/apps/{app_id}/unpublish", response_model=AppDetailOut)
def unpublish_app(
    app_id: int,
    payload: AdminUnpublishRequest | None = None,
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    app = _load_app_for_admin(db, app_id)
    if payload and payload.review_note is not None:
        cleaned_note = payload.review_note.strip()
        _enforce_td_note_immutability(staff_user, app.review_note, cleaned_note)
        if cleaned_note:
            app.review_note = cleaned_note
    app.status = "unpublished"
    app.updated_at = utcnow()
    record_staff_audit(
        db,
        staff_user,
        action="app_unpublish",
        target_type="app",
        target_id=app.id,
        summary=f"下架应用「{app.name}」{('：' + app.review_note) if app.review_note else ''}",
    )
    db.commit()
    return to_app_detail(_load_app_for_admin(db, app.id))


@router.patch("/apps/{app_id}/featured", response_model=AppDetailOut)
def update_featured(
    app_id: int,
    payload: AdminPublishRequest,
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> AppDetailOut:
    app = _load_app_for_admin(db, app_id)
    if payload.is_featured is not None:
        app.is_featured = payload.is_featured
    if payload.featured_rank is not None:
        app.featured_rank = payload.featured_rank
    app.updated_at = utcnow()
    record_staff_audit(
        db,
        staff_user,
        action="app_featured",
        target_type="app",
        target_id=app.id,
        summary=f"更新应用「{app.name}」精选设置（featured={app.is_featured}, rank={app.featured_rank}）",
    )
    db.commit()
    return to_app_detail(_load_app_for_admin(db, app.id))


@router.post("/apps/{app_id}/sync-github", response_model=GitHubSyncResponse)
def admin_sync_github(
    app_id: int,
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> GitHubSyncResponse:
    app = _load_app_for_admin(db, app_id)
    res = sync_github_releases_for_app(db, app)
    record_staff_audit(
        db,
        staff_user,
        action="app_sync_github",
        target_type="app",
        target_id=app.id,
        summary=f"手动同步应用「{app.name}」GitHub Releases（新增 {res.synced_count} 个）",
    )
    db.commit()
    return res


@router.get("/queues/summary", response_model=AdminReviewQueuesSummaryOut)
def admin_review_queues_summary(
    _: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> AdminReviewQueuesSummaryOut:
    """Live badge counts across all staff review queues (apps, claims, moderation, flagged reviews, takedowns)."""
    now_utc = utcnow()
    pending_apps = db.scalar(
        select(func.count()).select_from(AppListing).where(AppListing.status == "pending_review")
    ) or 0
    # Exclude expired pending_proof claims so badge counts never stay inflated by dead challenges.
    pending_claims = db.scalar(
        select(func.count())
        .select_from(AppClaimRequest)
        .where(
            or_(
                AppClaimRequest.status.in_(["pending_admin", "needs_more_info"]),
                and_(
                    AppClaimRequest.status == "pending_proof",
                    AppClaimRequest.expires_at > now_utc,
                ),
            )
        )
    ) or 0
    pending_mod = db.scalar(
        select(func.count())
        .select_from(AppModerationEvent)
        .where(AppModerationEvent.resolved_at.is_(None))
    ) or 0
    pending_reviews = db.scalar(
        select(func.count())
        .select_from(AppReview)
        .where(AppReview.is_flagged_anomaly.is_(True))
        .where(AppReview.status == "published")
    ) or 0
    pending_takedowns = db.scalar(
        select(func.count())
        .select_from(TakedownRequest)
        .where(TakedownRequest.status.in_(("submitted", "under_review", "counter_notice")))
    ) or 0
    return AdminReviewQueuesSummaryOut(
        pending_apps_count=int(pending_apps),
        pending_claims_count=int(pending_claims),
        pending_moderation_count=int(pending_mod),
        pending_reviews_count=int(pending_reviews),
        pending_takedowns_count=int(pending_takedowns),
        total_pending_count=int(
            pending_apps + pending_claims + pending_mod + pending_reviews + pending_takedowns
        ),
    )


@router.get("/moderation/events", response_model=list[ModerationEventOut])
def admin_list_moderation_events(
    unresolved_only: bool = Query(default=False),
    limit: int = Query(default=100, ge=1, le=500),
    _: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> list[ModerationEventOut]:
    stmt = select(AppModerationEvent)
    if unresolved_only:
        stmt = stmt.where(AppModerationEvent.resolved_at.is_(None))
    rows = db.scalars(
        stmt.order_by(desc(AppModerationEvent.created_at), desc(AppModerationEvent.id)).limit(limit)
    ).all()
    return [ModerationEventOut.model_validate(r) for r in rows]


@router.post("/moderation/events/{event_id}/resolve", response_model=ModerationEventOut)
def admin_resolve_moderation_event(
    event_id: int,
    payload: ModerationEventResolveRequest | None = None,
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> ModerationEventOut:
    """Admin or Community Volunteer marks a security/anti-poisoning moderation alert as reviewed/resolved."""
    ev = db.get(AppModerationEvent, event_id)
    if ev is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="安全告警事件不存在")
    note = (payload.note.strip() if payload and payload.note else "")[:1000]
    ev.resolved_at = utcnow()
    ev.resolved_by_user_id = staff_user.id
    ev.resolution_note = note or "已人工复核确认"
    record_staff_audit(
        db,
        staff_user,
        action="moderation_event_resolve",
        target_type="moderation_event",
        target_id=ev.id,
        summary=f"复核处理安全告警 #{ev.id}「{ev.app_name or ev.app_slug}」：{ev.resolution_note}",
    )
    db.commit()
    db.refresh(ev)
    return ModerationEventOut.model_validate(ev)


def _serialize_admin_review(rev: AppReview, *, mask_email: bool = False) -> AdminFlaggedReviewOut:
    raw_email = rev.user.email if rev.user else ""
    return AdminFlaggedReviewOut(
        id=rev.id,
        app_id=rev.app_id,
        app_name=rev.app.name if rev.app else f"App #{rev.app_id}",
        app_slug=rev.app.slug if rev.app else "",
        user_id=rev.user_id,
        author_name=rev.user.display_name if rev.user else f"User #{rev.user_id}",
        author_email=_mask_staff_email(raw_email) if mask_email else raw_email,
        rating=rev.rating,
        title=rev.title,
        content=rev.content,
        device_type=rev.device_type,
        app_version=rev.app_version,
        trust_weight=float(rev.trust_weight or 0.0),
        is_verified_download=bool(rev.is_verified_download),
        is_flagged_anomaly=bool(rev.is_flagged_anomaly),
        status=rev.status,
        created_at=rev.created_at,
        updated_at=rev.updated_at,
    )


@router.get("/reviews", response_model=list[AdminFlaggedReviewOut])
def admin_list_reviews(
    flagged_only: bool = Query(default=True),
    status_filter: str | None = Query(default=None, alias="status", pattern="^(published|hidden)$"),
    limit: int = Query(default=100, ge=1, le=500),
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> list[AdminFlaggedReviewOut]:
    """List flagged anomalous reviews (or all reviews) for Community Volunteer & Admin moderation."""
    stmt = select(AppReview).options(selectinload(AppReview.app), selectinload(AppReview.user))
    if flagged_only:
        stmt = stmt.where(AppReview.is_flagged_anomaly.is_(True))
    if status_filter:
        stmt = stmt.where(AppReview.status == status_filter)
    rows = db.scalars(stmt.order_by(desc(AppReview.updated_at), desc(AppReview.id)).limit(limit)).all()
    mask_email = staff_user.role != "admin"
    return [_serialize_admin_review(r, mask_email=mask_email) for r in rows]


@router.post("/reviews/{review_id}/approve", response_model=AdminFlaggedReviewOut)
def admin_approve_review(
    review_id: int,
    payload: AdminReviewModerateRequest | None = None,
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> AdminFlaggedReviewOut:
    """Clear anomaly flag and keep review published."""
    rev = db.scalar(
        select(AppReview)
        .options(selectinload(AppReview.app), selectinload(AppReview.user))
        .where(AppReview.id == review_id)
    )
    if rev is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="评论不存在")
    rev.is_flagged_anomaly = False
    rev.status = "published"
    if float(rev.trust_weight or 0.0) < 0.8:
        rev.trust_weight = 1.0
    rev.updated_at = utcnow()
    if rev.app is not None:
        recalculate_app_rating(db, rev.app)
    note = (payload.note.strip() if payload and payload.note else "")
    record_staff_audit(
        db,
        staff_user,
        action="review_approve",
        target_type="review",
        target_id=rev.id,
        summary=f"复核通过应用「{rev.app.name if rev.app else rev.app_id}」评论 #{rev.id}" + (f"（{note}）" if note else ""),
    )
    db.commit()
    db.refresh(rev)
    return _serialize_admin_review(rev, mask_email=(staff_user.role != "admin"))


@router.post("/reviews/{review_id}/hide", response_model=AdminFlaggedReviewOut)
def admin_hide_review(
    review_id: int,
    payload: AdminReviewModerateRequest | None = None,
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> AdminFlaggedReviewOut:
    """Hide a flagged or abusive user review and recalculate app composite rating."""
    rev = db.scalar(
        select(AppReview)
        .options(selectinload(AppReview.app), selectinload(AppReview.user))
        .where(AppReview.id == review_id)
    )
    if rev is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="评论不存在")
    rev.status = "hidden"
    rev.is_flagged_anomaly = False
    rev.updated_at = utcnow()
    if rev.app is not None:
        recalculate_app_rating(db, rev.app)
    note = (payload.note.strip() if payload and payload.note else "")
    record_staff_audit(
        db,
        staff_user,
        action="review_hide",
        target_type="review",
        target_id=rev.id,
        summary=f"隐藏应用「{rev.app.name if rev.app else rev.app_id}」异常评论 #{rev.id}" + (f"（{note}）" if note else ""),
    )
    db.commit()
    db.refresh(rev)
    return _serialize_admin_review(rev, mask_email=(staff_user.role != "admin"))


def _extract_quoted_app_name(summary: str) -> str:
    start = summary.find("「")
    end = summary.find("」", start + 1) if start >= 0 else -1
    if start >= 0 and end > start + 1:
        return summary[start + 1 : end]
    return ""


@router.get("/review-history", response_model=AdminReviewHistoryOut)
def admin_review_history(
    outcome: str = Query(default="all", pattern="^(all|approved|rejected|unpublished|blocked)$"),
    q: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=150, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> AdminReviewHistoryOut:
    """Unified review & moderation history across staff decisions, takedowns, auto-blocks, and rejected/unpublished apps."""
    audit_rows = db.scalars(
        select(StaffAuditLog)
        .where(
            StaffAuditLog.action.in_(
                ["app_publish", "app_reject", "app_unpublish", "takedown_taken_down", "takedown_rejected"]
            )
        )
        .order_by(desc(StaffAuditLog.created_at), desc(StaffAuditLog.id))
    ).all()
    # Exclude soft `review_needed` alerts so they are never misclassified as unpublished takedowns.
    mod_rows = db.scalars(
        select(AppModerationEvent)
        .where(AppModerationEvent.action.in_(["block", "takedown"]))
        .order_by(desc(AppModerationEvent.created_at), desc(AppModerationEvent.id))
    ).all()
    inactive_apps = db.scalars(
        select(AppListing)
        .where(AppListing.status.in_(["rejected", "unpublished"]))
        .order_by(desc(AppListing.updated_at), desc(AppListing.id))
    ).all()

    takedown_ids: set[int] = {
        int(r.target_id)
        for r in audit_rows
        if r.target_type == "takedown" and r.target_id is not None
    }
    takedowns_by_id: dict[int, TakedownRequest] = {}
    if takedown_ids:
        # Chunk `.in_(...)` queries in batches of 500 to stay safely below SQLite's 999 bind-parameter ceiling.
        td_id_list = sorted(takedown_ids)
        for i in range(0, len(td_id_list), _REVIEW_HISTORY_IN_CHUNK):
            chunk = td_id_list[i : i + _REVIEW_HISTORY_IN_CHUNK]
            for td in db.scalars(select(TakedownRequest).where(TakedownRequest.id.in_(chunk))).all():
                takedowns_by_id[td.id] = td

    referenced_app_ids: set[int] = set()
    for r in audit_rows:
        if r.target_type == "takedown" and r.target_id is not None:
            td = takedowns_by_id.get(int(r.target_id))
            if td and td.app_id is not None:
                referenced_app_ids.add(int(td.app_id))
        elif r.target_id is not None:
            referenced_app_ids.add(int(r.target_id))
    for m in mod_rows:
        if m.app_id is not None:
            referenced_app_ids.add(int(m.app_id))

    apps_by_id: dict[int, AppListing] = {a.id: a for a in inactive_apps}
    missing_ids = referenced_app_ids - set(apps_by_id.keys())
    if missing_ids:
        missing_list = sorted(missing_ids)
        for i in range(0, len(missing_list), _REVIEW_HISTORY_IN_CHUNK):
            chunk = missing_list[i : i + _REVIEW_HISTORY_IN_CHUNK]
            for a in db.scalars(select(AppListing).where(AppListing.id.in_(chunk))).all():
                apps_by_id[a.id] = a

    merged: list[AdminReviewHistoryItemOut] = []
    # Track app IDs already represented by a staff reject/unpublish/takedown audit or
    # auto-moderation event so we do not emit duplicate fallback `status_snapshot` rows.
    covered_negative_app_ids: set[int] = set()

    action_to_outcome = {
        "app_publish": "approved",
        "app_reject": "rejected",
        "app_unpublish": "unpublished",
        "takedown_taken_down": "unpublished",
        "takedown_rejected": "rejected",
    }

    for r in audit_rows:
        out_kind = action_to_outcome.get(r.action, "approved")
        if r.target_type == "takedown":
            td = takedowns_by_id.get(int(r.target_id)) if r.target_id is not None else None
            app = apps_by_id.get(td.app_id) if (td and td.app_id is not None) else None
            resolved_app_id = app.id if app else (td.app_id if td else None)
            if resolved_app_id is not None and out_kind == "unpublished":
                covered_negative_app_ids.add(int(resolved_app_id))
            app_name = (
                app.name
                if app
                else ((td.app_slug if td and td.app_slug else None) or (td.reference_id if td else f"Takedown #{r.target_id or r.id}"))
            )
            merged.append(
                AdminReviewHistoryItemOut(
                    id=f"audit-{r.id}",
                    source="staff_review",
                    outcome=out_kind,
                    app_id=resolved_app_id,
                    app_name=app_name,
                    app_slug=app.slug if app else (td.app_slug if td and td.app_slug else None),
                    bundle_name=app.bundle_name if app else None,
                    github_repo=app.github_repo if app else None,
                    current_status=app.status if app else (td.status if td else None),
                    category=app.category if app else (td.report_type if td else None),
                    actor_name=r.actor_name or "Staff",
                    actor_role=r.actor_role or "staff",
                    reason=r.summary or (td.resolution_note or "" if td else ""),
                    trigger_source=r.action,
                    created_at=r.created_at,
                )
            )
            continue

        app = apps_by_id.get(r.target_id) if r.target_id is not None else None
        if r.target_id is not None and out_kind in ("rejected", "unpublished"):
            covered_negative_app_ids.add(int(r.target_id))
        app_name = app.name if app else (_extract_quoted_app_name(r.summary) or f"App #{r.target_id or r.id}")
        merged.append(
            AdminReviewHistoryItemOut(
                id=f"audit-{r.id}",
                source="staff_review",
                outcome=out_kind,
                app_id=app.id if app else r.target_id,
                app_name=app_name,
                app_slug=app.slug if app else None,
                bundle_name=app.bundle_name if app else None,
                github_repo=app.github_repo if app else None,
                current_status=app.status if app else None,
                category=app.category if app else None,
                actor_name=r.actor_name or "Staff",
                actor_role=r.actor_role or "staff",
                reason=r.summary or (app.review_note or "" if app else ""),
                trigger_source=r.action,
                created_at=r.created_at,
            )
        )

    for m in mod_rows:
        app = apps_by_id.get(m.app_id) if m.app_id is not None else None
        out_kind = "blocked" if m.action == "block" else "unpublished"
        if m.app_id is not None:
            covered_negative_app_ids.add(int(m.app_id))
        merged.append(
            AdminReviewHistoryItemOut(
                id=f"mod-{m.id}",
                source="auto_moderation",
                outcome=out_kind,
                app_id=app.id if app else m.app_id,
                app_name=(app.name if app else m.app_name) or m.app_slug or f"Event #{m.id}",
                app_slug=app.slug if app else (m.app_slug or None),
                bundle_name=app.bundle_name if app else None,
                github_repo=(app.github_repo if app else None) or m.github_repo,
                current_status=app.status if app else ("blocked" if m.action == "block" else "unpublished"),
                category=m.category,
                actor_name="系统安全审核",
                actor_role="system",
                reason=m.reason or "",
                trigger_source=m.trigger_source,
                created_at=m.created_at,
            )
        )

    for a in inactive_apps:
        if a.id in covered_negative_app_ids:
            continue
        out_kind = "rejected" if a.status == "rejected" else "unpublished"
        merged.append(
            AdminReviewHistoryItemOut(
                id=f"app-{a.id}",
                source="status_snapshot",
                outcome=out_kind,
                app_id=a.id,
                app_name=a.name,
                app_slug=a.slug,
                bundle_name=a.bundle_name,
                github_repo=a.github_repo,
                current_status=a.status,
                category=a.category,
                actor_name="系统 / 审核记录",
                actor_role="system" if (a.review_note or "").startswith("[自动") else "staff",
                reason=a.review_note or ("管理员已驳回" if out_kind == "rejected" else "应用已下架"),
                trigger_source="status_snapshot",
                created_at=a.updated_at,
            )
        )

    merged.sort(key=lambda item: _as_utc_dt(item.created_at), reverse=True)

    approved_count = sum(1 for x in merged if x.outcome == "approved")
    rejected_count = sum(1 for x in merged if x.outcome == "rejected")
    unpublished_count = sum(1 for x in merged if x.outcome == "unpublished")
    blocked_count = sum(1 for x in merged if x.outcome == "blocked")

    q_norm = (q or "").strip().lower()
    filtered: list[AdminReviewHistoryItemOut] = []
    for item in merged:
        if outcome != "all" and item.outcome != outcome:
            continue
        if q_norm:
            hay = " ".join(
                [
                    item.app_name.lower(),
                    (item.app_slug or "").lower(),
                    (item.bundle_name or "").lower(),
                    (item.github_repo or "").lower(),
                    (item.actor_name or "").lower(),
                    (item.reason or "").lower(),
                    (item.category or "").lower(),
                ]
            )
            if q_norm not in hay:
                continue
        filtered.append(item)

    return AdminReviewHistoryOut(
        total=len(filtered),
        approved_count=approved_count,
        rejected_count=rejected_count,
        unpublished_count=unpublished_count,
        blocked_count=blocked_count,
        items=filtered[offset : offset + limit],
    )


@router.post("/moderation/scan", response_model=ModerationScanResponse)
def admin_scan_catalog_safety(
    dry_run: bool = Query(default=True),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ModerationScanResponse:
    """Run anti-poisoning text, image moderation & anti-forgery audit across all published apps."""
    apps = db.scalars(
        select(AppListing)
        .options(selectinload(AppListing.releases), selectinload(AppListing.media_items))
        .where(AppListing.status == "published")
        .order_by(AppListing.id.asc())
    ).all()
    findings: list[dict[str, object]] = []
    taken_down = 0
    for app in apps:
        verdict = audit_existing_app(
            db,
            app,
            apply_takedown=(not dry_run),
            trigger_source="admin_catalog_scan",
        )
        if not verdict.allowed:
            findings.append(
                {
                    "app_id": app.id,
                    "slug": app.slug,
                    "name": app.name,
                    "github_repo": app.github_repo,
                    "bundle_name": app.bundle_name,
                    "category": verdict.category,
                    "action": verdict.action,
                    "reason": verdict.reason,
                    "score": verdict.score,
                }
            )
            if not dry_run:
                taken_down += 1
    if not dry_run:
        db.commit()
    return ModerationScanResponse(
        scanned=len(apps),
        flagged=len(findings),
        taken_down=taken_down,
        dry_run=dry_run,
        findings=findings,
    )


_SHANGHAI_TZ = timezone(timedelta(hours=8))


def _as_utc_dt(dt: datetime | None) -> datetime:
    if dt is None:
        return datetime.now(timezone.utc)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _build_developer_item(
    user: User,
    app_stats_by_dev: dict[int, dict[str, int]],
    claimed_by_dev: dict[int, int],
    pending_claims_by_dev: dict[int, int],
    reviews_by_user: dict[int, int],
) -> AdminDeveloperItemOut:
    st = app_stats_by_dev.get(user.id) or {}
    return AdminDeveloperItemOut(
        id=user.id,
        email=user.email,
        username=user.username,
        display_name=user.display_name,
        role=user.role,
        auth_provider=user.auth_provider or "email",
        github_username=user.github_username,
        avatar_url=user.avatar_url,
        is_active=bool(getattr(user, "is_active", True)),
        created_at=user.created_at,
        apps_total=int(st.get("total", 0)),
        apps_published=int(st.get("published", 0)),
        apps_pending=int(st.get("pending_review", 0)),
        apps_draft=int(st.get("draft", 0)),
        claimed_apps_count=int(claimed_by_dev.get(user.id, 0)),
        pending_claims_count=int(pending_claims_by_dev.get(user.id, 0)),
        reviews_count=int(reviews_by_user.get(user.id, 0)),
        total_downloads=int(st.get("downloads", 0)),
    )


def _collect_developer_aggregates(
    db: Session,
) -> tuple[dict[int, dict[str, int]], dict[int, int], dict[int, int], dict[int, int]]:
    app_stats_by_dev: dict[int, dict[str, int]] = {}
    for dev_id, app_status, cnt, dl_sum in db.execute(
        select(
            AppListing.developer_id,
            AppListing.status,
            func.count(AppListing.id),
            func.coalesce(func.sum(AppListing.download_count), 0),
        ).group_by(AppListing.developer_id, AppListing.status)
    ).all():
        entry = app_stats_by_dev.setdefault(
            int(dev_id),
            {"total": 0, "published": 0, "pending_review": 0, "draft": 0, "downloads": 0},
        )
        c = int(cnt or 0)
        entry["total"] += c
        entry["downloads"] += int(dl_sum or 0)
        if app_status in entry:
            entry[app_status] += c

    claimed_by_dev: dict[int, int] = {}
    for uid, cnt in db.execute(
        select(AppListing.claimed_by_user_id, func.count(AppListing.id))
        .where(AppListing.is_claimed.is_(True), AppListing.claimed_by_user_id.is_not(None))
        .group_by(AppListing.claimed_by_user_id)
    ).all():
        if uid is not None:
            claimed_by_dev[int(uid)] = int(cnt or 0)

    pending_claims_by_dev: dict[int, int] = {}
    for uid, cnt in db.execute(
        select(AppClaimRequest.claimant_user_id, func.count(AppClaimRequest.id))
        .where(AppClaimRequest.status.in_(["pending_proof", "needs_more_info", "pending_admin"]))
        .group_by(AppClaimRequest.claimant_user_id)
    ).all():
        pending_claims_by_dev[int(uid)] = int(cnt or 0)

    reviews_by_user: dict[int, int] = {}
    for uid, cnt in db.execute(
        select(AppReview.user_id, func.count(AppReview.id)).group_by(AppReview.user_id)
    ).all():
        reviews_by_user[int(uid)] = int(cnt or 0)

    return app_stats_by_dev, claimed_by_dev, pending_claims_by_dev, reviews_by_user


@router.get("/developers", response_model=AdminDevelopersOverviewOut)
def admin_list_developers(
    q: str | None = Query(default=None, max_length=120),
    role: str | None = Query(default=None, pattern="^(all|developer|volunteer|admin)$"),
    auth_provider: str | None = Query(default=None, pattern="^(all|email|google|both)$"),
    status_filter: str | None = Query(default=None, alias="status", pattern="^(all|active|disabled)$"),
    has_apps: str | None = Query(default=None, pattern="^(all|yes|no)$"),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminDevelopersOverviewOut:
    """Return registered developer statistics, 14-day signup trend, and filterable user directory."""
    all_users = db.scalars(select(User).order_by(desc(User.created_at), desc(User.id))).all()
    app_stats_by_dev, claimed_by_dev, pending_claims_by_dev, reviews_by_user = _collect_developer_aggregates(db)

    now_utc = utcnow()
    today_cn = now_utc.astimezone(_SHANGHAI_TZ).date()
    day_7_cutoff = today_cn - timedelta(days=6)
    day_30_cutoff = today_cn - timedelta(days=29)

    trend_days = [today_cn - timedelta(days=offset) for offset in range(13, -1, -1)]
    trend_map: dict[str, dict[str, int]] = {d.isoformat(): {"count": 0, "developers": 0} for d in trend_days}

    total_developers = 0
    total_volunteers = 0
    total_admins = 0
    active_users = 0
    disabled_users = 0
    registered_today = 0
    registered_7d = 0
    registered_30d = 0
    developers_with_apps = 0
    developers_with_published_apps = 0
    developers_with_claimed_apps = 0
    by_auth_provider: dict[str, int] = {"google": 0, "email": 0, "both": 0}

    all_items: list[AdminDeveloperItemOut] = []
    for u in all_users:
        item = _build_developer_item(u, app_stats_by_dev, claimed_by_dev, pending_claims_by_dev, reviews_by_user)
        all_items.append(item)

        if item.role == "developer":
            total_developers += 1
        elif item.role == "volunteer":
            total_volunteers += 1
        elif item.role == "admin":
            total_admins += 1

        if item.is_active:
            active_users += 1
        else:
            disabled_users += 1

        prov = item.auth_provider if item.auth_provider in by_auth_provider else "email"
        by_auth_provider[prov] = by_auth_provider.get(prov, 0) + 1

        if item.apps_total > 0:
            developers_with_apps += 1
        if item.apps_published > 0:
            developers_with_published_apps += 1
        if item.claimed_apps_count > 0:
            developers_with_claimed_apps += 1

        created_cn = _as_utc_dt(u.created_at).astimezone(_SHANGHAI_TZ).date()
        if created_cn == today_cn:
            registered_today += 1
        if created_cn >= day_7_cutoff:
            registered_7d += 1
        if created_cn >= day_30_cutoff:
            registered_30d += 1

        dk = created_cn.isoformat()
        if dk in trend_map:
            trend_map[dk]["count"] += 1
            if item.role == "developer":
                trend_map[dk]["developers"] += 1

    # Apply optional query filters to the returned list (keeping top KPIs global)
    q_norm = (q or "").strip().lower()
    filtered: list[AdminDeveloperItemOut] = []
    for item in all_items:
        if role and role != "all" and item.role != role:
            continue
        if auth_provider and auth_provider != "all" and item.auth_provider != auth_provider:
            continue
        if status_filter == "active" and not item.is_active:
            continue
        if status_filter == "disabled" and item.is_active:
            continue
        if has_apps == "yes" and item.apps_total <= 0 and item.claimed_apps_count <= 0:
            continue
        if has_apps == "no" and (item.apps_total > 0 or item.claimed_apps_count > 0):
            continue
        if q_norm:
            hay = " ".join(
                [
                    item.email.lower(),
                    item.username.lower(),
                    item.display_name.lower(),
                    (item.github_username or "").lower(),
                ]
            )
            if q_norm not in hay:
                continue
        filtered.append(item)

    return AdminDevelopersOverviewOut(
        total_users=len(all_users),
        total_developers=total_developers,
        total_volunteers=total_volunteers,
        total_admins=total_admins,
        active_users=active_users,
        disabled_users=disabled_users,
        registered_today=registered_today,
        registered_7d=registered_7d,
        registered_30d=registered_30d,
        developers_with_apps=developers_with_apps,
        developers_with_published_apps=developers_with_published_apps,
        developers_with_claimed_apps=developers_with_claimed_apps,
        by_auth_provider=by_auth_provider,
        daily_registrations_14d=[
            AdminDeveloperRegistrationDayOut(
                date=d.isoformat(),
                count=trend_map[d.isoformat()]["count"],
                developers=trend_map[d.isoformat()]["developers"],
            )
            for d in trend_days
        ],
        developers=filtered,
    )


@router.get("/developers/{user_id}", response_model=AdminDeveloperDetailOut)
def admin_get_developer_detail(
    user_id: int,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminDeveloperDetailOut:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="开发者账号不存在")

    app_stats_by_dev, claimed_by_dev, pending_claims_by_dev, reviews_by_user = _collect_developer_aggregates(db)
    dev_item = _build_developer_item(user, app_stats_by_dev, claimed_by_dev, pending_claims_by_dev, reviews_by_user)

    apps = db.scalars(
        select(AppListing)
        .options(selectinload(AppListing.developer), selectinload(AppListing.releases))
        .where(or_(AppListing.developer_id == user.id, AppListing.claimed_by_user_id == user.id))
        .order_by(desc(AppListing.updated_at), desc(AppListing.id))
    ).all()

    claims = db.scalars(
        select(AppClaimRequest)
        .options(selectinload(AppClaimRequest.app))
        .where(AppClaimRequest.claimant_user_id == user.id)
        .order_by(desc(AppClaimRequest.created_at))
        .limit(20)
    ).all()

    return AdminDeveloperDetailOut(
        developer=dev_item,
        apps=[to_app_summary(a) for a in apps],
        recent_claims=[
            AdminDeveloperClaimSummaryOut(
                id=c.id,
                app_id=c.app_id,
                app_name=c.app.name if c.app else f"App #{c.app_id}",
                app_slug=c.app.slug if c.app else "",
                method=c.method,
                status=c.status,
                created_at=c.created_at,
            )
            for c in claims
        ],
    )


@router.patch("/developers/{user_id}", response_model=AdminDeveloperItemOut)
def admin_update_developer(
    user_id: int,
    payload: AdminDeveloperUpdateRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminDeveloperItemOut:
    """Super Admin updates developer profile, disables/enables account, or revokes active sessions."""
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="开发者账号不存在")

    changes: list[str] = []
    action_name = "developer_update"

    if payload.display_name is not None:
        cleaned = payload.display_name.strip()
        if not cleaned:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="显示名称不能为空")
        if cleaned != target.display_name:
            target.display_name = cleaned
            changes.append(f"名称->{cleaned}")

    if payload.github_username is not None:
        gh = payload.github_username.strip().lstrip("@")
        new_gh = gh or None
        if new_gh != target.github_username:
            target.github_username = new_gh
            changes.append(f"GitHub->{new_gh or '空'}")

    if payload.is_active is not None and payload.is_active != bool(getattr(target, "is_active", True)):
        if not payload.is_active:
            if target.id == admin_user.id:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不能停用当前登录的管理员账号")
            if target.role == "admin":
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不能停用管理员账号")
            target.is_active = False
            target.token_version = int(target.token_version or 1) + 1
            # If the disabled user is an active community volunteer, immediately offboard
            # their VolunteerMembership and demote their role so disabled volunteers never
            # stay listed as active volunteers (A2-21).
            now_utc = utcnow()
            active_mems = db.scalars(
                select(VolunteerMembership).where(
                    VolunteerMembership.user_id == target.id,
                    VolunteerMembership.status == "active",
                )
            ).all()
            if target.role == "volunteer" or active_mems:
                offboard_reason = (payload.reason or "").strip() or "账号已停用，自动回收志愿者权限"
                for mem in active_mems:
                    mem.status = "offboarded"
                    mem.offboarded_at = now_utc
                    mem.offboarded_by_user_id = admin_user.id
                    mem.offboard_type = "admin_removed"
                    mem.offboard_reason = offboard_reason
                target.role = "developer"
                changes.append("同步离职并回收志愿者角色")
            action_name = "developer_disable"
            changes.append("停用账号并吊销会话")
        else:
            target.is_active = True
            action_name = "developer_enable"
            changes.append("恢复启用账号")

    if payload.revoke_sessions:
        target.token_version = int(target.token_version or 1) + 1
        if action_name == "developer_update":
            action_name = "developer_revoke_sessions"
        changes.append("强制下线现有会话")

    if changes:
        reason_tail = f"（原因：{payload.reason.strip()}）" if payload.reason and payload.reason.strip() else ""
        record_staff_audit(
            db,
            admin_user,
            action=action_name,
            target_type="user",
            target_id=target.id,
            summary=f"管理账号 {target.display_name} ({target.email})：" + "，".join(changes) + reason_tail,
        )
        db.commit()
        db.refresh(target)

    app_stats_by_dev, claimed_by_dev, pending_claims_by_dev, reviews_by_user = _collect_developer_aggregates(db)
    return _build_developer_item(target, app_stats_by_dev, claimed_by_dev, pending_claims_by_dev, reviews_by_user)


def _serialize_email_settings(db: Session, row: EmailNotificationSettings) -> AdminEmailSettingsOut:
    eff_token = _resolve_effective_token(row)
    eff_account = _resolve_effective_account_id(row)
    logs = list_recent_email_logs(db, limit=30)
    return AdminEmailSettingsOut(
        provider=row.provider or "cloudflare",
        cloudflare_account_id=eff_account,
        api_token_configured=bool(eff_token),
        api_token_preview=mask_secret_token(eff_token),
        sending_domain=row.sending_domain or _config.CF_EMAIL_SENDING_DOMAIN,
        from_email=row.from_email or _config.CF_EMAIL_FROM_ADDRESS,
        from_name=row.from_name or _config.CF_EMAIL_FROM_NAME,
        reply_to_email=row.reply_to_email or _config.CF_EMAIL_REPLY_TO,
        default_locale=row.default_locale or "auto",
        auto_send_on_publish=bool(row.auto_send_on_publish),
        auto_send_on_claim=bool(row.auto_send_on_claim),
        updated_at=row.updated_at,
        supported_locales=[EmailLocaleOptionOut(**opt) for opt in list_email_locale_options()],
        recent_logs=[AdminEmailDeliveryLogOut.model_validate(item) for item in logs],
    )


@router.get("/email-settings", response_model=AdminEmailSettingsOut)
def admin_get_email_settings(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminEmailSettingsOut:
    """Super Admin only: return Cloudflare Email Sending configuration (API token masked) and recent delivery logs."""
    row = get_or_init_email_settings(db, create_if_missing=False)
    return _serialize_email_settings(db, row)


@router.patch("/email-settings", response_model=AdminEmailSettingsOut)
def admin_update_email_settings(
    payload: AdminEmailSettingsUpdateRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminEmailSettingsOut:
    """Super Admin updates Cloudflare Email Sending token, account ID, sender address, or auto-send toggle."""
    row = get_or_init_email_settings(db)
    changes: list[str] = []

    if payload.cloudflare_account_id is not None:
        clean_aid = payload.cloudflare_account_id.strip()
        if clean_aid and not _CF_ACCOUNT_ID_RE.match(clean_aid):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cloudflare Account ID 格式无效（需为 32 位十六进制字符）",
            )
        if clean_aid != row.cloudflare_account_id:
            row.cloudflare_account_id = clean_aid
            changes.append("更新 Cloudflare Account ID")

    if payload.clear_api_token:
        row.cloudflare_api_token = ""
        changes.append("清除 API Token")
    elif payload.cloudflare_api_token is not None and payload.cloudflare_api_token.strip():
        row.cloudflare_api_token = payload.cloudflare_api_token.strip()
        changes.append("更新 Cloudflare API Token")

    if payload.sending_domain is not None:
        clean_dom = payload.sending_domain.strip().lower()
        if not clean_dom or "." not in clean_dom:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="发件域名格式无效")
        if clean_dom != row.sending_domain:
            row.sending_domain = clean_dom
            changes.append(f"发件域名->{clean_dom}")

    if payload.from_email is not None:
        clean_from = payload.from_email.strip().lower()
        if not is_deliverable_email(clean_from):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="发件人邮箱格式无效")
        if clean_from != row.from_email:
            row.from_email = clean_from
            changes.append(f"发件邮箱->{clean_from}")

    if payload.from_name is not None:
        clean_name = re.sub(r"[\x00-\x1f\x7f\u0085\u2028\u2029]+", " ", payload.from_name).strip() or (
            _config.CF_EMAIL_FROM_NAME or "Qmart Open Core"
        )
        if clean_name != row.from_name:
            row.from_name = clean_name
            changes.append(f"发件人名称->{clean_name}")

    if payload.reply_to_email is not None:
        clean_rt = payload.reply_to_email.strip().lower()
        if clean_rt and not is_deliverable_email(clean_rt):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="回复邮箱格式无效")
        if clean_rt != row.reply_to_email:
            row.reply_to_email = clean_rt
            changes.append(f"回复邮箱->{clean_rt or '空'}")

    if payload.default_locale is not None:
        raw_loc = payload.default_locale.strip()
        if raw_loc == "auto":
            norm_loc = "auto"
        else:
            norm_loc = normalize_email_locale(raw_loc)
            if not norm_loc:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不支持的邮件语言选项")
        if norm_loc != row.default_locale:
            row.default_locale = norm_loc
            changes.append(f"默认语言->{norm_loc}")

    if payload.auto_send_on_publish is not None and payload.auto_send_on_publish != bool(row.auto_send_on_publish):
        row.auto_send_on_publish = bool(payload.auto_send_on_publish)
        changes.append("开启上架自动发信" if row.auto_send_on_publish else "关闭上架自动发信")

    if payload.auto_send_on_claim is not None and payload.auto_send_on_claim != bool(row.auto_send_on_claim):
        row.auto_send_on_claim = bool(payload.auto_send_on_claim)
        changes.append("开启认领接管自动发信" if row.auto_send_on_claim else "关闭认领接管自动发信")

    row.updated_by_user_id = admin_user.id
    row.updated_at = utcnow()

    if changes:
        record_staff_audit(
            db,
            admin_user,
            action="email_settings_update",
            target_type="settings",
            target_id=1,
            summary="更新 Cloudflare 邮件配置：" + "，".join(changes),
        )
    db.commit()
    db.refresh(row)
    return _serialize_email_settings(db, row)


@router.post("/email-settings/verify", response_model=AdminEmailVerifyOut)
def admin_verify_email_token(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminEmailVerifyOut:
    """Verify configured Cloudflare Email Sending API token (read-only, does not send mail)."""
    row = get_or_init_email_settings(db, create_if_missing=False)
    token = _resolve_effective_token(row)
    account_id = _resolve_effective_account_id(row)
    result = verify_cloudflare_token(token, account_id)
    discovered = str(result.get("discovered_account_id") or "").strip()
    if discovered and _CF_ACCOUNT_ID_RE.match(discovered) and not row.cloudflare_account_id:
        persisted = get_or_init_email_settings(db, create_if_missing=True)
        persisted.cloudflare_account_id = discovered
        persisted.updated_at = utcnow()
        db.commit()
    return AdminEmailVerifyOut(
        valid=bool(result.get("valid")),
        status=str(result.get("status") or ""),
        discovered_account_id=result.get("discovered_account_id"),
        detail=str(result.get("detail") or ""),
    )


def _pick_preview_showcase_app(db: Session, app_id: int | None = None) -> AppListing | None:
    if app_id:
        app = db.scalar(
            select(AppListing)
            .options(selectinload(AppListing.developer), selectinload(AppListing.releases))
            .where(AppListing.id == app_id)
        )
        if app is not None:
            return app
    for preferred_slug in ("qflick", "qodex", "qly", "tiktoh"):
        app = db.scalar(
            select(AppListing)
            .options(selectinload(AppListing.developer), selectinload(AppListing.releases))
            .where(
                AppListing.slug == preferred_slug,
                AppListing.status == "published",
                AppListing.hero_cover_url.is_not(None),
            )
            .limit(1)
        )
        if app is not None and (app.hero_cover_url or "").strip():
            return app
    return db.scalar(
        select(AppListing)
        .options(selectinload(AppListing.developer), selectinload(AppListing.releases))
        .where(
            AppListing.status == "published",
            AppListing.hero_cover_url.is_not(None),
        )
        .order_by(desc(AppListing.is_featured), desc(AppListing.id))
        .limit(1)
    )


@router.post("/email-settings/preview", response_model=AdminEmailPreviewOut)
def admin_preview_email_template(
    payload: AdminEmailPreviewRequest,
    _: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> AdminEmailPreviewOut:
    """Render live multilingual preview of Qmart transactional developer emails."""
    row = get_or_init_email_settings(db, create_if_missing=False)
    dev_name = payload.developer_name or "Alex Chen"
    app_name = payload.app_name or "Qodex"
    app_slug = "qodex"
    bundle_name = "com.example.qodex"
    category = "效率工具"
    version_name = payload.version_name or "1.0.0"
    is_featured = payload.is_featured
    app_subtitle: str | None = None
    hero_cover_url: str | None = None
    icon_url: str | None = None
    theme_color: str | None = None

    app = _pick_preview_showcase_app(db, payload.app_id)
    if app is not None:
        dev_name = payload.developer_name or (app.developer.display_name if app.developer else "Developer")
        app_name = payload.app_name or app.name
        app_slug = app.slug
        bundle_name = app.bundle_name
        category = app.category
        version_name = payload.version_name or (app.releases[0].version_name if app.releases else "1.0.0")
        app_subtitle = app.subtitle
        hero_cover_url = app.hero_cover_url
        icon_url = app.icon_url
        theme_color = app.theme_color

    fallback_email = CF_EMAIL_FROM_ADDRESS or "noreply@example.com"
    if payload.template_key == "app_claimed":
        rendered = render_app_claimed_email(
            locale=payload.locale,
            developer_name=dev_name,
            app_name=app_name,
            app_slug=app_slug,
            bundle_name=bundle_name,
            category=category,
            version_name=version_name,
            claim_method=payload.claim_method,
            review_note=payload.review_note,
            app_subtitle=app_subtitle,
            hero_cover_url=hero_cover_url,
            icon_url=icon_url,
            theme_color=theme_color,
            public_base_url=PUBLIC_BASE_URL,
            support_email=row.reply_to_email or row.from_email or fallback_email,
        )
    else:
        rendered = render_app_published_email(
            locale=payload.locale,
            developer_name=dev_name,
            app_name=app_name,
            app_slug=app_slug,
            bundle_name=bundle_name,
            category=category,
            version_name=version_name,
            is_featured=is_featured,
            app_subtitle=app_subtitle,
            hero_cover_url=hero_cover_url,
            icon_url=icon_url,
            theme_color=theme_color,
            public_base_url=PUBLIC_BASE_URL,
            support_email=row.reply_to_email or row.from_email or fallback_email,
        )
    return AdminEmailPreviewOut(
        locale=rendered.locale,
        subject=rendered.subject,
        preheader=rendered.preheader,
        html=rendered.html,
        text=rendered.text,
    )


@router.post("/email-settings/test", response_model=AdminEmailTestOut)
def admin_send_test_email(
    payload: AdminEmailTestRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminEmailTestOut:
    """Super Admin explicitly sends a test transactional email via Cloudflare Email Sending."""
    to_email = payload.to_email.strip().lower()
    if not is_deliverable_email(to_email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="测试收件人邮箱格式无效")

    row = get_or_init_email_settings(db, create_if_missing=False)
    token = _resolve_effective_token(row)
    account_id = _resolve_effective_account_id(row)
    showcase = _pick_preview_showcase_app(db)
    sample_name = showcase.name if showcase else "Qmart Sample App"
    sample_slug = showcase.slug if showcase else "qodex"
    sample_bundle = showcase.bundle_name if showcase else "com.example.sample"
    sample_cat = showcase.category if showcase else "效率工具"
    sample_ver = (showcase.releases[0].version_name if showcase and showcase.releases else "1.0.0")
    sample_sub = showcase.subtitle if showcase else None
    sample_hero = showcase.hero_cover_url if showcase else None
    sample_icon = showcase.icon_url if showcase else None
    sample_theme = showcase.theme_color if showcase else None

    fallback_email = CF_EMAIL_FROM_ADDRESS or "noreply@example.com"
    if payload.template_key == "app_claimed":
        rendered = render_app_claimed_email(
            locale=payload.locale,
            developer_name=admin_user.display_name or "Qmart Developer",
            app_name=sample_name,
            app_slug=sample_slug,
            bundle_name=sample_bundle,
            category=sample_cat,
            version_name=sample_ver,
            claim_method=payload.claim_method,
            app_subtitle=sample_sub,
            hero_cover_url=sample_hero,
            icon_url=sample_icon,
            theme_color=sample_theme,
            public_base_url=PUBLIC_BASE_URL,
            support_email=row.reply_to_email or row.from_email or fallback_email,
        )
        log_template_key = "test_claim"
    else:
        rendered = render_app_published_email(
            locale=payload.locale,
            developer_name=admin_user.display_name or "Qmart Developer",
            app_name=sample_name,
            app_slug=sample_slug,
            bundle_name=sample_bundle,
            category=sample_cat,
            version_name=sample_ver,
            is_featured=payload.is_featured,
            app_subtitle=sample_sub,
            hero_cover_url=sample_hero,
            icon_url=sample_icon,
            theme_color=sample_theme,
            public_base_url=PUBLIC_BASE_URL,
            support_email=row.reply_to_email or row.from_email or fallback_email,
        )
        log_template_key = "test"
    ok, msg_id, err = send_cloudflare_email(
        api_token=token,
        account_id=account_id,
        from_email=row.from_email or fallback_email,
        from_name=row.from_name or CF_EMAIL_FROM_NAME or "Qmart Open Core",
        to_email=to_email,
        to_name=admin_user.display_name or "",
        reply_to_email=row.reply_to_email or row.from_email or fallback_email,
        subject=f"[Test] {rendered.subject}",
        html=rendered.html,
        text=rendered.text,
    )
    log = EmailDeliveryLog(
        app_id=None,
        app_name=sample_name,
        recipient_user_id=admin_user.id,
        recipient_email=to_email,
        template_key=log_template_key,
        locale=rendered.locale,
        subject=f"[Test] {rendered.subject}",
        status="sent" if ok else "failed",
        provider_message_id=msg_id,
        error_detail=err,
        created_at=utcnow(),
    )
    db.add(log)
    record_staff_audit(
        db,
        admin_user,
        action="email_test_send",
        target_type="settings",
        target_id=1,
        summary=f"发送测试邮件（{payload.template_key}）至 {to_email}（{rendered.locale}）：{'成功' if ok else '失败'}",
    )
    db.commit()
    return AdminEmailTestOut(
        ok=ok,
        locale=rendered.locale,
        subject=f"[Test] {rendered.subject}",
        message_id=msg_id,
        detail="测试邮件已通过 Cloudflare Email Sending 发出" if ok else (err or "发送失败"),
    )

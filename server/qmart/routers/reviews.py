"""App user ratings & reviews endpoints with anti-shill weighting and Open Core regional filtering.

Security & data-integrity invariants:
  - All review endpoints enforce Open Core regional visibility (`evaluate_open_core_app`),
    returning HTTP 404 when the app is hidden in the caller's region/OS family.
  - `GET /reviews` is strictly read-only (no Write-on-GET `db.commit()`).
  - `POST /reviews` ignores untrusted client-claimed `is_verified_download`, runs automated
    content moderation (`moderate_text_fields`), blocks developers from self-rating, refuses
    re-publishing a review previously hidden by staff moderation (HTTP 403), and catches
    concurrent unique-constraint `IntegrityError` cleanly.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import desc, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from ..auth import require_developer
from ..content_safety import moderate_text_fields
from ..database import get_db
from ..models import AppListing, AppReview, User, utcnow
from ..rating_engine import (
    _as_utc,
    compute_review_trust_weight,
    count_recent_fresh_extreme_reviews,
    recalculate_app_rating,
)
from ..region import evaluate_open_core_app, resolve_country_code, resolve_request_edition
from ..schemas import AppReviewCreateRequest, AppReviewOut, AppReviewsSummaryOut

router = APIRouter(prefix="/api/v1/apps", tags=["reviews"])


def _resolve_app(
    db: Session,
    slug_or_id: str,
    *,
    request: Request,
    edition: str | None,
    region: str | None,
    os_family: str,
) -> AppListing:
    stmt = (
        select(AppListing)
        .options(selectinload(AppListing.releases), selectinload(AppListing.developer))
        .where(AppListing.status == "published")
    )
    if slug_or_id.isdigit():
        stmt = stmt.where(AppListing.id == int(slug_or_id))
    else:
        stmt = stmt.where(AppListing.slug == slug_or_id)
    app = db.scalar(stmt)
    if app is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="未找到已发布的应用")

    if resolve_request_edition(request, edition) == "open_core":
        user_country = resolve_country_code(request, explicit_region=region)
        visible, _, _ = evaluate_open_core_app(app, user_country, os_family=os_family)
        if not visible:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="该应用在您当前所在区域暂无可用的 AppGallery / AppTest 官方渠道",
            )
    return app


def _serialize_review(rev: AppReview) -> AppReviewOut:
    return AppReviewOut(
        id=rev.id,
        app_id=rev.app_id,
        user_id=rev.user_id,
        author_name=rev.user.display_name if rev.user else f"User #{rev.user_id}",
        author_avatar=rev.user.avatar_url if rev.user else None,
        rating=rev.rating,
        title=rev.title,
        content=rev.content,
        device_type=rev.device_type,
        app_version=rev.app_version,
        is_verified_download=rev.is_verified_download,
        is_flagged_anomaly=rev.is_flagged_anomaly,
        created_at=rev.created_at,
        updated_at=rev.updated_at,
    )


@router.get("/{slug_or_id}/reviews", response_model=AppReviewsSummaryOut)
def get_app_reviews(
    slug_or_id: str,
    request: Request,
    limit: int = Query(default=50, ge=1, le=200),
    edition: str | None = Query(default=None, max_length=24),
    region: str | None = Query(default=None, max_length=8),
    os_family: str = Query(default="harmonyos", pattern="^(harmonyos|openharmony|oniro)$"),
    db: Session = Depends(get_db),
) -> AppReviewsSummaryOut:
    app = _resolve_app(db, slug_or_id, request=request, edition=edition, region=region, os_family=os_family)
    # Read-only rating summary computation — never mutate DB state or commit on GET.
    stats = recalculate_app_rating(db, app, persist=False)

    rows = db.scalars(
        select(AppReview)
        .options(selectinload(AppReview.user))
        .where(AppReview.app_id == app.id)
        .where(AppReview.status == "published")
        .order_by(desc(AppReview.updated_at))
        .limit(limit)
    ).all()

    if app.github_repo:
        policy_note = (
            "综合评分结合开源社区热度（GitHub Star/Fork/迭代活跃度）与真实用户加权评价；"
            "系统已启用人因反刷分机制（账号账龄、评语深度、异常集中刷评降权）。"
        )
    else:
        policy_note = (
            "综合评分以真实用户评价为主，并采用贝叶斯先验收缩与人因反刷分加权"
            "（禁止开发者自评、一账号一评、新号短时刷分自动降权），保障榜单公平。"
        )

    return AppReviewsSummaryOut(
        app_id=app.id,
        composite_rating=float(stats["composite_rating"]),
        community_rating=float(stats["community_rating"]),
        user_rating_avg=float(stats["user_rating_avg"]),
        user_rating_count=int(stats["user_rating_count"]),
        github_stars=app.github_stars,
        github_forks=app.github_forks,
        has_github_source=bool(app.github_repo),
        distribution=dict(stats["distribution"]),  # type: ignore[arg-type]
        rating_policy_note=policy_note,
        reviews=[_serialize_review(r) for r in rows],
    )


@router.post("/{slug_or_id}/reviews", response_model=AppReviewOut, status_code=status.HTTP_201_CREATED)
def upsert_app_review(
    slug_or_id: str,
    payload: AppReviewCreateRequest,
    request: Request,
    edition: str | None = Query(default=None, max_length=24),
    region: str | None = Query(default=None, max_length=8),
    os_family: str = Query(default="harmonyos", pattern="^(harmonyos|openharmony|oniro)$"),
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> AppReviewOut:
    app = _resolve_app(db, slug_or_id, request=request, edition=edition, region=region, os_family=os_family)

    # Anti-shill rule #1: app owner/uploader cannot rate their own app.
    if app.is_claimed and app.developer_id == user.id and user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="为防止刷分，应用开发者本人不可对自己的应用评分",
        )
    if not app.is_claimed and app.developer_id == user.id and user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="为防止刷分，上传者本人不可对自己的应用评分",
        )

    # Content safety screening on review text before persistence.
    text_verdict = moderate_text_fields(
        {
            "review_title": payload.title,
            "review_content": payload.content,
        }
    )
    if not text_verdict.allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"评价内容未通过安全合规审核：{text_verdict.reason}",
        )

    # Anti-shill rule #2: one account = one review per app (editing updates existing review).
    existing = db.scalar(
        select(AppReview)
        .options(selectinload(AppReview.user))
        .where(AppReview.app_id == app.id)
        .where(AppReview.user_id == user.id)
    )
    if existing is not None and existing.status == "hidden":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="该评价已被管理员隐藏，无法重新发布",
        )

    # Never trust client-asserted `payload.is_verified_download`; retain server-verified state only.
    verified_download = bool(existing.is_verified_download) if existing is not None else False

    now = utcnow()
    burst_1h = count_recent_fresh_extreme_reviews(db, app.id, now_utc=now)
    # Count the incoming extreme review so the 5th fresh extreme review within 1h triggers
    # immediate damping (`burst_1h + 1 >= 5`), without double-counting an edit of an already-counted row.
    already_counted = bool(
        existing is not None
        and existing.rating in (1, 5)
        and existing.updated_at is not None
        and (now - _as_utc(existing.updated_at)).total_seconds() <= 3600.0
        and (now - _as_utc(user.created_at)).total_seconds() < 86400.0
    )
    effective_burst_1h = burst_1h if already_counted else (burst_1h + 1 if payload.rating in (1, 5) else burst_1h)
    weight, flagged = compute_review_trust_weight(
        user=user,
        rating=payload.rating,
        content=payload.content,
        is_verified_download=verified_download,
        fresh_burst_count_1h=effective_burst_1h,
        now_utc=now,
    )

    latest_ver = payload.app_version.strip() or (app.releases[0].version_name if app.releases else "")

    if existing is not None:
        existing.rating = payload.rating
        existing.title = payload.title.strip()[:120]
        existing.content = payload.content.strip()[:4000]
        existing.device_type = payload.device_type
        existing.app_version = latest_ver[:64]
        existing.trust_weight = weight
        existing.is_verified_download = verified_download
        existing.is_flagged_anomaly = flagged
        existing.updated_at = now
        rev = existing
    else:
        rev = AppReview(
            app_id=app.id,
            user_id=user.id,
            rating=payload.rating,
            title=payload.title.strip()[:120],
            content=payload.content.strip()[:4000],
            device_type=payload.device_type,
            app_version=latest_ver[:64],
            trust_weight=weight,
            is_verified_download=False,
            is_flagged_anomaly=flagged,
            status="published",
            created_at=now,
            updated_at=now,
        )
        db.add(rev)

    try:
        db.flush()
        recalculate_app_rating(db, app, persist=True)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="检测到重复提交评价，请刷新后重试",
        ) from exc

    loaded = db.scalar(
        select(AppReview).options(selectinload(AppReview.user)).where(AppReview.id == rev.id)
    )
    return _serialize_review(loaded or rev)


@router.delete("/{slug_or_id}/reviews/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_app_review(
    slug_or_id: str,
    review_id: int,
    request: Request,
    edition: str | None = Query(default=None, max_length=24),
    region: str | None = Query(default=None, max_length=8),
    os_family: str = Query(default="harmonyos", pattern="^(harmonyos|openharmony|oniro)$"),
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> None:
    app = _resolve_app(db, slug_or_id, request=request, edition=edition, region=region, os_family=os_family)
    rev = db.get(AppReview, review_id)
    if rev is None or rev.app_id != app.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="评论不存在")
    if user.role != "admin" and rev.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权删除他人评论")
    if user.role != "admin" and rev.status == "hidden":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="该评价已被管理员隐藏，不可删除后重新发布",
        )
    db.delete(rev)
    db.flush()
    recalculate_app_rating(db, app, persist=True)
    db.commit()

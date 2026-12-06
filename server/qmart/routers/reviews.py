from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, selectinload

from ..auth import require_developer
from ..database import get_db
from ..models import AppListing, AppReview, User, utcnow
from ..rating_engine import (
    compute_review_trust_weight,
    count_recent_fresh_extreme_reviews,
    recalculate_app_rating,
)
from ..schemas import AppReviewCreateRequest, AppReviewOut, AppReviewsSummaryOut

router = APIRouter(prefix="/api/v1/apps", tags=["reviews"])


def _resolve_app(db: Session, slug_or_id: str) -> AppListing:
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
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> AppReviewsSummaryOut:
    app = _resolve_app(db, slug_or_id)
    stats = recalculate_app_rating(db, app)
    db.commit()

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
            "系统已启用人因反刷分机制（账号账龄、评语深度、已安装权重与异常集中刷评降权）。"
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
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> AppReviewOut:
    app = _resolve_app(db, slug_or_id)

    # Anti-shill rule #1: app owner cannot rate their own app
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

    now = utcnow()
    burst_1h = count_recent_fresh_extreme_reviews(db, app.id, now_utc=now)
    weight, flagged = compute_review_trust_weight(
        user=user,
        rating=payload.rating,
        content=payload.content,
        is_verified_download=payload.is_verified_download,
        fresh_burst_count_1h=burst_1h,
        now_utc=now,
    )

    # Anti-shill rule #2: one account = one review per app (editing updates existing review)
    existing = db.scalar(
        select(AppReview)
        .options(selectinload(AppReview.user))
        .where(AppReview.app_id == app.id)
        .where(AppReview.user_id == user.id)
    )
    latest_ver = payload.app_version.strip() or (app.releases[0].version_name if app.releases else "")

    if existing is not None:
        existing.rating = payload.rating
        existing.title = payload.title.strip()[:120]
        existing.content = payload.content.strip()[:4000]
        existing.device_type = payload.device_type
        existing.app_version = latest_ver[:64]
        existing.trust_weight = weight
        existing.is_verified_download = existing.is_verified_download or payload.is_verified_download
        existing.is_flagged_anomaly = flagged
        existing.status = "published"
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
            is_verified_download=payload.is_verified_download,
            is_flagged_anomaly=flagged,
            status="published",
            created_at=now,
            updated_at=now,
        )
        db.add(rev)

    db.flush()
    recalculate_app_rating(db, app)
    db.commit()

    loaded = db.scalar(
        select(AppReview).options(selectinload(AppReview.user)).where(AppReview.id == rev.id)
    )
    return _serialize_review(loaded or rev)


@router.delete("/{slug_or_id}/reviews/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_app_review(
    slug_or_id: str,
    review_id: int,
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> None:
    app = _resolve_app(db, slug_or_id)
    rev = db.get(AppReview, review_id)
    if rev is None or rev.app_id != app.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="评论不存在")
    if user.role != "admin" and rev.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权删除他人评论")
    db.delete(rev)
    db.flush()
    recalculate_app_rating(db, app)
    db.commit()

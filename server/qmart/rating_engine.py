"""Anti-shill human-factor composite rating engine & listing text cleaner for Qmart."""
from __future__ import annotations

import math
import re
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING

from sqlalchemy import func, select

if TYPE_CHECKING:
    from sqlalchemy.orm import Session
    from .models import AppListing, User


def _as_utc(dt: datetime | None) -> datetime:
    if dt is None:
        return datetime.now(timezone.utc)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def compute_community_rating(
    *,
    github_repo: str | None,
    github_stars: int,
    github_forks: int,
    release_count: int,
    device_count: int,
    killer_score: int = 0,
) -> tuple[float, float]:
    """Compute open-source community baseline rating (3.5..4.9) & virtual weight.

    Returns (community_rating, community_weight).
    For closed-source / developer-uploaded apps (no github_repo), returns (0.0, 0.0)
    so user evaluations dominate via Bayesian shrinkage.
    """
    if not github_repo:
        return 0.0, 0.0

    stars = max(0, int(github_stars or 0))
    forks = max(0, int(github_forks or 0))
    rels = max(0, int(release_count or 0))
    devs = max(1, int(device_count or 1))

    # Weighted organic open-source activity signal (forks are harder to fake than stars)
    activity = stars + (2.5 * forks) + (2.0 * min(rels, 15)) + (3.0 * max(0, devs - 1))
    if killer_score >= 65:
        activity += 12.0

    log_val = math.log10(1.0 + activity)
    # Maps activity=0 -> 3.6, ~10 -> 4.0, ~100 -> 4.35, ~500 -> 4.6, ~3000+ -> 4.85..4.9
    score = min(4.9, max(3.5, 3.6 + 0.36 * log_val))
    # Community weight scales smoothly 2.5 .. 14.0 so mature open-source apps resist shill bursts
    weight = min(14.0, max(2.5, 2.5 + 2.6 * log_val))
    return round(score, 2), round(weight, 2)


def compute_review_trust_weight(
    *,
    user: User,
    rating: int,
    content: str,
    is_verified_download: bool,
    fresh_burst_count_1h: int,
    now_utc: datetime | None = None,
) -> tuple[float, bool]:
    """Human-factor anti-shill trust weighting for an individual user review.

    Signals:
    1. Account tenure (brand-new accounts <24h carry reduced weight)
    2. Review depth (empty drive-by 5★/1★ reviews carry reduced weight vs reasoned reviews)
    3. Verified download signal (+0.25 trust bonus)
    4. Velocity burst detection: >=5 extreme (1★/5★) reviews from <24h accounts within 1h
       triggers anomaly dampening (0.15x) & admin audit flag.
    """
    now = now_utc or datetime.now(timezone.utc)
    account_age_hours = max(0.0, (now - _as_utc(user.created_at)).total_seconds() / 3600.0)

    if account_age_hours < 24.0:
        age_factor = 0.55
    elif account_age_hours < 168.0:
        age_factor = 0.80
    else:
        age_factor = 1.00

    clean_text = (content or "").strip()
    if len(clean_text) < 6:
        depth_factor = 0.45
    elif len(clean_text) < 24:
        depth_factor = 0.78
    else:
        depth_factor = 1.05

    weight = age_factor * depth_factor
    if is_verified_download:
        weight += 0.25

    flagged = False
    if account_age_hours < 24.0 and rating in (1, 5) and fresh_burst_count_1h >= 5:
        weight = 0.15
        flagged = True

    return round(min(1.35, max(0.15, weight)), 3), flagged


def recalculate_app_rating(db: Session, app: AppListing) -> dict[str, object]:
    """Recalculate & persist composite_rating, community_rating, user_rating_avg/count."""
    from .models import AppReview

    reviews = db.scalars(
        select(AppReview)
        .where(AppReview.app_id == app.id)
        .where(AppReview.status == "published")
    ).all()

    devices = [d for d in (app.supported_devices_csv or "phone").split(",") if d.strip()]
    comm_score, comm_weight = compute_community_rating(
        github_repo=app.github_repo,
        github_stars=app.github_stars,
        github_forks=app.github_forks,
        release_count=len(app.releases) if app.releases is not None else 1,
        device_count=len(devices),
        killer_score=app.killer_score,
    )

    user_count = len(reviews)
    if user_count > 0:
        raw_avg = sum(r.rating for r in reviews) / user_count
        weighted_sum = sum(r.rating * max(0.1, float(r.trust_weight or 1.0)) for r in reviews)
        total_user_weight = sum(max(0.1, float(r.trust_weight or 1.0)) for r in reviews)
    else:
        raw_avg = 0.0
        weighted_sum = 0.0
        total_user_weight = 0.0

    if app.github_repo:
        # Open-source / GitHub app: blend community reputation with weighted user reviews
        denom = comm_weight + total_user_weight
        composite = ((comm_score * comm_weight) + weighted_sum) / denom if denom > 0 else comm_score
    else:
        # Self-uploaded app: user-driven with Bayesian prior (mu0=4.0, m=4.0) to prevent 1-review 5.0 gaming
        if user_count > 0:
            prior_mean = 4.0
            prior_m = 4.0
            composite = ((prior_mean * prior_m) + weighted_sum) / (prior_m + total_user_weight)
        else:
            # Unrated self-uploaded app starts with modest neutral baseline (4.2 if featured, else 4.0)
            composite = 4.2 if app.is_featured else 4.0

    composite = round(min(5.0, max(1.0, composite)), 1)
    app.community_rating = round(comm_score, 1)
    app.user_rating_avg = round(raw_avg, 1)
    app.user_rating_count = user_count
    app.composite_rating = composite

    dist = {"5": 0, "4": 0, "3": 0, "2": 0, "1": 0}
    for r in reviews:
        k = str(min(5, max(1, int(r.rating))))
        dist[k] += 1

    return {
        "composite_rating": app.composite_rating,
        "community_rating": app.community_rating,
        "user_rating_avg": app.user_rating_avg,
        "user_rating_count": app.user_rating_count,
        "distribution": dist,
    }


def count_recent_fresh_extreme_reviews(db: Session, app_id: int, now_utc: datetime | None = None) -> int:
    from .models import AppReview, User

    now = now_utc or datetime.now(timezone.utc)
    one_hour_ago = now - timedelta(hours=1)
    one_day_ago = now - timedelta(hours=24)
    return int(
        db.scalar(
            select(func.count(AppReview.id))
            .join(User, User.id == AppReview.user_id)
            .where(AppReview.app_id == app_id)
            .where(AppReview.created_at >= one_hour_ago)
            .where(AppReview.rating.in_([1, 5]))
            .where(User.created_at >= one_day_ago)
        )
        or 0
    )


_BOILERPLATE_SUBTITLE_RE = re.compile(
    r"(?:由\s*[\w.\-\u4e00-\u9fff]+\s*开发[的]?|developed\s+by\s+[\w.\-\s]+|made\s+by\s+[\w.\-\s]+|"
    r"created\s+by\s+[\w.\-\s]+|开源自\s*[^\s·]+|来自\s*GitHub\s*·?\s*[^\s]+|原生鸿蒙应用\s*·\s*支持[^·]+·?)",
    re.I,
)
_REDUNDANT_QUOTE_LINE_RE = re.compile(
    r"^\s*>\s*(?:开源鸿蒙原生应用\s*·\s*仓库：|包名：[`']?[\w.]+[`']?\s*·\s*适配设备：).*$"
)


def strip_redundant_description_header(description: str) -> str:
    """Remove auto-crawled header quote lines that duplicate the top App Summary card."""
    if not description:
        return ""
    lines = description.replace("\r\n", "\n").splitlines()
    out: list[str] = []
    for line in lines:
        if _REDUNDANT_QUOTE_LINE_RE.match(line):
            continue
        out.append(line)
    # Trim leading blank lines & redundant bare section heading right at the top
    cleaned = "\n".join(out).strip()
    cleaned = re.sub(r"^\s*###\s*项目简介\s*\n+", "", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    return cleaned


def extract_concise_subtitle(
    *,
    name: str,
    raw_subtitle: str,
    raw_description: str,
    category: str,
) -> str:
    """Extract a clean, functional one-line tagline describing what the app does.

    Avoids 'developed by xxx' or redundant '开源自 owner/repo' boilerplate.
    """
    candidates: list[str] = []
    if raw_subtitle:
        candidates.append(raw_subtitle)

    clean_desc = strip_redundant_description_header(raw_description or "")
    for line in clean_desc.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith(("#", ">", "```", "|", "<", "!", "[![", "---", "===")):
            continue
        # Remove markdown links & emphasis
        s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)
        s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
        s = re.sub(r"[`*_~]", "", s)
        s = re.sub(r"^\s*[-•*+]\s+", "", s).strip()
        if len(s) < 6:
            continue
        if s.lower().startswith(("http://", "https://", "install", "download", "license", "mit ", "apache", "gpl")):
            continue
        if any(skip in s.lower() for skip in ("star history", "shields.io", "badge", "screenshot", "changelog", "更新日志")):
            continue
        candidates.append(s)
        if len(candidates) >= 6:
            break

    for cand in candidates:
        text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", cand)
        text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
        text = re.sub(r"https?://\S+", "", text)
        text = _BOILERPLATE_SUBTITLE_RE.sub("", text)
        text = re.sub(r"\s+", " ", text).strip(" ·-|,:;，。：；")
        # Strip leading app name duplication like "BiliMusic - ..."
        if name and text.lower().startswith(name.lower()):
            rest = text[len(name):].lstrip(" :-—–·：,，")
            if len(rest) >= 6:
                text = rest
        if len(text) < 6:
            continue
        # Keep first meaningful sentence up to ~64 chars
        sent = re.split(r"[。！？!?;\n]|(?:\.\s)", text)[0].strip()
        if len(sent) >= 6:
            text = sent
        if len(text) > 72:
            text = text[:70].rstrip(" ,，、") + "…"
        return text

    fallback_by_cat = {
        "影音娱乐": "鸿蒙原生影音播放与娱乐体验",
        "阅读资讯": "轻量流畅的鸿蒙原生阅读与资讯工具",
        "社交通讯": "高效便捷的鸿蒙原生社交与通讯客户端",
        "系统增强": "实用的鸿蒙系统增强与网络管理工具",
        "开发调试": "面向开发者的鸿蒙原生调试与工程工具",
        "生活服务": "贴心的鸿蒙原生生活与日常实用工具",
        "游戏": "原生适配鸿蒙生态的精选游戏娱乐体验",
        "效率工具": "简洁高效的鸿蒙原生效率工具",
    }
    return fallback_by_cat.get(category, "简洁高效的鸿蒙原生应用")

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, selectinload

from ..audit import record_staff_audit
from ..auth import require_admin, require_developer, require_staff
from ..config import GITHUB_OIDC_AUDIENCE, GITHUB_TOKEN, PUBLIC_BASE_URL
from ..database import get_db
from ..email_service import (
    is_deliverable_email,
    maybe_send_app_claimed_email,
    maybe_send_claim_update_email,
    send_claim_official_confirmation_email,
)
from ..models import AppClaimRequest, AppListing, User, utcnow
from ..region import format_region_csv
from ..schemas import (
    AppClaimCreateRequest,
    AppClaimOfficialDecisionRequest,
    AppClaimOfficialEmailRequest,
    AppClaimOfficialEmailResponse,
    AppClaimOfficialPublicOut,
    AppClaimOut,
    AppClaimReviewRequest,
    AppClaimRevokeRequest,
    AppClaimStatusOut,
    AppClaimVerifyRequest,
    ClaimMethod,
    GitHubOidcClaimRequest,
    GitHubOidcClaimResponse,
)
from ..serializers import normalize_huawei_store_url
from ..update_checker import check_single_app_update, validate_observed_tag

router = APIRouter(tags=["claims"])

CLAIM_TTL_HOURS = 48
NEEDS_INFO_EXTEND_HOURS = 72
OFFICIAL_CONFIRM_TTL_HOURS = 72
RAW_GITHUB_TIMEOUT_SEC = 10
USER_AGENT = "Qmart-Claim-Verifier/1.1"
AUTO_CLAIM_METHODS = frozenset({"github_file", "github_release", "dns_txt"})
HIGH_RISK_CLAIM_METHODS = frozenset({"manual", "hap_cert"})
OPEN_CLAIM_STATUSES = ("pending_proof", "needs_more_info", "pending_admin")


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _normalize_proof_url(raw: str | None) -> str | None:
    if not raw:
        return None
    cleaned = raw.strip()
    if not cleaned:
        return None
    parsed = urllib.parse.urlparse(cleaned)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="证明链接必须是有效的 http:// 或 https:// 地址",
        )
    return cleaned[:500]


def _mask_email(email: str | None) -> str:
    raw = (email or "").strip()
    if "@" not in raw:
        return "***"
    local, domain = raw.rsplit("@", 1)
    if len(local) <= 2:
        masked_local = local[:1] + "***"
    else:
        masked_local = f"{local[:2]}***{local[-1]}"
    return f"{masked_local}@{domain}"


def _reverse_bundle_domain(bundle_name: str) -> str | None:
    """Convert reverse-DNS bundleName like com.example.myapp -> example.com."""
    parts = [p.strip().lower() for p in bundle_name.split(".") if p.strip()]
    if len(parts) < 2:
        return None
    tld, sld = parts[0], parts[1]
    if tld in {"com", "net", "org", "io", "dev", "app", "cn", "me", "ai", "co", "xyz", "top", "cc", "im", "pro"}:
        return f"{sld}.{tld}"
    return None


def _supported_methods_for_app(app: AppListing) -> list[ClaimMethod]:
    methods: list[ClaimMethod] = []
    if app.github_repo:
        methods.extend(["github_file", "github_release"])
    if _reverse_bundle_domain(app.bundle_name):
        methods.append("dns_txt")
    methods.extend(["hap_cert", "manual"])
    return methods


def _build_instructions(claim: AppClaimRequest, app: AppListing) -> str:
    token = claim.challenge_token
    if claim.method == "github_file":
        repo = app.github_repo or "<owner/repo>"
        return (
            f"在 GitHub 仓库 {repo} 的默认分支创建文件 `.well-known/qmart-claim.txt`"
            f"（或写入 `QMART_CLAIM.txt` / `README.md`），内容包含挑战码：`{token}`。"
            "推送后点击「核验并提交审核」，系统将自动核验并提交管理员快速终审；认领通过后可移除该临时挑战码。"
        )
    if claim.method == "github_release":
        repo = app.github_repo or "<owner/repo>"
        return (
            f"在 GitHub 仓库 {repo} 最近 3 个已发布 Release 说明（Release Body）中加入挑战码：`{token}`，"
            "保存后点击「核验并提交审核」，系统将自动核验并提交管理员快速终审；通过后可删除挑战码。"
        )
    if claim.method == "dns_txt":
        domain = _reverse_bundle_domain(app.bundle_name) or "<your-domain>"
        return (
            f"为域名 `{domain}` 添加一条 DNS TXT 解析记录：主机记录 `_qmart-claim.{domain}`，"
            f"记录值 `{token}`。生效后点击「核验并提交审核」，自动核验通过后进入管理员快速终审。"
        )
    if claim.method == "hap_cert":
        return (
            f"请填写该应用 HAP 签名证书 SHA-256 指纹、AGC 开发者身份说明，并尽可能附带包含挑战码 `{token}` 的公开页面链接。"
            "提交后将由超级管理员复核（必要时可能向官方公示邮箱发送二次确认信）。"
        )
    return (
        f"请提供官网、GitHub 主页、AppGallery 开发者页等公开权属链接，并在说明中附带挑战码 `{token}` 与权属说明。"
        "人工认领仅限超级管理员终审，审核人员可能会向从公开官方渠道查证的开发者邮箱发送二次确认邮件以防止冒领。"
    )


def _effective_official_confirm_status(claim: AppClaimRequest, now: datetime | None = None) -> str:
    st = claim.official_confirm_status or "not_sent"
    if st == "sent" and claim.official_confirm_expires_at is not None:
        ref = now or utcnow()
        if _as_utc(claim.official_confirm_expires_at) < ref:
            return "expired"
    return st


def _serialize_claim(claim: AppClaimRequest) -> AppClaimOut:
    app = claim.app
    claimant = claim.claimant
    auto_verified = bool(claim.method in AUTO_CLAIM_METHODS and claim.verified_at is not None)
    requires_admin_only = bool(claim.method in HIGH_RISK_CLAIM_METHODS or not auto_verified)
    return AppClaimOut(
        id=claim.id,
        app_id=claim.app_id,
        app_name=app.name if app else f"App #{claim.app_id}",
        app_slug=app.slug if app else "",
        github_repo=app.github_repo if app else None,
        bundle_name=app.bundle_name if app else "",
        claimant_user_id=claim.claimant_user_id,
        claimant_name=claimant.display_name if claimant else f"User #{claim.claimant_user_id}",
        claimant_email=claimant.email if claimant else "",
        method=claim.method,
        challenge_token=claim.challenge_token,
        proof_detail=claim.proof_detail,
        proof_url=claim.proof_url,
        status=claim.status,
        expires_at=claim.expires_at,
        verified_at=claim.verified_at,
        review_note=claim.review_note,
        official_contact_email=claim.official_contact_email,
        official_email_source=claim.official_email_source,
        official_confirm_status=_effective_official_confirm_status(claim),
        official_confirm_sent_at=claim.official_confirm_sent_at,
        official_confirm_expires_at=claim.official_confirm_expires_at,
        official_confirmed_at=claim.official_confirmed_at,
        official_confirm_note=claim.official_confirm_note,
        revoked_at=claim.revoked_at,
        revoke_reason=claim.revoke_reason,
        auto_verified=auto_verified,
        requires_admin_only=requires_admin_only,
        verification_instructions=_build_instructions(claim, app) if app else "",
        created_at=claim.created_at,
        updated_at=claim.updated_at,
    )


def _serialize_official_public(claim: AppClaimRequest) -> AppClaimOfficialPublicOut:
    now = utcnow()
    eff_status = _effective_official_confirm_status(claim, now)
    can_respond = (
        eff_status == "sent"
        and claim.status in OPEN_CLAIM_STATUSES
        and (claim.app is not None and not claim.app.is_claimed)
    )
    return AppClaimOfficialPublicOut(
        app_name=claim.app.name if claim.app else f"App #{claim.app_id}",
        app_slug=claim.app.slug if claim.app else "",
        bundle_name=claim.app.bundle_name if claim.app else "",
        github_repo=claim.app.github_repo if claim.app else None,
        claimant_name=claim.claimant.display_name if claim.claimant else f"User #{claim.claimant_user_id}",
        claimant_email_masked=_mask_email(claim.claimant.email if claim.claimant else ""),
        method=claim.method,
        challenge_token=claim.challenge_token,
        official_email_masked=_mask_email(claim.official_contact_email),
        official_email_source=claim.official_email_source or "",
        official_confirm_status=eff_status,
        claim_status=claim.status,
        expires_at=claim.official_confirm_expires_at,
        confirmed_at=claim.official_confirmed_at,
        confirm_note=claim.official_confirm_note,
        can_respond=can_respond,
    )


def _fetch_text_url(url: str, *, github_api: bool = False) -> str | None:
    headers = {"User-Agent": USER_AGENT}
    if github_api:
        headers["Accept"] = "application/vnd.github+json"
        if GITHUB_TOKEN:
            headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=RAW_GITHUB_TIMEOUT_SEC) as resp:
            if resp.status != 200:
                return None
            return resp.read(256 * 1024).decode("utf-8", errors="ignore")
    except (urllib.error.URLError, TimeoutError, OSError):
        return None


def _verify_github_file(repo: str, token: str) -> tuple[bool, str]:
    candidates = [
        f"https://raw.githubusercontent.com/{repo}/HEAD/.well-known/qmart-claim.txt",
        f"https://raw.githubusercontent.com/{repo}/HEAD/QMART_CLAIM.txt",
        f"https://raw.githubusercontent.com/{repo}/HEAD/README.md",
        f"https://raw.githubusercontent.com/{repo}/HEAD/readme.md",
    ]
    for url in candidates:
        body = _fetch_text_url(url)
        if body and token in body:
            return True, f"已通过 {url} 自动核验挑战码"
    return (
        False,
        "未在仓库 .well-known/qmart-claim.txt、QMART_CLAIM.txt 或 README.md 中检测到挑战码（GitHub raw 缓存可能延迟 10–30 秒）",
    )


def _verify_github_release(repo: str, token: str) -> tuple[bool, str]:
    url = f"https://api.github.com/repos/{repo}/releases?per_page=3"
    raw = _fetch_text_url(url, github_api=True)
    if not raw:
        return False, "无法读取 GitHub Releases（请稍后重试或改用仓库文件验证）"
    try:
        releases = json.loads(raw)
    except json.JSONDecodeError:
        return False, "GitHub Releases 响应格式异常，请稍后重试"
    if not isinstance(releases, list):
        return False, "GitHub Releases 返回数据无效，请稍后重试"
    for rel in releases[:3]:
        if not isinstance(rel, dict) or rel.get("draft"):
            continue
        body = str(rel.get("body") or "")
        if token in body:
            tag = str(rel.get("tag_name") or "latest")
            return True, f"已通过 GitHub Release ({repo} @ {tag}) 正文自动核验挑战码"
    return False, "最近 3 个已发布 GitHub Release 正文中未检测到挑战码"


def _verify_dns_txt(bundle_name: str, token: str) -> tuple[bool, str]:
    domain = _reverse_bundle_domain(bundle_name)
    if not domain:
        return False, "应用包名无法解析为合法域名，请改用人工或 GitHub 验证"
    qname = f"_qmart-claim.{domain}"
    url = f"https://dns.google/resolve?name={urllib.parse.quote(qname)}&type=TXT"
    raw = _fetch_text_url(url)
    if not raw:
        return False, f"无法查询 DNS TXT ({qname})，请稍后重试"
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return False, f"DNS TXT ({qname}) 查询返回异常，请稍后重试"
    if not isinstance(parsed, dict) or parsed.get("Status") != 0:
        return False, f"尚未在 DNS TXT ({qname}) 中查询到有效记录"
    answers = parsed.get("Answer") or []
    if isinstance(answers, list):
        for ans in answers:
            if not isinstance(ans, dict) or ans.get("type") != 16:
                continue
            txt_data = str(ans.get("data") or "").replace('"', "")
            if token in txt_data:
                return True, f"已通过 DNS TXT ({qname}) 记录值自动核验挑战码"
    return False, f"尚未在 DNS TXT ({qname}) 的 TXT 记录值中查询到挑战码"


def _apply_claim_ownership_transfer(db: Session, claim: AppClaimRequest, reviewer: User | None, note: str) -> None:
    now = utcnow()
    app = claim.app
    # Snapshot previous owner & developer_name_override for safe rollback / revocation
    claim.previous_owner_user_id = app.developer_id
    claim.previous_developer_name_override = app.developer_name_override

    app.developer_id = claim.claimant_user_id
    app.is_claimed = True
    app.claimed_at = now
    app.claimed_by_user_id = claim.claimant_user_id
    # Clear curated name override so the verified developer's authoritative display name applies
    app.developer_name_override = None
    app.updated_at = now

    claim.status = "approved"
    if claim.verified_at is None:
        claim.verified_at = now
    claim.reviewed_by_user_id = reviewer.id if reviewer else None
    claim.review_note = note
    claim.updated_at = now

    # Automatically supersede any other open claims on the same app
    other_open = db.scalars(
        select(AppClaimRequest)
        .where(AppClaimRequest.app_id == app.id)
        .where(AppClaimRequest.id != claim.id)
        .where(AppClaimRequest.status.in_(OPEN_CLAIM_STATUSES))
    ).all()
    for other in other_open:
        other.status = "rejected"
        other.review_note = "该应用已由其他开发者完成认领验证"
        other.updated_at = now


def _load_claim(db: Session, claim_id: int) -> AppClaimRequest:
    claim = db.scalar(
        select(AppClaimRequest)
        .options(
            selectinload(AppClaimRequest.app).selectinload(AppListing.releases),
            selectinload(AppClaimRequest.app).selectinload(AppListing.developer),
            selectinload(AppClaimRequest.claimant),
        )
        .where(AppClaimRequest.id == claim_id)
    )
    if claim is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="认领申请不存在")
    return claim


def _load_claim_by_official_token(db: Session, token: str) -> AppClaimRequest:
    cleaned = (token or "").strip()
    if not cleaned:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="确认链接无效或不存在")
    claim = db.scalar(
        select(AppClaimRequest)
        .options(
            selectinload(AppClaimRequest.app).selectinload(AppListing.releases),
            selectinload(AppClaimRequest.app).selectinload(AppListing.developer),
            selectinload(AppClaimRequest.claimant),
        )
        .where(AppClaimRequest.official_confirm_token == cleaned)
    )
    if claim is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="确认链接无效或已失效")
    return claim


@router.get("/api/v1/apps/{slug_or_id}/claim-status", response_model=AppClaimStatusOut)
def get_app_claim_status(slug_or_id: str, db: Session = Depends(get_db)) -> AppClaimStatusOut:
    stmt = select(AppListing).options(selectinload(AppListing.developer))
    if slug_or_id.isdigit():
        stmt = stmt.where(AppListing.id == int(slug_or_id))
    else:
        stmt = stmt.where(AppListing.slug == slug_or_id)
    app = db.scalar(stmt)
    if app is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="应用不存在")

    return AppClaimStatusOut(
        app_id=app.id,
        app_slug=app.slug,
        app_name=app.name,
        github_repo=app.github_repo,
        bundle_name=app.bundle_name,
        is_claimed=app.is_claimed,
        claimed_at=app.claimed_at,
        owner_display_name=app.developer.display_name if app.developer else "Qmart Curated",
        supported_methods=_supported_methods_for_app(app),
    )


@router.post("/api/v1/apps/{app_id}/claims", response_model=AppClaimOut, status_code=status.HTTP_201_CREATED)
def create_app_claim(
    app_id: int,
    payload: AppClaimCreateRequest,
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> AppClaimOut:
    app = db.scalar(select(AppListing).where(AppListing.id == app_id))
    if app is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="应用不存在")
    if app.is_claimed and user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="该应用已完成官方开发者认领，如有权属争议请联系管理员仲裁",
        )

    supported = _supported_methods_for_app(app)
    if payload.method not in supported:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"该应用不支持 {payload.method} 认领方式，可选：{', '.join(supported)}",
        )

    proof_url = _normalize_proof_url(payload.proof_url)
    now = utcnow()
    # Reuse non-expired pending_proof or needs_more_info claim for same user + app + method
    existing = db.scalar(
        select(AppClaimRequest)
        .options(selectinload(AppClaimRequest.app), selectinload(AppClaimRequest.claimant))
        .where(AppClaimRequest.app_id == app.id)
        .where(AppClaimRequest.claimant_user_id == user.id)
        .where(AppClaimRequest.method == payload.method)
        .where(AppClaimRequest.status.in_(["pending_proof", "needs_more_info"]))
        .order_by(desc(AppClaimRequest.id))
    )
    if existing and _as_utc(existing.expires_at) > now:
        changed = False
        if payload.proof_detail.strip():
            existing.proof_detail = payload.proof_detail.strip()
            changed = True
        if proof_url is not None:
            existing.proof_url = proof_url
            changed = True
        if changed:
            existing.updated_at = now
            db.commit()
            db.refresh(existing)
        return _serialize_claim(existing)

    token = f"qmart-claim-{secrets.token_hex(12)}"
    claim = AppClaimRequest(
        app_id=app.id,
        claimant_user_id=user.id,
        method=payload.method,
        challenge_token=token,
        proof_detail=payload.proof_detail.strip(),
        proof_url=proof_url,
        status="pending_proof",
        expires_at=now + timedelta(hours=CLAIM_TTL_HOURS),
        created_at=now,
        updated_at=now,
    )
    db.add(claim)
    db.commit()
    return _serialize_claim(_load_claim(db, claim.id))


@router.post("/api/v1/claims/{claim_id}/verify", response_model=AppClaimOut)
def verify_app_claim(
    claim_id: int,
    payload: AppClaimVerifyRequest | None = None,
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> AppClaimOut:
    claim = _load_claim(db, claim_id)
    if user.role != "admin" and claim.claimant_user_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权验证他人的认领申请")
    if claim.status == "approved":
        return _serialize_claim(claim)
    if claim.status in ("rejected", "revoked"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该认领申请已结束，请重新发起")
    if claim.status == "pending_admin":
        return _serialize_claim(claim)

    now = utcnow()
    if _as_utc(claim.expires_at) < now:
        claim.status = "expired"
        claim.updated_at = now
        db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="认领挑战码已过期，请重新获取")

    if claim.app.is_claimed and user.role != "admin":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="该应用已被其他开发者认领")

    if payload:
        if payload.proof_detail is not None:
            claim.proof_detail = payload.proof_detail.strip()
        if payload.proof_url is not None:
            claim.proof_url = _normalize_proof_url(payload.proof_url)

    if claim.method == "github_file":
        if not claim.app.github_repo:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该应用未绑定 GitHub 仓库")
        ok, msg = _verify_github_file(claim.app.github_repo, claim.challenge_token)
        if not ok:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=msg)
        claim.proof_detail = f"[系统自动核验通过] {msg}"
        claim.verified_at = now
        claim.status = "pending_admin"
        claim.review_note = "GitHub 挑战码自动核验通过，等待管理员终审放行"
        claim.updated_at = now
        db.commit()
        return _serialize_claim(_load_claim(db, claim.id))

    if claim.method == "github_release":
        if not claim.app.github_repo:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该应用未绑定 GitHub 仓库")
        ok, msg = _verify_github_release(claim.app.github_repo, claim.challenge_token)
        if not ok:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=msg)
        claim.proof_detail = f"[系统自动核验通过] {msg}"
        claim.verified_at = now
        claim.status = "pending_admin"
        claim.review_note = "GitHub Release 挑战码自动核验通过，等待管理员终审放行"
        claim.updated_at = now
        db.commit()
        return _serialize_claim(_load_claim(db, claim.id))

    if claim.method == "dns_txt":
        ok, msg = _verify_dns_txt(claim.app.bundle_name, claim.challenge_token)
        if not ok:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=msg)
        claim.proof_detail = f"[系统自动核验通过] {msg}"
        claim.verified_at = now
        claim.status = "pending_admin"
        claim.review_note = "DNS TXT 挑战码自动核验通过，等待管理员终审放行"
        claim.updated_at = now
        db.commit()
        return _serialize_claim(_load_claim(db, claim.id))

    # hap_cert or manual -> submit structured proof into Admin review queue
    if not claim.proof_detail and not claim.proof_url:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="请填写权属证明说明或官方公开证明链接后再提交审核",
        )
    was_needs_info = claim.status == "needs_more_info"
    claim.status = "pending_admin"
    if was_needs_info:
        claim.review_note = "开发者已补充权属证明材料，待管理员复核"
    claim.updated_at = now
    db.commit()
    return _serialize_claim(_load_claim(db, claim.id))


@router.get("/api/v1/developer/claims", response_model=list[AppClaimOut])
def list_developer_claims(
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> list[AppClaimOut]:
    claims = db.scalars(
        select(AppClaimRequest)
        .options(selectinload(AppClaimRequest.app), selectinload(AppClaimRequest.claimant))
        .where(AppClaimRequest.claimant_user_id == user.id)
        .order_by(desc(AppClaimRequest.updated_at))
    ).all()
    return [_serialize_claim(c) for c in claims]


@router.get("/api/v1/claims/official-confirm/{token}", response_model=AppClaimOfficialPublicOut)
def get_official_claim_confirmation(
    token: str,
    db: Session = Depends(get_db),
) -> AppClaimOfficialPublicOut:
    """Read-only endpoint for official developer confirmation page (safe against email link prefetchers)."""
    claim = _load_claim_by_official_token(db, token)
    return _serialize_official_public(claim)


@router.post("/api/v1/claims/official-confirm/{token}", response_model=AppClaimOfficialPublicOut)
def respond_official_claim_confirmation(
    token: str,
    payload: AppClaimOfficialDecisionRequest,
    db: Session = Depends(get_db),
) -> AppClaimOfficialPublicOut:
    """Single-use explicit POST confirmation or denial by the official developer email holder."""
    claim = _load_claim_by_official_token(db, token)
    now = utcnow()
    eff_status = _effective_official_confirm_status(claim, now)

    if eff_status == "expired":
        claim.official_confirm_status = "expired"
        claim.updated_at = now
        db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该官方确认链接已过期，请联系管理员重新发送")
    if eff_status in ("confirmed", "denied"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="该确认链接已处理，请勿重复操作")
    if eff_status != "sent" or claim.status not in OPEN_CLAIM_STATUSES:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="该认领申请已结束，无需再确认")
    if claim.app and claim.app.is_claimed:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="该应用已被认领，请直接联系 Qmart 管理员")

    note_clean = payload.note.strip()
    claim.official_confirmed_at = now
    claim.official_confirm_note = note_clean or None
    claim.updated_at = now

    if payload.decision == "confirm":
        claim.official_confirm_status = "confirmed"
        if claim.status in ("pending_proof", "needs_more_info"):
            claim.status = "pending_admin"
        src = claim.official_email_source or "公开官方渠道"
        suffix = f"（附言：{note_clean}）" if note_clean else ""
        claim.review_note = f"官方公示邮箱（{claim.official_contact_email}，来源：{src}）已确认本人授权认领{suffix}，待超级管理员终审放行"
        db.commit()
        return _serialize_official_public(_load_claim(db, claim.id))

    # Denied by official developer -> immediately block & auto-reject to prevent hijacking
    claim.official_confirm_status = "denied"
    claim.status = "rejected"
    src = claim.official_email_source or "公开官方渠道"
    deny_reason = f"官方公示邮箱持有人否认本次认领申请（邮箱来源：{src}）"
    if note_clean:
        deny_reason += f"：{note_clean}"
    claim.review_note = deny_reason
    db.commit()

    refreshed = _load_claim(db, claim.id)
    if refreshed.app is not None:
        if (
            maybe_send_claim_update_email(
                db,
                refreshed.app,
                recipient=refreshed.claimant,
                event="rejected",
                claim_method=refreshed.method,
                review_note=deny_reason,
            )
            is not None
        ):
            db.commit()
    return _serialize_official_public(refreshed)


@router.get("/api/v1/admin/claims", response_model=list[AppClaimOut])
def admin_list_claims(
    status_filter: str | None = Query(
        default=None,
        alias="status",
        pattern="^(pending_proof|needs_more_info|pending_admin|approved|rejected|expired|revoked)$",
    ),
    _: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> list[AppClaimOut]:
    stmt = (
        select(AppClaimRequest)
        .options(selectinload(AppClaimRequest.app), selectinload(AppClaimRequest.claimant))
        .order_by(desc(AppClaimRequest.updated_at))
    )
    if status_filter:
        stmt = stmt.where(AppClaimRequest.status == status_filter)
    return [_serialize_claim(c) for c in db.scalars(stmt).all()]


@router.post("/api/v1/admin/claims/{claim_id}/send-official-confirmation", response_model=AppClaimOfficialEmailResponse)
def admin_send_official_confirmation(
    claim_id: int,
    payload: AppClaimOfficialEmailRequest,
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> AppClaimOfficialEmailResponse:
    """Send an out-of-band confirmation email to an independently verified official developer email."""
    claim = _load_claim(db, claim_id)
    if claim.status not in OPEN_CLAIM_STATUSES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="仅未完结的认领申请可发送官方确认邮件")
    if claim.app and claim.app.is_claimed:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="该应用已被认领")

    official_email = payload.official_email.strip().lower()
    if not is_deliverable_email(official_email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="请输入有效的官方开发者邮箱地址")
    source_note = payload.source_note.strip()
    if len(source_note) < 2:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="请填写该官方邮箱的独立查证来源（如 GitHub / 官网 / AppGallery）")

    now = utcnow()
    token = secrets.token_urlsafe(32)
    claim.official_contact_email = official_email
    claim.official_email_source = source_note
    claim.official_confirm_token = token
    claim.official_confirm_status = "sent"
    claim.official_confirm_sent_at = now
    claim.official_confirm_expires_at = now + timedelta(hours=OFFICIAL_CONFIRM_TTL_HOURS)
    claim.official_confirmed_at = None
    claim.official_confirm_note = None
    # Extend claim expiry so it does not expire before the official email link does
    if _as_utc(claim.expires_at) < claim.official_confirm_expires_at:
        claim.expires_at = claim.official_confirm_expires_at
    claim.updated_at = now

    confirm_url = f"{PUBLIC_BASE_URL}/claim-confirm/{token}"
    log, ok, detail = send_claim_official_confirmation_email(
        db,
        app=claim.app,
        claimant=claim.claimant,
        official_email=official_email,
        source_note=source_note,
        challenge_token=claim.challenge_token,
        confirm_url=confirm_url,
        staff_note=payload.note.strip(),
    )
    record_staff_audit(
        db,
        staff_user,
        action="claim_send_official_email",
        target_type="claim",
        target_id=claim.id,
        summary=f"向「{claim.app.name if claim.app else claim.app_id}」官方查证邮箱 {official_email}（来源：{source_note}）发送认领二次确认信（状态：{log.status}）",
    )
    db.commit()
    return AppClaimOfficialEmailResponse(
        claim=_serialize_claim(_load_claim(db, claim.id)),
        email_sent=ok,
        delivery_status=log.status,
        delivery_detail=detail,
        confirm_url=confirm_url,
    )


@router.post("/api/v1/admin/claims/{claim_id}/request-info", response_model=AppClaimOut)
def admin_request_more_info(
    claim_id: int,
    payload: AppClaimReviewRequest,
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> AppClaimOut:
    """Return a claim to the developer requesting additional evidence and extend TTL by 72h."""
    claim = _load_claim(db, claim_id)
    if claim.status not in OPEN_CLAIM_STATUSES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="当前状态不支持退回补充材料")
    note = payload.review_note.strip()
    if len(note) < 2:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="请填写具体需要补充的权属证明说明")

    now = utcnow()
    claim.status = "needs_more_info"
    claim.reviewed_by_user_id = staff_user.id
    claim.review_note = note
    extended = now + timedelta(hours=NEEDS_INFO_EXTEND_HOURS)
    if _as_utc(claim.expires_at) < extended:
        claim.expires_at = extended
    claim.updated_at = now

    record_staff_audit(
        db,
        staff_user,
        action="claim_request_info",
        target_type="claim",
        target_id=claim.id,
        summary=f"退回应用「{claim.app.name if claim.app else claim.app_id}」认领申请要求补充材料：{note}",
    )
    db.commit()

    refreshed = _load_claim(db, claim.id)
    if refreshed.app is not None:
        if (
            maybe_send_claim_update_email(
                db,
                refreshed.app,
                recipient=refreshed.claimant,
                event="needs_more_info",
                claim_method=refreshed.method,
                review_note=note,
            )
            is not None
        ):
            db.commit()
    return _serialize_claim(refreshed)



@router.post("/api/v1/admin/claims/{claim_id}/approve", response_model=AppClaimOut)
def admin_approve_claim(
    claim_id: int,
    payload: AppClaimReviewRequest | None = None,
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> AppClaimOut:
    claim = _load_claim(db, claim_id)
    if claim.status == "approved":
        return _serialize_claim(claim)
    if claim.status != "pending_admin":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"仅「待管理员终审 (pending_admin)」状态的认领申请可通过，当前状态为 {claim.status}",
        )
    if claim.app and claim.app.is_claimed:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="该应用已被其他开发者认领，如需变更权属请先撤销原认领",
        )
    if claim.official_confirm_status == "denied":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="官方公示邮箱持有人已否认本次认领申请，禁止通过",
        )

    auto_verified = bool(claim.method in AUTO_CLAIM_METHODS and claim.verified_at is not None)
    if (claim.method in HIGH_RISK_CLAIM_METHODS or not auto_verified) and staff_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="人工/证书认领涉及高风险所有权转移，仅限超级管理员终审通过；社区志愿者可发起官方邮箱确认、要求补充材料或驳回",
        )

    custom_note = payload.review_note.strip() if payload and payload.review_note else ""
    note = custom_note or "审核通过，已转移应用所有权"
    _apply_claim_ownership_transfer(db, claim, reviewer=staff_user, note=note)
    record_staff_audit(
        db,
        staff_user,
        action="claim_approve",
        target_type="claim",
        target_id=claim.id,
        summary=f"通过应用「{claim.app.name if claim.app else claim.app_id}」认领申请（方式：{claim.method}，申请人：{claim.claimant.display_name if claim.claimant else claim.claimant_user_id}）",
    )
    db.commit()
    refreshed = _load_claim(db, claim.id)
    if refreshed.app is not None:
        if (
            maybe_send_app_claimed_email(
                db,
                refreshed.app,
                recipient=refreshed.claimant,
                claim_method=refreshed.method,
                review_note=custom_note or None,
            )
            is not None
        ):
            db.commit()
    return _serialize_claim(refreshed)



@router.post("/api/v1/admin/claims/{claim_id}/reject", response_model=AppClaimOut)
def admin_reject_claim(
    claim_id: int,
    payload: AppClaimReviewRequest,
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> AppClaimOut:
    claim = _load_claim(db, claim_id)
    if claim.status == "approved":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="已通过的认领申请不能驳回，请使用管理员「撤销认领」功能")
    if claim.status not in OPEN_CLAIM_STATUSES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"当前状态 ({claim.status}) 不可驳回")

    note = payload.review_note.strip() or "权属证明不足，已驳回"
    claim.status = "rejected"
    claim.reviewed_by_user_id = staff_user.id
    claim.review_note = note
    claim.updated_at = utcnow()
    record_staff_audit(
        db,
        staff_user,
        action="claim_reject",
        target_type="claim",
        target_id=claim.id,
        summary=f"驳回应用「{claim.app.name if claim.app else claim.app_id}」认领申请：{note}",
    )
    db.commit()

    refreshed = _load_claim(db, claim.id)
    if refreshed.app is not None:
        if (
            maybe_send_claim_update_email(
                db,
                refreshed.app,
                recipient=refreshed.claimant,
                event="rejected",
                claim_method=refreshed.method,
                review_note=note,
            )
            is not None
        ):
            db.commit()
    return _serialize_claim(refreshed)



@router.post("/api/v1/admin/claims/{claim_id}/revoke", response_model=AppClaimOut)
def admin_revoke_claim(
    claim_id: int,
    payload: AppClaimRevokeRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AppClaimOut:
    """Admin-only safe rollback of a previously approved ownership claim."""
    claim = _load_claim(db, claim_id)
    if claim.status != "approved":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="仅「已通过 (approved)」的认领记录支持撤销")

    reason = payload.reason.strip()
    now = utcnow()
    app = claim.app
    if app is not None:
        restore_owner_id = claim.previous_owner_user_id
        if restore_owner_id is not None and db.get(User, restore_owner_id) is None:
            restore_owner_id = None
        if restore_owner_id is None:
            fallback_admin = db.scalar(select(User).where(User.role == "admin").order_by(User.id.asc()))
            restore_owner_id = fallback_admin.id if fallback_admin else admin_user.id
        app.developer_id = restore_owner_id
        app.is_claimed = False
        app.claimed_at = None
        app.claimed_by_user_id = None
        app.developer_name_override = claim.previous_developer_name_override
        app.updated_at = now

    claim.status = "revoked"
    claim.revoked_at = now
    claim.revoked_by_user_id = admin_user.id
    claim.revoke_reason = reason
    claim.review_note = f"管理员已撤销认领：{reason}"
    claim.updated_at = now

    record_staff_audit(
        db,
        admin_user,
        action="claim_revoke",
        target_type="claim",
        target_id=claim.id,
        summary=f"撤销应用「{app.name if app else claim.app_id}」的开发者认领并恢复原归属：{reason}",
    )
    db.commit()

    refreshed = _load_claim(db, claim.id)
    if refreshed.app is not None:
        if (
            maybe_send_claim_update_email(
                db,
                refreshed.app,
                recipient=refreshed.claimant,
                event="revoked",
                claim_method=refreshed.method,
                review_note=reason,
            )
            is not None
        ):
            db.commit()
    return _serialize_claim(refreshed)


# ---------------------------------------------------------------------------
# GitHub Actions OIDC Zero-Secret Verification & Claim / Release Sync
# ---------------------------------------------------------------------------

GITHUB_OIDC_ISSUER = "https://token.actions.githubusercontent.com"
GITHUB_OIDC_JWKS_URL = "https://token.actions.githubusercontent.com/.well-known/jwks"
_OIDC_JWKS_CACHE: tuple[float, list[dict]] = (0.0, [])
_SHA256_PKCS1_PREFIX = bytes.fromhex("3031300d060960864801650304020105000420")


def _b64url_decode(segment: str) -> bytes:
    padded = segment + "=" * ((4 - len(segment) % 4) % 4)
    return base64.urlsafe_b64decode(padded.encode("ascii"))


def _fetch_github_oidc_jwks(*, force_refresh: bool = False) -> list[dict]:
    global _OIDC_JWKS_CACHE
    now_mono = time.monotonic()
    if not force_refresh and _OIDC_JWKS_CACHE[0] > now_mono and _OIDC_JWKS_CACHE[1]:
        return _OIDC_JWKS_CACHE[1]
    req = urllib.request.Request(
        GITHUB_OIDC_JWKS_URL,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=RAW_GITHUB_TIMEOUT_SEC) as resp:
            data = json.loads(resp.read(256 * 1024).decode("utf-8"))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"无法获取 GitHub OIDC JWKS 公钥集：{exc}",
        ) from exc
    keys = data.get("keys") if isinstance(data, dict) else None
    if not isinstance(keys, list) or not keys:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="GitHub OIDC JWKS 公钥集为空",
        )
    _OIDC_JWKS_CACHE = (now_mono + 3600.0, keys)
    return keys


def _verify_rs256_signature(signing_input: bytes, signature: bytes, jwk: dict) -> bool:
    """RFC 8017 RSASSA-PKCS1-v1_5 SHA-256 verification using Python stdlib only."""
    if jwk.get("kty") != "RSA" or not jwk.get("n") or not jwk.get("e"):
        return False
    n = int.from_bytes(_b64url_decode(str(jwk["n"])), "big")
    e = int.from_bytes(_b64url_decode(str(jwk["e"])), "big")
    if n <= 0 or e <= 0:
        return False
    k = (n.bit_length() + 7) // 8
    if len(signature) != k:
        return False
    sig_int = int.from_bytes(signature, "big")
    if sig_int >= n:
        return False
    em = pow(sig_int, e, n).to_bytes(k, "big")
    digest = hashlib.sha256(signing_input).digest()
    digest_info = _SHA256_PKCS1_PREFIX + digest
    ps_len = k - len(digest_info) - 3
    if ps_len < 8:
        return False
    expected = b"\x00\x01" + (b"\xff" * ps_len) + b"\x00" + digest_info
    return hmac.compare_digest(em, expected)


def verify_github_oidc_jwt(token: str, *, expected_audience: str = GITHUB_OIDC_AUDIENCE) -> dict:
    parts = (token or "").strip().split(".")
    if len(parts) != 3:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="OIDC JWT 格式无效")
    header_b64, payload_b64, sig_b64 = parts
    try:
        header = json.loads(_b64url_decode(header_b64).decode("utf-8"))
        claims = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        sig_bytes = _b64url_decode(sig_b64)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="OIDC JWT 解码失败") from exc

    if not isinstance(header, dict) or not isinstance(claims, dict):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="OIDC JWT 载荷格式无效")
    if header.get("alg") != "RS256":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="仅支持 RS256 签名的 GitHub OIDC Token")

    kid = str(header.get("kid") or "").strip()
    keys = _fetch_github_oidc_jwks(force_refresh=False)
    jwk = next((k for k in keys if str(k.get("kid") or "") == kid), None)
    if jwk is None:
        keys = _fetch_github_oidc_jwks(force_refresh=True)
        jwk = next((k for k in keys if str(k.get("kid") or "") == kid), None)
    if jwk is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="未在 GitHub OIDC JWKS 中找到匹配的签名密钥")

    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    if not _verify_rs256_signature(signing_input, sig_bytes, jwk):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="GitHub OIDC Token 签名校验失败")

    if claims.get("iss") != GITHUB_OIDC_ISSUER:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="OIDC Token 签发方不是 GitHub Actions")

    aud = claims.get("aud")
    aud_ok = (aud == expected_audience) or (isinstance(aud, list) and expected_audience in aud)
    if not aud_ok:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"OIDC Token audience 不匹配（期望 {expected_audience}）",
        )

    now_ts = int(time.time())
    exp = claims.get("exp")
    if not isinstance(exp, (int, float)) or now_ts > int(exp) + 60:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="OIDC Token 已过期")
    nbf = claims.get("nbf")
    if isinstance(nbf, (int, float)) and now_ts < int(nbf) - 60:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="OIDC Token 尚未生效")

    repo = str(claims.get("repository") or "").strip()
    if "/" not in repo:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="OIDC Token 缺少有效的 repository 声明")
    return claims


@router.post("/api/v1/claims/oidc", response_model=GitHubOidcClaimResponse)
def claim_and_sync_via_github_oidc(
    payload: GitHubOidcClaimRequest,
    db: Session = Depends(get_db),
) -> GitHubOidcClaimResponse:
    """Zero-secret GitHub Actions OIDC repository ownership verification and optional release sync."""
    claims = verify_github_oidc_jwt(payload.oidc_token)
    token_repo = str(claims.get("repository") or "").strip()
    repo_owner = str(claims.get("repository_owner") or token_repo.split("/", 1)[0]).strip()

    slug_clean = payload.app_slug.strip()
    stmt = select(AppListing).options(selectinload(AppListing.releases), selectinload(AppListing.developer))
    if slug_clean.isdigit():
        stmt = stmt.where(AppListing.id == int(slug_clean))
    else:
        stmt = stmt.where(AppListing.slug == slug_clean)
    app = db.scalar(stmt)
    if app is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="未找到目标应用")
    if not app.github_repo:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该应用尚未绑定 GitHub 仓库")
    if app.github_repo.strip().lower() != token_repo.lower():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"OIDC 仓库声明 ({token_repo}) 与应用绑定仓库 ({app.github_repo}) 不一致",
        )

    now = utcnow()
    if not app.is_claimed:
        app.is_claimed = True
        app.claimed_at = now
    if payload.appgallery_url is not None:
        cleaned_ag = normalize_huawei_store_url(payload.appgallery_url) if payload.appgallery_url.strip() else None
        if payload.appgallery_url.strip() and cleaned_ag is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="appgallery_url 格式无效")
        app.appgallery_url = cleaned_ag
    if payload.apptest_url is not None:
        cleaned_at = normalize_huawei_store_url(payload.apptest_url) if payload.apptest_url.strip() else None
        if payload.apptest_url.strip() and cleaned_at is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="apptest_url 格式无效")
        app.apptest_url = cleaned_at
    if payload.appgallery_regions is not None:
        app.appgallery_regions_csv = format_region_csv(payload.appgallery_regions)
    if payload.apptest_regions is not None:
        app.apptest_regions_csv = format_region_csv(payload.apptest_regions)
    app.updated_at = now
    db.commit()

    release_synced = False
    latest_version = app.releases[0].version_name if app.releases else ""
    detail = f"已通过 GitHub Actions OIDC 核验仓库 {token_repo} 归属"
    if payload.tag_name and payload.tag_name.strip():
        try:
            obs_tag = validate_observed_tag(payload.tag_name)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
        sync_res = check_single_app_update(db, app, force=True, hint_tag=obs_tag)
        release_synced = bool(sync_res.get("updated"))
        latest_version = str(sync_res.get("latest_version") or latest_version)
        detail = f"{detail}；Release 同步状态：{sync_res.get('reason', 'checked')}"

    return GitHubOidcClaimResponse(
        ok=True,
        app_id=app.id,
        app_slug=app.slug,
        github_repo=app.github_repo,
        repository_owner=repo_owner,
        claimed=True,
        release_synced=release_synced,
        latest_version=latest_version,
        detail=detail,
    )

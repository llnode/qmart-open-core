"""Developer app ownership claims, out-of-band official email confirmation, and GitHub Actions OIDC sync.

Security & trust invariants:
  1. Visibility & Ownership Boundaries:
     - Public claim-status and developer claim submission require `app.status == "published"`
       and enforce Open Core regional visibility (`evaluate_open_core_app`).
     - Apps already owned by a bound developer (`is_developer_owned_app`) cannot be hijacked via
       new claims, EXCEPT curated apps verified only via GitHub Actions OIDC (`is_claimed=True`
       with `claimed_by_user_id is None`) remain claimable so the legitimate maintainer can bind
       their Qmart developer account.
  2. Automatic Challenge Verifiers (`github_file`, `github_release`, `dns_txt`):
     - GitHub repository coordinates are normalized via `normalize_github_repo()` before URL
       interpolation to eliminate SSRF/path-traversal.
     - Reverse-DNS bundle derivation rejects multi-tenant shared hosting suffixes (`github.io`,
       `pages.dev`, `vercel.app`, `netlify.app`, `appspot.com`, etc.) and respects common
       two-level public suffixes (`com.cn`, `co.uk`, `co.jp`, etc.).
  3. Staff & Out-of-Band Approval Separation:
     - Volunteers cannot self-approve their own claims, cannot approve high-risk `manual`/`hap_cert`
       claims, and NEVER receive raw bearer `confirm_url` tokens from `send-official-confirmation`
       (the fallback URL is exposed only to `admin` when automated email delivery fails).
  4. Zero-Secret GitHub Actions OIDC Verification (pure-Python RFC 8017 RS256):
     - JWKS fetches are thread-safe (`_OIDC_JWKS_LOCK`) with a 60s minimum refresh cooldown to
       prevent unknown-`kid` cache-busting DoS.
     - Enforces non-empty `kid`, RSA `use=="sig"`, `alg=="RS256"`, `e >= 3`, strict `iss`/`aud`,
       non-boolean `exp`/`nbf`, trusted `event_name` allowlist (`release`/`push`/`workflow_dispatch`/
       `schedule`), single-use `jti` replay cache, immutable `github_repo_id` pinning (anti
       repo-jacking), blocked-app rejection (`unpublished`/`rejected`), strict Huawei store URL
       validation, and immutable `StaffAuditLog` entries.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import delete, desc, select
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session, selectinload

from .. import config
from .. import database as _database
from ..audit import record_staff_audit
from ..auth import require_admin, require_developer, require_staff
from ..database import get_db
from ..email_service import (
    is_deliverable_email,
    maybe_send_app_claimed_email,
    maybe_send_claim_update_email,
    send_claim_official_confirmation_email,
)
from ..github_collector import GitHubCollectorError, normalize_github_repo
from ..models import AppClaimRequest, AppListing, OidcConsumedJti, User, utcnow
from ..region import evaluate_open_core_app, format_region_csv, resolve_country_code, resolve_request_edition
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
from ..serializers import is_developer_owned_app, normalize_huawei_store_url, resolve_developer_name
from ..update_checker import check_single_app_update, validate_observed_tag

router = APIRouter(tags=["claims"])

CLAIM_TTL_HOURS = 48
NEEDS_INFO_EXTEND_HOURS = 72
OFFICIAL_CONFIRM_TTL_HOURS = 72
RAW_GITHUB_TIMEOUT_SEC = 10
USER_AGENT = "Qmart-Claim-Verifier/1.2"
AUTO_CLAIM_METHODS = frozenset({"github_file", "github_release", "dns_txt"})
HIGH_RISK_CLAIM_METHODS = frozenset({"manual", "hap_cert"})
OPEN_CLAIM_STATUSES = ("pending_proof", "needs_more_info", "pending_admin")

# Multi-tenant PaaS / static-site suffixes that MUST NOT be trusted for DNS TXT ownership claims
# because unrelated users control arbitrary subdomains under them.
_SHARED_HOSTING_SUFFIXES = frozenset(
    {
        "github.io",
        "gitlab.io",
        "gitee.io",
        "pages.dev",
        "workers.dev",
        "vercel.app",
        "netlify.app",
        "appspot.com",
        "herokuapp.com",
        "onrender.com",
        "firebaseapp.com",
        "web.app",
        "azurewebsites.net",
    }
)

# Common two-level public suffixes requiring 3 reverse-DNS labels (e.g. cn.com.acme -> acme.com.cn).
_TWO_LEVEL_PUBLIC_SUFFIXES = frozenset(
    {
        "com.cn",
        "org.cn",
        "net.cn",
        "gov.cn",
        "edu.cn",
        "ac.cn",
        "co.uk",
        "org.uk",
        "ac.uk",
        "gov.uk",
        "me.uk",
        "ltd.uk",
        "co.jp",
        "or.jp",
        "ne.jp",
        "ac.jp",
        "go.jp",
        "com.hk",
        "org.hk",
        "edu.hk",
        "net.hk",
        "gov.hk",
        "com.tw",
        "org.tw",
        "edu.tw",
        "net.tw",
        "gov.tw",
        "com.au",
        "org.au",
        "net.au",
        "edu.au",
        "gov.au",
        "com.sg",
        "org.sg",
        "edu.sg",
        "net.sg",
        "gov.sg",
        "com.br",
        "co.kr",
    }
)

_SINGLE_LEVEL_TLDS = frozenset(
    {"com", "net", "org", "io", "dev", "app", "cn", "me", "ai", "co", "xyz", "top", "cc", "im", "pro", "uk", "jp", "hk", "tw", "au", "sg"}
)
_DNS_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _is_bound_developer_owned(app: AppListing) -> bool:
    """Return True when `app` already belongs to a bound Qmart developer account.

    Curated apps that were only verified via GitHub Actions OIDC (`is_claimed=True` and
    `claimed_by_user_id is None`, still owned by a staff/curator account) return False so
    the legitimate maintainer can bind their Qmart account without being permanently locked out.
    """
    if app.is_claimed:
        if app.claimed_by_user_id is not None:
            return True
        if not app.is_curated and app.developer is not None and app.developer.role == "developer":
            return True
        return False
    return is_developer_owned_app(app)


def _ensure_public_claimable_app(
    app: AppListing | None,
    *,
    request: Request,
    edition: str | None,
    region: str | None,
    os_family: str,
) -> AppListing:
    """Require that `app` exists, is published, and passes Open Core regional filtering."""
    if app is None or app.status != "published":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="未找到已发布的应用")
    is_open_core = resolve_request_edition(request, edition) == "open_core"
    if is_open_core:
        user_country = resolve_country_code(request, explicit_region=region)
        visible, _, _ = evaluate_open_core_app(app, user_country, os_family=os_family)
        if not visible:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="该应用在您当前所在区域暂无可用的 AppGallery / AppTest 官方渠道",
            )
    return app


def _normalize_proof_url(raw: str | None) -> str | None:
    if not raw:
        return None
    if _CONTROL_CHARS_RE.search(raw):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="证明链接包含非法控制字符",
        )
    cleaned = raw.strip()
    if not cleaned:
        return None
    try:
        parsed = urllib.parse.urlparse(cleaned)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="证明链接必须是有效的 http:// 或 https:// 地址",
        ) from exc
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
    """Convert reverse-DNS bundleName into a registrable domain for DNS TXT verification.

    Examples:
      - `com.example.myapp` -> `example.com`
      - `cn.com.acme.client` -> `acme.com.cn` (3-label extraction for 2-level public suffix)
      - `io.github.alice.tool` -> `None` (rejected shared hosting suffix `github.io`)
    """
    parts = [p.strip().lower() for p in (bundle_name or "").split(".") if p.strip()]
    if len(parts) < 2:
        return None

    tld, second = parts[0], parts[1]
    two_level = f"{second}.{tld}"
    if two_level in _TWO_LEVEL_PUBLIC_SUFFIXES:
        if len(parts) < 3:
            return None
        labels = [parts[2], second, tld]
    elif tld in _SINGLE_LEVEL_TLDS:
        labels = [second, tld]
    else:
        return None

    if not all(_DNS_LABEL_RE.fullmatch(lbl) for lbl in labels):
        return None
    domain = ".".join(labels)
    if domain in _SHARED_HOSTING_SUFFIXES or any(domain.endswith(f".{s}") for s in _SHARED_HOSTING_SUFFIXES):
        return None
    return domain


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
            f"请填写该应用 OpenHarmony 签名证书 SHA-256 指纹与官方项目主页/维护者身份证明，并尽可能附带包含挑战码 `{token}` 的公开页面链接。"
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
        and (claim.app is not None and not _is_bound_developer_owned(claim.app))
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
        if config.GITHUB_TOKEN:
            headers["Authorization"] = f"Bearer {config.GITHUB_TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=RAW_GITHUB_TIMEOUT_SEC) as resp:
            if resp.status != 200:
                return None
            return resp.read(256 * 1024).decode("utf-8", errors="ignore")
    except (urllib.error.URLError, TimeoutError, OSError):
        return None


def _verify_github_file(repo: str, token: str) -> tuple[bool, str]:
    try:
        safe_repo = normalize_github_repo(repo)
    except GitHubCollectorError:
        return False, "该应用绑定的 GitHub 仓库格式无效"

    candidates = [
        f"https://raw.githubusercontent.com/{safe_repo}/HEAD/.well-known/qmart-claim.txt",
        f"https://raw.githubusercontent.com/{safe_repo}/HEAD/QMART_CLAIM.txt",
        f"https://raw.githubusercontent.com/{safe_repo}/HEAD/README.md",
        f"https://raw.githubusercontent.com/{safe_repo}/HEAD/readme.md",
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
    try:
        safe_repo = normalize_github_repo(repo)
    except GitHubCollectorError:
        return False, "该应用绑定的 GitHub 仓库格式无效"

    url = f"https://api.github.com/repos/{safe_repo}/releases?per_page=3"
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
            return True, f"已通过 GitHub Release ({safe_repo} @ {tag}) 正文自动核验挑战码"
    return False, "最近 3 个已发布 GitHub Release 正文中未检测到挑战码"


def _verify_dns_txt(bundle_name: str, token: str) -> tuple[bool, str]:
    domain = _reverse_bundle_domain(bundle_name)
    if not domain:
        return False, "应用包名无法解析为合法独立域名，请改用人工或 GitHub 验证"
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
    # Snapshot previous owner & developer_name_override for safe rollback / revocation.
    claim.previous_owner_user_id = app.developer_id
    claim.previous_developer_name_override = app.developer_name_override

    app.developer_id = claim.claimant_user_id
    app.is_claimed = True
    app.claimed_at = now
    app.claimed_by_user_id = claim.claimant_user_id
    # Clear curated name override so the verified developer's authoritative display name applies.
    app.developer_name_override = None
    app.updated_at = now

    claim.status = "approved"
    if claim.verified_at is None:
        claim.verified_at = now
    claim.reviewed_by_user_id = reviewer.id if reviewer else None
    claim.review_note = note
    claim.updated_at = now

    # Automatically supersede any other open claims on the same app.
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
def get_app_claim_status(
    slug_or_id: str,
    request: Request,
    edition: str | None = Query(default=None, max_length=24),
    region: str | None = Query(default=None, max_length=8),
    os_family: str = Query(default="harmonyos", pattern="^(harmonyos|openharmony|oniro)$"),
    db: Session = Depends(get_db),
) -> AppClaimStatusOut:
    stmt = select(AppListing).options(
        selectinload(AppListing.developer),
        selectinload(AppListing.releases),
    )
    if slug_or_id.isdigit():
        stmt = stmt.where(AppListing.id == int(slug_or_id))
    else:
        stmt = stmt.where(AppListing.slug == slug_or_id)
    app = _ensure_public_claimable_app(
        db.scalar(stmt),
        request=request,
        edition=edition,
        region=region,
        os_family=os_family,
    )

    bound_owned = _is_bound_developer_owned(app)
    return AppClaimStatusOut(
        app_id=app.id,
        app_slug=app.slug,
        app_name=app.name,
        github_repo=app.github_repo,
        bundle_name=app.bundle_name,
        is_claimed=bound_owned,
        claimed_at=app.claimed_at if bound_owned else None,
        owner_display_name=resolve_developer_name(app) or "Qmart Curated",
        supported_methods=_supported_methods_for_app(app),
    )


@router.post("/api/v1/apps/{app_id}/claims", response_model=AppClaimOut, status_code=status.HTTP_201_CREATED)
def create_app_claim(
    app_id: int,
    payload: AppClaimCreateRequest,
    request: Request,
    edition: str | None = Query(default=None, max_length=24),
    region: str | None = Query(default=None, max_length=8),
    os_family: str = Query(default="harmonyos", pattern="^(harmonyos|openharmony|oniro)$"),
    user: User = Depends(require_developer),
    db: Session = Depends(get_db),
) -> AppClaimOut:
    app = db.scalar(
        select(AppListing)
        .options(selectinload(AppListing.developer), selectinload(AppListing.releases))
        .where(AppListing.id == app_id)
    )
    app = _ensure_public_claimable_app(
        app,
        request=request,
        edition=edition,
        region=region,
        os_family=os_family,
    )
    if _is_bound_developer_owned(app):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="该应用已归属开发者账号所有，如需变更权属请先撤销原认领或联系管理员仲裁",
        )

    supported = _supported_methods_for_app(app)
    if payload.method not in supported:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"该应用不支持 {payload.method} 认领方式，可选：{', '.join(supported)}",
        )

    proof_url = _normalize_proof_url(payload.proof_url)
    now = utcnow()
    # Reuse non-expired pending_proof/needs_more_info claim for same user + app + method,
    # and transition any expired pending claims to `expired` before minting a fresh challenge.
    existing_list = db.scalars(
        select(AppClaimRequest)
        .options(selectinload(AppClaimRequest.app), selectinload(AppClaimRequest.claimant))
        .where(AppClaimRequest.app_id == app.id)
        .where(AppClaimRequest.claimant_user_id == user.id)
        .where(AppClaimRequest.method == payload.method)
        .where(AppClaimRequest.status.in_(["pending_proof", "needs_more_info"]))
        .order_by(desc(AppClaimRequest.id))
    ).all()

    for existing in existing_list:
        if _as_utc(existing.expires_at) > now:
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
        existing.status = "expired"
        existing.updated_at = now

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

    if _is_bound_developer_owned(claim.app):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="该应用已被其他开发者认领，如需变更权属请先撤销原认领")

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

    # hap_cert or manual -> submit structured proof into Admin review queue.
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
    if claim.app and _is_bound_developer_owned(claim.app):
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
        claim.review_note = (
            f"官方公示邮箱（{claim.official_contact_email}，来源：{src}）已确认本人授权认领{suffix}，待超级管理员终审放行"
        )
        db.commit()
        return _serialize_official_public(_load_claim(db, claim.id))

    # Denied by official developer -> immediately block & auto-reject to prevent hijacking.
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
    if claim.claimant_user_id == staff_user.id and staff_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="审核人员不可对本人提交的认领申请发起官方邮箱确认，请由其他管理员或志愿者处理",
        )
    if claim.status not in OPEN_CLAIM_STATUSES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="仅未完结的认领申请可发送官方确认邮件")
    if claim.app and _is_bound_developer_owned(claim.app):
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
    # Extend claim expiry so it does not expire before the official email link does.
    if _as_utc(claim.expires_at) < claim.official_confirm_expires_at:
        claim.expires_at = claim.official_confirm_expires_at
    claim.updated_at = now

    confirm_url = f"{config.PUBLIC_BASE_URL}/claim-confirm/{token}"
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
        summary=(
            f"向「{claim.app.name if claim.app else claim.app_id}」官方查证邮箱 "
            f"{official_email}（来源：{source_note}）发送认领二次确认信（状态：{log.status}）"
        ),
    )
    db.commit()

    # Security invariant: NEVER leak raw bearer confirmation links to volunteers or when
    # automated email delivery already succeeded; only expose to an admin on delivery fallback.
    exposed_confirm_url = confirm_url if (staff_user.role == "admin" and not ok) else ""
    return AppClaimOfficialEmailResponse(
        claim=_serialize_claim(_load_claim(db, claim.id)),
        email_sent=ok,
        delivery_status=log.status,
        delivery_detail=detail,
        confirm_url=exposed_confirm_url,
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
    if claim.claimant_user_id == staff_user.id and staff_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="审核人员不可对本人提交的认领申请退回或延长有效期，请由其他管理员或志愿者处理",
        )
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
    if claim.claimant_user_id == staff_user.id and staff_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="审核人员不可自行通过本人提交的认领申请，请由其他管理员或志愿者复核",
        )
    if claim.app and _is_bound_developer_owned(claim.app):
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
        summary=(
            f"通过应用「{claim.app.name if claim.app else claim.app_id}」认领申请"
            f"（方式：{claim.method}，申请人：{claim.claimant.display_name if claim.claimant else claim.claimant_user_id}）"
        ),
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

# DER-encoded DigestInfo prefix for SHA-256 per RFC 8017 Section 9.2 Notes 1:
#   SEQUENCE { SEQUENCE { OID 2.16.840.1.101.3.4.2.1 (sha-256), NULL }, OCTET STRING (32 bytes) }
_SHA256_PKCS1_PREFIX = bytes.fromhex("3031300d060960864801650304020105000420")

# Thread-safe JWKS cache with 60s minimum cooldown on `force_refresh=True` (stops unknown-kid DoS).
_OIDC_JWKS_LOCK = threading.Lock()
_OIDC_JWKS_CACHE: tuple[float, list[dict]] = (0.0, [])
_OIDC_JWKS_LAST_FETCH_MONO: float = 0.0
_OIDC_JWKS_REFRESH_COOLDOWN_SEC = 60.0

# Single-use `jti` replay-protection cache (jti -> exp unix timestamp), pruned lazily on verify.
_OIDC_JTI_LOCK = threading.Lock()
_OIDC_JTI_CACHE: dict[str, int] = {}

# Untrusted PR/comment/fork events can execute attacker-controlled workflow code in some configs;
# only repository-maintainer-controlled events are permitted for OIDC claim/sync.
_UNTRUSTED_OIDC_EVENTS = frozenset(
    {"pull_request", "pull_request_target", "issue_comment", "discussion", "fork"}
)
_ALLOWED_OIDC_EVENTS = frozenset({"release", "push", "workflow_dispatch", "schedule"})


def _b64url_decode(segment: str) -> bytes:
    padded = segment + "=" * ((4 - len(segment) % 4) % 4)
    return base64.urlsafe_b64decode(padded.encode("ascii"))


def _fetch_github_oidc_jwks(*, force_refresh: bool = False) -> list[dict]:
    """Fetch & cache GitHub Actions OIDC JWKS with thread lock and 60s refresh rate-limit."""
    global _OIDC_JWKS_CACHE, _OIDC_JWKS_LAST_FETCH_MONO
    with _OIDC_JWKS_LOCK:
        now_mono = time.monotonic()
        cached_exp, cached_keys = _OIDC_JWKS_CACHE
        if not force_refresh and cached_exp > now_mono and cached_keys:
            return cached_keys
        if force_refresh and cached_keys and (now_mono - _OIDC_JWKS_LAST_FETCH_MONO) < _OIDC_JWKS_REFRESH_COOLDOWN_SEC:
            return cached_keys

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
        refreshed_at = time.monotonic()
        _OIDC_JWKS_CACHE = (refreshed_at + 3600.0, keys)
        _OIDC_JWKS_LAST_FETCH_MONO = refreshed_at
        return keys


def _verify_rs256_signature(signing_input: bytes, signature: bytes, jwk: dict) -> bool:
    """Verify an RSASSA-PKCS1-v1_5 SHA-256 signature per RFC 8017 Section 8.2.2 (stdlib-only).

    Steps:
      1. Validate JWK metadata (`kty == "RSA"`, `use` is `None|"sig"`, `alg` is `None|"RS256"`).
      2. Decode modulus `n` and public exponent `e` (rejecting weak `e < 3` or small `n`).
      3. Check signature octet length equals modulus byte length `k` and `0 <= s < n`.
      4. Compute RSA public operation `m = s^e mod n` and encode as `k`-byte big-endian `EM`.
      5. Construct exact EMSA-PKCS1-v1_5 block `0x00 || 0x01 || 0xFF*ps_len || 0x00 || DigestInfo`
         (requiring `ps_len >= 8` per RFC 8017) and compare in constant time via `hmac.compare_digest`.
    """
    if jwk.get("kty") != "RSA":
        return False
    if jwk.get("use") not in (None, "sig"):
        return False
    if jwk.get("alg") not in (None, "RS256"):
        return False
    if not jwk.get("n") or not jwk.get("e"):
        return False

    try:
        n = int.from_bytes(_b64url_decode(str(jwk["n"])), "big")
        e = int.from_bytes(_b64url_decode(str(jwk["e"])), "big")
    except Exception:
        return False

    if n.bit_length() < 2048 or e < 3 or (e % 2 == 0):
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


def _consume_oidc_jti(jti: str, *, exp_int: int, now_ts: int, db: Session | None = None) -> None:
    """Persist and check single-use OIDC `jti` SHA-256 hash in `oidc_consumed_jtis` (multi-worker safe)."""
    jti_hash = hashlib.sha256(jti.encode("utf-8")).hexdigest()
    cutoff_dt = datetime.fromtimestamp(now_ts - 60, tz=timezone.utc)
    expires_dt = datetime.fromtimestamp(exp_int, tz=timezone.utc)

    with _OIDC_JTI_LOCK:
        expired_jtis = [k for k, v in _OIDC_JTI_CACHE.items() if v < now_ts - 60]
        for k in expired_jtis:
            _OIDC_JTI_CACHE.pop(k, None)
        if jti_hash in _OIDC_JTI_CACHE:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="OIDC Token 已被消费（防重放拦截）",
            )

    def _record_in_db(session: Session) -> None:
        session.execute(delete(OidcConsumedJti).where(OidcConsumedJti.expires_at < cutoff_dt))
        if session.get(OidcConsumedJti, jti_hash) is not None:
            session.rollback()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="OIDC Token 已被消费（防重放拦截）",
            )
        session.add(OidcConsumedJti(jti_hash=jti_hash, expires_at=expires_dt))
        try:
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="OIDC Token 已被消费（防重放拦截）",
            ) from exc

    if db is not None:
        _record_in_db(db)
    else:
        try:
            with _database.SessionLocal() as own_db:
                _record_in_db(own_db)
        except OperationalError:
            # Isolated unit tests without an initialized DB still benefit from process-local guard.
            pass

    with _OIDC_JTI_LOCK:
        _OIDC_JTI_CACHE[jti_hash] = exp_int


def verify_github_oidc_jwt(
    token: str,
    *,
    expected_audience: str | None = None,
    db: Session | None = None,
) -> dict:
    """Cryptographically verify a GitHub Actions OIDC JWT and enforce persistent anti-replay & event policies."""
    audience = expected_audience if expected_audience is not None else config.GITHUB_OIDC_AUDIENCE
    parts = (token or "").strip().split(".")
    if len(parts) != 3:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="OIDC JWT 格式无效")
    header_b64, payload_b64, sig_b64 = parts
    try:
        signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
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
    if not kid:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="OIDC JWT 缺少有效的签名密钥标识 (kid)")

    keys = _fetch_github_oidc_jwks(force_refresh=False)
    jwk = next((k for k in keys if isinstance(k, dict) and str(k.get("kid") or "") == kid), None)
    if jwk is None:
        keys = _fetch_github_oidc_jwks(force_refresh=True)
        jwk = next((k for k in keys if isinstance(k, dict) and str(k.get("kid") or "") == kid), None)
    if jwk is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="未在 GitHub OIDC JWKS 中找到匹配的签名密钥")

    if not _verify_rs256_signature(signing_input, sig_bytes, jwk):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="GitHub OIDC Token 签名校验失败")

    if claims.get("iss") != GITHUB_OIDC_ISSUER:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="OIDC Token 签发方不是 GitHub Actions")

    aud = claims.get("aud")
    aud_ok = (aud == audience) or (isinstance(aud, list) and audience in aud)
    if not aud_ok:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"OIDC Token audience 不匹配（期望 {audience}）",
        )

    now_ts = int(time.time())
    exp = claims.get("exp")
    if isinstance(exp, bool) or not isinstance(exp, (int, float)) or now_ts > int(exp) + 60:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="OIDC Token 已过期")
    nbf = claims.get("nbf")
    if nbf is not None:
        if isinstance(nbf, bool) or not isinstance(nbf, (int, float)):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="OIDC Token nbf 字段无效")
        if now_ts < int(nbf) - 60:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="OIDC Token 尚未生效")

    # Enforce trusted GitHub Actions trigger events when `event_name` is present.
    event_name = str(claims.get("event_name") or "").strip().lower()
    if event_name and (event_name in _UNTRUSTED_OIDC_EVENTS or event_name not in _ALLOWED_OIDC_EVENTS):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"不支持由 GitHub 事件 '{event_name}' 触发的 OIDC 认领或同步（仅允许 release/push/workflow_dispatch/schedule）",
        )

    repo = str(claims.get("repository") or "").strip()
    if "/" not in repo:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="OIDC Token 缺少有效的 repository 声明")

    # Single-use `jti` persistent anti-replay protection across multi-worker deployments.
    jti = str(claims.get("jti") or "").strip()
    if jti:
        _consume_oidc_jti(jti, exp_int=int(exp), now_ts=now_ts, db=db)

    return claims


@router.post("/api/v1/claims/oidc", response_model=GitHubOidcClaimResponse)
def claim_and_sync_via_github_oidc(
    payload: GitHubOidcClaimRequest,
    db: Session = Depends(get_db),
) -> GitHubOidcClaimResponse:
    """Zero-secret GitHub Actions OIDC repository ownership verification and optional release sync."""
    claims = verify_github_oidc_jwt(payload.oidc_token, db=db)
    token_repo = str(claims.get("repository") or "").strip()
    repo_owner = str(claims.get("repository_owner") or token_repo.split("/", 1)[0]).strip()
    token_repo_id = str(claims.get("repository_id") or "").strip()[:64]

    # Validate optional `tag_name` BEFORE any DB mutation or commit.
    obs_tag: str | None = None
    if payload.tag_name is not None and payload.tag_name.strip():
        try:
            obs_tag = validate_observed_tag(payload.tag_name)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    slug_clean = payload.app_slug.strip()
    stmt = select(AppListing).options(selectinload(AppListing.releases), selectinload(AppListing.developer))
    if slug_clean.isdigit():
        stmt = stmt.where(AppListing.id == int(slug_clean))
    else:
        stmt = stmt.where(AppListing.slug == slug_clean)
    app = db.scalar(stmt)
    if app is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="未找到目标应用")
    if app.status in ("unpublished", "rejected"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="该应用已下架或被驳回，禁止通过 OIDC 修改或同步",
        )
    if not app.github_repo:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该应用尚未绑定 GitHub 仓库")
    if app.github_repo.strip().lower() != token_repo.lower():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"OIDC 仓库声明 ({token_repo}) 与应用绑定仓库 ({app.github_repo}) 不一致",
        )

    # Unconditionally enforce pinned immutable `repository_id` (even when token omits `repository_id`).
    if app.github_repo_id and app.github_repo_id != token_repo_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="GitHub 仓库数字 ID (repository_id) 与首次认证记录不匹配，已拦截疑似仓库抢注",
        )

    # Validate optional official Huawei store URLs BEFORE mutating the app row.
    cleaned_ag: str | None = None
    if payload.appgallery_url is not None:
        cleaned_ag = (
            normalize_huawei_store_url(payload.appgallery_url, reject_placeholders=True)
            if payload.appgallery_url.strip()
            else None
        )
        if payload.appgallery_url.strip() and cleaned_ag is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="appgallery_url 必须是有效的华为官方 AppGallery 链接",
            )

    cleaned_at: str | None = None
    if payload.apptest_url is not None:
        cleaned_at = (
            normalize_huawei_store_url(payload.apptest_url, reject_placeholders=True)
            if payload.apptest_url.strip()
            else None
        )
        if payload.apptest_url.strip() and cleaned_at is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="apptest_url 必须是有效的华为官方 AppTest 邀测链接",
            )

    now = utcnow()
    if token_repo_id and not app.github_repo_id:
        app.github_repo_id = token_repo_id
    if not app.is_claimed:
        app.is_claimed = True
        app.claimed_at = now
    if payload.appgallery_url is not None:
        app.appgallery_url = cleaned_ag
    if payload.apptest_url is not None:
        app.apptest_url = cleaned_at
    if payload.appgallery_regions is not None:
        app.appgallery_regions_csv = format_region_csv(payload.appgallery_regions)
    if payload.apptest_regions is not None:
        app.apptest_regions_csv = format_region_csv(payload.apptest_regions)
    app.updated_at = now

    record_staff_audit(
        db,
        None,
        action="oidc_claim_sync",
        target_type="app",
        target_id=app.id,
        summary=(
            f"GitHub Actions OIDC ({token_repo}"
            f"{f'#{token_repo_id}' if token_repo_id else ''}) 认证并同步应用「{app.name}」"
            f"{f' tag={obs_tag}' if obs_tag else ''}"
        ),
        actor_name_override=f"github-oidc:{token_repo}",
        actor_role_override="oidc",
    )
    db.commit()

    release_synced = False
    latest_version = app.releases[0].version_name if app.releases else ""
    detail = f"已通过 GitHub Actions OIDC 核验仓库 {token_repo} 归属"
    if obs_tag:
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

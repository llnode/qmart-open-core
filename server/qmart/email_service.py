"""Transactional email dispatch service backed by Cloudflare Email Sending REST API.

Security & reliability invariants:
  - Strict address validation (`is_deliverable_email`): rejects CR/LF, NUL,
    whitespace, commas, semicolons, angle brackets, and multi-`@` addresses to
    prevent SMTP/API header injection and recipient smuggling.
  - Header sanitization (`_sanitize_email_header`): strips CR/LF/NUL characters
    from `subject`, `from_name`, and `to_name` before constructing outbound
    JSON payloads.
  - Path parameter validation (`is_valid_cloudflare_account_id`): validates
    `cloudflare_account_id` against `^[0-9a-fA-F]{32}$` before interpolating
    it into `/accounts/{account_id}/email/sending/send`.
  - Concurrency-safe singleton settings (`get_or_init_email_settings`): uses a
    savepoint (`db.begin_nested()`) + `IntegrityError` retry on creation, and
    supports `create_if_missing=False` so read-only paths and disabled hooks
    never issue unnecessary DB writes.
"""
from __future__ import annotations

import json
import logging
import re
import urllib.error
import urllib.request
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .config import (
    CF_EMAIL_ACCOUNT_ID,
    CF_EMAIL_API_TOKEN,
    CF_EMAIL_FROM_ADDRESS,
    CF_EMAIL_FROM_NAME,
    CF_EMAIL_REPLY_TO,
    CF_EMAIL_SENDING_DOMAIN,
    PUBLIC_BASE_URL,
)
from .claim_email_templates import (
    render_claim_official_confirm_email,
    render_claim_status_email,
)
from .email_templates import (
    detect_email_locale,
    normalize_email_locale,
    render_app_claimed_email,
    render_app_published_email,
)
from .models import AppListing, EmailDeliveryLog, EmailNotificationSettings, User, utcnow
from .serializers import is_developer_owned_app

logger = logging.getLogger(__name__)

CLOUDFLARE_API_BASE = "https://api.cloudflare.com/client/v4"
_CF_ACCOUNT_ID_RE = re.compile(r"^[0-9a-fA-F]{32}$")
_DOMAIN_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")
_HEADER_CTRL_RE = re.compile(r"[\x00-\x1f\x7f\u0085\u2028\u2029]+")


def is_valid_cloudflare_account_id(account_id: str | None) -> bool:
    """Return True iff `account_id` is a valid 32-hex Cloudflare Account ID."""
    return bool(_CF_ACCOUNT_ID_RE.fullmatch((account_id or "").strip()))


def _sanitize_email_header(value: str | None) -> str:
    """Strip CR/LF/NUL characters from email header fields (subject, display names)."""
    if not value:
        return ""
    return _HEADER_CTRL_RE.sub(" ", str(value)).strip()


def mask_secret_token(token: str | None) -> str:
    raw = (token or "").strip()
    if not raw:
        return ""
    if len(raw) <= 10:
        return raw[:2] + "•" * max(4, len(raw) - 4) + raw[-2:]
    return f"{raw[:5]}••••••{raw[-4:]}"


def is_deliverable_email(email: str | None) -> bool:
    """Strictly validate a single deliverable email address against header/recipient injection."""
    if not email or not isinstance(email, str):
        return False
    # Reject ASCII control characters and Unicode line separators anywhere in the raw input.
    if any(ord(ch) < 32 or ord(ch) == 127 or ch in "\u0085\u2028\u2029" for ch in email):
        return False
    e = email.strip().lower()
    if not e or len(e) > 254:
        return False
    # Reject whitespace, multi-recipient delimiters, and RFC 5322 display wrappers.
    if any(ch.isspace() or ch in ",;<>\"'\\" for ch in e):
        return False
    if e.count("@") != 1:
        return False
    local, domain = e.split("@", 1)
    if not local or len(local) > 64 or local.startswith(".") or local.endswith(".") or ".." in local:
        return False
    if not domain or "." not in domain or domain.startswith(".") or domain.endswith(".") or ".." in domain:
        return False
    if domain.endswith(".local") or domain in ("localhost", "example.invalid"):
        return False
    labels = domain.split(".")
    if len(labels[-1]) < 2:
        return False
    if not all(_DOMAIN_LABEL_RE.fullmatch(label) for label in labels):
        return False
    return True


def _default_email_settings() -> EmailNotificationSettings:
    """Build an in-memory singleton settings object populated from environment defaults."""
    return EmailNotificationSettings(
        id=1,
        provider="cloudflare",
        cloudflare_account_id=CF_EMAIL_ACCOUNT_ID,
        cloudflare_api_token=CF_EMAIL_API_TOKEN,
        sending_domain=CF_EMAIL_SENDING_DOMAIN or "example.com",
        from_email=CF_EMAIL_FROM_ADDRESS or "noreply@example.com",
        from_name=CF_EMAIL_FROM_NAME or "Qmart Open Core",
        reply_to_email=CF_EMAIL_REPLY_TO or "noreply@example.com",
        default_locale="auto",
        auto_send_on_publish=False,
        auto_send_on_claim=False,
    )


def get_or_init_email_settings(
    db: Session,
    *,
    create_if_missing: bool = True,
) -> EmailNotificationSettings:
    """Fetch singleton email settings row (id=1).

    When `create_if_missing=False`, returns an unsaved default instance without
    mutating the database (preferred for read-only GETs and no-op hook checks).
    When `create_if_missing=True`, inserts inside a nested savepoint and catches
    `IntegrityError` so concurrent initializers safely converge on the same row.
    """
    row = db.get(EmailNotificationSettings, 1)
    if row is not None:
        return row
    if not create_if_missing:
        return _default_email_settings()
    row = _default_email_settings()
    try:
        with db.begin_nested():
            db.add(row)
            db.flush()
        return row
    except IntegrityError:
        existing = db.get(EmailNotificationSettings, 1)
        if existing is not None:
            return existing
        raise


def _resolve_effective_token(settings: EmailNotificationSettings) -> str:
    return (settings.cloudflare_api_token or "").strip() or CF_EMAIL_API_TOKEN


def _resolve_effective_account_id(settings: EmailNotificationSettings) -> str:
    return (settings.cloudflare_account_id or "").strip() or CF_EMAIL_ACCOUNT_ID


def _cf_request_json(
    method: str,
    path: str,
    api_token: str,
    payload: dict[str, Any] | None = None,
    timeout: int = 15,
) -> tuple[int, dict[str, Any] | None, str]:
    url = f"{CLOUDFLARE_API_BASE}{path}"
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json",
            "User-Agent": "Qmart-EmailService/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            parsed = json.loads(raw) if raw.strip() else {}
            return resp.status, parsed if isinstance(parsed, dict) else None, raw
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw) if raw.strip() else None
        except Exception:
            parsed = None
        return exc.code, parsed if isinstance(parsed, dict) else None, raw
    except Exception as exc:
        return 0, None, str(exc)


def _extract_cf_error(parsed: dict[str, Any] | None, raw: str, status_code: int) -> str:
    if isinstance(parsed, dict):
        errs = parsed.get("errors")
        if isinstance(errs, list) and errs:
            parts = []
            for e in errs[:3]:
                if isinstance(e, dict):
                    code = e.get("code")
                    msg = e.get("message") or ""
                    parts.append(f"[{code}] {msg}" if code is not None else msg)
                else:
                    parts.append(str(e))
            joined = "; ".join(p for p in parts if p)
            if joined:
                return joined
    snippet = (raw or "").strip()[:280]
    return f"HTTP {status_code}: {snippet}" if status_code else (snippet or "Cloudflare API request failed")


def verify_cloudflare_token(api_token: str, existing_account_id: str = "") -> dict[str, Any]:
    token = (api_token or "").strip()
    if not token:
        return {
            "valid": False,
            "status": "missing",
            "discovered_account_id": None,
            "detail": "尚未配置 Cloudflare API Token",
        }
    if _HEADER_CTRL_RE.search(token):
        return {
            "valid": False,
            "status": "invalid",
            "discovered_account_id": None,
            "detail": "Cloudflare API Token 包含非法控制字符",
        }
    clean_existing_aid = (existing_account_id or "").strip()
    if clean_existing_aid and not is_valid_cloudflare_account_id(clean_existing_aid):
        return {
            "valid": False,
            "status": "invalid",
            "discovered_account_id": None,
            "detail": "Cloudflare Account ID 格式无效（需为 32 位十六进制字符）",
        }
    st, parsed, raw = _cf_request_json("GET", "/user/tokens/verify", token)
    if st != 200 or not parsed or not parsed.get("success"):
        return {
            "valid": False,
            "status": "invalid",
            "discovered_account_id": None,
            "detail": _extract_cf_error(parsed, raw, st),
        }
    result = parsed.get("result") if isinstance(parsed.get("result"), dict) else {}
    token_status = str(result.get("status") or "active")

    discovered: str | None = None
    if not clean_existing_aid:
        st2, p2, _ = _cf_request_json("GET", "/accounts?per_page=10", token)
        if st2 == 200 and isinstance(p2, dict) and p2.get("success"):
            accts = p2.get("result") or []
            if isinstance(accts, list) and len(accts) == 1 and isinstance(accts[0], dict):
                cand = str(accts[0].get("id") or "").strip()
                if is_valid_cloudflare_account_id(cand):
                    discovered = cand

    detail = (
        f"令牌状态正常 ({token_status})，已自动识别 Account ID"
        if discovered
        else f"令牌状态正常 ({token_status})"
    )
    if not clean_existing_aid and not discovered:
        detail += "；该令牌仅授予发信权限，请手动填写 Cloudflare Account ID 后即可发送邮件"

    return {
        "valid": True,
        "status": token_status,
        "discovered_account_id": discovered,
        "detail": detail,
    }


def send_cloudflare_email(
    *,
    api_token: str,
    account_id: str,
    from_email: str,
    from_name: str,
    to_email: str,
    to_name: str = "",
    reply_to_email: str = "",
    subject: str,
    html: str,
    text: str,
) -> tuple[bool, str | None, str | None]:
    """Send a transactional email via Cloudflare Email Sending REST API.

    Security invariants:
      - Rejects CR/LF/NUL in API token and strips them from `subject`, `from_name`, `to_name`.
      - Validates `account_id` against `^[0-9a-fA-F]{32}$` prior to URL path interpolation.
      - Validates sender, recipient, and reply-to addresses with `is_deliverable_email()`.
    """
    clean_token = (api_token or "").strip()
    clean_account = (account_id or "").strip()
    if not clean_token:
        return False, None, "未配置 Cloudflare API Token"
    if _HEADER_CTRL_RE.search(clean_token):
        return False, None, "Cloudflare API Token 包含非法控制字符"
    if not clean_account:
        # Attempt single-account discovery once if token has Account:Read permission
        st_a, p_a, _ = _cf_request_json("GET", "/accounts?per_page=5", clean_token)
        if st_a == 200 and isinstance(p_a, dict) and p_a.get("success"):
            accts = p_a.get("result") or []
            if isinstance(accts, list) and len(accts) == 1 and isinstance(accts[0], dict):
                clean_account = str(accts[0].get("id") or "").strip()
    if not clean_account:
        return False, None, "未配置 Cloudflare Account ID（POST /accounts/{account_id}/email/sending/send 必填）"
    if not is_valid_cloudflare_account_id(clean_account):
        return False, None, "Cloudflare Account ID 格式无效（需为 32 位十六进制字符）"

    sender_addr = (from_email or CF_EMAIL_FROM_ADDRESS or "noreply@example.com").strip()
    sender_name = _sanitize_email_header(from_name or CF_EMAIL_FROM_NAME or "Qmart Open Core")
    recipient_addr = (to_email or "").strip()
    recipient_name = _sanitize_email_header(to_name)
    clean_subject = _sanitize_email_header(subject)

    if not is_deliverable_email(sender_addr):
        return False, None, "发件人邮箱格式无效"
    if not is_deliverable_email(recipient_addr):
        return False, None, "收件人邮箱格式无效"

    body: dict[str, Any] = {
        "from": {"address": sender_addr, "name": sender_name} if sender_name else sender_addr,
        "to": [{"address": recipient_addr, "name": recipient_name}] if recipient_name else [recipient_addr],
        "subject": clean_subject,
        "html": html,
        "text": text,
    }
    clean_reply_to = (reply_to_email or "").strip()
    if clean_reply_to:
        if not is_deliverable_email(clean_reply_to):
            return False, None, "回复邮箱格式无效"
        body["reply_to"] = {"address": clean_reply_to, "name": sender_name} if sender_name else clean_reply_to

    st, parsed, raw = _cf_request_json(
        "POST",
        f"/accounts/{clean_account}/email/sending/send",
        clean_token,
        payload=body,
        timeout=20,
    )
    if 200 <= st < 300 and isinstance(parsed, dict) and parsed.get("success", True):
        res = parsed.get("result")
        msg_id: str | None = None
        if isinstance(res, dict):
            msg_id = str(res.get("message_id") or res.get("id") or "").strip() or None
        return True, msg_id, None

    return False, None, _extract_cf_error(parsed, raw, st)


def maybe_send_app_published_email(
    db: Session,
    app: AppListing,
    *,
    force_resend: bool = False,
) -> EmailDeliveryLog | None:
    """Send congratulatory email when a developer-owned app is published (non-blocking, idempotent)."""
    if not is_developer_owned_app(app):
        return None
    dev = app.developer
    if dev is None or not is_deliverable_email(dev.email):
        return None

    settings = get_or_init_email_settings(db, create_if_missing=False)
    if not settings.auto_send_on_publish and not force_resend:
        return None

    if not force_resend:
        already_sent = db.scalar(
            select(EmailDeliveryLog.id)
            .where(
                EmailDeliveryLog.app_id == app.id,
                EmailDeliveryLog.template_key == "app_published",
                EmailDeliveryLog.status == "sent",
            )
            .limit(1)
        )
        if already_sent is not None:
            return None

    locale = detect_email_locale(
        preferred_locale=getattr(dev, "preferred_locale", None),
        default_locale=settings.default_locale or "auto",
        app_name=app.name,
        app_subtitle=app.subtitle or "",
        app_description=app.description or "",
        developer_name=dev.display_name or dev.username or "",
    )
    latest_version = app.releases[0].version_name if app.releases else None
    fallback_addr = CF_EMAIL_FROM_ADDRESS or "noreply@example.com"
    support_email = settings.reply_to_email or settings.from_email or fallback_addr
    rendered = render_app_published_email(
        locale=locale,
        developer_name=dev.display_name or dev.username or "Developer",
        app_name=app.name,
        app_slug=app.slug,
        bundle_name=app.bundle_name,
        category=app.category,
        version_name=latest_version,
        is_featured=bool(app.is_featured),
        app_subtitle=app.subtitle,
        hero_cover_url=app.hero_cover_url,
        icon_url=app.icon_url,
        theme_color=app.theme_color,
        public_base_url=PUBLIC_BASE_URL,
        support_email=support_email,
    )

    api_token = _resolve_effective_token(settings)
    account_id = _resolve_effective_account_id(settings)

    if not api_token or not account_id:
        reason = (
            "未配置 Cloudflare API Token"
            if not api_token
            else "尚未填写 Cloudflare Account ID，请前往管理后台「邮件通知设置」填写后启用发送"
        )
        log = EmailDeliveryLog(
            app_id=app.id,
            app_name=app.name,
            recipient_user_id=dev.id,
            recipient_email=dev.email,
            template_key="app_published",
            locale=rendered.locale,
            subject=rendered.subject,
            status="skipped",
            error_detail=reason,
            created_at=utcnow(),
        )
        db.add(log)
        return log

    try:
        ok, msg_id, err = send_cloudflare_email(
            api_token=api_token,
            account_id=account_id,
            from_email=settings.from_email or fallback_addr,
            from_name=settings.from_name or CF_EMAIL_FROM_NAME or "Qmart Open Core",
            to_email=dev.email,
            to_name=dev.display_name or dev.username or "",
            reply_to_email=support_email,
            subject=rendered.subject,
            html=rendered.html,
            text=rendered.text,
        )
    except Exception as exc:
        logger.warning("Failed sending app_published email for app %s: %s", app.id, exc)
        ok, msg_id, err = False, None, str(exc)

    log = EmailDeliveryLog(
        app_id=app.id,
        app_name=app.name,
        recipient_user_id=dev.id,
        recipient_email=dev.email,
        template_key="app_published",
        locale=rendered.locale,
        subject=rendered.subject,
        status="sent" if ok else "failed",
        provider_message_id=msg_id,
        error_detail=err,
        created_at=utcnow(),
    )
    db.add(log)
    return log


def maybe_send_app_claimed_email(
    db: Session,
    app: AppListing,
    *,
    recipient: User | None,
    claim_method: str = "github_file",
    review_note: str | None = None,
    force_resend: bool = False,
) -> EmailDeliveryLog | None:
    """Send ownership handover email after a developer successfully claims an app (non-blocking, idempotent)."""
    if recipient is None or not is_deliverable_email(recipient.email):
        return None

    settings = get_or_init_email_settings(db, create_if_missing=False)
    if not settings.auto_send_on_claim and not force_resend:
        return None

    if not force_resend:
        already_sent = db.scalar(
            select(EmailDeliveryLog.id)
            .where(
                EmailDeliveryLog.app_id == app.id,
                EmailDeliveryLog.recipient_user_id == recipient.id,
                EmailDeliveryLog.template_key == "app_claimed",
                EmailDeliveryLog.status == "sent",
            )
            .limit(1)
        )
        if already_sent is not None:
            return None

    locale = detect_email_locale(
        preferred_locale=getattr(recipient, "preferred_locale", None),
        default_locale=settings.default_locale or "auto",
        app_name=app.name,
        app_subtitle=app.subtitle or "",
        app_description=app.description or "",
        developer_name=recipient.display_name or recipient.username or "",
    )
    latest_version = app.releases[0].version_name if app.releases else None
    fallback_addr = CF_EMAIL_FROM_ADDRESS or "noreply@example.com"
    support_email = settings.reply_to_email or settings.from_email or fallback_addr
    rendered = render_app_claimed_email(
        locale=locale,
        developer_name=recipient.display_name or recipient.username or "Developer",
        app_name=app.name,
        app_slug=app.slug,
        bundle_name=app.bundle_name,
        category=app.category,
        version_name=latest_version,
        claim_method=claim_method,
        review_note=review_note,
        app_subtitle=app.subtitle,
        hero_cover_url=app.hero_cover_url,
        icon_url=app.icon_url,
        theme_color=app.theme_color,
        public_base_url=PUBLIC_BASE_URL,
        support_email=support_email,
    )

    api_token = _resolve_effective_token(settings)
    account_id = _resolve_effective_account_id(settings)

    if not api_token or not account_id:
        reason = (
            "未配置 Cloudflare API Token"
            if not api_token
            else "尚未填写 Cloudflare Account ID，请前往管理后台「邮件通知设置」填写后启用发送"
        )
        log = EmailDeliveryLog(
            app_id=app.id,
            app_name=app.name,
            recipient_user_id=recipient.id,
            recipient_email=recipient.email,
            template_key="app_claimed",
            locale=rendered.locale,
            subject=rendered.subject,
            status="skipped",
            error_detail=reason,
            created_at=utcnow(),
        )
        db.add(log)
        return log

    try:
        ok, msg_id, err = send_cloudflare_email(
            api_token=api_token,
            account_id=account_id,
            from_email=settings.from_email or fallback_addr,
            from_name=settings.from_name or CF_EMAIL_FROM_NAME or "Qmart Open Core",
            to_email=recipient.email,
            to_name=recipient.display_name or recipient.username or "",
            reply_to_email=support_email,
            subject=rendered.subject,
            html=rendered.html,
            text=rendered.text,
        )
    except Exception as exc:
        logger.warning("Failed sending app_claimed email for app %s: %s", app.id, exc)
        ok, msg_id, err = False, None, str(exc)

    log = EmailDeliveryLog(
        app_id=app.id,
        app_name=app.name,
        recipient_user_id=recipient.id,
        recipient_email=recipient.email,
        template_key="app_claimed",
        locale=rendered.locale,
        subject=rendered.subject,
        status="sent" if ok else "failed",
        provider_message_id=msg_id,
        error_detail=err,
        created_at=utcnow(),
    )
    db.add(log)
    return log


def send_claim_official_confirmation_email(
    db: Session,
    *,
    app: AppListing,
    claimant: User | None,
    official_email: str,
    source_note: str,
    challenge_token: str,
    confirm_url: str,
    staff_note: str = "",
) -> tuple[EmailDeliveryLog, bool, str]:
    """Explicitly send an out-of-band official developer email confirmation link (always attempted when staff triggers)."""
    settings = get_or_init_email_settings(db, create_if_missing=False)
    locale = detect_email_locale(
        preferred_locale=getattr(claimant, "preferred_locale", None),
        default_locale=settings.default_locale or "auto",
        app_name=app.name,
        app_subtitle=app.subtitle or "",
        app_description=app.description or "",
        developer_name=(claimant.display_name or claimant.username) if claimant else "",
    )
    fallback_addr = CF_EMAIL_FROM_ADDRESS or "noreply@example.com"
    support_email = settings.reply_to_email or settings.from_email or fallback_addr
    rendered = render_claim_official_confirm_email(
        locale=locale,
        app_name=app.name,
        bundle_name=app.bundle_name,
        github_repo=app.github_repo,
        claimant_name=(claimant.display_name or claimant.username) if claimant else "Developer",
        claimant_email=claimant.email if claimant else "",
        challenge_token=challenge_token,
        source_note=source_note,
        staff_note=staff_note,
        confirm_url=confirm_url,
        public_base_url=PUBLIC_BASE_URL,
        support_email=support_email,
    )

    api_token = _resolve_effective_token(settings)
    account_id = _resolve_effective_account_id(settings)
    if not api_token or not account_id:
        reason = (
            "未配置 Cloudflare API Token，已生成确认链接但未实际发出邮件"
            if not api_token
            else "未配置 Cloudflare Account ID，已生成确认链接但未实际发出邮件"
        )
        log = EmailDeliveryLog(
            app_id=app.id,
            app_name=app.name,
            recipient_user_id=None,
            recipient_email=official_email,
            template_key="claim_official_confirm",
            locale=rendered.locale,
            subject=rendered.subject,
            status="skipped",
            error_detail=reason,
            created_at=utcnow(),
        )
        db.add(log)
        return log, False, reason

    try:
        ok, msg_id, err = send_cloudflare_email(
            api_token=api_token,
            account_id=account_id,
            from_email=settings.from_email or fallback_addr,
            from_name=settings.from_name or CF_EMAIL_FROM_NAME or "Qmart Open Core",
            to_email=official_email,
            to_name=app.name,
            reply_to_email=support_email,
            subject=rendered.subject,
            html=rendered.html,
            text=rendered.text,
        )
    except Exception as exc:
        logger.warning("Failed sending claim_official_confirm email for app %s: %s", app.id, exc)
        ok, msg_id, err = False, None, str(exc)

    log = EmailDeliveryLog(
        app_id=app.id,
        app_name=app.name,
        recipient_user_id=None,
        recipient_email=official_email,
        template_key="claim_official_confirm",
        locale=rendered.locale,
        subject=rendered.subject,
        status="sent" if ok else "failed",
        provider_message_id=msg_id,
        error_detail=err,
        created_at=utcnow(),
    )
    db.add(log)
    detail = "官方确认邮件已发送" if ok else (err or "邮件发送失败")
    return log, ok, detail


def maybe_send_claim_update_email(
    db: Session,
    app: AppListing,
    *,
    recipient: User | None,
    event: str,  # needs_more_info | rejected | revoked
    claim_method: str,
    review_note: str,
) -> EmailDeliveryLog | None:
    """Send non-blocking status update email to claimant on needs_more_info / rejected / revoked."""
    if recipient is None or not is_deliverable_email(recipient.email):
        return None
    settings = get_or_init_email_settings(db, create_if_missing=False)
    if not settings.auto_send_on_claim:
        return None

    locale = detect_email_locale(
        preferred_locale=getattr(recipient, "preferred_locale", None),
        default_locale=settings.default_locale or "auto",
        app_name=app.name,
        app_subtitle=app.subtitle or "",
        app_description=app.description or "",
        developer_name=recipient.display_name or recipient.username or "",
    )
    fallback_addr = CF_EMAIL_FROM_ADDRESS or "noreply@example.com"
    support_email = settings.reply_to_email or settings.from_email or fallback_addr
    rendered = render_claim_status_email(
        locale=locale,
        event=event,
        claimant_name=recipient.display_name or recipient.username or "Developer",
        app_name=app.name,
        app_slug=app.slug,
        bundle_name=app.bundle_name,
        method=claim_method,
        review_note=review_note,
        public_base_url=PUBLIC_BASE_URL,
        support_email=support_email,
    )
    template_key = f"claim_{event}"
    api_token = _resolve_effective_token(settings)
    account_id = _resolve_effective_account_id(settings)
    if not api_token or not account_id:
        reason = "未配置 Cloudflare API Token 或 Account ID"
        log = EmailDeliveryLog(
            app_id=app.id,
            app_name=app.name,
            recipient_user_id=recipient.id,
            recipient_email=recipient.email,
            template_key=template_key,
            locale=rendered.locale,
            subject=rendered.subject,
            status="skipped",
            error_detail=reason,
            created_at=utcnow(),
        )
        db.add(log)
        return log

    try:
        ok, msg_id, err = send_cloudflare_email(
            api_token=api_token,
            account_id=account_id,
            from_email=settings.from_email or fallback_addr,
            from_name=settings.from_name or CF_EMAIL_FROM_NAME or "Qmart Open Core",
            to_email=recipient.email,
            to_name=recipient.display_name or recipient.username or "",
            reply_to_email=support_email,
            subject=rendered.subject,
            html=rendered.html,
            text=rendered.text,
        )
    except Exception as exc:
        logger.warning("Failed sending %s email for app %s: %s", template_key, app.id, exc)
        ok, msg_id, err = False, None, str(exc)

    log = EmailDeliveryLog(
        app_id=app.id,
        app_name=app.name,
        recipient_user_id=recipient.id,
        recipient_email=recipient.email,
        template_key=template_key,
        locale=rendered.locale,
        subject=rendered.subject,
        status="sent" if ok else "failed",
        provider_message_id=msg_id,
        error_detail=err,
        created_at=utcnow(),
    )
    db.add(log)
    return log


def list_recent_email_logs(db: Session, limit: int = 30) -> list[EmailDeliveryLog]:
    return list(
        db.scalars(
            select(EmailDeliveryLog)
            .order_by(desc(EmailDeliveryLog.created_at), desc(EmailDeliveryLog.id))
            .limit(limit)
        ).all()
    )

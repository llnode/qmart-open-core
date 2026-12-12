"""Optional Qly Google Identity OAuth relay client for Qmart Open Core.

Protocol summary (compatible with `Qly/services/google-identity/server.mjs`):
  - `POST /v1/login/start { claimChallenge }` -> `201 { transactionId, authorizationUrl, expiresAt }`
    (requests ONLY `openid email profile`, no mailbox/Gmail scope)
  - `POST /v1/login/poll { transactionId, claimSecret }` -> `202` pending | `200 { status:'complete', sessionToken, identity }`
  - `DELETE /v1/session` (best-effort revocation of temporary relay session once Qmart issues its JWT)

Security invariants:
  - PKCE-style `claim_secret` transaction JSON files are stored under
    `config.STATE_DIR / "google_auth"` (strictly OUTSIDE `config.STORAGE_DIR`,
    which is publicly mounted at `/media`) with `0700` dir / `0600` file modes.
  - Multi-worker uvicorn deployments share transaction files safely via atomic
    `os.replace()` writes and periodic expired-file sweeps.
  - When `QMART_QLY_IDENTITY_URL` is unset (the Open Core default), login
    endpoints fail cleanly with HTTP 503 instead of contacting any private relay.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx
from fastapi import HTTPException, status

from . import config


class QlyIdentityError(RuntimeError):
    """Raised when the configured Google Identity relay returns an error."""


@dataclass
class PendingGoogleLogin:
    transaction_id: str
    claim_secret: str
    expires_at_ms: int


# Keep module-level references patchable in tests while dynamically tracking `config.*`.
_INITIAL_STATE_DIR = config.STATE_DIR
STATE_DIR: Path = config.STATE_DIR
QLY_IDENTITY_URL: str | None = None

_lock = threading.Lock()
_pending: dict[str, PendingGoogleLogin] = {}
_SAFE_TX_RE = re.compile(r"^[A-Za-z0-9._-]{8,160}$")
_SWEEP_INTERVAL_SEC = 60.0
_LAST_SWEEP_MONO: float = 0.0


def _get_identity_url() -> str:
    """Resolve the active OAuth relay URL or raise HTTP 503 if unconfigured."""
    raw = QLY_IDENTITY_URL if QLY_IDENTITY_URL is not None else config.QLY_IDENTITY_URL
    url = (raw or "").strip().rstrip("/")
    if not url:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth identity relay is not configured (QMART_QLY_IDENTITY_URL)",
        )
    return url


def _state_dir() -> Path:
    """Return private state directory for OAuth transactions, strictly outside /media."""
    base = STATE_DIR if STATE_DIR != _INITIAL_STATE_DIR else config.STATE_DIR
    d = Path(base).resolve() / "google_auth"
    d.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(d, 0o700)
    except OSError:
        pass
    return d


def _tx_path(transaction_id: str) -> Path | None:
    if not _SAFE_TX_RE.match(transaction_id):
        return None
    return _state_dir() / f"{transaction_id}.json"


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _persist_tx(tx: PendingGoogleLogin) -> None:
    path = _tx_path(tx.transaction_id)
    if path is None:
        return
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    payload = json.dumps(
        {
            "transaction_id": tx.transaction_id,
            "claim_secret": tx.claim_secret,
            "expires_at_ms": tx.expires_at_ms,
        }
    )
    tmp.write_text(payload, encoding="utf-8")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    os.replace(tmp, path)


def _load_tx(transaction_id: str) -> PendingGoogleLogin | None:
    now_ms = int(time.time() * 1000)
    tx = _pending.get(transaction_id)
    if tx is not None:
        if tx.expires_at_ms <= now_ms:
            _delete_tx(transaction_id)
            return None
        return tx
    path = _tx_path(transaction_id)
    if path is None or not path.exists():
        return None
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        loaded = PendingGoogleLogin(
            transaction_id=str(raw["transaction_id"]),
            claim_secret=str(raw["claim_secret"]),
            expires_at_ms=int(raw["expires_at_ms"]),
        )
    except Exception:
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass
        return None
    if loaded.expires_at_ms <= now_ms:
        _delete_tx(transaction_id)
        return None
    _pending[transaction_id] = loaded
    return loaded


def _delete_tx(transaction_id: str) -> None:
    _pending.pop(transaction_id, None)
    path = _tx_path(transaction_id)
    if path is not None:
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass


def _sweep_expired(*, force: bool = False) -> None:
    """Sweep expired OAuth transaction files at most once every 60 seconds (caller holds `_lock`)."""
    global _LAST_SWEEP_MONO
    now_mono = time.monotonic()
    if not force and _LAST_SWEEP_MONO > 0.0 and (now_mono - _LAST_SWEEP_MONO) < _SWEEP_INTERVAL_SEC:
        return
    _LAST_SWEEP_MONO = now_mono

    now_ms = int(time.time() * 1000)
    expired = [k for k, v in _pending.items() if v.expires_at_ms <= now_ms]
    for k in expired:
        _delete_tx(k)
    try:
        for fp in _state_dir().glob("*.json"):
            try:
                raw = json.loads(fp.read_text(encoding="utf-8"))
                if int(raw.get("expires_at_ms", 0)) <= now_ms:
                    fp.unlink(missing_ok=True)
            except Exception:
                # Ignore partially written or unreadable entries from concurrent workers.
                pass
    except OSError:
        pass


def _parse_bool_claim(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() == "true"
    return False


def start_qly_google_login(*, timeout: float = 12.0) -> dict[str, Any]:
    identity_url = _get_identity_url()
    raw_secret = os.urandom(32)
    claim_secret = _b64url(raw_secret)
    # Relay verifies: constant_time_eq(tx.challenge, base64url(sha256(base64url_decode(claimSecret))))
    claim_challenge = _b64url(hashlib.sha256(raw_secret).digest())

    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(
                f"{identity_url}/v1/login/start",
                json={"claimChallenge": claim_challenge},
                headers={"Accept": "application/json", "Content-Type": "application/json"},
            )
    except httpx.HTTPError as exc:
        raise QlyIdentityError(f"无法连接 Google 登录中继服务 ({identity_url}): {exc}") from exc

    if resp.status_code not in (200, 201):
        raise QlyIdentityError(f"Google 登录初始化失败 ({resp.status_code}): {resp.text[:200]}")

    try:
        data = resp.json()
        if not isinstance(data, dict):
            raise ValueError("Expected JSON object from Google identity relay")
        tx_id = str(data.get("transactionId") or "").strip()
        auth_url = str(data.get("authorizationUrl") or "").strip()
        raw_exp = data.get("expiresAt")
        if isinstance(raw_exp, bool):
            raise TypeError("expiresAt must be numeric")
        expires_at = int(raw_exp) if raw_exp is not None else (int(time.time() * 1000) + 600_000)
    except (json.JSONDecodeError, ValueError, TypeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Google 登录中继服务返回了无效的 JSON 响应: {exc}",
        ) from exc

    if not tx_id or not _SAFE_TX_RE.match(tx_id) or not auth_url:
        raise QlyIdentityError("Google 登录中继服务返回了无效的会话标识或授权链接")

    tx = PendingGoogleLogin(
        transaction_id=tx_id,
        claim_secret=claim_secret,
        expires_at_ms=expires_at,
    )
    with _lock:
        _sweep_expired()
        _pending[tx_id] = tx
        _persist_tx(tx)

    return {
        "transaction_id": tx_id,
        "authorization_url": auth_url,
        "expires_at": expires_at,
    }


def poll_qly_google_login(transaction_id: str, *, timeout: float = 12.0) -> dict[str, Any]:
    identity_url = _get_identity_url()
    clean_tx_id = (transaction_id or "").strip()
    if not _SAFE_TX_RE.match(clean_tx_id):
        raise QlyIdentityError("无效的 Google 登录会话标识，请重新点击 Google 登录")

    with _lock:
        _sweep_expired()
        tx = _load_tx(clean_tx_id)

    if tx is None:
        raise QlyIdentityError("登录会话已过期或不存在，请重新点击 Google 登录")

    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(
                f"{identity_url}/v1/login/poll",
                json={"transactionId": tx.transaction_id, "claimSecret": tx.claim_secret},
                headers={"Accept": "application/json", "Content-Type": "application/json"},
            )
            if resp.status_code == 202:
                return {"status": "pending"}
            if resp.status_code >= 500:
                # Transient upstream error — keep transaction alive so subsequent poll succeeds.
                return {"status": "pending"}
            if resp.status_code != 200:
                with _lock:
                    _delete_tx(clean_tx_id)
                raise QlyIdentityError(f"Google 授权未完成或已取消 ({resp.status_code})")

            try:
                payload = resp.json()
                if not isinstance(payload, dict):
                    raise ValueError("Expected JSON object from Google identity relay")
            except (json.JSONDecodeError, ValueError, TypeError) as exc:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"Google 登录中继服务返回了无效的 JSON 响应: {exc}",
                ) from exc

            if str(payload.get("status") or "").lower() == "pending":
                return {"status": "pending"}

            qly_session_token = payload.get("sessionToken")
            identity = payload.get("identity") if isinstance(payload.get("identity"), dict) else {}

            # Best-effort revoke temporary relay session after extracting verified identity.
            if qly_session_token:
                try:
                    client.delete(
                        f"{identity_url}/v1/session",
                        headers={"Authorization": f"Bearer {qly_session_token}"},
                        timeout=5.0,
                    )
                except Exception:
                    pass
    except httpx.HTTPError as exc:
        # Keep tx alive on transient network timeout so subsequent polls recover.
        raise QlyIdentityError(f"轮询 Google 登录状态失败: {exc}") from exc

    with _lock:
        _delete_tx(clean_tx_id)

    # Preserve upstream email verification claim (defaults to False unless explicitly True).
    raw_verified = identity.get("emailVerified", identity.get("email_verified", False))
    return {
        "status": "complete",
        "identity": {
            "subject": str(identity.get("subject") or ""),
            "email": str(identity.get("email") or "").strip().lower(),
            "name": str(identity.get("name") or "").strip(),
            "picture": str(identity.get("picture") or "").strip() or None,
            "email_verified": _parse_bool_claim(raw_verified),
        },
    }

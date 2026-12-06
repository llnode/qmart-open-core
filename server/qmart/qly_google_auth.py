"""Qly Google Identity (`https://account.qabc.net`) OAuth relay client.

Matches `Qly/services/google-identity/server.mjs`:
- POST /v1/login/start { claimChallenge } -> 201 { transactionId, authorizationUrl, expiresAt }
  (omitting connectMailbox requests ONLY `openid email profile`, no Gmail scope)
- POST /v1/login/poll { transactionId, claimSecret } -> 202 pending | 200 { status:'complete', sessionToken, identity }
- DELETE /v1/session (revokes temporary Qly session once Qmart issues its own JWT)

Transactions are persisted on shared disk under `STORAGE_DIR/_google_auth` so
multi-worker uvicorn deployments (e.g. `--workers 2`) share Google login state seamlessly.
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

from .config import QLY_IDENTITY_URL, STORAGE_DIR


class QlyIdentityError(RuntimeError):
    """Raised when Qly Google Identity relay fails."""


@dataclass
class PendingGoogleLogin:
    transaction_id: str
    claim_secret: str
    expires_at_ms: int


_lock = threading.Lock()
_pending: dict[str, PendingGoogleLogin] = {}
_SAFE_TX_RE = re.compile(r"^[A-Za-z0-9._-]{8,160}$")


def _state_dir() -> Path:
    d = STORAGE_DIR / "_google_auth"
    d.mkdir(parents=True, exist_ok=True)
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


def _sweep_expired() -> None:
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
                # Ignore partially written or unreadable entries from concurrent workers
                pass
    except OSError:
        pass


def start_qly_google_login(*, timeout: float = 12.0) -> dict[str, Any]:
    raw_secret = os.urandom(32)
    claim_secret = _b64url(raw_secret)
    # Qly checks: same(tx.challenge, sha256(Buffer.from(claimSecret, 'base64url')).toString('base64url'))
    claim_challenge = _b64url(hashlib.sha256(raw_secret).digest())

    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(
                f"{QLY_IDENTITY_URL}/v1/login/start",
                json={"claimChallenge": claim_challenge},
                headers={"Accept": "application/json", "Content-Type": "application/json"},
            )
    except httpx.HTTPError as exc:
        raise QlyIdentityError(f"无法连接 Qly Google 登录服务 ({QLY_IDENTITY_URL}): {exc}") from exc

    if resp.status_code not in (200, 201):
        raise QlyIdentityError(f"Qly Google 登录初始化失败 ({resp.status_code}): {resp.text[:200]}")

    data = resp.json()
    tx_id = str(data.get("transactionId") or "")
    auth_url = str(data.get("authorizationUrl") or "")
    expires_at = int(data.get("expiresAt") or (int(time.time() * 1000) + 600_000))
    if not tx_id or not auth_url:
        raise QlyIdentityError("Qly Google 登录服务返回了无效的授权链接")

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
    with _lock:
        _sweep_expired()
        tx = _load_tx(transaction_id)

    if tx is None:
        raise QlyIdentityError("登录会话已过期或不存在，请重新点击 Google 登录")

    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(
                f"{QLY_IDENTITY_URL}/v1/login/poll",
                json={"transactionId": tx.transaction_id, "claimSecret": tx.claim_secret},
                headers={"Accept": "application/json", "Content-Type": "application/json"},
            )
            if resp.status_code == 202:
                return {"status": "pending"}
            if resp.status_code >= 500:
                # Transient upstream error — keep tx alive so next poll succeeds
                return {"status": "pending"}
            if resp.status_code != 200:
                with _lock:
                    _delete_tx(transaction_id)
                raise QlyIdentityError(f"Google 授权未完成或已取消 ({resp.status_code})")

            payload = resp.json()
            if str(payload.get("status") or "").lower() == "pending":
                return {"status": "pending"}

            qly_session_token = payload.get("sessionToken")
            identity = payload.get("identity") or {}

            # Best-effort revoke temporary Qly session after reading identity
            if qly_session_token:
                try:
                    client.delete(
                        f"{QLY_IDENTITY_URL}/v1/session",
                        headers={"Authorization": f"Bearer {qly_session_token}"},
                        timeout=5.0,
                    )
                except Exception:
                    pass
    except httpx.HTTPError as exc:
        # Keep tx alive on transient network timeout so subsequent polls recover
        raise QlyIdentityError(f"轮询 Qly Google 登录状态失败: {exc}") from exc

    with _lock:
        _delete_tx(transaction_id)

    return {
        "status": "complete",
        "identity": {
            "subject": str(identity.get("subject") or ""),
            "email": str(identity.get("email") or "").strip().lower(),
            "name": str(identity.get("name") or "").strip(),
            "picture": str(identity.get("picture") or "").strip() or None,
        },
    }

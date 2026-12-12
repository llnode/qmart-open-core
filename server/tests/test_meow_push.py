from __future__ import annotations

import re
from datetime import timedelta
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from qmart import database
from qmart.models import AppListing, PushSubscription, utcnow
from qmart.push_service import notify_subscribers_of_app_update, send_meow_payload
from tests.test_api import client as api_client  # noqa: F401


def _login_admin(client: TestClient) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "admin@qmart.test", "password": "AdminPass123!"},
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_meow_nickname_validation_and_challenge_confirm_lifecycle(api_client: TestClient):
    cid = "hmos-meow-client-01"

    # 1. Invalid nicknames rejected locally with 400 (never sent upstream)
    with patch("qmart.routers.push.send_meow_payload") as mock_send:
        for bad in ("bad/nick", "has space", "../traverse", "nick?x=1"):
            r = api_client.post("/api/v1/push/meow/challenge", json={"client_id": cid, "nickname": bad})
            assert r.status_code == 400, f"Expected 400 for {bad!r}, got {r.status_code}"
        mock_send.assert_not_called()

    # 2. Unverified direct subscribe with channel=meow is rejected
    unverified = api_client.post(
        "/api/v1/push/subscribe",
        json={"client_id": cid, "channel": "meow", "meow_nickname": "steve_meow", "enabled": True},
    )
    assert unverified.status_code == 400

    # 3. Send challenge captures 6-digit verification code
    sent_messages: list[dict[str, object]] = []

    def fake_send(nickname: str, *, title: str, msg: str, url=None, category="Qmart", img_url=None):
        sent_messages.append({"nickname": nickname, "title": title, "msg": msg, "url": url, "category": category})
        return True, ""

    with patch("qmart.routers.push.send_meow_payload", side_effect=fake_send):
        ch = api_client.post(
            "/api/v1/push/meow/challenge",
            json={"client_id": cid, "nickname": "steve_meow", "device_name": "Mate 70 Pro"},
        )
        assert ch.status_code == 200, ch.text
        body = ch.json()
        assert body["ok"] is True
        assert body["nickname"] == "steve_meow"
        assert len(sent_messages) == 1
        code_match = re.search(r"(\d{6})", str(sent_messages[0]["msg"]))
        assert code_match is not None
        code = code_match.group(1)

        # 4. Immediate resend hits cooldown (429)
        ch_again = api_client.post(
            "/api/v1/push/meow/challenge",
            json={"client_id": cid, "nickname": "steve_meow"},
        )
        assert ch_again.status_code == 429

    # 5. Wrong code fails with 400
    bad_confirm = api_client.post(
        "/api/v1/push/meow/confirm",
        json={"client_id": cid, "code": "000000" if code != "000000" else "999999"},
    )
    assert bad_confirm.status_code == 400

    # 6. Correct code activates MeoW push & returns verified status
    ok_confirm = api_client.post(
        "/api/v1/push/meow/confirm",
        json={
            "client_id": cid,
            "code": code,
            "device_name": "Mate 70 Pro",
            "enabled": True,
            "installed": [{"bundle_name": "com.example.qly", "version_code": 100, "version_name": "1.0.0"}],
        },
    )
    assert ok_confirm.status_code == 200, ok_confirm.text
    st = ok_confirm.json()
    assert st["configured"] is True
    assert st["channel"] == "meow"
    assert st["meow_nickname"] == "steve_meow"
    assert st["meow_verified"] is True
    assert st["enabled"] is True
    assert st["watched_count"] == 1
    assert st["endpoint_host"] == "api.chuckfang.com"

    # 7. GET /api/v1/push/status reflects verified MeoW state
    got = api_client.get(f"/api/v1/push/status?client_id={cid}")
    assert got.status_code == 200
    assert got.json()["channel"] == "meow"
    assert got.json()["meow_nickname"] == "steve_meow"

    # 8. Test push dispatches via MeoW with qmart-opencore:// deep link
    with patch("qmart.routers.push.send_meow_payload", side_effect=fake_send):
        tst = api_client.post("/api/v1/push/test", json={"client_id": cid})
        assert tst.status_code == 200, tst.text
        assert tst.json()["ok"] is True
        assert tst.json()["channel"] == "meow"
        assert sent_messages[-1]["nickname"] == "steve_meow"
        assert str(sent_messages[-1]["url"]).startswith("qmart-opencore://")

    # 9. Pause & resume verified MeoW via /subscribe without re-verification
    paused = api_client.post(
        "/api/v1/push/subscribe",
        json={"client_id": cid, "channel": "meow", "enabled": False},
    )
    assert paused.status_code == 201, paused.text
    assert paused.json()["enabled"] is False
    assert paused.json()["channel"] == "meow"

    resumed = api_client.post(
        "/api/v1/push/subscribe",
        json={"client_id": cid, "channel": "meow", "enabled": True},
    )
    assert resumed.status_code == 201
    assert resumed.json()["enabled"] is True

    # 10. Sync installed bundles preserves MeoW channel & updates watchlist
    sync = api_client.post(
        "/api/v1/push/sync-installed",
        json={
            "client_id": cid,
            "device_name": "Mate 70 Pro",
            "installed": [
                {"bundle_name": "com.example.qly", "version_code": 100, "version_name": "1.0.0"},
                {"bundle_name": "com.example.qwitter", "version_code": 200, "version_name": "0.4.0"},
            ],
        },
    )
    assert sync.status_code == 200
    after_sync = api_client.get(f"/api/v1/push/status?client_id={cid}").json()
    assert after_sync["channel"] == "meow"
    assert after_sync["meow_nickname"] == "steve_meow"
    assert after_sync["watched_count"] == 2

    # 11. Unsubscribe removes MeoW binding cleanly
    unsub = api_client.post("/api/v1/push/unsubscribe", json={"client_id": cid})
    assert unsub.status_code == 200
    assert unsub.json()["configured"] is False
    assert unsub.json()["meow_nickname"] == ""


def test_meow_update_dispatch_dedup_and_invalid_nickname_autopause(api_client: TestClient):
    from tests.test_api import seed_published_app

    seeded = seed_published_app(
        bundle_name="com.qmart.meowtest",
        slug="meowapp",
        name="MeowApp",
        subtitle="MeoW push test app",
        description="MeoW push dispatch test application",
        category="效率工具",
        github_repo="llnode/meowapp",
        supported_devices=["phone", "tablet"],
        appgallery_url="https://appgallery.huawei.com/app/detail?id=com.qmart.meowtest",
        releases=[
            {
                "tag_name": "v2.0.0",
                "version_name": "2.0.0",
                "version_code": 20000,
                "release_notes": "New release",
                "asset_name": "MeowApp-2.0.0.hap",
                "asset_url": "https://github.com/llnode/meowapp/releases/download/v2.0.0/MeowApp-2.0.0.hap",
                "asset_size": 1024 * 1024,
                "sha256": "a" * 64,
            }
        ],
    )
    app_id = seeded["id"]

    with database.SessionLocal() as db:
        now = utcnow()
        # Two devices sharing the same MeoW nickname -> should only send once
        db.add(
            PushSubscription(
                client_id="dev-phone-1",
                channel="meow",
                meow_nickname="shared_nick",
                meow_verified=True,
                watched_bundles_json='{"com.qmart.meowtest": {"version_code": 10000, "version_name": "1.0.0"}}',
                enabled=True,
                created_at=now,
                updated_at=now,
            )
        )
        db.add(
            PushSubscription(
                client_id="dev-tablet-2",
                channel="meow",
                meow_nickname="shared_nick",
                meow_verified=True,
                watched_bundles_json='{"com.qmart.meowtest": {"version_code": 10000, "version_name": "1.0.0"}}',
                enabled=True,
                created_at=now,
                updated_at=now,
            )
        )
        # Already up-to-date device (even without version_name) -> should NOT be notified
        db.add(
            PushSubscription(
                client_id="dev-uptodate-3",
                channel="meow",
                meow_nickname="uptodate_nick",
                meow_verified=True,
                watched_bundles_json='{"com.qmart.meowtest": {"version_code": 20000, "version_name": ""}}',
                enabled=True,
                created_at=now,
                updated_at=now,
            )
        )
        # Subscriber with empty installed list -> MUST NOT be notified (installed-only policy)
        db.add(
            PushSubscription(
                client_id="dev-empty-watch-5",
                channel="meow",
                meow_nickname="empty_watch_nick",
                meow_verified=True,
                watched_bundles_json="{}",
                enabled=True,
                created_at=now,
                updated_at=now,
            )
        )
        # Subscriber with a different app installed -> MUST NOT be notified
        db.add(
            PushSubscription(
                client_id="dev-other-app-6",
                channel="meow",
                meow_nickname="other_app_nick",
                meow_verified=True,
                watched_bundles_json='{"com.other.unrelated": {"version_code": 100, "version_name": "0.1.0"}}',
                enabled=True,
                created_at=now,
                updated_at=now,
            )
        )
        # Invalid nickname subscriber who has this app installed -> auto-disabled on upstream invalid_nickname error
        db.add(
            PushSubscription(
                client_id="dev-gone-4",
                channel="meow",
                meow_nickname="gone_nick",
                meow_verified=True,
                watched_bundles_json='{"com.qmart.meowtest": {"version_code": 10000, "version_name": "1.0.0"}}',
                enabled=True,
                created_at=now,
                updated_at=now,
            )
        )
        db.commit()

        app_obj = db.get(AppListing, app_id)
        assert app_obj is not None

        called_nicks: list[str] = []
        called_urls: list[str] = []

        def fake_dispatch(nickname: str, **kwargs):
            called_nicks.append(nickname)
            called_urls.append(str(kwargs.get("url") or ""))
            if nickname == "gone_nick":
                return False, "invalid_nickname:user not found"
            return True, ""

        with patch("qmart.push_service.send_meow_payload", side_effect=fake_dispatch):
            sent = notify_subscribers_of_app_update(
                db, app_obj, new_version="2.0.0", version_code=20000, tag_name="v2.0.0"
            )

        assert sent == 1
        assert called_nicks == ["shared_nick", "gone_nick"]
        assert all(u == f"qmart-opencore://app/{app_obj.slug}" for u in called_urls)
        gone_sub = db.query(PushSubscription).filter_by(client_id="dev-gone-4").one()
        assert gone_sub.enabled is False


def test_send_meow_payload_handles_http_200_business_errors_and_expired_code(api_client: TestClient):
    # Upstream HTTP 200 with JSON status=404 is treated as invalid_nickname
    fake_resp = MagicMock()
    fake_resp.status_code = 200
    fake_resp.json.return_value = {"status": 404, "msg": "user not found"}
    fake_resp.text = '{"status": 404}'
    fake_client = MagicMock()
    fake_client.__enter__.return_value = fake_client
    fake_client.post.return_value = fake_resp

    with patch("qmart.push_service.httpx.Client", return_value=fake_client):
        ok, err = send_meow_payload("missing_user", title="Test", msg="Hello")
        assert ok is False
        assert err.startswith("invalid_nickname:")

    # Expired challenge code is rejected
    cid = "hmos-meow-expired"
    with database.SessionLocal() as db:
        now = utcnow()
        db.add(
            PushSubscription(
                client_id=cid,
                channel="native",
                meow_pending_nickname="steve_exp",
                meow_challenge_code_hash="deadbeef",
                meow_challenge_expires_at=now - timedelta(minutes=1),
                created_at=now,
                updated_at=now,
            )
        )
        db.commit()

    exp = api_client.post("/api/v1/push/meow/confirm", json={"client_id": cid, "code": "123456"})
    assert exp.status_code == 400
    assert "过期" in exp.json()["detail"]

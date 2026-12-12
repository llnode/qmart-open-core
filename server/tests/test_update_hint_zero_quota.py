from __future__ import annotations

from unittest.mock import patch

from fastapi.testclient import TestClient

from qmart import database, update_checker
from qmart.models import PushSubscription, utcnow
from tests.test_api import client as api_client  # noqa: F401


def _login_admin(client: TestClient) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "admin@qmart.test", "password": "AdminPass123!"},
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _seed_github_app(client: TestClient, bundle: str = "com.crowd.hintapp", slug_hint: str = "HintApp") -> str:
    from tests.test_api import seed_published_app

    seeded = seed_published_app(
        bundle_name=bundle,
        name=slug_hint,
        subtitle="Crowdsourced update hint test app",
        description="App for testing crowdsourced update hints and zero-quota checks.",
        category="效率工具",
        github_repo="llnode/hint-app",
        supported_devices=["phone", "tablet"],
        appgallery_url=f"https://appgallery.huawei.com/app/detail?id={bundle}",
        releases=[
            {
                "tag_name": "v1.0.0",
                "version_name": "1.0.0",
                "version_code": 10000,
                "release_notes": "Initial release",
                "asset_name": "HintApp-1.0.0.hap",
                "asset_url": "https://github.com/llnode/hint-app/releases/download/v1.0.0/HintApp-1.0.0.hap",
                "asset_size": 2_000_000,
                "sha256": "b" * 64,
            }
        ],
    )
    return seeded["slug"]


def test_crowdsourced_update_hint_verifies_authoritatively_and_broadcasts_meow(api_client: TestClient):
    update_checker._hint_seen_monotonic.clear()
    slug = _seed_github_app(api_client)

    # Register another user subscribed to MeoW watching com.crowd.hintapp@1.0.0
    with database.SessionLocal() as db:
        now = utcnow()
        db.add(
            PushSubscription(
                client_id="other-user-phone-01",
                channel="meow",
                meow_nickname="other_user_meow",
                meow_verified=True,
                watched_bundles_json='{"com.crowd.hintapp": {"version_code": 10000, "version_name": "1.0.0"}}',
                enabled=True,
                created_at=now,
                updated_at=now,
            )
        )
        db.commit()

    # 1. Invalid tag rejected with 400 and zero upstream calls
    with patch("qmart.update_checker._fetch_github_releases_conditional") as mock_api:
        bad = api_client.post(f"/api/v1/apps/{slug}/update-hint", json={"observed_tag": "bad/tag"})
        assert bad.status_code == 400
        mock_api.assert_not_called()

    # 2. Already known tag short-circuits with zero upstream calls
    with patch("qmart.update_checker._fetch_github_releases_conditional") as mock_api:
        known = api_client.post(
            f"/api/v1/apps/{slug}/update-hint",
            json={"observed_tag": "v1.0.0", "source": "native_detail"},
        )
        assert known.status_code == 200, known.text
        assert known.json()["updated"] is False
        assert known.json()["reason"] == "already_known"
        mock_api.assert_not_called()

    # 3. Novel tag hint when GitHub REST API is rate-limited (403) falls back to authoritative web fetch & broadcasts MeoW
    web_payload = [
        {
            "id": None,
            "tag_name": "v1.1.0",
            "name": "v1.1.0",
            "body": "Performance improvements and HarmonyOS 6 fixes",
            "draft": False,
            "prerelease": False,
            "published_at": "2026-12-05T10:00:00Z",
            "assets": [
                {
                    "name": "HintApp-1.1.0.hap",
                    "browser_download_url": "https://github.com/llnode/hint-app/releases/download/v1.1.0/HintApp-1.1.0.hap",
                    "size": 2_500_000,
                }
            ],
        }
    ]
    meow_dispatched: list[tuple[str, str]] = []

    def fake_meow(nickname: str, *, title: str, msg: str, **kwargs):
        meow_dispatched.append((nickname, title))
        return True, ""

    with (
        patch("qmart.update_checker._verify_github_tag_exists_zero_quota", return_value=True),
        patch("qmart.update_checker._fetch_github_releases_conditional", return_value=(403, None, None)),
        patch("qmart.update_checker._fetch_github_release_via_web_fallback", return_value=web_payload) as mock_web,
        patch("qmart.push_service.send_meow_payload", side_effect=fake_meow),
    ):
        res = api_client.post(
            f"/api/v1/apps/{slug}/update-hint",
            json={"observed_tag": "v1.1.0", "source": "native_detail", "client_id": "reporter-device-1"},
        )
        assert res.status_code == 200, res.text
        body = res.json()
        assert body["checked"] is True
        assert body["updated"] is True
        assert body["latest_version"] == "1.1.0"
        assert body["new_releases_count"] == 1
        assert body["notified_count"] == 1
        mock_web.assert_called_once_with("llnode/hint-app", "v1.1.0")
        assert len(meow_dispatched) == 1
        assert meow_dispatched[0][0] == "other_user_meow"
        assert "1.1.0" in meow_dispatched[0][1]

    # 4. Spoofed nonexistent tag is rejected at zero-quota HEAD pre-check (0 REST calls), then deduplicated
    with (
        patch("qmart.update_checker._verify_github_tag_exists_zero_quota", return_value=False) as mock_head,
        patch("qmart.update_checker._fetch_github_releases_conditional", return_value=(403, None, None)) as mock_api,
        patch("qmart.update_checker._fetch_github_release_via_web_fallback", return_value=None) as mock_web,
    ):
        first = api_client.post(f"/api/v1/apps/{slug}/update-hint", json={"observed_tag": "v9.9.9"})
        assert first.status_code == 200
        assert first.json()["updated"] is False
        assert mock_head.call_count == 1
        assert mock_api.call_count == 0
        assert mock_web.call_count == 0

        second = api_client.post(f"/api/v1/apps/{slug}/update-hint", json={"observed_tag": "v9.9.9"})
        assert second.status_code == 200
        assert second.json()["reason"] == "hint_recently_checked"
        assert mock_head.call_count == 1
        assert mock_api.call_count == 0
        assert mock_web.call_count == 0


def test_zero_quota_precheck_avoids_github_rest_api_when_unchanged(api_client: TestClient):
    update_checker._hint_seen_monotonic.clear()
    slug = _seed_github_app(api_client, bundle="com.crowd.zeroquota", slug_hint="ZeroQuotaApp")

    with (
        patch("qmart.update_checker._probe_github_latest_tag_zero_quota", return_value="v1.0.0") as mock_probe,
        patch("qmart.update_checker._fetch_github_releases_conditional") as mock_rest,
    ):
        res = api_client.post(f"/api/v1/apps/{slug}/check-update?force=false")
        assert res.status_code == 200, res.text
        body = res.json()
        assert body["checked"] is True
        assert body["updated"] is False
        assert body["reason"] == "not_modified_zero_quota"
        mock_probe.assert_called_once()
        mock_rest.assert_not_called()

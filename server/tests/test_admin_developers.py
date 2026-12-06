from __future__ import annotations

from fastapi.testclient import TestClient

from tests.test_api import _make_hap_bytes, client as api_client  # noqa: F401


def _login_admin(client: TestClient) -> str:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "admin@qmart.test", "password": "AdminPass123!"},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def _register_dev(client: TestClient, email: str, username: str, display_name: str, github: str | None = None) -> tuple[str, int]:
    body = {
        "email": email,
        "username": username,
        "display_name": display_name,
        "password": "DevPassword123!",
    }
    if github:
        body["github_username"] = github
    resp = client.post("/api/v1/auth/register", json=body)
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return data["access_token"], int(data["user"]["id"])


def test_admin_developers_overview_filters_detail_and_disable_lifecycle(api_client: TestClient):
    admin_token = _login_admin(api_client)
    admin_hdr = {"Authorization": f"Bearer {admin_token}"}

    dev1_token, dev1_id = _register_dev(api_client, "alice@dev.test", "alice_dev", "Alice Studio", github="alice-ohos")
    dev2_token, dev2_id = _register_dev(api_client, "bob@dev.test", "bob_dev", "Bob Builder")

    # Non-staff developers cannot access admin developers endpoint
    denied = api_client.get("/api/v1/admin/developers", headers={"Authorization": f"Bearer {dev1_token}"})
    assert denied.status_code == 403

    # Alice uploads an app so app counts & detail list populate
    hap_bytes = _make_hap_bytes(bundle_name="com.alice.reader", label="AliceReader")
    up = api_client.post(
        "/api/v1/developer/apps/upload-package",
        headers={"Authorization": f"Bearer {dev1_token}"},
        files={"file": ("AliceReader-1.0.0.hap", hap_bytes, "application/octet-stream")},
        data={"category": "阅读资讯"},
    )
    assert up.status_code == 201, up.text
    app_id = up.json()["id"]

    # Admin publishes Alice's app
    pub = api_client.post(f"/api/v1/admin/apps/{app_id}/publish", headers=admin_hdr, json={})
    assert pub.status_code == 200, pub.text

    # 1. Overview stats + full list
    ov = api_client.get("/api/v1/admin/developers", headers=admin_hdr)
    assert ov.status_code == 200, ov.text
    data = ov.json()
    assert data["total_users"] >= 3
    assert data["total_developers"] >= 2
    assert data["total_admins"] >= 1
    assert data["registered_today"] >= 2
    assert data["developers_with_apps"] >= 1
    assert data["developers_with_published_apps"] >= 1
    assert len(data["daily_registrations_14d"]) == 14
    assert sum(d["developers"] for d in data["daily_registrations_14d"]) >= 2

    # 2. Search & has_apps filter
    search_res = api_client.get("/api/v1/admin/developers?q=alice&has_apps=yes", headers=admin_hdr)
    assert search_res.status_code == 200
    found = search_res.json()["developers"]
    assert len(found) == 1
    assert found[0]["id"] == dev1_id
    assert found[0]["apps_total"] == 1
    assert found[0]["apps_published"] == 1
    assert found[0]["github_username"] == "alice-ohos"

    no_apps_res = api_client.get("/api/v1/admin/developers?role=developer&has_apps=no", headers=admin_hdr)
    assert no_apps_res.status_code == 200
    no_app_ids = [d["id"] for d in no_apps_res.json()["developers"]]
    assert dev2_id in no_app_ids
    assert dev1_id not in no_app_ids

    # 3. Detail endpoint returns developer's apps
    detail = api_client.get(f"/api/v1/admin/developers/{dev1_id}", headers=admin_hdr)
    assert detail.status_code == 200, detail.text
    det = detail.json()
    assert det["developer"]["email"] == "alice@dev.test"
    assert len(det["apps"]) == 1
    assert det["apps"][0]["id"] == app_id

    # 4. Admin updates profile + disables Bob -> Bob's token & login are immediately blocked
    upd = api_client.patch(
        f"/api/v1/admin/developers/{dev2_id}",
        headers=admin_hdr,
        json={"display_name": "Bob Updated", "github_username": "@bob-hm", "is_active": False, "reason": "测试停用"},
    )
    assert upd.status_code == 200, upd.text
    assert upd.json()["display_name"] == "Bob Updated"
    assert upd.json()["github_username"] == "bob-hm"
    assert upd.json()["is_active"] is False

    bob_me = api_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {dev2_token}"})
    assert bob_me.status_code == 403

    bob_login = api_client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "bob@dev.test", "password": "DevPassword123!"},
    )
    assert bob_login.status_code == 403

    # 5. Re-enable Bob -> Bob can log in again, but old pre-disable token stays revoked (token_version bumped!)
    reenable = api_client.patch(
        f"/api/v1/admin/developers/{dev2_id}",
        headers=admin_hdr,
        json={"is_active": True},
    )
    assert reenable.status_code == 200
    assert reenable.json()["is_active"] is True

    bob_old_token = api_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {dev2_token}"})
    assert bob_old_token.status_code == 401

    bob_relogin = api_client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "bob@dev.test", "password": "DevPassword123!"},
    )
    assert bob_relogin.status_code == 200

    # 6. Admin cannot disable own admin account
    me_admin = api_client.get("/api/v1/auth/me", headers=admin_hdr).json()
    self_disable = api_client.patch(
        f"/api/v1/admin/developers/{me_admin['id']}",
        headers=admin_hdr,
        json={"is_active": False},
    )
    assert self_disable.status_code == 400

from __future__ import annotations

import io

from fastapi.testclient import TestClient
from PIL import Image

from tests.test_api import _make_hap_bytes, client as api_client  # noqa: F401


def _make_real_png(width: int, height: int, color: tuple[int, int, int] = (24, 118, 242)) -> bytes:
    img = Image.new("RGB", (width, height), color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _login_admin(client: TestClient) -> str:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "admin@qmart.test", "password": "AdminPass123!"},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def _register_dev(client: TestClient, email: str, username: str, display_name: str) -> str:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "username": username,
            "display_name": display_name,
            "password": "DevPassword123!",
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["access_token"]


def test_app_hero_cover_auto_generated_and_custom_upload(api_client: TestClient):
    dev_token = _register_dev(api_client, "dev_hero@test.local", "dev_hero", "Hero Dev")
    admin_token = _login_admin(api_client)
    dev_hdr = {"Authorization": f"Bearer {dev_token}"}
    admin_hdr = {"Authorization": f"Bearer {admin_token}"}

    # 1. Upload HAP without uploading a hero cover -> system must auto-generate one!
    hap_bytes = _make_hap_bytes(bundle_name="com.qmart.test.herocover", label="HeroPlayer")
    up_resp = api_client.post(
        "/api/v1/developer/apps/upload-package",
        headers=dev_hdr,
        files={"file": ("hero.hap", hap_bytes, "application/octet-stream")},
        data={
            "category": "影音娱乐",
            "subtitle": "4K 弹幕播放器",
            "appgallery_url": "https://appgallery.huawei.com/app/detail?id=com.qmart.test.herocover",
        },
    )
    assert up_resp.status_code == 201, up_resp.text
    app = up_resp.json()
    app_id = app["id"]
    assert app["hero_cover_source"] == "generated"
    assert app["hero_cover_url"] and app["hero_cover_url"].startswith(f"/media/apps/{app_id}/hero/")

    # Generated cover is servable as valid JPEG
    img_resp = api_client.get(app["hero_cover_url"])
    assert img_resp.status_code == 200
    parsed = Image.open(io.BytesIO(img_resp.content))
    assert parsed.size == (1280, 720)

    # 2. Upload optional custom hero cover -> switches source to 'custom'
    custom_png = _make_real_png(1280, 720, (180, 40, 90))
    custom_resp = api_client.post(
        f"/api/v1/developer/apps/{app_id}/hero-cover",
        headers=dev_hdr,
        files={"file": ("custom_banner.png", custom_png, "image/png")},
    )
    assert custom_resp.status_code == 200, custom_resp.text
    custom_app = custom_resp.json()
    assert custom_app["hero_cover_source"] == "custom"
    assert custom_app["hero_cover_url"] != app["hero_cover_url"]

    # 3. Publish & confirm public App Detail exposes both hero_cover_url and featured_cover_url
    pub_resp = api_client.post(f"/api/v1/admin/apps/{app_id}/publish", headers=admin_hdr)
    assert pub_resp.status_code == 200, pub_resp.text

    detail_resp = api_client.get(f"/api/v1/apps/{custom_app['slug']}")
    assert detail_resp.status_code == 200, detail_resp.text
    detail = detail_resp.json()
    assert detail["hero_cover_url"] == custom_app["hero_cover_url"]
    assert detail["featured_cover_url"] == custom_app["hero_cover_url"]
    assert detail["is_recommended"] is True

    # 4. Delete custom hero cover -> automatically falls back to freshly generated cover
    reset_resp = api_client.delete(f"/api/v1/developer/apps/{app_id}/hero-cover", headers=dev_hdr)
    assert reset_resp.status_code == 200, reset_resp.text
    reset_app = reset_resp.json()
    assert reset_app["hero_cover_source"] == "generated"
    assert reset_app["hero_cover_url"] and reset_app["hero_cover_url"] != custom_app["hero_cover_url"]


def test_community_volunteer_full_lifecycle_invite_ops_and_offboarding(api_client: TestClient):
    admin_token = _login_admin(api_client)
    admin_hdr = {"Authorization": f"Bearer {admin_token}"}

    # Prepare a developer app in pending_review for volunteer to review & edit
    dev_token = _register_dev(api_client, "dev_vol@test.local", "dev_vol", "App Author")
    dev_hdr = {"Authorization": f"Bearer {dev_token}"}
    hap_bytes = _make_hap_bytes(bundle_name="com.qmart.test.volapp", label="VolReviewApp")
    up = api_client.post(
        "/api/v1/developer/apps/upload-package",
        headers=dev_hdr,
        files={"file": ("vol.hap", hap_bytes, "application/octet-stream")},
        data={"category": "效率工具", "subtitle": "测试待审核应用"},
    )
    assert up.status_code == 201, up.text
    app_id = up.json()["id"]

    # Add 1 phone screenshot & submit for review
    shot_png = _make_real_png(1080, 1920, (32, 82, 168))
    shot_resp = api_client.post(
        f"/api/v1/developer/apps/{app_id}/media/image",
        headers=dev_hdr,
        data={"device_type": "phone"},
        files={"file": ("shot.png", shot_png, "image/png")},
    )
    assert shot_resp.status_code == 201, shot_resp.text
    sub_resp = api_client.post(f"/api/v1/developer/apps/{app_id}/submit", headers=dev_hdr)
    assert sub_resp.status_code == 200, sub_resp.text
    assert sub_resp.json()["status"] == "pending_review"

    # 1. Admin creates an email-bound volunteer invite
    inv_resp = api_client.post(
        "/api/v1/admin/volunteers/invites",
        headers=admin_hdr,
        json={
            "email": "alice.vol@test.local",
            "invited_name": "Alice Volunteer",
            "note": "负责影音与应用审核",
            "expires_in_days": 7,
        },
    )
    assert inv_resp.status_code == 201, inv_resp.text
    inv = inv_resp.json()
    assert inv["status"] == "pending"
    assert "/volunteer/join?token=" in inv["invite_url"]

    # 2. Public preview works and masks email
    prev_resp = api_client.get(f"/api/v1/volunteers/invites/{inv['token']}")
    assert prev_resp.status_code == 200, prev_resp.text
    prev = prev_resp.json()
    assert prev["valid"] is True
    assert prev["email_bound"] is True
    assert prev["masked_email"] and "***" in prev["masked_email"]

    # Wrong email rejected on registration
    wrong_reg = api_client.post(
        f"/api/v1/volunteers/invites/{inv['token']}/register",
        json={
            "email": "someone_else@test.local",
            "username": "wrong_vol",
            "display_name": "Wrong",
            "password": "VolPassword123!",
        },
    )
    assert wrong_reg.status_code == 403

    # 3. Invited user registers via invite link -> immediately becomes volunteer!
    reg_resp = api_client.post(
        f"/api/v1/volunteers/invites/{inv['token']}/register",
        json={
            "email": "alice.vol@test.local",
            "username": "alice_vol",
            "display_name": "Alice Volunteer",
            "password": "VolPassword123!",
        },
    )
    assert reg_resp.status_code == 201, reg_resp.text
    vol_data = reg_resp.json()
    assert vol_data["user"]["role"] == "volunteer"
    vol_token = vol_data["access_token"]
    vol_user_id = vol_data["user"]["id"]
    vol_hdr = {"Authorization": f"Bearer {vol_token}"}

    # Single-use invite cannot be reused
    reuse_resp = api_client.post(
        f"/api/v1/volunteers/invites/{inv['token']}/register",
        json={
            "email": "alice.vol@test.local",
            "username": "alice_vol_2",
            "display_name": "Alice 2",
            "password": "VolPassword123!",
        },
    )
    assert reuse_resp.status_code == 409

    # 4. Volunteer CAN inspect queue, set app hero cover & icon, and publish the app!
    queue_resp = api_client.get("/api/v1/admin/apps?status=pending_review", headers=vol_hdr)
    assert queue_resp.status_code == 200
    assert any(a["id"] == app_id for a in queue_resp.json())

    vol_hero_resp = api_client.post(
        f"/api/v1/admin/apps/{app_id}/hero-cover",
        headers=vol_hdr,
        files={"file": ("vol_hero.png", _make_real_png(1280, 720, (16, 130, 110)), "image/png")},
    )
    assert vol_hero_resp.status_code == 200, vol_hero_resp.text
    assert vol_hero_resp.json()["hero_cover_source"] == "custom"

    vol_pub = api_client.post(
        f"/api/v1/admin/apps/{app_id}/publish",
        headers=vol_hdr,
        json={"is_featured": False, "review_note": "志愿者核验通过"},
    )
    assert vol_pub.status_code == 200, vol_pub.text
    assert vol_pub.json()["status"] == "published"

    # 5. Volunteer CANNOT access admin-only volunteer management endpoints (403 Forbidden!)
    assert api_client.get("/api/v1/admin/volunteers", headers=vol_hdr).status_code == 403
    assert (
        api_client.post(
            "/api/v1/admin/volunteers/invites",
            headers=vol_hdr,
            json={"email": "unauthorized@test.local"},
        ).status_code
        == 403
    )

    # 6. Admin offboards Alice -> old volunteer JWT IMMEDIATELY becomes 401!
    off_resp = api_client.post(
        f"/api/v1/admin/volunteers/{vol_user_id}/offboard",
        headers=admin_hdr,
        json={"reason": "完成阶段性志愿任务，正常离职"},
    )
    assert off_resp.status_code == 200, off_resp.text
    assert off_resp.json()["membership"]["status"] == "offboarded"
    assert off_resp.json()["membership"]["offboard_type"] == "admin_removed"

    # Old token immediately revoked!
    assert api_client.get("/api/v1/admin/apps", headers=vol_hdr).status_code == 401
    assert api_client.get("/api/v1/auth/me", headers=vol_hdr).status_code == 401

    # Re-login succeeds as normal developer, but staff console returns 403!
    relogin = api_client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "alice.vol@test.local", "password": "VolPassword123!"},
    )
    assert relogin.status_code == 200
    assert relogin.json()["user"]["role"] == "developer"
    relogin_hdr = {"Authorization": f"Bearer {relogin.json()['access_token']}"}
    assert api_client.get("/api/v1/admin/apps", headers=relogin_hdr).status_code == 403

    # 7. Test Existing-User Accept + Volunteer Self-Resignation (自主离职)
    open_inv = api_client.post(
        "/api/v1/admin/volunteers/invites",
        headers=admin_hdr,
        json={"invited_name": "Bob Existing", "note": "老用户受邀"},
    ).json()
    bob_token = _register_dev(api_client, "bob.dev@test.local", "bob_dev", "Bob Dev")
    accept_resp = api_client.post(
        f"/api/v1/volunteers/invites/{open_inv['token']}/accept",
        headers={"Authorization": f"Bearer {bob_token}"},
    )
    assert accept_resp.status_code == 200, accept_resp.text
    assert accept_resp.json()["user"]["role"] == "volunteer"
    bob_vol_hdr = {"Authorization": f"Bearer {accept_resp.json()['access_token']}"}

    # Bob checks profile then self-resigns
    me_resp = api_client.get("/api/v1/volunteers/me", headers=bob_vol_hdr)
    assert me_resp.status_code == 200
    assert me_resp.json()["is_volunteer"] is True

    resign_resp = api_client.post(
        "/api/v1/volunteers/me/resign",
        headers=bob_vol_hdr,
        json={"reason": "近期工作较忙，主动申请离职"},
    )
    assert resign_resp.status_code == 200, resign_resp.text
    assert resign_resp.json()["membership"]["offboard_type"] == "self_resigned"

    # Bob's volunteer token is IMMEDIATELY invalidated (401)!
    assert api_client.get("/api/v1/admin/apps", headers=bob_vol_hdr).status_code == 401

    # 8. Test Admin Revoke Pending Invite
    rev_inv = api_client.post(
        "/api/v1/admin/volunteers/invites",
        headers=admin_hdr,
        json={"email": "cancel@test.local"},
    ).json()
    revoked = api_client.post(f"/api/v1/admin/volunteers/invites/{rev_inv['id']}/revoke", headers=admin_hdr)
    assert revoked.status_code == 200
    assert revoked.json()["status"] == "revoked"
    assert api_client.get(f"/api/v1/volunteers/invites/{rev_inv['token']}").json()["valid"] is False

    # 9. Admin overview shows offboarded volunteers, invites, and full audit trail!
    ov = api_client.get("/api/v1/admin/volunteers", headers=admin_hdr).json()
    assert len(ov["active_volunteers"]) == 0
    assert len(ov["offboarded_volunteers"]) == 2
    actions = {log["action"] for log in ov["recent_audit_logs"]}
    assert {"volunteer_invite_create", "volunteer_join", "app_publish", "volunteer_offboard", "volunteer_resign", "volunteer_invite_revoke"}.issubset(actions)

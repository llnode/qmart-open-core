from __future__ import annotations

import json
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import select

from qmart.auth import hash_password
from qmart.database import SessionLocal
from qmart.email_service import get_or_init_email_settings
from qmart.models import AppClaimRequest, AppListing, EmailDeliveryLog, User
from tests.test_api import client as api_client  # noqa: F401


def _login(client: TestClient, email: str, password: str) -> dict[str, str]:
    r = client.post("/api/v1/auth/login", json={"email_or_username": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _seed_users_and_apps():
    with SessionLocal() as db:
        admin = db.scalar(select(User).where(User.role == "admin").order_by(User.id.asc()))
        assert admin is not None

        vol = User(
            email="claim_vol@example.com",
            username="claim_vol",
            display_name="Claim Volunteer",
            password_hash=hash_password("VolPass123!"),
            role="volunteer",
            is_active=True,
        )
        dev1 = User(
            email="claim_dev1@example.com",
            username="claim_dev1",
            display_name="Real Author",
            password_hash=hash_password("DevPass123!"),
            role="developer",
            is_active=True,
        )
        dev2 = User(
            email="impostor@example.com",
            username="impostor_dev",
            display_name="Impostor User",
            password_hash=hash_password("DevPass123!"),
            role="developer",
            is_active=True,
        )
        db.add_all([vol, dev1, dev2])
        db.flush()

        app_manual = AppListing(
            developer_id=admin.id,
            slug="closed-source-tool",
            bundle_name="com.closedtool.hmos",
            name="ClosedTool",
            subtitle="鸿蒙效率工具",
            description="闭源效率应用",
            category="效率工具",
            appgallery_url="https://appgallery.huawei.com/app/detail?id=com.closedtool.hmos",
            developer_name_override="OriginalStudio",
            is_curated=True,
            status="published",
        )
        app_gh = AppListing(
            developer_id=admin.id,
            slug="oss-github-tool",
            bundle_name="io.osstool.app",
            name="OssTool",
            subtitle="开源工具",
            description="Open source HarmonyOS tool",
            category="效率工具",
            github_repo="oss-org/osstool",
            appgallery_url="https://appgallery.huawei.com/app/detail?id=io.osstool.app",
            is_curated=True,
            status="published",
        )
        db.add_all([app_manual, app_gh])

        settings = get_or_init_email_settings(db)
        settings.cloudflare_account_id = "acct_test_123456"
        settings.cloudflare_api_token = "tok_test_1234567890"
        settings.auto_send_on_claim = True
        db.commit()
        return admin.id, app_manual.id, app_gh.id


def test_strict_github_release_and_dns_txt_verifiers(api_client: TestClient):
    _seed_users_and_apps()
    dev_hdr = _login(api_client, "claim_dev1@example.com", "DevPass123!")
    vol_hdr = _login(api_client, "claim_vol@example.com", "VolPass123!")

    with SessionLocal() as db:
        app_gh = db.scalar(select(AppListing).where(AppListing.slug == "oss-github-tool"))
        assert app_gh is not None
        app_gh_id = app_gh.id

    # 1. github_release rejects draft release & non-body field injection, accepts published body
    c_rel = api_client.post(f"/api/v1/apps/{app_gh_id}/claims", headers=dev_hdr, json={"method": "github_release"})
    assert c_rel.status_code == 201
    rel_id = c_rel.json()["id"]
    rel_tok = c_rel.json()["challenge_token"]

    fake_draft_and_name = json.dumps([
        {"draft": True, "tag_name": "v1.0", "body": f"draft {rel_tok}"},
        {"draft": False, "tag_name": "v0.9", "name": f"title {rel_tok}", "body": "clean notes"},
    ])
    with patch("qmart.routers.claims._fetch_text_url", return_value=fake_draft_and_name):
        bad = api_client.post(f"/api/v1/claims/{rel_id}/verify", headers=dev_hdr)
        assert bad.status_code == 400

    valid_rel = json.dumps([
        {"draft": False, "tag_name": "v1.0.1", "body": f"Release notes\nverify: {rel_tok}"},
    ])
    with patch("qmart.routers.claims._fetch_text_url", return_value=valid_rel):
        ok = api_client.post(f"/api/v1/claims/{rel_id}/verify", headers=dev_hdr)
        assert ok.status_code == 200
        assert ok.json()["status"] == "pending_admin"
        assert ok.json()["auto_verified"] is True
        assert ok.json()["requires_admin_only"] is False

    # 2. dns_txt rejects non-zero Status or non-TXT answers, accepts type=16 TXT answer
    c_dns = api_client.post(f"/api/v1/apps/{app_gh_id}/claims", headers=dev_hdr, json={"method": "dns_txt"})
    assert c_dns.status_code == 201
    dns_id = c_dns.json()["id"]
    dns_tok = c_dns.json()["challenge_token"]

    bad_dns = json.dumps({"Status": 3, "Answer": [{"type": 16, "data": f'"{dns_tok}"'}]})
    with patch("qmart.routers.claims._fetch_text_url", return_value=bad_dns):
        assert api_client.post(f"/api/v1/claims/{dns_id}/verify", headers=dev_hdr).status_code == 400

    wrong_rr = json.dumps({"Status": 0, "Answer": [{"type": 1, "data": dns_tok}]})
    with patch("qmart.routers.claims._fetch_text_url", return_value=wrong_rr):
        assert api_client.post(f"/api/v1/claims/{dns_id}/verify", headers=dev_hdr).status_code == 400

    good_dns = json.dumps({"Status": 0, "Answer": [{"type": 16, "data": f'"{dns_tok}"'}]})
    with patch("qmart.routers.claims._fetch_text_url", return_value=good_dns):
        ok_dns = api_client.post(f"/api/v1/claims/{dns_id}/verify", headers=dev_hdr)
        assert ok_dns.status_code == 200
        assert ok_dns.json()["status"] == "pending_admin"
        assert ok_dns.json()["auto_verified"] is True

    # Volunteer CAN approve auto-verified github_release claim
    with patch("qmart.email_service.send_cloudflare_email", return_value=(True, "msg-auto-1", None)):
        appr = api_client.post(
            f"/api/v1/admin/claims/{rel_id}/approve",
            headers=vol_hdr,
            json={"review_note": "自动核验通过，志愿者放行"},
        )
        assert appr.status_code == 200, appr.text
        assert appr.json()["status"] == "approved"


def test_manual_claim_official_email_confirm_needs_info_role_guard_and_revoke(api_client: TestClient):
    admin_id, app_manual_id, _ = _seed_users_and_apps()
    admin_hdr = _login(api_client, "admin@qmart.test", "AdminPass123!")
    vol_hdr = _login(api_client, "claim_vol@example.com", "VolPass123!")
    dev1_hdr = _login(api_client, "claim_dev1@example.com", "DevPass123!")
    dev2_hdr = _login(api_client, "impostor@example.com", "DevPass123!")

    # 1. Real author creates manual claim (status=pending_proof)
    c1 = api_client.post(
        f"/api/v1/apps/{app_manual_id}/claims",
        headers=dev1_hdr,
        json={"method": "manual", "proof_url": "https://closedtool.com/about", "proof_detail": "我是原作者"},
    )
    assert c1.status_code == 201, c1.text
    claim1_id = c1.json()["id"]
    assert c1.json()["status"] == "pending_proof"

    # Admin CANNOT approve while still in pending_proof
    premature = api_client.post(f"/api/v1/admin/claims/{claim1_id}/approve", headers=admin_hdr, json={})
    assert premature.status_code == 400

    # Developer submits manual proof -> pending_admin
    sub1 = api_client.post(f"/api/v1/claims/{claim1_id}/verify", headers=dev1_hdr)
    assert sub1.status_code == 200
    assert sub1.json()["status"] == "pending_admin"
    assert sub1.json()["requires_admin_only"] is True

    # Volunteer CANNOT approve manual claim (403)
    vol_approve = api_client.post(f"/api/v1/admin/claims/{claim1_id}/approve", headers=vol_hdr, json={})
    assert vol_approve.status_code == 403

    # Volunteer CAN request more info -> needs_more_info + sends email
    with patch("qmart.email_service.send_cloudflare_email", return_value=(True, "msg-info-1", None)) as mock_send:
        req_info = api_client.post(
            f"/api/v1/admin/claims/{claim1_id}/request-info",
            headers=vol_hdr,
            json={"review_note": "请补充官网页面或开发者支持邮箱线索"},
        )
        assert req_info.status_code == 200, req_info.text
        assert req_info.json()["status"] == "needs_more_info"
        assert mock_send.call_count == 1

    # Developer resubmits updated proof_url & proof_detail -> back to pending_admin
    resub = api_client.post(
        f"/api/v1/claims/{claim1_id}/verify",
        headers=dev1_hdr,
        json={"proof_url": "https://closedtool.com/contact", "proof_detail": "官网联系页公示了 support@closedtool.com"},
    )
    assert resub.status_code == 200, resub.text
    assert resub.json()["status"] == "pending_admin"
    assert resub.json()["proof_url"] == "https://closedtool.com/contact"

    # Staff sends out-of-band confirmation email to independently verified official email
    with patch("qmart.email_service.send_cloudflare_email", return_value=(True, "msg-off-1", None)) as mock_send:
        sent_off = api_client.post(
            f"/api/v1/admin/claims/{claim1_id}/send-official-confirmation",
            headers=vol_hdr,
            json={
                "official_email": "support@closedtool.com",
                "source_note": "官网联系页公示邮箱",
                "note": "请核对是否为本人发起",
            },
        )
        assert sent_off.status_code == 200, sent_off.text
        sbody = sent_off.json()
        assert sbody["email_sent"] is True
        assert sbody["delivery_status"] == "sent"
        assert sbody["claim"]["official_confirm_status"] == "sent"
        # Security invariant: raw bearer confirmation link is NEVER leaked to volunteers or on email success
        assert sbody["confirm_url"] == ""
        assert mock_send.call_count == 1
        with SessionLocal() as db:
            claim1_row = db.get(AppClaimRequest, claim1_id)
            assert claim1_row is not None and claim1_row.official_confirm_token
            confirm_token = claim1_row.official_confirm_token
        assert f"/claim-confirm/{confirm_token}" in mock_send.call_args.kwargs["html"]

    # Public GET preview is safe & read-only
    pub_get = api_client.get(f"/api/v1/claims/official-confirm/{confirm_token}")
    assert pub_get.status_code == 200, pub_get.text
    assert pub_get.json()["can_respond"] is True
    assert pub_get.json()["official_confirm_status"] == "sent"

    # Official developer clicks Confirm (POST)
    pub_post = api_client.post(
        f"/api/v1/claims/official-confirm/{confirm_token}",
        json={"decision": "confirm", "note": "确认是本人 Qmart 账号申请"},
    )
    assert pub_post.status_code == 200, pub_post.text
    assert pub_post.json()["official_confirm_status"] == "confirmed"
    assert pub_post.json()["can_respond"] is False

    # Replay is blocked (409)
    replay = api_client.post(f"/api/v1/claims/official-confirm/{confirm_token}", json={"decision": "confirm"})
    assert replay.status_code == 409

    # Super-admin approves -> ownership transferred, developer_name_override cleared, handover email sent
    with patch("qmart.email_service.send_cloudflare_email", return_value=(True, "msg-appr-1", None)):
        approved = api_client.post(
            f"/api/v1/admin/claims/{claim1_id}/approve",
            headers=admin_hdr,
            json={"review_note": "官方邮箱已二次确认，核准通过"},
        )
        assert approved.status_code == 200, approved.text
        assert approved.json()["status"] == "approved"

    with SessionLocal() as db:
        app_row = db.get(AppListing, app_manual_id)
        assert app_row is not None
        assert app_row.is_claimed is True
        assert app_row.developer_name_override is None

    # Cannot reject an approved claim (400); volunteer cannot revoke (403)
    assert api_client.post(f"/api/v1/admin/claims/{claim1_id}/reject", headers=admin_hdr, json={"review_note": "x"}).status_code == 400
    assert api_client.post(f"/api/v1/admin/claims/{claim1_id}/revoke", headers=vol_hdr, json={"reason": "no perm"}).status_code == 403

    # Super-admin revokes -> restores original admin owner & developer_name_override + sends revoke email
    with patch("qmart.email_service.send_cloudflare_email", return_value=(True, "msg-rev-1", None)):
        rev = api_client.post(
            f"/api/v1/admin/claims/{claim1_id}/revoke",
            headers=admin_hdr,
            json={"reason": "测试演练撤销并恢复原归属"},
        )
        assert rev.status_code == 200, rev.text
        assert rev.json()["status"] == "revoked"

    with SessionLocal() as db:
        app_row = db.get(AppListing, app_manual_id)
        assert app_row is not None
        assert app_row.is_claimed is False
        assert app_row.developer_id == admin_id
        assert app_row.developer_name_override == "OriginalStudio"

    # 2. Impostor tries manual claim -> official developer DENIES -> auto-rejected & blocked from approval
    c2 = api_client.post(
        f"/api/v1/apps/{app_manual_id}/claims",
        headers=dev2_hdr,
        json={"method": "manual", "proof_detail": "我是冒充者"},
    )
    assert c2.status_code == 201
    claim2_id = c2.json()["id"]
    assert api_client.post(f"/api/v1/claims/{claim2_id}/verify", headers=dev2_hdr).status_code == 200

    with patch("qmart.email_service.send_cloudflare_email", return_value=(True, "msg-off-2", None)) as mock_send2:
        sent2 = api_client.post(
            f"/api/v1/admin/claims/{claim2_id}/send-official-confirmation",
            headers=admin_hdr,
            json={"official_email": "support@closedtool.com", "source_note": "官网联系页"},
        )
        assert sent2.status_code == 200
        assert sent2.json()["confirm_url"] == ""
        with SessionLocal() as db:
            claim2_row = db.get(AppClaimRequest, claim2_id)
            assert claim2_row is not None and claim2_row.official_confirm_token
            tok2 = claim2_row.official_confirm_token
        assert f"/claim-confirm/{tok2}" in mock_send2.call_args.kwargs["html"]

    with patch("qmart.email_service.send_cloudflare_email", return_value=(True, "msg-deny-rej", None)):
        denied = api_client.post(
            f"/api/v1/claims/official-confirm/{tok2}",
            json={"decision": "deny", "note": "不认识此账号，请拦截"},
        )
        assert denied.status_code == 200
        assert denied.json()["official_confirm_status"] == "denied"
        assert denied.json()["claim_status"] == "rejected"

    # Admin attempting to approve denied/rejected claim is blocked
    assert api_client.post(f"/api/v1/admin/claims/{claim2_id}/approve", headers=admin_hdr, json={}).status_code == 400

    # Verify EmailDeliveryLog captured all lifecycle templates cleanly
    with SessionLocal() as db:
        keys = {
            row.template_key
            for row in db.scalars(select(EmailDeliveryLog)).all()
        }
        for expected in ("claim_needs_more_info", "claim_official_confirm", "app_claimed", "claim_revoked", "claim_rejected"):
            assert expected in keys, f"Missing email log template_key={expected}, got {keys}"

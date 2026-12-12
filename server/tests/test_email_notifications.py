from __future__ import annotations

from unittest.mock import patch

from fastapi.testclient import TestClient

from qmart import config
from qmart.database import SessionLocal
from qmart.email_templates import (
    SUPPORTED_EMAIL_LOCALES,
    detect_email_locale,
    render_app_claimed_email,
    render_app_published_email,
)
from qmart.models import AppListing, EmailDeliveryLog, EmailNotificationSettings
from tests.test_admin_developers import _login_admin
from tests.test_admin_edit_ownership import _register_developer
from tests.test_api import client as api_client  # noqa: F401


def test_all_24_email_templates_render_cleanly_for_standard_and_featured():
    assert len(SUPPORTED_EMAIL_LOCALES) == 24
    for loc in SUPPORTED_EMAIL_LOCALES:
        for featured in (False, True):
            rendered = render_app_published_email(
                locale=loc,
                developer_name="Alex Dev",
                app_name="Qflick",
                app_slug="qflick",
                bundle_name="com.cex.qflick",
                category="影音娱乐",
                version_name="1.0.2",
                is_featured=featured,
                app_subtitle="原生鸿蒙开源视频播放器 · libmpv 4K 硬解",
                hero_cover_url="/media/apps/5/hero/sample.jpg",
                icon_url="/media/apps/5/icon/sample.png",
                theme_color="#B71636",
                public_base_url="https://mart.qabc.net",
                support_email="support@mart.qabc.net",
            )
            assert rendered.locale == loc
            assert "Qflick" in rendered.subject
            assert "https://mart.qabc.net/apps/qflick" in rendered.html
            assert "https://mart.qabc.net/media/apps/5/hero/sample.jpg" in rendered.html
            assert "https://mart.qabc.net/media/apps/5/icon/sample.png" in rendered.html
            assert "https://mart.qabc.net/qmart-logo.png" in rendered.html
            assert "https://mart.qabc.net/apps/qflick" in rendered.text
            assert "support@mart.qabc.net" in rendered.html
            if loc == "ar":
                assert 'dir="rtl"' in rendered.html
            else:
                assert 'dir="ltr"' in rendered.html


def test_detect_email_locale_heuristics():
    assert detect_email_locale(app_name="清风笔记", app_subtitle="原生鸿蒙效率应用") == "zh-Hans"
    assert detect_email_locale(app_name="繁體應用", app_subtitle="原生鴻蒙檔案工具") == "zh-Hant"
    assert detect_email_locale(app_name="メモアプリ", app_subtitle="シンプルなノート") == "ja-JP"
    assert detect_email_locale(app_name="노트 앱", app_subtitle="하모니OS 메모") == "ko-KR"
    assert detect_email_locale(app_name="Qflick", app_subtitle="Native HarmonyOS 4K player") == "en-US"
    assert detect_email_locale(preferred_locale="fr-FR", app_name="Qflick") == "fr-FR"
    assert detect_email_locale(default_locale="de-DE", preferred_locale="fr-FR", app_name="清风笔记") == "de-DE"


def test_admin_email_settings_masking_update_preview_and_publish_hook(api_client: TestClient):
    admin_token = _login_admin(api_client)
    admin_hdr = {"Authorization": f"Bearer {admin_token}"}

    # 1. GET default settings
    g1 = api_client.get("/api/v1/admin/email-settings", headers=admin_hdr)
    assert g1.status_code == 200, g1.text
    s1 = g1.json()
    assert s1["sending_domain"] == "example.com"
    assert s1["from_email"] == "noreply@example.com"
    assert len(s1["supported_locales"]) == 24

    # 2. PATCH settings with token + account ID and enable auto_send_on_publish
    p1 = api_client.patch(
        "/api/v1/admin/email-settings",
        headers=admin_hdr,
        json={
            "cloudflare_account_id": "0123456789abcdef0123456789abcdef",
            "cloudflare_api_token": "cfut_TEST_SECRET_TOKEN_9876543210",
            "sending_domain": "mart.qabc.net",
            "from_email": "support@mart.qabc.net",
            "from_name": "Qmart",
            "reply_to_email": "support@mart.qabc.net",
            "default_locale": "auto",
            "auto_send_on_publish": True,
        },
    )
    assert p1.status_code == 200, p1.text
    s2 = p1.json()
    assert s2["api_token_configured"] is True
    assert "TEST_SECRET_TOKEN" not in s2["api_token_preview"]
    assert s2["api_token_preview"].startswith("cfut_")
    assert s2["api_token_preview"].endswith("3210")
    assert s2["auto_send_on_publish"] is True

    # 3. Preview endpoint works for any locale
    pv = api_client.post(
        "/api/v1/admin/email-settings/preview",
        headers=admin_hdr,
        json={"locale": "ja-JP", "app_name": "Qodex", "is_featured": True},
    )
    assert pv.status_code == 200, pv.text
    assert "Qodex" in pv.json()["subject"]
    assert "おすすめ" in pv.json()["subject"]

    # 4. Developer submits an app -> Admin publishes -> Cloudflare send invoked ONCE with idempotency
    dev_token, dev_id = _register_developer(api_client, "mail_dev_zh", "林清风")
    c_res = api_client.post(
        "/api/v1/developer/apps",
        headers={"Authorization": f"Bearer {dev_token}"},
        json={
            "bundle_name": "com.lin.qingfeng",
            "name": "清风清单",
            "subtitle": "极简鸿蒙待办",
            "description": "一款原生鸿蒙待办应用",
            "category": "效率工具",
        },
    )
    assert c_res.status_code == 201, c_res.text
    app_id = c_res.json()["id"]

    sent_calls: list[dict] = []

    def _fake_cf_send(**kwargs):
        sent_calls.append(kwargs)
        return True, "cf-msg-001", None

    with patch("qmart.email_service.send_cloudflare_email", side_effect=_fake_cf_send):
        pub1 = api_client.post(
            f"/api/v1/admin/apps/{app_id}/publish",
            headers=admin_hdr,
            json={"is_featured": True},
        )
        assert pub1.status_code == 200, pub1.text
        assert len(sent_calls) == 1
        assert sent_calls[0]["to_email"] == "mail_dev_zh@example.com"
        assert sent_calls[0]["from_email"] == "support@mart.qabc.net"
        assert sent_calls[0]["account_id"] == "0123456789abcdef0123456789abcdef"
        assert "清风清单" in sent_calls[0]["subject"]
        assert "精选" in sent_calls[0]["subject"]

        # Re-publishing the same app should NOT send duplicate congratulatory email
        pub2 = api_client.post(
            f"/api/v1/admin/apps/{app_id}/publish",
            headers=admin_hdr,
            json={"is_featured": True},
        )
        assert pub2.status_code == 200
        assert len(sent_calls) == 1

    # 5. Delivery log recorded cleanly
    g2 = api_client.get("/api/v1/admin/email-settings", headers=admin_hdr)
    assert g2.status_code == 200
    logs = g2.json()["recent_logs"]
    assert any(l["app_id"] == app_id and l["status"] == "sent" and l["locale"] == "zh-Hans" for l in logs)

    # 6. Cleanup singleton toggle so subsequent tests stay isolated
    with SessionLocal() as db:
        row = db.get(EmailNotificationSettings, 1)
        if row:
            row.auto_send_on_publish = False
            row.auto_send_on_claim = False
            row.cloudflare_api_token = ""
            row.cloudflare_account_id = ""
            db.commit()
        db.query(EmailDeliveryLog).delete()
        db.commit()


def test_all_24_app_claimed_email_templates_render_cleanly():
    assert len(SUPPORTED_EMAIL_LOCALES) == 24
    methods = ("github_file", "github_release", "dns_txt", "hap_cert", "manual")
    for idx, loc in enumerate(SUPPORTED_EMAIL_LOCALES):
        method = methods[idx % len(methods)]
        rendered = render_app_claimed_email(
            locale=loc,
            developer_name="Alex Dev",
            app_name="Qflick",
            app_slug="qflick",
            bundle_name="com.cex.qflick",
            category="影音娱乐",
            version_name="1.0.2",
            claim_method=method,
            review_note="Verified via official repo",
            app_subtitle="｜原生鸿蒙开源视频播放器",
            hero_cover_url="/media/apps/5/hero/sample.jpg",
            icon_url="/media/apps/5/icon/sample.png",
            theme_color="#1644B7",
            public_base_url="https://mart.qabc.net",
            support_email="support@mart.qabc.net",
        )
        assert rendered.locale == loc
        assert "Qflick" in rendered.subject
        assert "https://mart.qabc.net/developer" in rendered.html
        assert "https://mart.qabc.net/apps/qflick" in rendered.html
        assert "https://mart.qabc.net/media/apps/5/hero/sample.jpg" in rendered.html
        assert "https://mart.qabc.net/media/apps/5/icon/sample.png" in rendered.html
        assert "｜原生鸿蒙开源视频播放器" not in rendered.html
        assert "原生鸿蒙开源视频播放器" in rendered.html
        assert "https://mart.qabc.net/developer" in rendered.text
        assert "Verified via official repo" in rendered.html
        assert "Verified via official repo" in rendered.text
        assert "support@mart.qabc.net" in rendered.html
        if loc == "ar":
            assert 'dir="rtl"' in rendered.html
        else:
            assert 'dir="ltr"' in rendered.html


def test_admin_claim_approval_sends_handover_email_idempotently(api_client: TestClient):
    admin_token = _login_admin(api_client)
    admin_hdr = {"Authorization": f"Bearer {admin_token}"}

    # 1. Enable auto_send_on_claim while keeping auto_send_on_publish independent
    p1 = api_client.patch(
        "/api/v1/admin/email-settings",
        headers=admin_hdr,
        json={
            "cloudflare_account_id": "0123456789abcdef0123456789abcdef",
            "cloudflare_api_token": "cfut_TEST_CLAIM_TOKEN_1122334455",
            "default_locale": "auto",
            "auto_send_on_publish": False,
            "auto_send_on_claim": True,
        },
    )
    assert p1.status_code == 200, p1.text
    assert p1.json()["auto_send_on_claim"] is True
    assert p1.json()["auto_send_on_publish"] is False

    # 2. Preview endpoint supports template_key="app_claimed"
    pv_zh = api_client.post(
        "/api/v1/admin/email-settings/preview",
        headers=admin_hdr,
        json={
            "template_key": "app_claimed",
            "locale": "zh-Hans",
            "app_name": "Qflick",
            "claim_method": "github_file",
            "review_note": "已确认 GitHub 仓库所有权",
        },
    )
    assert pv_zh.status_code == 200, pv_zh.text
    assert "Qflick" in pv_zh.json()["subject"]
    assert "接管" in pv_zh.json()["subject"]
    assert "已确认 GitHub 仓库所有权" in pv_zh.json()["html"]

    pv_ar = api_client.post(
        "/api/v1/admin/email-settings/preview",
        headers=admin_hdr,
        json={"template_key": "app_claimed", "locale": "ar", "app_name": "Qflick"},
    )
    assert pv_ar.status_code == 200, pv_ar.text
    assert 'dir="rtl"' in pv_ar.json()["html"]

    # 3. Create & publish an unclaimed curated app with official AppGallery link, register developer, claim & approve
    app_res = api_client.post(
        "/api/v1/developer/apps",
        headers=admin_hdr,
        json={
            "bundle_name": "org.wavenote.claimhandover",
            "name": "WaveNote",
            "subtitle": "Native HarmonyOS markdown workspace",
            "description": "Fast local-first markdown notes for HarmonyOS devices.",
            "category": "效率工具",
            "appgallery_url": "https://appgallery.huawei.com/app/detail?id=org.wavenote.claimhandover",
        },
    )
    assert app_res.status_code == 201, app_res.text
    app_id = app_res.json()["id"]
    pub_app = api_client.post(f"/api/v1/admin/apps/{app_id}/publish", headers=admin_hdr, json={})
    assert pub_app.status_code == 200, pub_app.text

    dev_token, dev_id = _register_developer(api_client, "claim_owner_en", "Morgan Lee")
    dev_hdr = {"Authorization": f"Bearer {dev_token}"}

    claim_res = api_client.post(
        f"/api/v1/apps/{app_id}/claims",
        headers=dev_hdr,
        json={"method": "manual", "proof_detail": "Official author verified via email and repo"},
    )
    assert claim_res.status_code == 201, claim_res.text
    claim_id = claim_res.json()["id"]

    ver_res = api_client.post(
        f"/api/v1/claims/{claim_id}/verify",
        headers=dev_hdr,
        json={"proof_detail": "Official author verified via email and repo"},
    )
    assert ver_res.status_code == 200, ver_res.text
    assert ver_res.json()["status"] == "pending_admin"

    sent_calls: list[dict] = []

    def _fake_cf_send(**kwargs):
        sent_calls.append(kwargs)
        return True, "cf-claim-001", None

    with patch("qmart.email_service.send_cloudflare_email", side_effect=_fake_cf_send):
        ap1 = api_client.post(
            f"/api/v1/admin/claims/{claim_id}/approve",
            headers=admin_hdr,
            json={"review_note": "Ownership verified, welcome to Qmart!"},
        )
        assert ap1.status_code == 200, ap1.text
        assert ap1.json()["status"] == "approved"
        assert len(sent_calls) == 1
        assert sent_calls[0]["to_email"] == "claim_owner_en@example.com"
        assert "WaveNote" in sent_calls[0]["subject"]
        assert "Ownership verified, welcome to Qmart!" in sent_calls[0]["html"]
        assert f"{config.PUBLIC_BASE_URL}/developer" in sent_calls[0]["html"]

        # Re-approving the already-approved claim should NOT send a duplicate email
        ap2 = api_client.post(
            f"/api/v1/admin/claims/{claim_id}/approve",
            headers=admin_hdr,
            json={"review_note": "Second click"},
        )
        assert ap2.status_code == 200
        assert len(sent_calls) == 1

    # 4. Delivery log recorded with template_key="app_claimed"
    g2 = api_client.get("/api/v1/admin/email-settings", headers=admin_hdr)
    assert g2.status_code == 200
    logs = g2.json()["recent_logs"]
    assert any(
        l["app_id"] == app_id
        and l["template_key"] == "app_claimed"
        and l["status"] == "sent"
        and l["locale"] == "en-US"
        for l in logs
    )

    # 5. When auto_send_on_claim is disabled, claim approval does NOT call Cloudflare
    api_client.patch(
        "/api/v1/admin/email-settings",
        headers=admin_hdr,
        json={"auto_send_on_publish": True, "auto_send_on_claim": False},
    )
    app_res2 = api_client.post(
        "/api/v1/developer/apps",
        headers=admin_hdr,
        json={
            "bundle_name": "org.quietpad.claimdisabled",
            "name": "QuietPad",
            "subtitle": "Offline notepad",
            "description": "Simple notepad.",
            "category": "效率工具",
            "appgallery_url": "https://appgallery.huawei.com/app/detail?id=org.quietpad.claimdisabled",
        },
    )
    assert app_res2.status_code == 201, app_res2.text
    app_id2 = app_res2.json()["id"]
    pub_app2 = api_client.post(f"/api/v1/admin/apps/{app_id2}/publish", headers=admin_hdr, json={})
    assert pub_app2.status_code == 200, pub_app2.text
    claim_res2 = api_client.post(
        f"/api/v1/apps/{app_id2}/claims",
        headers=dev_hdr,
        json={"method": "manual", "proof_detail": "Proof"},
    )
    assert claim_res2.status_code == 201, claim_res2.text
    claim_id2 = claim_res2.json()["id"]
    api_client.post(f"/api/v1/claims/{claim_id2}/verify", headers=dev_hdr, json={"proof_detail": "Proof"})

    sent_calls.clear()
    with patch("qmart.email_service.send_cloudflare_email", side_effect=_fake_cf_send):
        ap3 = api_client.post(
            f"/api/v1/admin/claims/{claim_id2}/approve",
            headers=admin_hdr,
            json={},
        )
        assert ap3.status_code == 200, ap3.text
        assert len(sent_calls) == 0

    # 6. Cleanup singleton toggle so subsequent tests stay isolated
    with SessionLocal() as db:
        row = db.get(EmailNotificationSettings, 1)
        if row:
            row.auto_send_on_publish = False
            row.auto_send_on_claim = False
            row.cloudflare_api_token = ""
            row.cloudflare_account_id = ""
            db.commit()
        db.query(EmailDeliveryLog).delete()
        db.commit()

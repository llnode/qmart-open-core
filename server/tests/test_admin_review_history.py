from __future__ import annotations

from fastapi.testclient import TestClient

from qmart.database import SessionLocal
from qmart.models import AppModerationEvent
from tests.test_admin_developers import _login_admin, _register_dev
from tests.test_api import _make_hap_bytes, client as api_client  # noqa: F401


def test_admin_review_history_includes_staff_decisions_and_auto_blocks(api_client: TestClient):
    admin_token = _login_admin(api_client)
    admin_hdr = {"Authorization": f"Bearer {admin_token}"}

    dev_token, _ = _register_dev(api_client, "reviewer@dev.test", "rev_dev", "Review Dev")
    dev_hdr = {"Authorization": f"Bearer {dev_token}"}

    # Non-staff cannot view review history
    denied = api_client.get("/api/v1/admin/review-history", headers=dev_hdr)
    assert denied.status_code == 403

    # Upload 2 apps
    hap1 = _make_hap_bytes(bundle_name="com.rev.app1", label="AlphaApp")
    up1 = api_client.post(
        "/api/v1/developer/apps/upload-package",
        headers=dev_hdr,
        files={"file": ("AlphaApp-1.0.0.hap", hap1, "application/octet-stream")},
        data={"category": "效率工具"},
    )
    assert up1.status_code == 201, up1.text
    app1_id = up1.json()["id"]

    hap2 = _make_hap_bytes(bundle_name="com.rev.app2", label="BetaApp")
    up2 = api_client.post(
        "/api/v1/developer/apps/upload-package",
        headers=dev_hdr,
        files={"file": ("BetaApp-1.0.0.hap", hap2, "application/octet-stream")},
        data={"category": "开发调试"},
    )
    assert up2.status_code == 201, up2.text
    app2_id = up2.json()["id"]

    # Reject app1 with a reason
    rej = api_client.post(
        f"/api/v1/admin/apps/{app1_id}/reject",
        headers=admin_hdr,
        json={"review_note": "缺少清晰应用截图"},
    )
    assert rej.status_code == 200, rej.text

    # Publish then unpublish app2 with a reason
    pub = api_client.post(f"/api/v1/admin/apps/{app2_id}/publish", headers=admin_hdr, json={})
    assert pub.status_code == 200, pub.text
    unpub = api_client.post(
        f"/api/v1/admin/apps/{app2_id}/unpublish",
        headers=admin_hdr,
        json={"review_note": "版本兼容性问题暂时下架"},
    )
    assert unpub.status_code == 200, unpub.text

    # Insert an auto-moderation block event (like a pre-ingest blocked repo)
    with SessionLocal() as db:
        db.add(
            AppModerationEvent(
                app_id=None,
                app_slug="blocked-repack",
                app_name="BlockedRepack",
                github_repo="spammer/repack-hap",
                trigger_source="admin_ingest",
                action="block",
                category="forgery_repack",
                reason="疑似第三方搬运聚合号，拒绝录入",
                score=95,
            )
        )
        db.commit()

    res = api_client.get("/api/v1/admin/review-history", headers=admin_hdr)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["approved_count"] >= 1
    assert data["rejected_count"] >= 1
    assert data["unpublished_count"] >= 1
    assert data["blocked_count"] >= 1
    assert data["total"] >= 4

    outcomes = {item["outcome"] for item in data["items"]}
    assert {"approved", "rejected", "unpublished", "blocked"}.issubset(outcomes)

    # Filter by rejected only
    rej_only = api_client.get("/api/v1/admin/review-history?outcome=rejected", headers=admin_hdr)
    assert rej_only.status_code == 200
    rej_items = rej_only.json()["items"]
    assert len(rej_items) >= 1
    assert any(i["app_id"] == app1_id and "缺少清晰应用截图" in i["reason"] for i in rej_items)

    # Filter by blocked + search query
    blk = api_client.get("/api/v1/admin/review-history?outcome=blocked&q=repack", headers=admin_hdr)
    assert blk.status_code == 200
    blk_items = blk.json()["items"]
    assert len(blk_items) == 1
    assert blk_items[0]["app_name"] == "BlockedRepack"
    assert blk_items[0]["source"] == "auto_moderation"

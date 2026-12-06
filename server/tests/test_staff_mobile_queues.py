from __future__ import annotations

from fastapi.testclient import TestClient

from qmart.auth import hash_password
from qmart.database import SessionLocal
from qmart.models import AppListing, AppModerationEvent, AppReview, StaffAuditLog, User
from tests.test_api import _make_png, client as api_client  # noqa: F401


def _login(client: TestClient, email: str, password: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"email_or_username": email, "password": password})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_volunteer_mobile_review_queues_and_detail_media_ops(api_client: TestClient):
    # Seed a developer, a community volunteer, an app, a moderation event, and 2 flagged reviews
    with SessionLocal() as db:
        dev = User(
            email="indie@example.com",
            username="indiedev",
            display_name="Indie Dev",
            password_hash=hash_password("DevPass123!"),
            role="developer",
            is_active=True,
        )
        vol = User(
            email="vol@example.com",
            username="volmod",
            display_name="Community Vol",
            password_hash=hash_password("VolPass123!"),
            role="volunteer",
            is_active=True,
        )
        reviewer1 = User(
            email="rev1@example.com",
            username="rev1",
            display_name="Reviewer One",
            password_hash=hash_password("RevPass123!"),
            role="developer",
            is_active=True,
        )
        reviewer2 = User(
            email="rev2@example.com",
            username="rev2",
            display_name="Reviewer Two",
            password_hash=hash_password("RevPass123!"),
            role="developer",
            is_active=True,
        )
        db.add_all([dev, vol, reviewer1, reviewer2])
        db.flush()

        app = AppListing(
            developer_id=dev.id,
            slug="indie-note",
            bundle_name="com.indie.note",
            name="Indie Note",
            subtitle="Offline notes",
            description="Native HarmonyOS notes",
            category="效率工具",
            status="pending_review",
            is_claimed=True,
            claimed_by_user_id=dev.id,
        )
        db.add(app)
        db.flush()

        mod_ev = AppModerationEvent(
            app_id=app.id,
            app_slug=app.slug,
            app_name=app.name,
            category="image_safety",
            action="review_needed",
            reason="Low-confidence flag needs manual check",
            trigger_source="screenshot_upload",
        )
        r1 = AppReview(
            app_id=app.id,
            user_id=reviewer1.id,
            rating=5,
            title="Suspicious burst",
            content="Great app",
            is_flagged_anomaly=True,
            trust_weight=0.2,
            status="published",
        )
        r2 = AppReview(
            app_id=app.id,
            user_id=reviewer2.id,
            rating=1,
            title="Spam comment",
            content="spam link",
            is_flagged_anomaly=True,
            trust_weight=0.1,
            status="published",
        )
        db.add_all([mod_ev, r1, r2])
        db.commit()
        app_id, dev_id, mod_id, r1_id, r2_id = app.id, dev.id, mod_ev.id, r1.id, r2.id

    vol_hdr = _login(api_client, "vol@example.com", "VolPass123!")
    dev_hdr = _login(api_client, "indie@example.com", "DevPass123!")
    rev1_hdr = _login(api_client, "rev1@example.com", "RevPass123!")

    # Regular developer is forbidden from staff queues
    assert api_client.get("/api/v1/admin/queues/summary", headers=dev_hdr).status_code == 403
    assert api_client.get("/api/v1/admin/moderation/events", headers=dev_hdr).status_code == 403
    assert api_client.get("/api/v1/admin/reviews", headers=dev_hdr).status_code == 403

    # Volunteer sees accurate queue counts
    summary = api_client.get("/api/v1/admin/queues/summary", headers=vol_hdr)
    assert summary.status_code == 200, summary.text
    sdata = summary.json()
    assert sdata["pending_apps_count"] == 1
    assert sdata["pending_moderation_count"] == 1
    assert sdata["pending_reviews_count"] == 2
    assert sdata["total_pending_count"] == 4

    # Volunteer updates store links, uploads screenshot, replaces icon & hero cover WITHOUT altering ownership
    links = api_client.post(
        f"/api/v1/developer/apps/{app_id}/store-links",
        headers=vol_hdr,
        json={
            "appgallery_url": "https://appgallery.huawei.com/app/detail?id=com.indie.note",
            "apptest_url": "https://appgallery.huawei.com/link/invite-test-huawei?id=123456",
        },
    )
    assert links.status_code == 200, links.text
    assert links.json()["developer_id"] == dev_id
    assert links.json()["is_claimed"] is True

    shot_png = _make_png(1080, 1920)
    shot = api_client.post(
        f"/api/v1/developer/apps/{app_id}/media/image",
        headers=vol_hdr,
        data={"device_type": "phone"},
        files={"file": ("phone1.png", shot_png, "image/png")},
    )
    assert shot.status_code == 201, shot.text
    media_id = shot.json()["id"]

    icon_png = _make_png(256, 256)
    icon_resp = api_client.post(
        f"/api/v1/admin/apps/{app_id}/icon",
        headers=vol_hdr,
        files={"file": ("icon.png", icon_png, "image/png")},
    )
    assert icon_resp.status_code == 200, icon_resp.text
    assert icon_resp.json()["developer_id"] == dev_id

    hero_png = _make_png(1600, 900)
    hero_resp = api_client.post(
        f"/api/v1/admin/apps/{app_id}/hero-cover",
        headers=vol_hdr,
        files={"file": ("hero.png", hero_png, "image/png")},
    )
    assert hero_resp.status_code == 200, hero_resp.text
    assert hero_resp.json()["hero_cover_source"] == "custom"

    # Unrelated non-owner developer cannot upload screenshot or update store links
    assert (
        api_client.post(
            f"/api/v1/developer/apps/{app_id}/store-links",
            headers=rev1_hdr,
            json={"appgallery_url": "https://appgallery.huawei.com/app/detail?id=com.indie.note"},
        ).status_code
        == 403
    )

    # Volunteer resolves moderation event
    events = api_client.get("/api/v1/admin/moderation/events?unresolved_only=true", headers=vol_hdr)
    assert events.status_code == 200 and len(events.json()) == 1
    res_ev = api_client.post(
        f"/api/v1/admin/moderation/events/{mod_id}/resolve",
        headers=vol_hdr,
        json={"note": "Verified safe"},
    )
    assert res_ev.status_code == 200, res_ev.text
    assert res_ev.json()["resolved_at"] is not None
    assert len(api_client.get("/api/v1/admin/moderation/events?unresolved_only=true", headers=vol_hdr).json()) == 0

    # Volunteer moderates flagged reviews: approve r1, hide r2
    flagged = api_client.get("/api/v1/admin/reviews?flagged_only=true", headers=vol_hdr)
    assert flagged.status_code == 200 and len(flagged.json()) == 2

    apr = api_client.post(f"/api/v1/admin/reviews/{r1_id}/approve", headers=vol_hdr, json={"note": "Genuine user"})
    assert apr.status_code == 200 and apr.json()["is_flagged_anomaly"] is False and apr.json()["status"] == "published"

    hid = api_client.post(f"/api/v1/admin/reviews/{r2_id}/hide", headers=vol_hdr, json={"note": "Spam"})
    assert hid.status_code == 200 and hid.json()["status"] == "hidden" and hid.json()["is_flagged_anomaly"] is False

    # Volunteer deletes screenshot & publishes app -> queues drop to 0
    assert api_client.delete(f"/api/v1/developer/apps/{app_id}/media/{media_id}", headers=vol_hdr).status_code == 204
    pub = api_client.post(f"/api/v1/admin/apps/{app_id}/publish", headers=vol_hdr, json={"review_note": "LGTM"})
    assert pub.status_code == 200 and pub.json()["status"] == "published"

    summary_after = api_client.get("/api/v1/admin/queues/summary", headers=vol_hdr).json()
    assert summary_after["total_pending_count"] == 0

    # Staff audit trail captured volunteer operations
    with SessionLocal() as db:
        actions = {row.action for row in db.query(StaffAuditLog).all()}
    assert {
        "app_store_links_update",
        "app_screenshot_upload",
        "app_media_delete",
        "app_icon_upload",
        "moderation_event_resolve",
        "review_approve",
        "review_hide",
        "app_publish",
    }.issubset(actions)

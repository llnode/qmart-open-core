from __future__ import annotations

from tests.test_api import client as api_client  # noqa: F401


def test_two_stage_precision_search_and_store_links_endpoint(api_client):
    login = api_client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "admin@qmart.test", "password": "AdminPass123!"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    def create_and_publish(bundle: str, name: str, subtitle: str, desc: str, featured: bool = False) -> int:
        r = api_client.post(
            "/api/v1/developer/apps",
            headers=headers,
            json={
                "bundle_name": bundle,
                "name": name,
                "subtitle": subtitle,
                "description": desc,
                "category": "效率工具",
                "supported_devices": ["phone", "tablet", "pc_2in1"],
                "appgallery_url": f"https://appgallery.huawei.com/app/detail?id={bundle}",
            },
        )
        assert r.status_code in (200, 201), r.text
        app_id = r.json()["id"]
        pub = api_client.patch(
            f"/api/v1/admin/apps/{app_id}",
            headers=headers,
            json={"status": "published", "is_featured": featured},
        )
        assert pub.status_code == 200, pub.text
        return app_id

    # App A: featured app whose long description mentions "Qly" and "quantum-ledger", but name is unrelated
    a_id = create_and_publish(
        "org.qmart.featurednoise",
        "SuperNote",
        "Markdown notebook",
        "Inspired by Qly Mail and includes quantum-ledger sync.",
        featured=True,
    )
    # App B: subtitle mentions Qly
    create_and_publish(
        "org.qmart.qlyhelper",
        "MailCompanion",
        "Best Qly plugin helper",
        "Works alongside mail apps.",
    )
    # App C: exact name match "Qly" (NOT featured)
    c_id = create_and_publish(
        "net.qabc.qly",
        "Qly",
        "Native AI Mail",
        "Fast native HarmonyOS email client.",
        featured=False,
    )

    # 1. Search "Qly": must return ONLY Stage 1 matches (Qly first, then MailCompanion), excluding SuperNote (description-only)!
    r_qly = api_client.get("/api/v1/apps?q=Qly")
    assert r_qly.status_code == 200
    names = [item["name"] for item in r_qly.json()]
    assert names == ["Qly", "MailCompanion"], f"Expected precision ranking ['Qly', 'MailCompanion'], got {names}"

    # 2. Search "quantum-ledger": zero Stage 1 matches -> MUST fall back to description and find SuperNote!
    r_desc = api_client.get("/api/v1/apps?q=quantum-ledger")
    assert r_desc.status_code == 200
    assert [item["name"] for item in r_desc.json()] == ["SuperNote"]

    # 3. POST /api/v1/developer/apps/{id}/store-links updates AppTest & AppGallery URL cleanly
    upd = api_client.post(
        f"/api/v1/developer/apps/{c_id}/store-links",
        headers=headers,
        json={
            "appgallery_url": "https://appgallery.huawei.com/app/detail?id=C123456",
            "apptest_url": "https://appgallery.huawei.com/apptest/2PmesSfCN7A",
        },
    )
    assert upd.status_code == 200, upd.text
    assert upd.json()["apptest_url"] == "https://appgallery.huawei.com/apptest/2PmesSfCN7A"
    assert upd.json()["appgallery_url"] == "https://appgallery.huawei.com/app/detail?id=C123456"

    # 4. Pasted Huawei share text (Chinese prefix/suffix) & bare domain without https:// are extracted cleanly!
    share_upd = api_client.post(
        f"/api/v1/developer/apps/{c_id}/store-links",
        headers=headers,
        json={
            "appgallery_url": "appgallery.huawei.com/app/detail?id=C999888",
            "apptest_url": "邀请您参与「Qly」邀测，点击链接加入：https://appgallery.huawei.com/apptest/2PmesSfCN7A （有效期30天）",
        },
    )
    assert share_upd.status_code == 200, share_upd.text
    assert share_upd.json()["appgallery_url"] == "https://appgallery.huawei.com/app/detail?id=C999888"
    assert share_upd.json()["apptest_url"] == "https://appgallery.huawei.com/apptest/2PmesSfCN7A"

    # 5. Non-empty invalid text returns 400 instead of silently clearing to None
    bad_upd = api_client.post(
        f"/api/v1/developer/apps/{c_id}/store-links",
        headers=headers,
        json={"apptest_url": "not a valid link at all"},
    )
    assert bad_upd.status_code == 400

    # Clearing link works cleanly
    clr = api_client.post(
        f"/api/v1/developer/apps/{a_id}/store-links",
        headers=headers,
        json={"appgallery_url": None, "apptest_url": None},
    )
    assert clr.status_code == 200
    assert clr.json()["apptest_url"] is None

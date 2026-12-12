from __future__ import annotations

from tests.test_api import client as api_client  # noqa: F401
from qmart.serializers import extract_huawei_store_links


def test_extract_huawei_store_links_distinguishes_appgallery_and_apptest():
    ag, at = extract_huawei_store_links(
        "下载方式：\n"
        "- AppGallery: https://appgallery.huawei.com/app/detail?id=org.qmart.demo&amp;channelId=SHARE\n"
        "- AppTest: https://appgallery.huawei.com/link/invite-test-wap?taskId=abc&invitationCode=xyz**\n"
    )
    assert ag == "https://appgallery.huawei.com/app/detail?id=org.qmart.demo&channelId=SHARE"
    assert at == "https://appgallery.huawei.com/link/invite-test-wap?taskId=abc&invitationCode=xyz"

    # Documentation placeholder URLs (id=com.example.*) MUST be rejected
    ag_placeholder, at_placeholder = extract_huawei_store_links(
        "- AppGallery: https://appgallery.huawei.com/app/detail?id=com.example.demo&amp;channelId=SHARE\n"
    )
    assert ag_placeholder is None
    assert at_placeholder is None

    ag2, at2 = extract_huawei_store_links("官网 https://appgallery.huawei.com/")
    assert ag2 is None
    assert at2 is None


def test_client_heartbeat_and_admin_install_stats(api_client, monkeypatch):
    from qmart.routers import telemetry as telemetry_router

    monkeypatch.setattr(
        telemetry_router,
        "_lookup_country_by_ip",
        lambda ip: {"203.0.113.45": "JP", "198.51.100.77": "US"}.get(ip, ""),
    )

    login = api_client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "admin@qmart.test", "password": "AdminPass123!"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # Device 1: Cloudflare headers take precedence over edge X-Real-IP
    hb = api_client.post(
        "/api/v1/telemetry/heartbeat",
        headers={
            "CF-Connecting-IP": "113.88.12.45",
            "CF-IPCountry": "cn",
            "X-Real-IP": "172.70.208.129",
            "X-Forwarded-For": "113.88.12.45, 172.70.208.129",
        },
        json={
            "client_id": "qm-test-device-001",
            "device_type": "tablet",
            "device_name": "MatePad Pro",
            "app_version": "0.2.28",
            "version_code": 100048,
            "os_version": "HarmonyOS 5.0",
            "locale": "zh-Hans",
        },
    )
    assert hb.status_code == 200
    assert hb.json()["launch_count"] == 1
    assert hb.json()["client_ip"] == "113.88.12.45"
    assert hb.json()["country_code"] == "CN"

    # Repeat heartbeat without geo header preserves known country while updating IP
    hb2 = api_client.post(
        "/api/v1/telemetry/heartbeat",
        headers={"X-Forwarded-For": "::ffff:113.88.12.99, 172.70.147.160"},
        json={
            "client_id": "qm-test-device-001",
            "device_type": "tablet",
            "device_name": "MatePad Pro",
            "app_version": "0.2.28",
            "version_code": 100048,
            "os_version": "HarmonyOS 5.0",
            "locale": "zh-Hans",
        },
    )
    assert hb2.status_code == 200
    assert hb2.json()["launch_count"] == 2
    assert hb2.json()["client_ip"] == "113.88.12.99"
    # Response does not echo previously stored country (prevents cross-device IDOR);
    # persisted DB row still retains "CN" as asserted below in admin stats.
    assert hb2.json()["country_code"] == ""

    # Device 2: non-Cloudflare XFF resolves via GeoIP fallback
    hb3 = api_client.post(
        "/api/v1/telemetry/heartbeat",
        headers={"X-Forwarded-For": "203.0.113.45"},
        json={
            "client_id": "qm-test-device-002",
            "device_type": "phone",
            "device_name": "Mate 90 RS",
            "app_version": "0.2.28",
            "version_code": 100048,
            "os_version": "HarmonyOS 6.0",
            "locale": "ja-JP",
        },
    )
    assert hb3.status_code == 200
    assert hb3.json()["client_ip"] == "203.0.113.45"
    assert hb3.json()["country_code"] == "JP"

    # Device 3: no IP / no country -> grouped under UNKNOWN at end
    hb4 = api_client.post(
        "/api/v1/telemetry/heartbeat",
        json={
            "client_id": "qm-test-device-003",
            "device_type": "phone",
            "device_name": "Pura 80",
            "app_version": "0.2.28",
            "version_code": 100048,
            "os_version": "HarmonyOS 6.0",
            "locale": "zh-Hans",
        },
    )
    assert hb4.status_code == 200
    assert hb4.json()["client_ip"] == ""
    assert hb4.json()["country_code"] == ""

    stats = api_client.get("/api/v1/admin/stats/installs", headers=headers)
    assert stats.status_code == 200
    data = stats.json()
    assert data["total_unique_devices"] == 3
    assert data["active_today"] == 3
    assert data["by_device_type"]["tablet"] == 1
    assert data["by_device_type"]["phone"] == 2
    assert data["known_country_count"] == 2
    assert [row["country_code"] for row in data["by_country"]] == ["CN", "JP", "UNKNOWN"]
    assert data["by_country"][0] == {"country_code": "CN", "count": 1, "active_7d": 1}
    assert data["by_country"][1] == {"country_code": "JP", "count": 1, "active_7d": 1}
    assert data["by_country"][2] == {"country_code": "UNKNOWN", "count": 1, "active_7d": 1}
    assert len(data["daily_trend_14d"]) == 14
    by_dev = {d["device_name"]: d for d in data["recent_devices"]}
    assert by_dev["MatePad Pro"]["last_ip"] == "113.88.12.99"
    assert by_dev["MatePad Pro"]["country_code"] == "CN"
    assert by_dev["MatePad Pro"]["launch_count"] == 2
    assert by_dev["Mate 90 RS"]["last_ip"] == "203.0.113.45"
    assert by_dev["Mate 90 RS"]["country_code"] == "JP"

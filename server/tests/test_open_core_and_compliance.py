"""Comprehensive tests for crawler removal, 7-day telemetry IP purge, Open Core regional filtering,
GitHub Actions OIDC zero-secret RS256 claim, and DMCA / EU DSA takedown workflow."""
from __future__ import annotations

import base64
import hashlib
import json
import time
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from qmart import config, database, qly_google_auth
from qmart.models import AppListing, ClientInstall, ExploreCard, StaffAuditLog, StoreBanner, utcnow
from qmart.routers.telemetry import purge_expired_telemetry_ips
from qmart.serializers import extract_huawei_store_links, normalize_huawei_store_url
from tests.test_api import _make_hap_bytes, _make_png, client as api_client, seed_published_app  # noqa: F401


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


_TEST_RSA_KEYPAIR_CACHE: tuple[int, int, int] | None = None


def _generate_test_rsa_keypair() -> tuple[int, int, int]:
    """Generate a deterministic 2048-bit RSA keypair using pure stdlib (for unit testing RS256)."""
    global _TEST_RSA_KEYPAIR_CACHE
    if _TEST_RSA_KEYPAIR_CACHE is not None:
        return _TEST_RSA_KEYPAIR_CACHE

    def _is_probable_prime(n: int) -> bool:
        if n < 2:
            return False
        for small in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
            if n == small:
                return True
            if n % small == 0:
                return False
        d = n - 1
        r = 0
        while d % 2 == 0:
            d //= 2
            r += 1
        for a in (2, 3, 5, 7, 11, 13, 17):
            x = pow(a, d, n)
            if x == 1 or x == n - 1:
                continue
            for _ in range(r - 1):
                x = pow(x, 2, n)
                if x == n - 1:
                    break
            else:
                return False
        return True

    def _next_prime(start: int) -> int:
        cand = start | 1
        while not _is_probable_prime(cand):
            cand += 2
        return cand

    p = _next_prime((1 << 1023) + (1 << 1022) + 123456789)
    q = _next_prime((1 << 1023) + (1 << 1022) + 987654321)
    n = p * q
    assert n.bit_length() == 2048
    e = 65537
    phi = (p - 1) * (q - 1)
    d = pow(e, -1, phi)
    _TEST_RSA_KEYPAIR_CACHE = (n, e, d)
    return n, e, d


def _sign_rs256_jwt(header: dict, payload: dict, n: int, d: int) -> str:
    h_b64 = _b64url(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    p_b64 = _b64url(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{h_b64}.{p_b64}".encode("ascii")
    digest = hashlib.sha256(signing_input).digest()
    prefix = bytes.fromhex("3031300d060960864801650304020105000420")
    digest_info = prefix + digest
    k = (n.bit_length() + 7) // 8
    ps_len = k - len(digest_info) - 3
    em = b"\x00\x01" + (b"\xff" * ps_len) + b"\x00" + digest_info
    sig_int = pow(int.from_bytes(em, "big"), d, n)
    sig_b64 = _b64url(sig_int.to_bytes(k, "big"))
    return f"{h_b64}.{p_b64}.{sig_b64}"


def _login_admin(client: TestClient) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "admin@qmart.test", "password": "AdminPass123!"},
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_crawler_removed_and_background_polling_disabled(api_client: TestClient):
    hdr = _login_admin(api_client)
    resp = api_client.post("/api/v1/admin/apps/ingest", headers=hdr, json={})
    assert resp.status_code in (404, 405)
    assert config.UPDATE_CHECK_ENABLED is False


def test_telemetry_7day_ip_purge_and_opt_out(api_client: TestClient):
    # Record 2 devices: one stale (>7 days), one fresh (<7 days)
    r_old = api_client.post(
        "/api/v1/telemetry/heartbeat",
        headers={"CF-Connecting-IP": "198.51.100.10", "CF-IPCountry": "JP"},
        json={
            "client_id": "device-stale-7d",
            "device_type": "phone",
            "app_version": "0.2.29",
            "version_code": 100049,
        },
    )
    assert r_old.status_code == 200
    assert r_old.json()["client_ip"] == "198.51.100.10"
    assert r_old.json()["country_code"] == "JP"

    r_new = api_client.post(
        "/api/v1/telemetry/heartbeat",
        headers={"CF-Connecting-IP": "203.0.113.20", "CF-IPCountry": "US"},
        json={
            "client_id": "device-fresh-1d",
            "device_type": "tablet",
            "app_version": "0.2.29",
            "version_code": 100049,
        },
    )
    assert r_new.status_code == 200

    # Backdate stale device's last_ip_recorded_at to 9 days ago
    with database.SessionLocal() as db:
        row = db.query(ClientInstall).filter(ClientInstall.client_id == "device-stale-7d").first()
        assert row is not None
        row.last_ip_recorded_at = utcnow() - timedelta(days=9)
        row.last_seen_at = utcnow() - timedelta(days=9)
        db.commit()

        purged = purge_expired_telemetry_ips(db, retention_days=7)
        assert purged == 1

        stale_after = db.query(ClientInstall).filter(ClientInstall.client_id == "device-stale-7d").first()
        fresh_after = db.query(ClientInstall).filter(ClientInstall.client_id == "device-fresh-1d").first()
        assert stale_after is not None and stale_after.last_ip == ""
        assert stale_after.country_code == "JP"  # country_code retained long-term!
        assert fresh_after is not None and fresh_after.last_ip == "203.0.113.20"
        assert fresh_after.country_code == "US"

    # Opt-out immediately scrubs the fresh device's IP
    opt = api_client.post("/api/v1/telemetry/opt-out", json={"client_id": "device-fresh-1d"})
    assert opt.status_code == 200, opt.text
    assert opt.json()["ok"] is True
    assert opt.json()["scrubbed"] is True

    with database.SessionLocal() as db:
        fresh_after = db.query(ClientInstall).filter(ClientInstall.client_id == "device-fresh-1d").first()
        assert fresh_after is not None and fresh_after.last_ip == ""
        assert fresh_after.country_code == "US"


def test_region_endpoint_and_open_core_ip_regional_filtering(api_client: TestClient, monkeypatch):
    # 1a. Default Open Core lock (ALLOW_CLIENT_EDITION_SWITCH=False): ?edition=qmart CANNOT downgrade!
    assert config.QMART_EDITION == "open_core"
    assert config.ALLOW_CLIENT_EDITION_SWITCH is False
    locked_cn = api_client.get("/api/v1/region?edition=qmart", headers={"CF-IPCountry": "CN"}).json()
    assert locked_cn["edition"] == "open_core"
    assert locked_cn["service_available"] is True
    assert locked_cn["mainland_china_restricted"] is False

    # 1b. With explicit dual-edition test flag enabled, /api/v1/region distinguishes Qmart vs Open Core
    with monkeypatch.context() as mp:
        mp.setattr(config, "ALLOW_CLIENT_EDITION_SWITCH", True)
        reg_qmart_cn = api_client.get("/api/v1/region?edition=qmart", headers={"CF-IPCountry": "CN"}).json()
        assert reg_qmart_cn["service_available"] is False
        assert reg_qmart_cn["mainland_china_restricted"] is True

        reg_qmart_us = api_client.get("/api/v1/region?edition=qmart", headers={"CF-IPCountry": "US"}).json()
        assert reg_qmart_us["service_available"] is True
        assert reg_qmart_us["mainland_china_restricted"] is False

    reg_oc_cn = api_client.get("/api/v1/region?edition=open_core", headers={"CF-IPCountry": "CN"}).json()
    assert reg_oc_cn["service_available"] is True
    assert reg_oc_cn["mainland_china_restricted"] is False

    # 2. Seed 5 distinct apps with different store channel availability & regions
    seed_published_app(
        bundle_name="com.test.sideloadonly",
        slug="sideload-only",
        name="SideloadOnly",
        github_repo="dev/sideload-only",
        releases=[{"version_name": "1.0.0", "version_code": 100, "is_signed": False}],
    )
    seed_published_app(
        bundle_name="com.test.cnapp",
        slug="cn-appgallery-only",
        name="CNStoreApp",
        github_repo="dev/cn-app",
        appgallery_url="https://appgallery.huawei.com/app/detail?id=com.test.cnapp",
        appgallery_regions_csv="CN",
        releases=[{"version_name": "1.0.0", "version_code": 100, "is_signed": False}],
    )
    seed_published_app(
        bundle_name="com.test.overseasapp",
        slug="overseas-apptest-only",
        name="OverseasTestApp",
        github_repo="dev/overseas-app",
        apptest_url="https://appgallery.huawei.com/link/invite-test-huawei?taskId=overseas123",
        apptest_regions_csv="OVERSEAS",
        releases=[{"version_name": "1.0.0", "version_code": 100, "is_signed": False}],
    )
    seed_published_app(
        bundle_name="com.test.globaldual",
        slug="global-dual",
        name="GlobalDualApp",
        github_repo="dev/global-dual",
        appgallery_url="https://appgallery.huawei.com/app/detail?id=com.test.globaldual",
        appgallery_regions_csv="GLOBAL",
        apptest_url="https://appgallery.huawei.com/link/invite-test-huawei?taskId=cnonly999",
        apptest_regions_csv="CN",
        releases=[{"version_name": "2.0.0", "version_code": 200, "is_signed": False}],
    )
    seed_published_app(
        bundle_name="org.oniro.signed",
        slug="oniro-signed",
        name="OniroSignedApp",
        github_repo="dev/oniro-signed",
        releases=[{"version_name": "1.0.0", "version_code": 100, "is_signed": True}],
    )

    # Commercial HarmonyOS in CN -> sees CNStoreApp + GlobalDualApp ONLY!
    cn_list = api_client.get(
        "/api/v1/apps?edition=open_core&os_family=harmonyos",
        headers={"CF-IPCountry": "CN"},
    )
    assert cn_list.status_code == 200
    cn_slugs = {a["slug"] for a in cn_list.json()}
    assert cn_slugs == {"cn-appgallery-only", "global-dual"}

    # Verify unsigned sideload releases are stripped in Open Core commercial HarmonyOS
    for item in cn_list.json():
        assert item["latest_version"] is None
    cn_detail = api_client.get(
        "/api/v1/apps/global-dual?edition=open_core&os_family=harmonyos",
        headers={"CF-IPCountry": "CN"},
    )
    assert cn_detail.status_code == 200
    assert cn_detail.json()["releases"] == []

    # Commercial HarmonyOS in US -> sees OverseasTestApp + GlobalDualApp ONLY!
    us_list = api_client.get(
        "/api/v1/apps?edition=open_core&os_family=harmonyos",
        headers={"CF-IPCountry": "US"},
    )
    assert us_list.status_code == 200
    us_by_slug = {a["slug"]: a for a in us_list.json()}
    assert set(us_by_slug.keys()) == {"overseas-apptest-only", "global-dual"}
    # For GlobalDualApp in US: appgallery_url is GLOBAL (kept), apptest_url is CN-only (stripped!)
    assert us_by_slug["global-dual"]["appgallery_url"] is not None
    assert us_by_slug["global-dual"]["apptest_url"] is None

    # Direct detail lookup of CN-only app from US in Open Core -> 404
    blocked_detail = api_client.get(
        "/api/v1/apps/cn-appgallery-only?edition=open_core&os_family=harmonyos",
        headers={"CF-IPCountry": "US"},
    )
    assert blocked_detail.status_code == 404

    # Direct unsigned sideload download in Open Core commercial HarmonyOS -> 403
    blocked_dl = api_client.post(
        "/api/v1/apps/global-dual/download?edition=open_core&os_family=harmonyos",
        headers={"CF-IPCountry": "US"},
    )
    assert blocked_dl.status_code == 403

    # OpenHarmony / Oniro os_family in US ALSO sees OniroSignedApp with its signed release intact!
    oh_list = api_client.get(
        "/api/v1/apps?edition=open_core&os_family=openharmony",
        headers={"CF-IPCountry": "US"},
    )
    assert oh_list.status_code == 200
    oh_slugs = {a["slug"] for a in oh_list.json()}
    assert "oniro-signed" in oh_slugs
    assert "sideload-only" not in oh_slugs

    # Storefront apps-home respects Open Core regional filtering too
    home_us = api_client.get(
        "/api/v1/store/apps-home?edition=open_core&os_family=harmonyos",
        headers={"CF-IPCountry": "US"},
    )
    assert home_us.status_code == 200
    home_slugs = {a["slug"] for a in home_us.json()["fresh_apps"]}
    assert home_slugs == {"overseas-apptest-only", "global-dual"}


def test_github_oidc_rs256_zero_secret_claim(api_client: TestClient):
    seed_published_app(
        bundle_name="org.open.oidcapp",
        slug="oidc-app",
        name="OidcApp",
        github_repo="openorg/oidc-app",
    )

    n, e, d = _generate_test_rsa_keypair()
    jwk = {
        "kty": "RSA",
        "kid": "test-kid-1",
        "alg": "RS256",
        "use": "sig",
        "n": _b64url(n.to_bytes((n.bit_length() + 7) // 8, "big")),
        "e": _b64url(e.to_bytes((e.bit_length() + 7) // 8, "big")),
    }
    now_ts = int(time.time())
    good_jwt = _sign_rs256_jwt(
        {"alg": "RS256", "kid": "test-kid-1", "typ": "JWT"},
        {
            "iss": "https://token.actions.githubusercontent.com",
            "aud": config.GITHUB_OIDC_AUDIENCE,
            "exp": now_ts + 300,
            "nbf": now_ts - 10,
            "event_name": "release",
            "repository": "openorg/oidc-app",
            "repository_owner": "openorg",
            "repository_id": "99887766",
            "jti": "oidc-jti-001",
        },
        n,
        d,
    )

    with patch("qmart.routers.claims._fetch_github_oidc_jwks", return_value=[jwk]):
        # Tampered JWT fails with 401
        bad_sig = good_jwt[:-4] + ("AAAA" if not good_jwt.endswith("AAAA") else "BBBB")
        r_bad = api_client.post(
            "/api/v1/claims/oidc",
            json={"app_slug": "oidc-app", "oidc_token": bad_sig},
        )
        assert r_bad.status_code == 401

        # Valid JWT claims app & sets regional AppGallery metadata!
        r_ok = api_client.post(
            "/api/v1/claims/oidc",
            json={
                "app_slug": "oidc-app",
                "oidc_token": good_jwt,
                "appgallery_url": "https://appgallery.huawei.com/app/detail?id=org.open.oidcapp",
                "appgallery_regions": ["CN", "SG"],
            },
        )
        assert r_ok.status_code == 200, r_ok.text
        body = r_ok.json()
        assert body["claimed"] is True
        assert body["repository_owner"] == "openorg"

    detail_us = api_client.get("/api/v1/apps/oidc-app", headers={"CF-IPCountry": "US"})
    assert detail_us.status_code == 404
    detail = api_client.get("/api/v1/apps/oidc-app", headers={"CF-IPCountry": "SG"}).json()
    assert detail["is_claimed"] is True
    assert detail["appgallery_regions"] == ["CN", "SG"]


def test_dmca_takedown_submission_lookup_and_auto_unpublish(api_client: TestClient):
    seeded = seed_published_app(
        bundle_name="com.dmca.target",
        slug="dmca-target",
        name="DmcaTarget",
        github_repo="someone/dmca-target",
    )
    app_id = seeded["id"]

    # 1. Public DMCA / DSA takedown submission
    submit = api_client.post(
        "/api/v1/takedowns",
        json={
            "app_slug": "dmca-target",
            "report_type": "dmca",
            "reporter_name": "Rightsholder Legal",
            "reporter_email": "legal@example.org",
            "reporter_org": "Example Rights Corp",
            "copyrighted_work": "Original copyrighted source code and artwork.",
            "infringing_url": "https://mart.qabc.net/apps/dmca-target",
            "description": "This listing redistributes our copyrighted source code without license.",
            "statement_good_faith": True,
            "statement_accuracy": True,
            "signature": "Jane Counsel",
        },
    )
    assert submit.status_code == 201, submit.text
    ref_id = submit.json()["reference_id"]
    assert ref_id.startswith("TD-")

    # 2. Public status lookup by reference_id
    status_resp = api_client.get(f"/api/v1/takedowns/{ref_id}")
    assert status_resp.status_code == 200
    assert status_resp.json()["status"] == "submitted"

    # 3. Admin lists & upholds takedown -> target app is automatically unpublished!
    hdr = _login_admin(api_client)
    admin_list = api_client.get("/api/v1/admin/takedowns", headers=hdr)
    assert admin_list.status_code == 200
    td_id = next(item["id"] for item in admin_list.json() if item["reference_id"] == ref_id)
    res = api_client.post(
        f"/api/v1/admin/takedowns/{td_id}/resolve",
        headers=hdr,
        json={"decision": "taken_down", "resolution_note": "Confirmed valid DMCA notice, listing removed."},
    )
    assert res.status_code == 200, res.text
    assert res.json()["status"] == "taken_down"

    with database.SessionLocal() as db:
        app = db.get(AppListing, app_id)
        assert app is not None and app.status == "unpublished"


def test_open_core_explore_hides_cards_without_appgallery_or_apptest(api_client: TestClient, monkeypatch):
    sideload = seed_published_app(
        bundle_name="com.explore.sideload",
        slug="explore-sideload",
        name="ExploreSideload",
        github_repo="dev/explore-sideload",
        releases=[{"version_name": "1.0.0", "version_code": 100, "is_signed": False}],
    )
    ag_global = seed_published_app(
        bundle_name="com.explore.agglobal",
        slug="explore-ag-global",
        name="ExploreAgGlobal",
        github_repo="dev/explore-ag-global",
        appgallery_url="https://appgallery.huawei.com/app/detail?id=com.explore.agglobal",
        appgallery_regions_csv="GLOBAL",
        releases=[{"version_name": "1.2.0", "version_code": 120, "is_signed": False}],
    )
    at_overseas = seed_published_app(
        bundle_name="com.explore.atoverseas",
        slug="explore-at-overseas",
        name="ExploreAtOverseas",
        github_repo="dev/explore-at-overseas",
        apptest_url="https://appgallery.huawei.com/link/invite-test-huawei?taskId=overseas777",
        apptest_regions_csv="OVERSEAS",
        releases=[{"version_name": "1.0.0", "version_code": 100, "is_signed": False}],
    )
    ag_cn = seed_published_app(
        bundle_name="com.explore.agcn",
        slug="explore-ag-cn",
        name="ExploreAgCn",
        github_repo="dev/explore-ag-cn",
        appgallery_url="https://appgallery.huawei.com/app/detail?id=com.explore.agcn",
        appgallery_regions_csv="CN",
        releases=[{"version_name": "1.0.0", "version_code": 100, "is_signed": False}],
    )

    now = utcnow()
    with database.SessionLocal() as db:
        card_sideload = ExploreCard(
            card_type="hero_story",
            eyebrow="Sideload Only",
            title="Sideload Only Hero",
            subtitle="No store link",
            target_devices_csv="phone,tablet,pc_2in1",
            app_ids_json=json.dumps([sideload["id"]]),
            action_label="安装",
            action_target="explore-sideload",
            sort_order=10,
            is_published=True,
            published_at=now,
        )
        card_mixed_sideload = ExploreCard(
            card_type="app_list_shelf",
            eyebrow="Mixed",
            title="ExploreSideload & Friends",
            subtitle="Contains an app without AppGallery/AppTest",
            target_devices_csv="phone,tablet,pc_2in1",
            app_ids_json=json.dumps([sideload["id"], ag_global["id"]]),
            action_label="安装",
            action_target="explore-sideload",
            sort_order=20,
            is_published=True,
            published_at=now,
        )
        card_empty_banner = ExploreCard(
            card_type="editorial_banner",
            eyebrow="Developers",
            title="GitHub Release One-Click Publish",
            subtitle="No apps linked",
            target_devices_csv="phone,tablet,pc_2in1",
            app_ids_json="[]",
            action_label="前往上传",
            action_target="developer_upload",
            sort_order=30,
            is_published=True,
            published_at=now,
        )
        card_global_ok = ExploreCard(
            card_type="hero_story",
            eyebrow="Official",
            title="ExploreAgGlobal Spotlight",
            subtitle="Global AppGallery",
            target_devices_csv="phone,tablet,pc_2in1",
            app_ids_json=json.dumps([ag_global["id"]]),
            action_label="查看",
            action_target="explore-ag-global",
            sort_order=40,
            is_published=True,
            published_at=now,
        )
        card_overseas_only = ExploreCard(
            card_type="spotlight_app",
            eyebrow="Overseas",
            title="ExploreAtOverseas Spotlight",
            subtitle="Overseas AppTest only",
            target_devices_csv="phone,tablet,pc_2in1",
            app_ids_json=json.dumps([at_overseas["id"]]),
            action_label="查看",
            action_target="explore-at-overseas",
            sort_order=50,
            is_published=True,
            published_at=now,
        )
        card_mixed_cn = ExploreCard(
            card_type="collection_grid",
            eyebrow="CN Collection",
            title="Global + CN Collection",
            subtitle="All available in CN, partially unavailable in US",
            target_devices_csv="phone,tablet,pc_2in1",
            app_ids_json=json.dumps([ag_global["id"], ag_cn["id"]]),
            action_label="查看",
            action_target="explore-ag-global",
            sort_order=60,
            is_published=True,
            published_at=now,
        )
        unlinked_banner = StoreBanner(
            scope="apps_top",
            eyebrow="Promo",
            title="Unlinked Banner",
            subtitle="No app attached",
            app_id=None,
            sort_order=1,
            is_published=True,
        )
        db.add_all(
            [
                card_sideload,
                card_mixed_sideload,
                card_empty_banner,
                card_global_ok,
                card_overseas_only,
                card_mixed_cn,
                unlinked_banner,
            ]
        )
        db.commit()
        ids = {
            "sideload": card_sideload.id,
            "mixed_sideload": card_mixed_sideload.id,
            "empty_banner": card_empty_banner.id,
            "global_ok": card_global_ok.id,
            "overseas_only": card_overseas_only.id,
            "mixed_cn": card_mixed_cn.id,
            "unlinked_banner": unlinked_banner.id,
        }

    # 1. With default Open Core lock, ?edition=qmart CANNOT leak sideload/empty cards;
    #    only when ALLOW_CLIENT_EDITION_SWITCH=True is explicitly enabled does legacy qmart mode serve all 6 cards.
    locked_feed = api_client.get(
        "/api/v1/explore/feed?edition=qmart&device=phone",
        headers={"CF-IPCountry": "US"},
    ).json()
    locked_curated_ids = {c["id"] for c in locked_feed["cards"] if c["id"] > 0}
    assert locked_curated_ids == {ids["global_ok"], ids["overseas_only"]}

    with monkeypatch.context() as mp:
        mp.setattr(config, "ALLOW_CLIENT_EDITION_SWITCH", True)
        qmart_feed = api_client.get("/api/v1/explore/feed?edition=qmart&device=phone").json()
    qmart_curated_ids = {c["id"] for c in qmart_feed["cards"] if c["id"] > 0}
    assert {
        ids["sideload"],
        ids["mixed_sideload"],
        ids["empty_banner"],
        ids["global_ok"],
        ids["overseas_only"],
        ids["mixed_cn"],
    }.issubset(qmart_curated_ids)

    # 2. Open Core in US: ONLY global_ok & overseas_only curated cards survive;
    #    sideload, mixed_sideload, empty_banner, and mixed_cn are ALL hidden!
    oc_us = api_client.get(
        "/api/v1/explore/feed?edition=open_core&os_family=harmonyos&device=phone",
        headers={"CF-IPCountry": "US"},
    )
    assert oc_us.status_code == 200
    oc_us_cards = oc_us.json()["cards"]
    oc_us_curated_ids = {c["id"] for c in oc_us_cards if c["id"] > 0}
    assert oc_us_curated_ids == {ids["global_ok"], ids["overseas_only"]}
    # Every single returned card (curated + algorithmic) has >=1 app and EVERY app has AppGallery or AppTest
    assert len(oc_us_cards) >= 2
    for c in oc_us_cards:
        assert len(c["apps"]) > 0
        assert c["app_ids"] == [a["id"] for a in c["apps"]]
        for a in c["apps"]:
            assert a.get("appgallery_url") or a.get("apptest_url")
            assert a["latest_version"] is None

    # 3. Open Core in CN: ONLY global_ok & mixed_cn curated cards survive; overseas_only is hidden!
    oc_cn = api_client.get(
        "/api/v1/explore/feed?edition=open_core&os_family=harmonyos&device=phone",
        headers={"CF-IPCountry": "CN"},
    )
    assert oc_cn.status_code == 200
    oc_cn_curated_ids = {c["id"] for c in oc_cn.json()["cards"] if c["id"] > 0}
    assert oc_cn_curated_ids == {ids["global_ok"], ids["mixed_cn"]}

    # 4. Direct story & story.html endpoints return 404 for every hidden card (even with slugs hint!)
    for hidden_key in ("sideload", "mixed_sideload", "empty_banner", "mixed_cn"):
        cid = ids[hidden_key]
        r_story = api_client.get(
            f"/api/v1/explore/cards/{cid}/story?edition=open_core&os_family=harmonyos&slugs=explore-ag-global",
            headers={"CF-IPCountry": "US"},
        )
        assert r_story.status_code == 404, f"card {hidden_key} leaked via /story: {r_story.text}"
        r_html = api_client.get(
            f"/api/v1/explore/cards/{cid}/story.html?edition=open_core&os_family=harmonyos",
            headers={"CF-IPCountry": "US"},
        )
        assert r_html.status_code == 404, f"card {hidden_key} leaked via /story.html"

    # Overseas card story is 200 in US and 404 in CN
    assert (
        api_client.get(
            f"/api/v1/explore/cards/{ids['overseas_only']}/story?edition=open_core&os_family=harmonyos",
            headers={"CF-IPCountry": "US"},
        ).status_code
        == 200
    )
    assert (
        api_client.get(
            f"/api/v1/explore/cards/{ids['overseas_only']}/story?edition=open_core&os_family=harmonyos",
            headers={"CF-IPCountry": "CN"},
        ).status_code
        == 404
    )

    # 5. App Detail related collections strictly filter out mixed/ineligible Explore cards
    rel_us = api_client.get(
        "/api/v1/apps/explore-ag-global/related?edition=open_core&os_family=harmonyos",
        headers={"CF-IPCountry": "US"},
    )
    assert rel_us.status_code == 200
    rel_us_ids = {c["id"] for c in rel_us.json()["related_collections"]}
    assert rel_us_ids == {ids["global_ok"]}

    rel_cn = api_client.get(
        "/api/v1/apps/explore-ag-global/related?edition=open_core&os_family=harmonyos",
        headers={"CF-IPCountry": "CN"},
    )
    assert rel_cn.status_code == 200
    rel_cn_ids = {c["id"] for c in rel_cn.json()["related_collections"]}
    assert rel_cn_ids == {ids["global_ok"], ids["mixed_cn"]}

    # Sideload-only app /related returns 404 in Open Core
    assert (
        api_client.get(
            "/api/v1/apps/explore-sideload/related?edition=open_core&os_family=harmonyos",
            headers={"CF-IPCountry": "US"},
        ).status_code
        == 404
    )

    # 6. Unlinked StoreBanner (app_id=None) is never returned in Open Core apps-home
    home_us = api_client.get(
        "/api/v1/store/apps-home?edition=open_core&os_family=harmonyos",
        headers={"CF-IPCountry": "US"},
    )
    assert home_us.status_code == 200
    banner_ids = {b["id"] for b in home_us.json()["hero_banners"]}
    assert ids["unlinked_banner"] not in banner_ids
    for b in home_us.json()["hero_banners"]:
        assert b["app"] is not None
        assert b["app"].get("appgallery_url") or b["app"].get("apptest_url")


# ==============================================================================
# Round 1 P0/P1 Security & Open Core Compliance Regression Tests
# ==============================================================================


def _register_user(client: TestClient, email: str, username: str, display_name: str) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "username": username,
            "display_name": display_name,
            "password": "StrongPassword123!",
        },
    )
    assert resp.status_code == 201, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_security_oauth_state_outside_media_and_edition_lock(api_client: TestClient, monkeypatch):
    # 1. Default unconfigured QLY_IDENTITY_URL fails closed with 503
    monkeypatch.setattr(config, "QLY_IDENTITY_URL", "")
    monkeypatch.setattr(qly_google_auth, "QLY_IDENTITY_URL", None)
    r_unconf = api_client.post("/api/v1/auth/google/start")
    assert r_unconf.status_code == 503

    # 2. Persisted OAuth PKCE transaction JSON lives in STATE_DIR, NEVER reachable via /media
    tx = qly_google_auth.PendingGoogleLogin(
        transaction_id="tx_sec_private_987654",
        claim_secret="super_secret_pkce_value",
        expires_at_ms=int(time.time() * 1000) + 120_000,
    )
    qly_google_auth._persist_tx(tx)
    tx_file = config.STATE_DIR / "google_auth" / f"{tx.transaction_id}.json"
    assert tx_file.is_file()
    assert not str(tx_file.resolve()).startswith(str(config.STORAGE_DIR.resolve()))
    assert api_client.get(f"/media/_google_auth/{tx.transaction_id}.json").status_code == 404
    assert api_client.get(f"/media/google_auth/{tx.transaction_id}.json").status_code == 404
    qly_google_auth._delete_tx(tx.transaction_id)

    # 3. Edition lock: ?edition=qmart and X-Qmart-Edition: qmart CANNOT downgrade Open Core
    assert config.QMART_EDITION == "open_core"
    assert config.ALLOW_CLIENT_EDITION_SWITCH is False

    seed_published_app(
        bundle_name="org.qmart.locked.sideload",
        slug="locked-sideload",
        name="LockedSideload",
        appgallery_url=None,
        releases=[{"version_name": "1.0.0", "version_code": 100, "is_signed": False}],
    )

    r_reg_q = api_client.get("/api/v1/region?edition=qmart", headers={"CF-IPCountry": "CN"})
    assert r_reg_q.status_code == 200
    assert r_reg_q.json()["edition"] == "open_core"
    assert r_reg_q.json()["service_available"] is True

    r_reg_hdr = api_client.get(
        "/api/v1/region",
        headers={"CF-IPCountry": "CN", "X-Qmart-Edition": "qmart"},
    )
    assert r_reg_hdr.status_code == 200
    assert r_reg_hdr.json()["edition"] == "open_core"

    r_apps = api_client.get(
        "/api/v1/apps?edition=qmart",
        headers={"CF-IPCountry": "US", "X-Qmart-Edition": "qmart"},
    )
    assert r_apps.status_code == 200
    assert all(a["slug"] != "locked-sideload" for a in r_apps.json())

    r_det = api_client.get(
        "/api/v1/apps/locked-sideload?edition=qmart",
        headers={"CF-IPCountry": "US", "X-Qmart-Edition": "qmart"},
    )
    assert r_det.status_code == 404


def test_security_huawei_store_url_strict_host_allowlist():
    malicious_and_placeholder_urls = [
        "https://evil.example/a.hap",
        "https://evil.com/appgallery.huawei.com/app/detail?id=org.real.app",
        "evil.com/appgallery.huawei.com/app/detail?id=org.real.app",
        "evil.appgallery.huawei.com/app/detail?id=org.real.app",
        "https://appgallery.huawei.com@evil.com/app/detail?id=org.real.app",
        "javascript:alert(1)",
        "javascript:alert('https://appgallery.huawei.com/app/detail?id=org.real.app')",
        "https://appgallery.huawei.com/app/detail?id=com.example.demo",
        "https://appgallery.huawei.com/app/detail?id=org.example.demo",
    ]
    for bad_url in malicious_and_placeholder_urls:
        assert normalize_huawei_store_url(bad_url) is None, f"Should reject URL: {bad_url!r}"
        ag, at = extract_huawei_store_links(f"Download: {bad_url}")
        assert ag is None and at is None, f"extract_huawei_store_links should reject: {bad_url!r}"

    # Fenced markdown code blocks must never be scraped as live store links
    fenced_only = (
        "Example usage:\n"
        "```\n"
        "https://appgallery.huawei.com/app/detail?id=org.qmart.codeblock\n"
        "https://appgallery.huawei.com/apptest/CODEBLOCK123\n"
        "```\n"
    )
    assert extract_huawei_store_links(fenced_only) == (None, None)

    # Genuine official Huawei URLs pass and upgrade http -> https
    assert (
        normalize_huawei_store_url("http://appgallery.huawei.com/app/detail?id=org.qmart.valid")
        == "https://appgallery.huawei.com/app/detail?id=org.qmart.valid"
    )
    ag_ok, at_ok = extract_huawei_store_links(
        "Official: https://appgallery.huawei.com/app/detail?id=org.qmart.valid "
        "Beta: https://appgallery.huawei.com/apptest/VALID999"
    )
    assert ag_ok == "https://appgallery.huawei.com/app/detail?id=org.qmart.valid"
    assert at_ok == "https://appgallery.huawei.com/apptest/VALID999"


def test_security_oidc_replay_event_repo_id_and_takedown_guards(api_client: TestClient):
    seeded = seed_published_app(
        bundle_name="org.guard.oidcapp",
        slug="oidc-guard-app",
        name="OidcGuardApp",
        github_repo="guardorg/oidc-guard-app",
        appgallery_url="https://appgallery.huawei.com/app/detail?id=org.guard.oidcapp",
    )
    app_id = seeded["id"]

    n, e, d = _generate_test_rsa_keypair()
    jwk = {
        "kty": "RSA",
        "kid": "guard-kid-2048",
        "alg": "RS256",
        "use": "sig",
        "n": _b64url(n.to_bytes((n.bit_length() + 7) // 8, "big")),
        "e": _b64url(e.to_bytes((e.bit_length() + 7) // 8, "big")),
    }
    now_ts = int(time.time())

    def _mint(*, event_name: str, repository_id: str, jti: str) -> str:
        return _sign_rs256_jwt(
            {"alg": "RS256", "kid": "guard-kid-2048", "typ": "JWT"},
            {
                "iss": "https://token.actions.githubusercontent.com",
                "aud": config.GITHUB_OIDC_AUDIENCE,
                "exp": now_ts + 300,
                "nbf": now_ts - 10,
                "event_name": event_name,
                "repository": "guardorg/oidc-guard-app",
                "repository_owner": "guardorg",
                "repository_id": repository_id,
                "jti": jti,
            },
            n,
            d,
        )

    with patch("qmart.routers.claims._fetch_github_oidc_jwks", return_value=[jwk]):
        # 1. Untrusted PR event (pull_request_target) is rejected with 403
        pr_jwt = _mint(event_name="pull_request_target", repository_id="77665544", jti="guard-jti-pr")
        r_pr = api_client.post(
            "/api/v1/claims/oidc",
            json={"app_slug": "oidc-guard-app", "oidc_token": pr_jwt},
        )
        assert r_pr.status_code == 403, r_pr.text

        # 2. First valid release JWT succeeds, pins repository_id, and records StaffAuditLog
        ok_jwt = _mint(event_name="release", repository_id="77665544", jti="guard-jti-ok-1")
        r_ok = api_client.post(
            "/api/v1/claims/oidc",
            json={
                "app_slug": "oidc-guard-app",
                "oidc_token": ok_jwt,
                "appgallery_url": "https://appgallery.huawei.com/app/detail?id=org.guard.oidcapp",
                "appgallery_regions": ["GLOBAL"],
            },
        )
        assert r_ok.status_code == 200, r_ok.text

        with database.SessionLocal() as db:
            app_row = db.get(AppListing, app_id)
            assert app_row is not None and app_row.github_repo_id == "77665544"
            audit_rows = (
                db.query(StaffAuditLog)
                .filter(StaffAuditLog.action == "oidc_claim_sync", StaffAuditLog.target_id == app_id)
                .all()
            )
            assert len(audit_rows) >= 1

        # 3. Replaying the same jti is blocked with 401
        r_replay = api_client.post(
            "/api/v1/claims/oidc",
            json={"app_slug": "oidc-guard-app", "oidc_token": ok_jwt},
        )
        assert r_replay.status_code == 401, r_replay.text

        # 4. Mismatched repository_id (repo-jacking) is blocked with 403
        jack_jwt = _mint(event_name="release", repository_id="11223344", jti="guard-jti-jack")
        r_jack = api_client.post(
            "/api/v1/claims/oidc",
            json={"app_slug": "oidc-guard-app", "oidc_token": jack_jwt},
        )
        assert r_jack.status_code == 403, r_jack.text

        # 5. Taken-down (unpublished) app cannot be modified or synced via OIDC (403)
        with database.SessionLocal() as db:
            app_row = db.get(AppListing, app_id)
            assert app_row is not None
            app_row.status = "unpublished"
            db.commit()

        after_td_jwt = _mint(event_name="release", repository_id="77665544", jti="guard-jti-td")
        r_td = api_client.post(
            "/api/v1/claims/oidc",
            json={"app_slug": "oidc-guard-app", "oidc_token": after_td_jwt},
        )
        assert r_td.status_code == 403, r_td.text


def test_security_takedown_hides_banners_reviews_claims_and_blocks_resubmit(api_client: TestClient):
    admin_hdr = _login_admin(api_client)
    dev_hdr = _register_user(api_client, "td_dev@example.com", "td_dev", "TD Dev")
    reviewer_hdr = _register_user(api_client, "td_reviewer@example.com", "td_reviewer", "TD Reviewer")

    # Developer uploads HAP with valid official AppGallery URL + 1 screenshot, submits, and admin publishes
    hap_bytes = _make_hap_bytes(bundle_name="org.qmart.tdverify", label="TdVerifyApp")
    up = api_client.post(
        "/api/v1/developer/apps/upload-package",
        headers=dev_hdr,
        files={"file": ("TdVerifyApp.hap", hap_bytes, "application/octet-stream")},
        data={
            "subtitle": "Takedown verification app",
            "category": "效率工具",
            "appgallery_url": "https://appgallery.huawei.com/app/detail?id=org.qmart.tdverify",
        },
    )
    assert up.status_code == 201, up.text
    app_id = up.json()["id"]
    slug = up.json()["slug"]

    shot = api_client.post(
        f"/api/v1/developer/apps/{app_id}/media/image",
        headers=dev_hdr,
        data={"device_type": "phone"},
        files={"file": ("s1.png", _make_png(1080, 1920), "image/png")},
    )
    assert shot.status_code == 201, shot.text

    sub = api_client.post(f"/api/v1/developer/apps/{app_id}/submit", headers=dev_hdr)
    assert sub.status_code == 200, sub.text

    pub = api_client.post(
        f"/api/v1/admin/apps/{app_id}/publish",
        headers=admin_hdr,
        json={"is_featured": True, "featured_rank": 1},
    )
    assert pub.status_code == 200, pub.text

    # Create linked StoreBanner, ExploreCard, and Review
    banner = api_client.post(
        "/api/v1/admin/banners",
        headers=admin_hdr,
        json={
            "scope": "apps_top",
            "eyebrow": "精选",
            "title": "TdVerifyApp Banner",
            "subtitle": "Active banner",
            "app_id": app_id,
            "sort_order": 1,
        },
    )
    assert banner.status_code == 201, banner.text
    banner_id = banner.json()["id"]

    card = api_client.post(
        "/api/v1/admin/explore/cards",
        headers=admin_hdr,
        json={
            "card_type": "hero_story",
            "eyebrow": "专题",
            "title": "TdVerifyApp Story",
            "subtitle": "Active card",
            "app_ids": [app_id],
            "action_label": "查看",
            "action_target": slug,
            "sort_order": 1,
            "is_published": True,
        },
    )
    assert card.status_code == 201, card.text
    card_id = card.json()["id"]

    rev = api_client.post(
        f"/api/v1/apps/{slug}/reviews",
        headers=reviewer_hdr,
        json={"rating": 5, "title": "Great", "content": "Clean app before takedown"},
    )
    assert rev.status_code == 201, rev.text

    # Pre-takedown visibility confirmed
    assert any(b["id"] == banner_id for b in api_client.get("/api/v1/store/apps-home").json()["hero_banners"])
    assert any(c["id"] == card_id for c in api_client.get("/api/v1/explore/feed?device=phone").json()["cards"])
    assert api_client.get(f"/api/v1/apps/{slug}/reviews").status_code == 200
    assert api_client.get(f"/api/v1/apps/{slug}/claim-status").status_code == 200

    # Submit DMCA takedown and resolve as taken_down
    td_sub = api_client.post(
        "/api/v1/takedowns",
        json={
            "app_slug": slug,
            "report_type": "dmca",
            "reporter_name": "Rights Owner",
            "reporter_email": "dmca@rightsholder.org",
            "copyrighted_work": "Original copyrighted codebase.",
            "infringing_url": f"https://mart.qabc.net/apps/{slug}",
            "description": "Unauthorized redistribution of copyrighted software.",
            "statement_good_faith": True,
            "statement_accuracy": True,
            "signature": "Legal Counsel",
        },
    )
    assert td_sub.status_code == 201, td_sub.text
    ref_id = td_sub.json()["reference_id"]

    td_list = api_client.get("/api/v1/admin/takedowns", headers=admin_hdr).json()
    td_id = next(item["id"] for item in td_list if item["reference_id"] == ref_id)
    td_res = api_client.post(
        f"/api/v1/admin/takedowns/{td_id}/resolve",
        headers=admin_hdr,
        json={"decision": "taken_down", "resolution_note": "Confirmed valid DMCA takedown."},
    )
    assert td_res.status_code == 200, td_res.text

    # Post-takedown: removed from hero banners, explore feed, reviews, and claim-status
    home_after = api_client.get("/api/v1/store/apps-home").json()
    assert all(b["id"] != banner_id and (b["app"] is None or b["app"]["id"] != app_id) for b in home_after["hero_banners"])

    feed_after = api_client.get("/api/v1/explore/feed?device=phone").json()
    assert all(c["id"] != card_id for c in feed_after["cards"])
    assert all(all(a["id"] != app_id for a in c["apps"]) for c in feed_after["cards"])

    assert api_client.get(f"/api/v1/apps/{slug}/reviews").status_code == 404
    assert api_client.get(f"/api/v1/apps/{slug}/claim-status").status_code == 404

    # Developer self-resubmit is blocked (403) and legal takedown review_note is preserved intact
    resub = api_client.post(f"/api/v1/developer/apps/{app_id}/submit", headers=dev_hdr)
    assert resub.status_code == 403, resub.text
    with database.SessionLocal() as db:
        row = db.get(AppListing, app_id)
        assert row is not None
        assert row.status == "unpublished"
        assert row.review_note and f"[{ref_id}]" in row.review_note


def test_security_story_html_xss_sanitization_csp_and_regional_links(api_client: TestClient):
    admin_hdr = _login_admin(api_client)
    cn_ag_url = "https://appgallery.huawei.com/app/detail?id=org.qmart.dualregion"
    us_at_url = "https://appgallery.huawei.com/apptest/OVERSEAS888"

    seeded = seed_published_app(
        bundle_name="org.qmart.dualregion",
        slug="dual-region-story",
        name="DualRegionStory",
        subtitle="Split-region dual channel app",
        appgallery_url=cn_ag_url,
        appgallery_regions_csv="CN",
        apptest_url=us_at_url,
        apptest_regions_csv="OVERSEAS",
    )

    malicious_story = (
        '<p>安全编辑正文</p>'
        '<script>alert("xss-payload")</script>'
        '<img src="https://cdn.example.test/ok.png" onerror="alert(1)" />'
        '<a href="javascript:alert(2)">unsafe-link</a>'
        "{{APP_CARD:dual-region-story}}"
    )
    card_resp = api_client.post(
        "/api/v1/admin/explore/cards",
        headers=admin_hdr,
        json={
            "card_type": "hero_story",
            "eyebrow": "安全测试",
            "title": "DualRegionStory 专题",
            "subtitle": "区域分流与安全净化",
            "app_ids": [seeded["id"]],
            "action_label": "查看",
            "action_target": "dual-region-story",
            "story_html": malicious_story,
            "sort_order": 1,
            "is_published": True,
        },
    )
    assert card_resp.status_code == 201, card_resp.text
    card_id = card_resp.json()["id"]

    # US visitor: strict CSP + nosniff + XSS stripped + OVERSEAS AppTest link ONLY (no CN AppGallery leak!)
    r_us = api_client.get(
        f"/api/v1/explore/cards/{card_id}/story.html?mode=web&lang=zh-Hans",
        headers={"CF-IPCountry": "US"},
    )
    assert r_us.status_code == 200, r_us.text
    csp = r_us.headers.get("content-security-policy", "")
    assert "default-src 'none'" in csp
    assert "base-uri 'none'" in csp
    assert "form-action 'none'" in csp
    assert r_us.headers.get("x-content-type-options") == "nosniff"

    html_us = r_us.text
    assert "安全编辑正文" in html_us
    assert "<script" not in html_us.lower()
    assert "xss-payload" not in html_us
    assert "onerror" not in html_us.lower()
    assert "javascript:" not in html_us.lower()
    assert us_at_url in html_us
    assert cn_ag_url not in html_us

    # CN visitor: CN AppGallery link ONLY (no OVERSEAS AppTest leak!)
    r_cn = api_client.get(
        f"/api/v1/explore/cards/{card_id}/story.html?mode=web&lang=zh-Hans",
        headers={"CF-IPCountry": "CN"},
    )
    assert r_cn.status_code == 200, r_cn.text
    assert cn_ag_url in r_cn.text
    assert us_at_url not in r_cn.text


def test_security_webpush_ssrf_and_explicit_open_core_watch(api_client: TestClient):
    # 1. SSRF endpoints rejected on /api/v1/push/subscribe
    bad_endpoints = [
        "http://127.0.0.1/push",
        "https://169.254.169.254/latest/meta-data/",
        "https://localhost/push",
        "https://127.0.0.1/push",
        "https://10.0.0.5/push",
        "https://user:pass@fcm.googleapis.com/fcm/send/abc",
    ]
    for bad_ep in bad_endpoints:
        r = api_client.post(
            "/api/v1/push/subscribe",
            json={
                "client_id": "ssrf-test-client-01",
                "channel": "webpush",
                "endpoint": bad_ep,
                "p256dh": "test-p256dh-key",
                "auth": "test-auth-secret",
                "enabled": True,
            },
        )
        assert r.status_code == 400, f"Expected 400 for SSRF endpoint {bad_ep!r}, got {r.status_code}"

    # 2. Explicit opt-in /api/v1/push/watch works end-to-end and enforces Open Core visibility
    seed_published_app(
        bundle_name="org.qmart.watch.ok",
        slug="watch-ok",
        name="WatchOk",
        appgallery_url="https://appgallery.huawei.com/app/detail?id=org.qmart.watch.ok",
        releases=[{"version_name": "1.2.0", "version_code": 10200, "is_signed": False}],
    )
    seed_published_app(
        bundle_name="org.qmart.watch.sideload",
        slug="watch-sideload",
        name="WatchSideload",
        appgallery_url=None,
        releases=[{"version_name": "1.0.0", "version_code": 10000, "is_signed": False}],
    )

    cid = "opencore-watch-client-01"
    r_blocked = api_client.post(
        "/api/v1/push/watch",
        json={"client_id": cid, "slug_or_bundle": "watch-sideload", "action": "watch"},
    )
    assert r_blocked.status_code == 404

    r_watch = api_client.post(
        "/api/v1/push/watch",
        json={"client_id": cid, "slug_or_bundle": "watch-ok", "action": "watch"},
    )
    assert r_watch.status_code == 200, r_watch.text
    assert r_watch.json()["configured"] is True
    assert r_watch.json()["watched_count"] == 1

    st = api_client.get(f"/api/v1/push/status?client_id={cid}")
    assert st.status_code == 200
    assert st.json()["watched_count"] == 1

    r_unwatch = api_client.post(
        "/api/v1/push/watch",
        json={"client_id": cid, "slug_or_bundle": "watch-ok", "action": "unwatch"},
    )
    assert r_unwatch.status_code == 200, r_unwatch.text
    assert r_unwatch.json()["watched_count"] == 0


def test_security_cross_app_hero_cover_delete_blocked(api_client: TestClient):
    dev_a_hdr = _register_user(api_client, "hero_dev_a@example.com", "hero_dev_a", "Hero Dev A")
    dev_b_hdr = _register_user(api_client, "hero_dev_b@example.com", "hero_dev_b", "Hero Dev B")

    # Developer A uploads a HAP -> gets a generated hero cover under /media/apps/{a_id}/hero/...
    up_a = api_client.post(
        "/api/v1/developer/apps/upload-package",
        headers=dev_a_hdr,
        files={"file": ("AppA.hap", _make_hap_bytes(bundle_name="org.qmart.heroa", label="HeroAppA"), "application/octet-stream")},
        data={"category": "效率工具", "subtitle": "App A"},
    )
    assert up_a.status_code == 201, up_a.text
    a_id = up_a.json()["id"]
    a_hero_url = up_a.json()["hero_cover_url"]
    assert a_hero_url and a_hero_url.startswith(f"/media/apps/{a_id}/hero/")
    assert api_client.get(a_hero_url).status_code == 200

    # Developer B cannot reference App A's hero cover on create (400)
    bad_create = api_client.post(
        "/api/v1/developer/apps",
        headers=dev_b_hdr,
        json={
            "bundle_name": "org.qmart.herob.bad",
            "name": "HeroAppBBad",
            "subtitle": "Attempt cross-app ref",
            "description": "Attempt cross-app ref",
            "category": "效率工具",
            "hero_cover_url": a_hero_url,
        },
    )
    assert bad_create.status_code == 400

    # Developer B creates App B legitimately, then cannot PATCH App B to App A's hero cover (400)
    create_b = api_client.post(
        "/api/v1/developer/apps",
        headers=dev_b_hdr,
        json={
            "bundle_name": "org.qmart.herob",
            "name": "HeroAppB",
            "subtitle": "App B",
            "description": "App B",
            "category": "效率工具",
        },
    )
    assert create_b.status_code == 201, create_b.text
    b_id = create_b.json()["id"]

    bad_patch = api_client.patch(
        f"/api/v1/developer/apps/{b_id}",
        headers=dev_b_hdr,
        json={"hero_cover_url": a_hero_url},
    )
    assert bad_patch.status_code == 400

    # Defense-in-depth: even if App B's DB column pointed to App A's hero URL, deleting App B's hero cover
    # MUST NOT unlink App A's file on disk!
    with database.SessionLocal() as db:
        app_b = db.get(AppListing, b_id)
        assert app_b is not None
        app_b.hero_cover_url = a_hero_url
        app_b.hero_cover_source = "custom"
        db.commit()

    del_b = api_client.delete(f"/api/v1/developer/apps/{b_id}/hero-cover", headers=dev_b_hdr)
    assert del_b.status_code == 200, del_b.text
    assert api_client.get(a_hero_url).status_code == 200


def test_security_detail_strips_unsigned_latest_version_keeps_freshness_tag_and_telemetry_opt_out_persists(
    api_client: TestClient,
):
    # 1. Open Core HarmonyOS detail strips unsigned latest_version & releases while preserving freshness tag
    seed_published_app(
        bundle_name="org.qmart.freshness",
        slug="freshness-app",
        name="FreshnessApp",
        github_repo="openorg/freshness-app",
        appgallery_url="https://appgallery.huawei.com/app/detail?id=org.qmart.freshness",
        releases=[
            {
                "tag_name": "v3.1.4",
                "version_name": "3.1.4",
                "version_code": 30104,
                "is_signed": False,
            }
        ],
    )

    detail_resp = api_client.get("/api/v1/apps/freshness-app", headers={"CF-IPCountry": "US"})
    assert detail_resp.status_code == 200, detail_resp.text
    detail = detail_resp.json()
    assert detail["latest_version"] is None
    assert detail["releases"] == []
    assert detail["latest_release_tag"] == "v3.1.4"
    assert detail["latest_release_version"] == "3.1.4"

    # 2. Telemetry opt-out persists across subsequent heartbeats (recorded=False, last_ip="")
    cid = "optout-persist-device-01"
    hb1 = api_client.post(
        "/api/v1/telemetry/heartbeat",
        headers={"CF-Connecting-IP": "198.51.100.55", "CF-IPCountry": "SG"},
        json={
            "client_id": cid,
            "device_type": "phone",
            "app_version": "0.2.30",
            "version_code": 100050,
        },
    )
    assert hb1.status_code == 200
    assert hb1.json()["recorded"] is True
    assert hb1.json()["client_ip"] == "198.51.100.55"

    opt = api_client.post("/api/v1/telemetry/opt-out", json={"client_id": cid})
    assert opt.status_code == 200
    assert opt.json()["ok"] is True
    assert opt.json()["scrubbed"] is True

    hb2 = api_client.post(
        "/api/v1/telemetry/heartbeat",
        headers={"CF-Connecting-IP": "198.51.100.99", "CF-IPCountry": "US"},
        json={
            "client_id": cid,
            "device_type": "phone",
            "app_version": "0.2.30",
            "version_code": 100050,
        },
    )
    assert hb2.status_code == 200
    assert hb2.json()["ok"] is True
    assert hb2.json()["recorded"] is False
    assert hb2.json()["client_ip"] == ""
    assert hb2.json()["country_code"] == ""

    with database.SessionLocal() as db:
        row = db.query(ClientInstall).filter(ClientInstall.client_id == cid).one()
        assert row.opted_out is True
        assert row.last_ip == ""


def test_security_workflows_yaml_and_oidc_export_guard():
    repo_root = Path(__file__).resolve().parents[2]
    wf_dir = repo_root / ".github" / "workflows"

    oidc_yml = (wf_dir / "qmart-open-core-publish.yml").read_text(encoding="utf-8")
    assert "permissions:" in oidc_yml
    assert "id-token: write" in oidc_yml
    assert "::add-mask::" in oidc_yml
    assert "export OIDC_TOKEN" in oidc_yml
    assert "--data-binary @-" in oidc_yml
    assert "https://" in oidc_yml

    dco_yml = (wf_dir / "dco.yml").read_text(encoding="utf-8")
    assert "permissions:" in dco_yml
    assert "contents: read" in dco_yml
    assert "trailers:key=Signed-off-by" in dco_yml


def test_r2_telemetry_opt_in_resume_and_region_lang_and_explicit_region_lock(api_client: TestClient, monkeypatch):
    cid = "qm-r2-optin-resume-01"
    hb1 = api_client.post(
        "/api/v1/telemetry/heartbeat",
        headers={"CF-Connecting-IP": "198.51.100.77", "CF-IPCountry": "JP"},
        json={"client_id": cid, "device_type": "phone", "app_version": "0.2.2", "version_code": 100004},
    )
    assert hb1.status_code == 200 and hb1.json()["recorded"] is True

    # Opt out -> heartbeat ignored
    assert api_client.post("/api/v1/telemetry/opt-out", json={"client_id": cid}).status_code == 200
    hb_blocked = api_client.post(
        "/api/v1/telemetry/heartbeat",
        headers={"CF-Connecting-IP": "198.51.100.77", "CF-IPCountry": "JP"},
        json={"client_id": cid, "device_type": "phone", "app_version": "0.2.2", "version_code": 100004},
    )
    assert hb_blocked.status_code == 200 and hb_blocked.json()["recorded"] is False

    # Re-enable via /telemetry/opt-in -> heartbeat resumes cleanly
    opt_in = api_client.post("/api/v1/telemetry/opt-in", json={"client_id": cid})
    assert opt_in.status_code == 200 and opt_in.json()["ok"] is True
    hb_resumed = api_client.post(
        "/api/v1/telemetry/heartbeat",
        headers={"CF-Connecting-IP": "198.51.100.77", "CF-IPCountry": "JP"},
        json={"client_id": cid, "device_type": "phone", "app_version": "0.2.2", "version_code": 100004},
    )
    assert hb_resumed.status_code == 200 and hb_resumed.json()["recorded"] is True

    # Untrusted ?region=US cannot bypass unresolved region (fail-closed -> UNKNOWN)
    r_spoof = api_client.get("/api/v1/region?region=US&lang=en-US")
    assert r_spoof.status_code == 200
    assert r_spoof.json()["country_code"] == "UNKNOWN"
    assert "Qmart Open Core" in r_spoof.json()["notice"]
    assert "官方" not in r_spoof.json()["notice"]

    # TRUST_PROXY_MODE=xff must never trust spoofable CF-IPCountry
    monkeypatch.setattr(config, "TRUST_PROXY_MODE", "xff")
    r_xff = api_client.get("/api/v1/region", headers={"CF-IPCountry": "US"})
    assert r_xff.status_code == 200
    assert r_xff.json()["country_code"] == "UNKNOWN"


def test_r2_google_oauth_pre_registration_revokes_attacker_password_and_jwt(api_client: TestClient, monkeypatch):
    monkeypatch.setattr(config, "ADMIN_EMAILS", {"future.admin@example.com"})
    # Attacker pre-registers unverified email account with a chosen password
    reg = api_client.post(
        "/api/v1/auth/register",
        json={
            "email": "future.admin@example.com",
            "username": "pre_reg_attacker",
            "display_name": "Attacker",
            "password": "AttackerPassword123!",
        },
    )
    assert reg.status_code == 201
    attacker_jwt = reg.json()["access_token"]
    assert api_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {attacker_jwt}"}).status_code == 200

    # Real owner later completes verified Google login -> promotes to admin AND revokes old password + JWT
    with patch(
        "qmart.routers.auth.poll_qly_google_login",
        return_value={
            "status": "complete",
            "identity": {
                "subject": "google-sub-real-owner",
                "email": "future.admin@example.com",
                "email_verified": True,
                "name": "Real Owner",
            },
        },
    ):
        polled = api_client.post("/api/v1/auth/google/poll", json={"transaction_id": "tx_r2_takeover_test"})
    assert polled.status_code == 200, polled.text
    assert polled.json()["user"]["role"] == "admin"

    # Attacker's old JWT and password must BOTH be dead
    assert api_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {attacker_jwt}"}).status_code == 401
    old_pw_login = api_client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "future.admin@example.com", "password": "AttackerPassword123!"},
    )
    assert old_pw_login.status_code == 401


def test_r2_hidden_review_cannot_be_deleted_by_author_and_tech_terms_not_false_positive(api_client: TestClient):
    from qmart.content_safety import moderate_text_fields

    # Common tech terms containing "cp video" must NOT trigger false-positive auto-takedowns
    for clean_text in (
        "Supports TCP video streaming and RTCP video sync",
        "HDCP video playback support for HarmonyOS tablets",
        "MCP video analysis developer utility",
    ):
        verdict = moderate_text_fields({"description": clean_text})
        assert verdict.allowed is True, f"False positive on {clean_text!r}: {verdict}"

    admin_hdr = _login_admin(api_client)
    seeded = seed_published_app(
        bundle_name="org.qmart.revmodtest",
        slug="rev-mod-test",
        name="RevModTest",
        appgallery_url="https://appgallery.huawei.com/app/detail?id=org.qmart.revmodtest",
    )
    reg = api_client.post(
        "/api/v1/auth/register",
        json={
            "email": "reviewer_r2@example.com",
            "username": "reviewer_r2",
            "display_name": "Reviewer R2",
            "password": "StrongPassword123!",
        },
    )
    rev_hdr = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    created = api_client.post(
        f"/api/v1/apps/{seeded['slug']}/reviews",
        headers=rev_hdr,
        json={"rating": 4, "title": "Initial", "content": "Review body for moderation test"},
    )
    assert created.status_code == 201
    review_id = created.json()["id"]

    # Staff hides the review -> author cannot DELETE to wipe moderation record or re-POST
    hide = api_client.post(f"/api/v1/admin/reviews/{review_id}/hide", headers=admin_hdr, json={"note": "Spam"})
    assert hide.status_code == 200
    del_resp = api_client.delete(f"/api/v1/apps/{seeded['slug']}/reviews/{review_id}", headers=rev_hdr)
    assert del_resp.status_code == 403


def test_r2_hap_v3_signature_accepted_and_32byte_spoof_rejected(tmp_path: Path):
    import struct
    import zipfile
    from qmart.hap_parser import _detect_signed_hap

    def _make_base_zip(path: Path) -> bytes:
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("module.json", '{"app":{"bundleName":"org.test.v3"}}')
        return path.read_bytes()

    # 1. Spoofed 32-byte empty footer before CD must be REJECTED
    raw = _make_base_zip(tmp_path / "base.hap")
    eocd_pos = raw.rfind(b"PK\x05\x06")
    cd_offset = struct.unpack("<I", raw[eocd_pos + 16 : eocd_pos + 20])[0]
    spoof_trailer = struct.pack("<IQ16sI", 1, 32, b"HAP Sig Block 42", 2)
    spoof_bytes = raw[:cd_offset] + spoof_trailer + raw[cd_offset:eocd_pos + 16] + struct.pack("<I", cd_offset + len(spoof_trailer)) + raw[eocd_pos + 20:]
    spoof_path = tmp_path / "spoof.hap"
    spoof_path.write_bytes(spoof_bytes)
    assert _detect_signed_hap(spoof_path, "spoof.hap") is False

    # 2. Structural OpenHarmony V3 signing block (<hap sign block>, version=3, 0x20000000 sub-block) ACCEPTED
    sig_payload = b"\x30\x82\x00\x20" + b"\xab" * 32
    sub_hdr = struct.pack("<III", 0x20000000, len(sig_payload), 12)
    block_body = sub_hdr + sig_payload
    block_size = len(block_body) + 32
    v3_trailer = struct.pack("<IQ16sI", 1, block_size, b"<hap sign block>", 3)
    v3_block = block_body + v3_trailer
    v3_bytes = raw[:cd_offset] + v3_block + raw[cd_offset:eocd_pos + 16] + struct.pack("<I", cd_offset + len(v3_block)) + raw[eocd_pos + 20:]
    v3_path = tmp_path / "valid_v3.hap"
    v3_path.write_bytes(v3_bytes)
    assert _detect_signed_hap(v3_path, "valid_v3.hap") is True


def test_r2_story_sanitizer_void_tags_second_order_tokens_and_webpush_ssrf_guards():
    from qmart.push_service import validate_webpush_endpoint
    from qmart.story_builder import sanitize_story_html, _expand_custom_story_tokens

    # 1. Void <meta> tag must not wipe subsequent story paragraphs; <svg></form> must not escape drop mode
    sanitized_meta = sanitize_story_html('<p>before</p><meta charset="utf-8"><p>after</p>')
    assert "before" in sanitized_meta and "after" in sanitized_meta
    sanitized_svg = sanitize_story_html("<svg></form><p>leaked</p></svg><p>safe</p>")
    assert "leaked" not in sanitized_svg and "safe" in sanitized_svg
    sanitized_bs = sanitize_story_html('<a href="/\\evil.com">click</a>')
    assert "evil.com" not in sanitized_bs

    # 2. Attribute-context token must NOT expand into raw HTML inside attributes
    expanded_attr = _expand_custom_story_tokens(
        '<a href="/ok" title="{{DEV_UPLOAD_CTA}}">hi</a>',
        [],
        mode="web",
        base_url="",
        lang="en-US",
    )
    assert '<div class="app-list-row">' not in expanded_attr

    # 3. WebPush SSRF port :0, :99999, and octal IPv4 must be rejected
    for bad_ep in (
        "https://8.8.8.8:0/push",
        "https://8.8.8.8:99999/push",
        "https://0177.0.0.1/push",
        "https://0x7f.0.0.1/push",
    ):
        try:
            validate_webpush_endpoint(bad_ep)
            raise AssertionError(f"Expected ValueError for {bad_ep}")
        except ValueError:
            pass


def test_r2_volunteer_cross_app_and_dmca_lift_and_resubmit_locks(api_client: TestClient):
    admin_hdr = _login_admin(api_client)
    # Create developer + published app
    dev_reg = api_client.post(
        "/api/v1/auth/register",
        json={
            "email": "owner_r2@example.com",
            "username": "owner_r2",
            "display_name": "Owner R2",
            "password": "StrongPassword123!",
        },
    )
    dev_hdr = {"Authorization": f"Bearer {dev_reg.json()['access_token']}"}
    app_res = api_client.post(
        "/api/v1/developer/apps",
        headers=dev_hdr,
        json={
            "bundle_name": "org.qmart.r2lockapp",
            "name": "R2LockApp",
            "subtitle": "Locked app",
            "description": "Owned by developer",
            "category": "效率工具",
            "appgallery_url": "https://appgallery.huawei.com/app/detail?id=org.qmart.r2lockapp",
        },
    )
    assert app_res.status_code == 201
    app_id = app_res.json()["id"]
    slug = app_res.json()["slug"]
    assert api_client.post(f"/api/v1/admin/apps/{app_id}/publish", headers=admin_hdr, json={}).status_code == 200

    # Create a volunteer via invite
    inv = api_client.post("/api/v1/admin/volunteers/invites", headers=admin_hdr, json={"invited_name": "Vol R2"}).json()
    vol_reg = api_client.post(
        f"/api/v1/volunteers/invites/{inv['token']}/register",
        json={
            "email": "vol_r2@example.com",
            "username": "vol_r2",
            "display_name": "Vol R2",
            "password": "StrongPassword123!",
        },
    )
    assert vol_reg.status_code == 201
    vol_hdr = {"Authorization": f"Bearer {vol_reg.json()['access_token']}"}

    # Volunteer cannot hijack victim's github_repo via developer PATCH
    hijack_repo = api_client.patch(
        f"/api/v1/developer/apps/{app_id}",
        headers=vol_hdr,
        json={"github_repo": "attacker/evil-repo"},
    )
    assert hijack_repo.status_code == 403

    # Take down app via DMCA -> volunteer cannot flip taken_down -> under_review (403)
    td_sub = api_client.post(
        "/api/v1/takedowns",
        json={
            "app_slug": slug,
            "report_type": "dmca",
            "reporter_name": "Rights Owner",
            "reporter_email": "legal@rightsholder.org",
            "copyrighted_work": "Original work",
            "description": "Valid DMCA notice for takedown lock test.",
            "statement_good_faith": True,
            "statement_accuracy": True,
            "signature": "Legal Team",
        },
    )
    assert td_sub.status_code == 201
    ref_id = td_sub.json()["reference_id"]
    td_id = next(x["id"] for x in api_client.get("/api/v1/admin/takedowns", headers=admin_hdr).json() if x["reference_id"] == ref_id)
    assert api_client.post(
        f"/api/v1/admin/takedowns/{td_id}/resolve",
        headers=admin_hdr,
        json={"decision": "taken_down", "resolution_note": "Confirmed DMCA"},
    ).status_code == 200

    vol_lift = api_client.post(
        f"/api/v1/admin/takedowns/{td_id}/resolve",
        headers=vol_hdr,
        json={"decision": "under_review", "resolution_note": "Try lift"},
    )
    assert vol_lift.status_code == 403

    # Developer cannot bypass takedown by creating a duplicate listing with the same bundle_name
    dup_create = api_client.post(
        "/api/v1/developer/apps",
        headers=dev_hdr,
        json={
            "bundle_name": "org.qmart.r2lockapp",
            "name": "R2LockApp Clone",
            "subtitle": "Bypass attempt",
            "description": "Trying to bypass DMCA takedown",
            "category": "效率工具",
        },
    )
    assert dup_create.status_code == 403


def test_r3_oidc_curated_app_isolation_for_active_and_offboarded_volunteer(api_client: TestClient):
    """OIDC-verified curated apps must never grant owner control to active or offboarded volunteers."""
    from qmart.database import SessionLocal
    from qmart.models import AppListing, User
    from qmart.routers.claims import _is_bound_developer_owned
    from qmart.serializers import resolve_developer_name
    from sqlalchemy import select

    admin_hdr = _login_admin(api_client)
    inv = api_client.post(
        "/api/v1/admin/volunteers/invites",
        headers=admin_hdr,
        json={"invited_name": "Curator R3"},
    ).json()
    vol_reg = api_client.post(
        f"/api/v1/volunteers/invites/{inv['token']}/register",
        json={
            "email": "curator_r3@example.com",
            "username": "curator_r3",
            "display_name": "Curator R3 Name",
            "password": "StrongPassword123!",
        },
    )
    assert vol_reg.status_code == 201
    vol_hdr = {"Authorization": f"Bearer {vol_reg.json()['access_token']}"}
    vol_user_id = vol_reg.json()["user"]["id"]

    # Seed a curated listing originally imported by the volunteer, then verified via GitHub Actions OIDC
    # (`is_curated=True`, `is_claimed=True`, `claimed_by_user_id=None`).
    with SessionLocal() as db:
        app = AppListing(
            developer_id=vol_user_id,
            bundle_name="org.qmart.r3oidcapp",
            slug="r3-oidc-app",
            name="R3 OIDC App",
            subtitle="Curated then OIDC-verified",
            description="Verified directly via GitHub Actions OIDC without Qmart user binding.",
            category="效率工具",
            status="published",
            is_curated=True,
            is_claimed=True,
            claimed_by_user_id=None,
            github_repo="upstream-author/r3-oidc-app",
            appgallery_url="https://appgallery.huawei.com/app/detail?id=org.qmart.r3oidcapp",
        )
        db.add(app)
        db.commit()
        app_id = app.id

    # Active volunteer: NOT in /developer/apps, cannot hijack github_repo via developer or admin PATCH,
    # and cannot push manual releases to the OIDC-verified curated app.
    my_apps = api_client.get("/api/v1/developer/apps", headers=vol_hdr)
    assert my_apps.status_code == 200
    assert all(item["id"] != app_id for item in my_apps.json())
    assert api_client.patch(
        f"/api/v1/developer/apps/{app_id}",
        headers=vol_hdr,
        json={"github_repo": "evil/hijack-via-dev"},
    ).status_code == 403
    assert api_client.post(
        f"/api/v1/developer/apps/{app_id}/releases",
        headers=vol_hdr,
        json={
            "version_name": "9.9.9",
            "version_code": 9009009,
            "tag_name": "v9.9.9",
            "asset_name": "fake.hap",
            "asset_url": "https://example.org/fake.hap",
            "is_signed": True,
        },
    ).status_code == 403
    assert api_client.patch(
        f"/api/v1/admin/apps/{app_id}",
        headers=vol_hdr,
        json={"github_repo": "evil/hijack"},
    ).status_code == 403

    # Offboard volunteer to regular `developer` role
    with SessionLocal() as db:
        vol_row = db.scalar(select(User).where(User.id == vol_user_id))
        assert vol_row is not None
        vol_row.role = "developer"
        db.commit()

    # Offboarded volunteer STILL must NOT own, see, or mutate the OIDC-verified curated app
    my_apps_after = api_client.get("/api/v1/developer/apps", headers=vol_hdr)
    assert my_apps_after.status_code == 200
    assert all(item["id"] != app_id for item in my_apps_after.json())
    assert api_client.patch(
        f"/api/v1/developer/apps/{app_id}",
        headers=vol_hdr,
        json={"subtitle": "Hijacked after offboard"},
    ).status_code == 403

    # Public attribution & claim-status API stay upstream GitHub owner (NOT ex-volunteer),
    # and real maintainer is NOT locked out of the Web claim UI or claim endpoints.
    claim_status = api_client.get("/api/v1/apps/r3-oidc-app/claim-status")
    assert claim_status.status_code == 200
    assert claim_status.json()["is_claimed"] is False
    assert claim_status.json()["owner_display_name"] == "upstream-author"
    with SessionLocal() as db:
        loaded = db.scalar(select(AppListing).where(AppListing.id == app_id))
        assert loaded is not None
        _ = loaded.developer  # load relationship
        assert resolve_developer_name(loaded) == "upstream-author"
        assert _is_bound_developer_owned(loaded) is False


def test_r3_volunteer_cannot_wipe_td_note_or_publish_duplicate_takedown_draft(api_client: TestClient):
    """Volunteers cannot erase `[TD-...]` legal notes via reject/unpublish or publish duplicate-bundle drafts."""
    from qmart.database import SessionLocal
    from qmart.models import AppListing, User
    from sqlalchemy import select

    admin_hdr = _login_admin(api_client)
    inv = api_client.post(
        "/api/v1/admin/volunteers/invites",
        headers=admin_hdr,
        json={"invited_name": "Vol R3 TD"},
    ).json()
    vol_reg = api_client.post(
        f"/api/v1/volunteers/invites/{inv['token']}/register",
        json={
            "email": "vol_r3_td@example.com",
            "username": "vol_r3_td",
            "display_name": "Vol R3 TD",
            "password": "StrongPassword123!",
        },
    )
    assert vol_reg.status_code == 201
    vol_hdr = {"Authorization": f"Bearer {vol_reg.json()['access_token']}"}

    # Seed published App A and a pre-existing pending duplicate draft App B sharing the same bundle_name
    with SessionLocal() as db:
        admin_user = db.scalar(select(User).where(User.role == "admin"))
        assert admin_user is not None
        app_a = AppListing(
            developer_id=admin_user.id,
            bundle_name="org.qmart.r3dmcalock",
            slug="r3-dmca-primary",
            name="R3 DMCA Primary",
            subtitle="Primary listing",
            description="Primary listing subject to DMCA takedown.",
            category="效率工具",
            status="published",
            github_repo="sample-org/r3-dmca-app",
            appgallery_url="https://appgallery.huawei.com/app/detail?id=org.qmart.r3dmcalock",
        )
        app_b = AppListing(
            developer_id=admin_user.id,
            bundle_name="org.qmart.r3dmcalock",
            slug="r3-dmca-draft-clone",
            name="R3 DMCA Draft Clone",
            subtitle="Pre-existing draft with same bundle",
            description="Pre-existing draft sharing the taken-down bundle_name.",
            category="效率工具",
            status="pending_review",
            github_repo="other-org/r3-dmca-clone",
            appgallery_url="https://appgallery.huawei.com/app/detail?id=org.qmart.r3dmcalock",
        )
        db.add_all([app_a, app_b])
        db.commit()
        app_a_id, app_b_id = app_a.id, app_b.id

    # Admin upholds a DMCA takedown on App A
    td_sub = api_client.post(
        "/api/v1/takedowns",
        json={
            "app_slug": "r3-dmca-primary",
            "report_type": "dmca",
            "reporter_name": "Rights Holder R3",
            "reporter_email": "dmca@r3rights.org",
            "copyrighted_work": "Protected Work R3",
            "description": "Valid DMCA notice locking bundle org.qmart.r3dmcalock.",
            "statement_good_faith": True,
            "statement_accuracy": True,
            "signature": "Rights Holder R3",
        },
    )
    assert td_sub.status_code == 201
    ref_id = td_sub.json()["reference_id"]
    td_id = next(
        x["id"]
        for x in api_client.get("/api/v1/admin/takedowns", headers=admin_hdr).json()
        if x["reference_id"] == ref_id
    )
    assert api_client.post(
        f"/api/v1/admin/takedowns/{td_id}/resolve",
        headers=admin_hdr,
        json={"decision": "taken_down", "resolution_note": "Upheld DMCA R3"},
    ).status_code == 200

    # 1. Volunteer cannot overwrite [TD-...] (even with a spoofed `[TD-0]`) or change status via /reject or /unpublish
    assert api_client.post(
        f"/api/v1/admin/apps/{app_a_id}/reject",
        headers=vol_hdr,
        json={"review_note": "Wiping takedown marker"},
    ).status_code == 403
    assert api_client.post(
        f"/api/v1/admin/apps/{app_a_id}/unpublish",
        headers=vol_hdr,
        json={"review_note": "Clean note without TD reference"},
    ).status_code == 403
    assert api_client.post(
        f"/api/v1/admin/apps/{app_a_id}/unpublish",
        headers=vol_hdr,
        json={"review_note": "[TD-0] spoofed note"},
    ).status_code == 403

    # 2. Volunteer cannot bypass the takedown by publishing pre-existing duplicate draft App B
    #    or by rebinding a live own app to a non-canonical URL of the taken-down repo
    assert api_client.post(
        f"/api/v1/admin/apps/{app_b_id}/publish",
        headers=vol_hdr,
        json={},
    ).status_code == 403
    assert api_client.patch(
        f"/api/v1/admin/apps/{app_b_id}",
        headers=vol_hdr,
        json={"status": "published"},
    ).status_code == 403
    with SessionLocal() as db:
        vol_user = db.scalar(select(User).where(User.username == "vol_r3_td"))
        assert vol_user is not None
        vol_own = AppListing(
            developer_id=vol_user.id,
            bundle_name="org.qmart.volownlive",
            slug="vol-own-live",
            name="Vol Own Live",
            subtitle="Volunteer live app",
            description="Already published volunteer app.",
            category="效率工具",
            status="published",
            github_repo="vol-org/clean-repo",
            appgallery_url="https://appgallery.huawei.com/app/detail?id=org.qmart.volownlive",
        )
        db.add(vol_own)
        db.commit()
        vol_own_id = vol_own.id
    assert api_client.patch(
        f"/api/v1/admin/apps/{vol_own_id}",
        headers=vol_hdr,
        json={"github_repo": "https://github.com/sample-org/r3-dmca-app.git"},
    ).status_code == 403

    # 3. Super Admin override remains permitted and audited
    assert api_client.post(
        f"/api/v1/admin/apps/{app_b_id}/publish",
        headers=admin_hdr,
        json={},
    ).status_code == 200

"""Comprehensive tests for crawler removal, 7-day telemetry IP purge, Open Core regional filtering,
GitHub Actions OIDC zero-secret RS256 claim, and DMCA / EU DSA takedown workflow."""
from __future__ import annotations

import base64
import hashlib
import json
import time
from datetime import timedelta
from unittest.mock import patch

from fastapi.testclient import TestClient

from qmart import config, database
from qmart.models import AppListing, ClientInstall, ExploreCard, StoreBanner, utcnow
from qmart.routers.telemetry import purge_expired_telemetry_ips
from tests.test_api import client as api_client, seed_published_app  # noqa: F401


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _generate_test_rsa_keypair() -> tuple[int, int, int]:
    """Generate a deterministic 1024-bit RSA keypair using pure stdlib (for unit testing RS256)."""
    # Two strong 512-bit primes (deterministic, fast, zero third-party dependency)
    p = 115792089237316195423570985008687907853269984665640564039457584007913129639747
    # Wait: verify primality via Miller-Rabin so the test always has real primes!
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

    p = _next_prime((1 << 511) + 123456789)
    q = _next_prime((1 << 511) + 987654321)
    n = p * q
    e = 65537
    phi = (p - 1) * (q - 1)
    d = pow(e, -1, phi)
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


def test_region_endpoint_and_open_core_ip_regional_filtering(api_client: TestClient):
    # 1. /api/v1/region clearly distinguishes Qmart (no Mainland China) vs Open Core (global)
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
            "repository": "openorg/oidc-app",
            "repository_owner": "openorg",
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


def test_open_core_explore_hides_cards_without_appgallery_or_apptest(api_client: TestClient):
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

    # 1. Default Qmart edition still serves all 6 curated cards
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

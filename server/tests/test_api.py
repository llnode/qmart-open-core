from __future__ import annotations

import io
import json
import os
import struct
import zipfile
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient


def _make_png(width: int, height: int) -> bytes:
    ihdr_data = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    ihdr = struct.pack(">I", len(ihdr_data)) + b"IHDR" + ihdr_data + b"\x00\x00\x00\x00"
    idat_body = b"\x78\x9c\x63\x00\x00\x00\x02\x00\x01"
    idat = struct.pack(">I", len(idat_body)) + b"IDAT" + idat_body + b"\x00\x00\x00\x00"
    iend = struct.pack(">I", 0) + b"IEND" + b"\x00\x00\x00\x00"
    return b"\x89PNG\r\n\x1a\n" + ihdr + idat + iend


def _make_hap_bytes(
    *,
    bundle_name: str = "com.qmart.sample.notes",
    label: str = "QNotes",
    version_name: str = "2.1.0",
    version_code: int = 20100,
) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        module_json = {
            "app": {
                "bundleName": bundle_name,
                "versionCode": version_code,
                "versionName": version_name,
                "minAPIVersion": 12,
                "label": label,
                "icon": "$media:app_icon",
            },
            "module": {
                "name": "entry",
                "type": "entry",
                "mainElement": "EntryAbility",
                "deviceTypes": ["phone", "tablet", "2in1"],
                "abilities": [
                    {
                        "name": "EntryAbility",
                        "icon": "$media:app_icon",
                        "skills": [{"entities": ["entity.system.home"], "actions": ["action.system.home"]}],
                    }
                ],
                "requestPermissions": [
                    {"name": "ohos.permission.INTERNET"},
                    {"name": "ohos.permission.KEEP_BACKGROUND_RUNNING"},
                ],
            },
        }
        pack_info = {
            "summary": {
                "app": {
                    "bundleName": bundle_name,
                    "version": {"code": version_code, "name": version_name},
                }
            }
        }
        zf.writestr("module.json", json.dumps(module_json))
        zf.writestr("pack.info", json.dumps(pack_info))
        zf.writestr("resources/base/media/app_icon.png", _make_png(256, 256))
    return buf.getvalue()


def _make_app_bundle_bytes(hap_bytes: bytes) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("entry-default-unsigned.hap", hap_bytes)
    return buf.getvalue()


def _mp4_box(box_type: bytes, payload: bytes) -> bytes:
    return struct.pack(">I4s", 8 + len(payload), box_type) + payload


def _make_mp4(width: int, height: int, duration_sec: int = 30) -> bytes:
    ftyp = _mp4_box(b"ftyp", b"isom\x00\x00\x02\x00isomiso2mp41")
    timescale = 1000
    mvhd_payload = (
        struct.pack(">B3sIII", 0, b"\x00\x00\x00", 0, 0, timescale)
        + struct.pack(">I", duration_sec * timescale)
        + b"\x00" * 80
    )
    mvhd = _mp4_box(b"mvhd", mvhd_payload)
    tkhd_payload = b"\x00" * 76 + struct.pack(">II", width << 16, height << 16)
    tkhd = _mp4_box(b"tkhd", tkhd_payload)
    trak = _mp4_box(b"trak", tkhd)
    moov = _mp4_box(b"moov", mvhd + trak)
    return ftyp + moov


@pytest.fixture()
def client(tmp_path: Path):
    db_file = tmp_path / "test_qmart.db"
    storage_dir = tmp_path / "uploads"
    state_dir = tmp_path / "state"
    db_url = f"sqlite:///{db_file}"
    os.environ["QMART_DATABASE_URL"] = db_url
    os.environ["QMART_STORAGE_DIR"] = str(storage_dir)
    os.environ["QMART_STATE_DIR"] = str(state_dir)
    os.environ["QMART_ADMIN_EMAIL"] = "admin@qmart.test"
    os.environ["QMART_ADMIN_PASSWORD"] = "AdminPass123!"
    os.environ["QMART_UPDATE_CHECK_ENABLED"] = "0"
    os.environ["QMART_VAPID_KEYS_FILE"] = str(tmp_path / "vapid.json")

    import qmart.config as config_mod
    import qmart.database as db_mod
    import qmart.main as main_mod
    import qmart.push_service as push_mod
    import qmart.qly_google_auth as gauth_mod
    import qmart.routers.claims as claims_mod
    import qmart.routers.developer as dev_mod
    import qmart.routers.explore as explore_mod
    import qmart.routers.push as push_router_mod
    import qmart.routers.storefront as storefront_mod
    import qmart.routers.takedowns as takedowns_mod
    import qmart.update_checker as upd_mod

    config_mod.DATABASE_URL = db_url
    config_mod.STORAGE_DIR = storage_dir
    config_mod.STATE_DIR = state_dir
    config_mod.BOOTSTRAP_ADMIN_EMAIL = "admin@qmart.test"
    config_mod.BOOTSTRAP_ADMIN_PASSWORD = "AdminPass123!"
    config_mod.UPDATE_CHECK_ENABLED = False
    config_mod.VAPID_KEYS_FILE = tmp_path / "vapid.json"
    push_mod.VAPID_KEYS_FILE = tmp_path / "vapid.json"
    push_mod._vapid_cache = None
    upd_mod.UPDATE_CHECK_ENABLED = False
    gauth_mod.STATE_DIR = state_dir
    gauth_mod._pending.clear()
    push_router_mod._MEOW_NICK_LAST_SENT.clear()
    push_router_mod._MEOW_IP_TIMESTAMPS.clear()
    push_router_mod._TEST_PUSH_LAST_SENT.clear()
    push_router_mod._QMART_LATEST_LAST_REFRESH_MONO = 0.0
    takedowns_mod._TAKEDOWN_IP_TIMESTAMPS.clear()
    claims_mod._OIDC_JTI_CACHE.clear()

    db_mod.engine.dispose()
    db_mod.engine = db_mod._make_engine(db_url)
    db_mod.SessionLocal.configure(bind=db_mod.engine)
    main_mod.engine = db_mod.engine
    main_mod.STORAGE_DIR = storage_dir
    main_mod.BOOTSTRAP_ADMIN_EMAIL = "admin@qmart.test"
    main_mod.BOOTSTRAP_ADMIN_PASSWORD = "AdminPass123!"
    dev_mod.STORAGE_DIR = storage_dir
    explore_mod.STORAGE_DIR = storage_dir
    storefront_mod.STORAGE_DIR = storage_dir

    app = main_mod.create_app()
    with TestClient(app) as tc:
        yield tc


def test_qly_google_login_and_manual_hap_app_upload_wizard(client: TestClient):
    # 1. Google Sign-In via Qly account.qabc.net relay
    with patch(
        "qmart.routers.auth.start_qly_google_login",
        return_value={
            "transaction_id": "tx_google_12345678",
            "authorization_url": "https://account.qabc.net/authorize/tx_google_12345678",
            "expires_at": 1999999999000,
        },
    ):
        start_resp = client.post("/api/v1/auth/google/start")
        assert start_resp.status_code == 201
        tx_id = start_resp.json()["transaction_id"]

    with patch("qmart.routers.auth.poll_qly_google_login", return_value={"status": "pending"}):
        p1 = client.post("/api/v1/auth/google/poll", json={"transaction_id": tx_id})
        assert p1.status_code == 200
        assert p1.json()["status"] == "pending"

    with patch(
        "qmart.routers.auth.poll_qly_google_login",
        return_value={
            "status": "complete",
            "identity": {
                "subject": "google-sub-999",
                "email": "alice.dev@gmail.com",
                "name": "Alice Harmony",
                "picture": "https://lh3.googleusercontent.com/a/example",
            },
        },
    ):
        p2 = client.post("/api/v1/auth/google/poll", json={"transaction_id": tx_id})
        assert p2.status_code == 200, p2.text
        body = p2.json()
        assert body["status"] == "complete"
        assert body["user"]["email"] == "alice.dev@gmail.com"
        assert body["user"]["display_name"] == "Alice Harmony"
        assert body["user"]["avatar_url"] == "https://lh3.googleusercontent.com/a/example"
        assert body["user"]["auth_provider"] == "google"
        dev_headers = {"Authorization": f"Bearer {body['access_token']}"}

    # 2. Step 1 (Manual .app archive upload): auto-parses bundleName, icon, permissions, devices
    hap_bytes = _make_hap_bytes()
    app_bundle = _make_app_bundle_bytes(hap_bytes)
    up_resp = client.post(
        "/api/v1/developer/apps/upload-package",
        headers=dev_headers,
        data={
            "subtitle": "三端原生笔记",
            "description": "完整应用说明",
            "category": "效率工具",
            "release_notes": "首个版本发布",
        },
        files={"file": ("QNotes-2.1.0.app", app_bundle, "application/octet-stream")},
    )
    assert up_resp.status_code == 201, up_resp.text
    app_data = up_resp.json()
    app_id = app_data["id"]
    assert app_data["bundle_name"] == "com.qmart.sample.notes"
    assert app_data["name"] == "QNotes"
    assert app_data["min_api_version"] == 12
    assert app_data["icon_url"] is not None
    assert set(app_data["supported_devices"]) == {"phone", "tablet", "pc_2in1"}
    perm_names = [p["name"] for p in app_data["permissions"]]
    assert "ohos.permission.INTERNET" in perm_names
    assert app_data["releases"][0]["package_kind"] == "app"
    assert len(app_data["releases"][0]["sha256"]) == 64

    # 3. Step 2: upload 10 phone screenshots (11th rejected) + tablet + pc + video
    for i in range(10):
        r = client.post(
            f"/api/v1/developer/apps/{app_id}/media/image",
            headers=dev_headers,
            data={"device_type": "phone"},
            files={"file": (f"p{i}.png", _make_png(1080, 1920), "image/png")},
        )
        assert r.status_code == 201
    r11 = client.post(
        f"/api/v1/developer/apps/{app_id}/media/image",
        headers=dev_headers,
        data={"device_type": "phone"},
        files={"file": ("p11.png", _make_png(1080, 1920), "image/png")},
    )
    assert r11.status_code == 400

    assert client.post(
        f"/api/v1/developer/apps/{app_id}/media/image",
        headers=dev_headers,
        data={"device_type": "tablet"},
        files={"file": ("tab.png", _make_png(2560, 1600), "image/png")},
    ).status_code == 201
    assert client.post(
        f"/api/v1/developer/apps/{app_id}/media/image",
        headers=dev_headers,
        data={"device_type": "pc_2in1"},
        files={"file": ("pc.png", _make_png(2560, 1440), "image/png")},
    ).status_code == 201
    assert client.post(
        f"/api/v1/developer/apps/{app_id}/media/video",
        headers=dev_headers,
        data={"device_type": "universal"},
        files={"file": ("demo.mp4", _make_mp4(1920, 1080, 30), "video/mp4")},
    ).status_code == 201

    # 4. Step 3: submit & Admin publish
    sub = client.post(f"/api/v1/developer/apps/{app_id}/submit", headers=dev_headers)
    assert sub.status_code == 200
    assert sub.json()["status"] == "pending_review"

    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "admin@qmart.test", "password": "AdminPass123!"},
    )
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
    pub = client.post(
        f"/api/v1/admin/apps/{app_id}/publish",
        headers=admin_headers,
        json={"is_featured": True, "featured_rank": 1},
    )
    assert pub.status_code == 200
    assert pub.json()["status"] == "published"


def test_github_import_readme_hap_icon_and_trusted_auto_publish(client: TestClient):
    from qmart.github_collector import CollectedRelease, GitHubRepoOverview
    from qmart.hap_parser import ParsedPackage

    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "admin@qmart.test", "password": "AdminPass123!"},
    )
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    fake_overview = GitHubRepoOverview(
        repo="open-hm/qreader",
        name="qreader",
        description="原生鸿蒙开源阅读器",
        readme_markdown="# QReader\n支持手机、平板、鸿蒙 PC 的高性能阅读器。",
    )
    fake_v1 = [
        CollectedRelease(
            github_release_id=1,
            tag_name="v1.0.0",
            version_name="1.0.0",
            version_code=10000,
            release_notes="首次开源发布",
            is_prerelease=False,
            asset_name="qreader-1.0.0-unsigned.hap",
            asset_url="https://github.com/open-hm/qreader/releases/download/v1.0.0/qreader-1.0.0-unsigned.hap",
            asset_size=9_000_000,
            published_at=None,
        )
    ]
    fake_parsed = ParsedPackage(
        bundle_name="com.openhm.qreader",
        display_name="QReader",
        version_name="1.0.0",
        version_code=10000,
        min_api_version=12,
        device_types=["phone", "tablet", "pc_2in1"],
        permissions=["ohos.permission.INTERNET"],
        package_kind="hap",
        file_size=9_000_000,
        sha256="a" * 64,
        is_signed=False,
        icon_bytes=_make_png(256, 256),
        icon_mime="image/png",
    )

    with (
        patch("qmart.routers.developer.fetch_github_repo_overview", return_value=fake_overview),
        patch("qmart.routers.developer.fetch_github_releases", return_value=fake_v1),
        patch("qmart.routers.developer.download_and_inspect_github_asset", return_value=fake_parsed),
    ):
        imp = client.post(
            "/api/v1/admin/apps/import-github",
            headers=admin_headers,
            json={"github_repo": "https://github.com/open-hm/qreader", "auto_publish_github": True},
        )
        assert imp.status_code == 201, imp.text
        data = imp.json()
        app_id = data["id"]
        assert data["bundle_name"] == "com.openhm.qreader"
        assert data["name"] == "QReader"
        assert "# QReader" in data["description"]
        assert data["icon_url"] is not None
        assert data["is_curated"] is True
        assert data["auto_publish_github"] is True

    # Publish app (trusted GitHub source enabled)
    pub = client.post(f"/api/v1/admin/apps/{app_id}/publish", headers=admin_headers, json={"auto_publish_github": True})
    assert pub.status_code == 200

    # New GitHub Release arrives -> auto-publishes seamlessly!
    fake_v2 = [
        CollectedRelease(
            github_release_id=2,
            tag_name="v1.1.0",
            version_name="1.1.0",
            version_code=10100,
            release_notes="支持鸿蒙 PC 快捷键",
            is_prerelease=False,
            asset_name="qreader-1.1.0-unsigned.hap",
            asset_url="https://github.com/open-hm/qreader/releases/download/v1.1.0/qreader-1.1.0-unsigned.hap",
            asset_size=9_500_000,
            published_at=None,
        )
    ] + fake_v1
    fake_parsed_v2 = ParsedPackage(
        bundle_name="com.openhm.qreader",
        display_name="QReader",
        version_name="1.1.0",
        version_code=10100,
        min_api_version=12,
        device_types=["phone", "tablet", "pc_2in1"],
        permissions=["ohos.permission.INTERNET"],
        package_kind="hap",
        file_size=9_500_000,
        sha256="b" * 64,
        is_signed=False,
    )
    with (
        patch("qmart.routers.developer.fetch_github_releases", return_value=fake_v2),
        patch("qmart.routers.developer.download_and_inspect_github_asset", return_value=fake_parsed_v2),
    ):
        sync = client.post(f"/api/v1/admin/apps/{app_id}/sync-github", headers=admin_headers)
        assert sync.status_code == 200, sync.text
        assert sync.json()["synced_count"] == 1
        assert sync.json()["auto_published"] is True


def test_monorepo_release_prefix_filter_and_permission_labels():
    from qmart.github_collector import parse_github_releases_payload
    from qmart.hap_parser import describe_permission

    payload = [
        {
            "id": 1,
            "tag_name": "whatsaqq-v0.1.1",
            "draft": False,
            "prerelease": False,
            "body": "WhatsAqq release",
            "assets": [
                {
                    "name": "WhatsAqq-0.1.1-unsigned.hap",
                    "browser_download_url": "https://example.com/whatsaqq.hap",
                    "size": 1000,
                }
            ],
        },
        {
            "id": 2,
            "tag_name": "qilo-v1.0.1",
            "draft": False,
            "prerelease": False,
            "body": "Qilo release",
            "assets": [
                {
                    "name": "Qilo-1.0.1-unsigned.hap",
                    "browser_download_url": "https://example.com/qilo.hap",
                    "size": 2000,
                }
            ],
        },
    ]

    only_wa = parse_github_releases_payload(payload, tag_or_asset_prefix="whatsaqq-")
    assert len(only_wa) == 1
    assert only_wa[0].tag_name == "whatsaqq-v0.1.1"
    assert only_wa[0].version_name == "0.1.1"

    assert describe_permission("ohos.permission.FILE_ACCESS_PERSIST") == "持久化访问已授权文件"
    assert describe_permission("ohos.permission.CUSTOM_SCREEN_CAPTURE") == "自定义截屏"


def test_explore_7day_lifecycle_and_republish(client: TestClient):
    from datetime import datetime, timedelta, timezone

    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "admin@qmart.test", "password": "AdminPass123!"},
    )
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
    now = datetime.now(timezone.utc)
    seeded = seed_published_app(
        bundle_name="org.qmart.explorelife",
        slug="explore-life",
        name="ExploreLife",
        appgallery_url="https://appgallery.huawei.com/app/detail?id=org.qmart.explorelife",
    )
    app_id = seeded["id"]

    # Create 5 cards across today (two priorities), 3d ago, 9d ago (>7d archived), and unpublished
    c_today_low = client.post(
        "/api/v1/admin/explore/cards",
        headers=admin_headers,
        json={"card_type": "editorial_banner", "title": "今日次优先", "app_ids": [app_id], "sort_order": 20, "is_published": True},
    )
    assert c_today_low.status_code == 201, c_today_low.text
    c_today_high = client.post(
        "/api/v1/admin/explore/cards",
        headers=admin_headers,
        json={"card_type": "editorial_banner", "title": "今日最高优先", "app_ids": [app_id], "sort_order": 5, "is_published": True},
    )
    assert c_today_high.status_code == 201
    c_hist_3d = client.post(
        "/api/v1/admin/explore/cards",
        headers=admin_headers,
        json={
            "card_type": "editorial_banner",
            "title": "三天前历史推荐",
            "app_ids": [app_id],
            "sort_order": 1,
            "is_published": True,
            "published_at": (now - timedelta(days=3)).isoformat(),
        },
    )
    assert c_hist_3d.status_code == 201
    c_archived_9d = client.post(
        "/api/v1/admin/explore/cards",
        headers=admin_headers,
        json={
            "card_type": "editorial_banner",
            "title": "九天前归档卡片",
            "app_ids": [app_id],
            "sort_order": 1,
            "is_published": True,
            "published_at": (now - timedelta(days=9)).isoformat(),
        },
    )
    assert c_archived_9d.status_code == 201
    archived_id = c_archived_9d.json()["id"]
    c_unpub = client.post(
        "/api/v1/admin/explore/cards",
        headers=admin_headers,
        json={"card_type": "editorial_banner", "title": "已下架卡片", "app_ids": [app_id], "sort_order": 1, "is_published": False},
    )
    assert c_unpub.status_code == 201

    # App Explore feed: today sorted by priority first, then <=7d history; >7d & unpublished hidden
    feed = client.get("/api/v1/explore/feed?device=phone")
    assert feed.status_code == 200, feed.text
    body = feed.json()
    assert [c["title"] for c in body["today_cards"]] == ["今日最高优先", "今日次优先"]
    assert [c["title"] for c in body["history_cards"]] == ["三天前历史推荐"]
    assert body["history_cards"][0]["feed_bucket"] == "history_7d"
    assert [c["title"] for c in body["cards"]] == ["今日最高优先", "今日次优先", "三天前历史推荐"]

    # Admin retains ALL 5 cards including >7d archived and unpublished
    admin_cards = client.get("/api/v1/admin/explore/cards", headers=admin_headers)
    assert admin_cards.status_code == 200
    buckets = {c["title"]: c["feed_bucket"] for c in admin_cards.json()}
    assert buckets["今日最高优先"] == "today"
    assert buckets["三天前历史推荐"] == "history_7d"
    assert buckets["九天前归档卡片"] == "archived"
    assert buckets["已下架卡片"] == "unpublished"

    # Republish archived card to today
    repub = client.post(f"/api/v1/admin/explore/cards/{archived_id}/republish-today", headers=admin_headers)
    assert repub.status_code == 200
    assert repub.json()["feed_bucket"] == "today"
    feed2 = client.get("/api/v1/explore/feed?device=phone").json()
    assert "九天前归档卡片" in [c["title"] for c in feed2["today_cards"]]


def seed_published_app(
    *,
    bundle_name: str,
    name: str,
    slug: str | None = None,
    subtitle: str = "测试应用简介",
    description: str = "测试应用完整介绍",
    category: str = "效率工具",
    github_repo: str | None = None,
    supported_devices: list[str] | None = None,
    icon_url: str | None = None,
    appgallery_url: str | None = None,
    apptest_url: str | None = None,
    appgallery_regions_csv: str = "",
    apptest_regions_csv: str = "",
    is_featured: bool = False,
    is_killer_app: bool = False,
    killer_score: int = 0,
    github_stars: int = 0,
    is_curated: bool = True,
    is_claimed: bool = False,
    releases: list[dict] | None = None,
) -> dict:
    """Direct DB seeding helper for tests (replaces removed crawler /apps/ingest endpoint)."""
    from sqlalchemy import select
    from qmart.database import SessionLocal
    from qmart.models import AppListing, AppRelease, User, utcnow
    from qmart.rating_engine import recalculate_app_rating
    from qmart.serializers import slugify

    now = utcnow()
    with SessionLocal() as db:
        admin = db.scalar(select(User).where(User.role == "admin").order_by(User.id.asc()))
        assert admin is not None
        final_slug = slug or slugify(name)
        app = AppListing(
            developer_id=admin.id,
            slug=final_slug,
            bundle_name=bundle_name,
            name=name,
            subtitle=subtitle,
            description=description,
            category=category,
            icon_url=icon_url,
            appgallery_url=appgallery_url,
            apptest_url=apptest_url,
            appgallery_regions_csv=appgallery_regions_csv,
            apptest_regions_csv=apptest_regions_csv,
            source_type="github_release" if github_repo else "manual_upload",
            github_repo=github_repo,
            supported_devices_csv=",".join(supported_devices or ["phone", "tablet", "pc_2in1"]),
            is_featured=is_featured,
            is_curated=is_curated,
            is_claimed=is_claimed,
            is_killer_app=is_killer_app,
            killer_score=killer_score,
            github_stars=github_stars,
            status="published",
            published_at=now,
            created_at=now,
            updated_at=now,
        )
        db.add(app)
        db.flush()
        for idx, rel in enumerate(releases or []):
            ver = rel["version_name"]
            db.add(
                AppRelease(
                    app_id=app.id,
                    tag_name=rel.get("tag_name") or f"v{ver}",
                    version_name=ver,
                    version_code=int(rel["version_code"]),
                    release_notes=rel.get("release_notes", ""),
                    package_kind=rel.get("package_kind", "hap"),
                    asset_name=rel.get("asset_name", f"{final_slug}-{ver}.hap"),
                    asset_url=rel.get("asset_url", f"https://example.com/{final_slug}-{ver}.hap"),
                    asset_size=int(rel.get("asset_size", 1024)),
                    sha256=rel.get("sha256", f"{idx}" * 64),
                    is_signed=bool(rel.get("is_signed", False)),
                    is_prerelease=bool(rel.get("is_prerelease", False)),
                    created_at=now,
                )
            )
        db.flush()
        recalculate_app_rating(db, app)
        db.commit()
        return {"id": app.id, "slug": app.slug}


def test_admin_ingest_and_app_claim_verification(client: TestClient):
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "admin@qmart.test", "password": "AdminPass123!"},
    )
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    # 1. Verify legacy crawler ingest endpoint has been removed
    removed_resp = client.post("/api/v1/admin/apps/ingest", headers=admin_headers, json={})
    assert removed_resp.status_code in (404, 405)

    seeded = seed_published_app(
        bundle_name="org.hmplayer.hmos",
        name="HMPlayer",
        slug="hmplayer",
        subtitle="鸿蒙原生高帧率视频播放器",
        description="# HMPlayer\n支持硬解 4K HDR。",
        category="影音娱乐",
        github_repo="example-org/hmplayer",
        supported_devices=["phone", "tablet", "pc_2in1"],
        icon_url="/media/apps/hmplayer/icon.png",
        appgallery_url="https://appgallery.huawei.com/app/detail?id=org.hmplayer.hmos",
        killer_score=88,
        is_killer_app=True,
        github_stars=620,
        releases=[
            {
                "tag_name": "v1.2.0",
                "version_name": "1.2.0",
                "version_code": 10200,
                "release_notes": "支持平板分屏",
                "asset_name": "HMPlayer-1.2.0.hap",
                "asset_url": "https://github.com/example-org/hmplayer/releases/download/v1.2.0/HMPlayer-1.2.0.hap",
                "asset_size": 12345678,
                "sha256": "c" * 64,
                "package_kind": "hap",
            }
        ],
    )
    app_id = seeded["id"]

    # 2. Register real author & verify automatic GitHub file claim
    reg1 = client.post(
        "/api/v1/auth/register",
        json={
            "email": "author@example.com",
            "username": "hmplayer_author",
            "display_name": "HMPlayer Author",
            "password": "StrongPassword123!",
        },
    )
    assert reg1.status_code == 201
    author_headers = {"Authorization": f"Bearer {reg1.json()['access_token']}"}

    status_resp = client.get(f"/api/v1/apps/{app_id}/claim-status")
    assert status_resp.status_code == 200
    assert status_resp.json()["is_claimed"] is False
    assert "github_file" in status_resp.json()["supported_methods"]

    c_resp = client.post(
        f"/api/v1/apps/{app_id}/claims",
        headers=author_headers,
        json={"method": "github_file"},
    )
    assert c_resp.status_code == 201, c_resp.text
    claim = c_resp.json()
    token = claim["challenge_token"]
    assert token.startswith("qmart-claim-")

    with patch("qmart.routers.claims._fetch_text_url", return_value=f"verified: {token}"):
        v_resp = client.post(f"/api/v1/claims/{claim['id']}/verify", headers=author_headers)
        assert v_resp.status_code == 200, v_resp.text
        assert v_resp.json()["status"] == "pending_admin"

    # Admin reviews & approves the verified claim -> transfers ownership to author
    approve = client.post(
        f"/api/v1/admin/claims/{claim['id']}/approve",
        headers=admin_headers,
        json={"review_note": "核验通过，移交所有权"},
    )
    assert approve.status_code == 200, approve.text
    assert approve.json()["status"] == "approved"

    # Author now owns the listing and can update it
    upd = client.patch(
        f"/api/v1/developer/apps/{app_id}",
        headers=author_headers,
        json={"subtitle": "官方作者已认领维护"},
    )
    assert upd.status_code == 200
    assert upd.json()["is_claimed"] is True
    assert upd.json()["subtitle"] == "官方作者已认领维护"

    # Second developer cannot hijack an already claimed app
    reg2 = client.post(
        "/api/v1/auth/register",
        json={
            "email": "other@example.com",
            "username": "other_dev",
            "display_name": "Other Dev",
            "password": "StrongPassword123!",
        },
    )
    other_headers = {"Authorization": f"Bearer {reg2.json()['access_token']}"}
    hijack = client.post(
        f"/api/v1/apps/{app_id}/claims",
        headers=other_headers,
        json={"method": "github_file"},
    )
    assert hijack.status_code == 409

    # 3. Anti-shill Ratings & Reviews: owner blocked from self-rating, other user can rate
    self_rate = client.post(
        f"/api/v1/apps/{app_id}/reviews",
        headers=author_headers,
        json={"rating": 5, "content": "自评应该被拦截"},
    )
    assert self_rate.status_code == 403

    good_rate = client.post(
        f"/api/v1/apps/{app_id}/reviews",
        headers=other_headers,
        json={"rating": 5, "title": "播放很丝滑", "content": "鸿蒙平板和 PC 端播放 4K HDR 都很流畅，硬解功耗低。", "device_type": "tablet"},
    )
    assert good_rate.status_code == 201, good_rate.text
    rev_summary = client.get(f"/api/v1/apps/{app_id}/reviews")
    assert rev_summary.status_code == 200
    rbody = rev_summary.json()
    assert rbody["user_rating_count"] == 1
    assert rbody["composite_rating"] >= 4.0
    assert rbody["community_rating"] > 0

    # 4. Admin can edit published app info directly
    admin_edit = client.patch(
        f"/api/v1/admin/apps/{app_id}",
        headers=admin_headers,
        json={"subtitle": "管理员修订后的高帧率播放器简介", "is_featured": True},
    )
    assert admin_edit.status_code == 200
    assert admin_edit.json()["subtitle"] == "管理员修订后的高帧率播放器简介"

    # 5. Storefront multi-hero banners + Apps Home + Category Hub + Related
    b_resp = client.post(
        "/api/v1/admin/banners",
        headers=admin_headers,
        json={
            "scope": "apps_top",
            "eyebrow": "重磅精选",
            "title": "HMPlayer 影院级体验",
            "subtitle": "三端硬解 4K HDR",
            "app_id": app_id,
            "sort_order": 1,
        },
    )
    assert b_resp.status_code == 201, b_resp.text
    home = client.get("/api/v1/store/apps-home")
    assert home.status_code == 200
    assert len(home.json()["hero_banners"]) >= 1
    assert len(home.json()["fresh_apps"]) >= 1
    assert len(home.json()["worth_trying"]) >= 1

    cat_hub = client.get("/api/v1/store/categories/影音娱乐")
    assert cat_hub.status_code == 200
    assert cat_hub.json()["total_count"] >= 1
    assert len(cat_hub.json()["top_rated"]) >= 1

    related = client.get(f"/api/v1/apps/{app_id}/related")
    assert related.status_code == 200
    assert related.json()["app_id"] == app_id


def test_webpush_sync_installed_check_update_and_algorithmic_explore(client: TestClient):
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "admin@qmart.test", "password": "AdminPass123!"},
    )
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    # Seed 2 distinct non-Q apps so algorithmic explore and sync-installed have real data
    for idx, (bundle, slug, name, repo, cat, ver, vcode) in enumerate(
        [
            ("com.community.reader", "creader", "CReader", "alice/creader", "阅读资讯", "2.4.0", 20400),
            ("com.community.player", "cplayer", "CPlayer", "bob/cplayer", "影音娱乐", "1.8.0", 10800),
        ]
    ):
        seed_published_app(
            bundle_name=bundle,
            slug=slug,
            name=name,
            subtitle=f"{name} 原生鸿蒙高口碑社区应用",
            description=f"{name} 完整介绍",
            category=cat,
            github_repo=repo,
            supported_devices=["phone", "tablet", "pc_2in1"],
            appgallery_url=f"https://appgallery.huawei.com/app/detail?id={bundle}",
            is_featured=(idx == 0),
            github_stars=320 + idx * 90,
            releases=[
                {
                    "tag_name": f"v{ver}",
                    "version_name": ver,
                    "version_code": vcode,
                    "release_notes": "性能提升与适配优化",
                    "asset_name": f"{slug}-{ver}.hap",
                    "asset_url": f"https://github.com/{repo}/releases/download/v{ver}/{slug}-{ver}.hap",
                    "asset_size": 12_000_000,
                }
            ],
        )

    # 1. Algorithmic Explore feed returns diverse cards
    feed = client.get("/api/v1/explore/feed?device=phone")
    assert feed.status_code == 200, feed.text
    fbody = feed.json()
    assert len(fbody["cards"]) >= 2

    # 2. Sync installed bundles detects available update for older installed versionCode
    sync = client.post(
        "/api/v1/push/sync-installed",
        json={
            "client_id": "test-device-001",
            "device_name": "MateBook",
            "installed": [
                {"bundle_name": "com.community.reader", "version_code": 20300, "version_name": "2.3.0"},
                {"bundle_name": "com.community.player", "version_code": 10800, "version_name": "1.8.0"},
            ],
        },
    )
    assert sync.status_code == 200, sync.text
    sbody = sync.json()
    assert sbody["update_count"] == 1
    assert sbody["updates"][0]["bundle_name"] == "com.community.reader"
    assert sbody["updates"][0]["latest_version_name"] == "2.4.0"

    # 3. Single-app check-update endpoint (mocked GitHub conditional 304)
    with (
        patch("qmart.update_checker._probe_github_latest_tag_zero_quota", return_value=None),
        patch("qmart.update_checker._fetch_github_releases_conditional", return_value=(304, None, '"etag-1"')),
    ):
        chk = client.post("/api/v1/apps/creader/check-update?force=true", headers=admin_headers)
        assert chk.status_code == 200, chk.text
        cbody = chk.json()
        assert cbody["checked"] is True
        assert cbody["updated"] is False
        assert cbody["app"]["slug"] == "creader"

    # 4. Qmart self-update latest endpoint (mocked fallback)
    with patch("qmart.update_checker.httpx.Client", side_effect=RuntimeError("offline")):
        latest = client.get("/api/v1/qmart/latest?refresh=true")
        assert latest.status_code == 200, latest.text
        assert latest.json()["repo"] == "llnode/qmart-open-core"

    # 5. Explore card editorial HTML story page includes story narrative + per-app download entries
    first_card_id = fbody["cards"][0]["id"]
    story_resp = client.get(f"/api/v1/explore/cards/{first_card_id}/story?device=phone&theme=light&mode=native")
    assert story_resp.status_code == 200, story_resp.text
    sdata = story_resp.json()
    assert "story-section" in sdata["story_html"]
    assert "app-list-row" in sdata["story_html"]
    assert "qmart-opencore://install/" in sdata["story_html"]


def test_anti_poisoning_image_moderation_and_anti_forgery(client: TestClient):
    from qmart.content_safety import evaluate_repo_authenticity, moderate_text_fields
    from qmart.database import SessionLocal

    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "admin@qmart.test", "password": "AdminPass123!"},
    )
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    # 1. Release-only closed-source original developer repo is ALLOWED!
    clean_sha = "1" * 64
    with SessionLocal() as db:
        auth_ok = evaluate_repo_authenticity(
            db,
            github_repo="indiedev/solonote-releases",
            bundle_name="net.indie.releaseonly",
            app_name="SoloNote",
            description="仅发布 HAP 的独立开发者笔记应用",
            readme="本仓库仅用于发布最新编译版 HAP 安装包，不公开源代码。",
            hap_sha256=clean_sha,
        )
        assert auth_ok.allowed is True

    seed_published_app(
        bundle_name="net.indie.releaseonly",
        slug="solonote",
        name="SoloNote",
        subtitle="仅发布 HAP 的独立开发者笔记应用",
        description="本仓库仅用于发布最新编译版 HAP 安装包，不公开源代码。",
        category="效率工具",
        github_repo="indiedev/solonote-releases",
        supported_devices=["phone", "tablet"],
        appgallery_url="https://appgallery.huawei.com/app/detail?id=net.indie.releaseonly",
        releases=[
            {
                "tag_name": "v1.0.0",
                "version_name": "1.0.0",
                "version_code": 10000,
                "release_notes": "首个正式版本",
                "asset_name": "solonote-1.0.0.hap",
                "asset_url": "https://github.com/indiedev/solonote-releases/releases/download/v1.0.0/solonote-1.0.0.hap",
                "asset_size": 5_000_000,
                "sha256": clean_sha,
            }
        ],
    )

    # 2. Repackager uploading the EXACT same HAP SHA-256 under another owner is BLOCKED!
    with SessionLocal() as db:
        repack = evaluate_repo_authenticity(
            db,
            github_repo="randomguy/fake-solonote",
            bundle_name="net.fake.repack",
            app_name="FakeSoloNote",
            description="第三方重新发布",
            readme="测试搬运",
            hap_sha256=clean_sha,
        )
        assert repack.allowed is False
        assert "搬运" in repack.reason or "SHA-256" in repack.reason or "原创" in repack.reason

        # 3. Protected official vendor namespace impersonation & mirror collection repo are BLOCKED!
        impersonate = evaluate_repo_authenticity(
            db,
            github_repo="someuser/harmonyos-hap-collection",
            bundle_name="com.tencent.mm",
            app_name="WeChatMirror",
            description="鸿蒙应用合集搬运",
            readme="收集整理第三方 HAP 合集",
        )
        assert impersonate.allowed is False

    # 4. Anti-poisoning: obscenity blocks ingestion (political rules are externalized in Open Core)
    poison_porn = moderate_text_fields(
        {
            "name": "AdultHub",
            "subtitle": "免费观看色情视频与无码AV大全",
            "description": "91porn pornhub 在线观看色情视频",
        }
    )
    assert poison_porn.allowed is False

    # 5. Live upstream release-note poisoning during update check IMMEDIATELY takes down published app!
    poisoned_release_payload = [
        {
            "id": 9999,
            "tag_name": "v1.0.1",
            "draft": False,
            "prerelease": False,
            "body": "新版本更新：pornhub 91porn 色情视频 恶意投毒测试",
            "assets": [
                {
                    "name": "solonote-1.0.1.hap",
                    "browser_download_url": "https://github.com/indiedev/solonote-releases/releases/download/v1.0.1/solonote.hap",
                    "size": 5_000_000,
                }
            ],
        }
    ]
    with (
        patch("qmart.update_checker._probe_github_latest_tag_zero_quota", return_value=None),
        patch(
            "qmart.update_checker._fetch_github_releases_conditional",
            return_value=(200, poisoned_release_payload, '"etag-poison"'),
        ),
    ):
        chk = client.post("/api/v1/apps/solonote/check-update?force=true", headers=admin_headers)
        assert chk.status_code == 404
        assert "自动下架" in chk.json()["detail"]

    # Verify it is now unpublished & gone from public storefront, with audit event recorded
    gone = client.get("/api/v1/apps/solonote")
    assert gone.status_code == 404
    events = client.get("/api/v1/admin/moderation/events", headers=admin_headers)
    assert events.status_code == 200
    assert len(events.json()) >= 1
    assert any(ev["app_slug"] == "solonote" and ev["action"] == "takedown" for ev in events.json())

    # 6. Image moderation: poisoned image filename/metadata is blocked while normal PNG passes
    from qmart.content_safety import moderate_image_bytes

    assert moderate_image_bytes(_make_png(256, 256), filename="clean_icon.png", is_icon=True).allowed is True
    assert moderate_image_bytes(_make_png(256, 256), filename="91porn_xxx_nude.png", is_icon=False).allowed is False

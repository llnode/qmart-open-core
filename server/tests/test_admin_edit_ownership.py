from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO
from unittest.mock import patch

from fastapi.testclient import TestClient

from qmart.database import SessionLocal
from qmart.github_collector import CollectedRelease, GitHubRepoOverview
from qmart.hap_parser import ParsedPackage
from qmart.models import AppListing, User
from tests.test_admin_developers import _login_admin
from tests.test_api import client as api_client  # noqa: F401


def _register_developer(api_client: TestClient, username: str, display_name: str) -> tuple[str, int]:
    res = api_client.post(
        "/api/v1/auth/register",
        json={
            "email": f"{username}@example.com",
            "username": username,
            "display_name": display_name,
            "password": "Password123!",
        },
    )
    assert res.status_code == 201, res.text
    body = res.json()
    return body["access_token"], body["user"]["id"]


def test_admin_patch_preserves_developer_submitted_app_ownership_and_ignores_override(api_client: TestClient):
    admin_token = _login_admin(api_client)
    dev_token, dev_id = _register_developer(api_client, "alice_own", "Alice Studio")

    create_res = api_client.post(
        "/api/v1/developer/apps",
        headers={"Authorization": f"Bearer {dev_token}"},
        json={
            "bundle_name": "com.alice.notes",
            "name": "Alice Notes",
            "subtitle": "Original subtitle",
            "description": "Original description",
            "category": "效率工具",
            "github_repo": "alice-org/alice-notes",
        },
    )
    assert create_res.status_code == 201, create_res.text
    app_id = create_res.json()["id"]

    # Admin assists by editing metadata and even attempts to send developer_name_override
    patch_res = api_client.patch(
        f"/api/v1/admin/apps/{app_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "name": "Alice Notes Pro",
            "subtitle": "Polished by admin",
            "developer_name_override": "Admin Override Attempt",
            "github_repo": "some-mirror/alice-notes",
            "is_featured": True,
        },
    )
    assert patch_res.status_code == 200, patch_res.text
    updated = patch_res.json()
    assert updated["name"] == "Alice Notes Pro"
    assert updated["developer_id"] == dev_id
    assert updated["owner_display_name"] == "Alice Studio"
    assert updated["owner_role"] == "developer"
    assert updated["is_curated"] is False
    assert updated["is_claimed"] is False
    assert updated["developer_name_override"] is None
    assert updated["developer_name"] == "Alice Studio"

    # Developer still sees and controls the app in Developer Console
    my_apps = api_client.get(
        "/api/v1/developer/apps",
        headers={"Authorization": f"Bearer {dev_token}"},
    )
    assert my_apps.status_code == 200
    assert any(a["id"] == app_id for a in my_apps.json())


def test_admin_edits_preserve_claimed_app_ownership_across_patch_wizard_and_publish(api_client: TestClient):
    admin_token = _login_admin(api_client)
    dev_token, dev_id = _register_developer(api_client, "bob_claim", "Bob Labs")
    claimed_at = datetime.now(timezone.utc)

    with SessionLocal() as db:
        app = AppListing(
            developer_id=dev_id,
            slug="bob-claimed-app",
            bundle_name="com.bob.claimed",
            name="Bob Claimed",
            subtitle="Sub",
            description="Desc",
            category="效率工具",
            source_type="github_release",
            github_repo="bob-labs/claimed",
            is_curated=True,
            is_claimed=True,
            claimed_at=claimed_at,
            claimed_by_user_id=dev_id,
            status="pending_review",
        )
        db.add(app)
        db.commit()
        db.refresh(app)
        app_id = app.id

    admin_hdr = {"Authorization": f"Bearer {admin_token}"}

    # 1. Admin PATCH via /admin/apps/{id}
    r1 = api_client.patch(
        f"/api/v1/admin/apps/{app_id}",
        headers=admin_hdr,
        json={"subtitle": "Admin edited subtitle", "developer_name_override": "Wrong Owner"},
    )
    assert r1.status_code == 200, r1.text
    assert r1.json()["developer_id"] == dev_id
    assert r1.json()["is_claimed"] is True
    assert r1.json()["developer_name"] == "Bob Labs"
    assert r1.json()["developer_name_override"] is None

    # 2. Admin edits via Wizard PATCH /developer/apps/{id}
    r2 = api_client.patch(
        f"/api/v1/developer/apps/{app_id}",
        headers=admin_hdr,
        json={"description": "Admin refined description via wizard"},
    )
    assert r2.status_code == 200, r2.text
    assert r2.json()["developer_id"] == dev_id
    assert r2.json()["is_claimed"] is True

    # 3. Admin publishes, unpublishes, and rejects
    for ep, body in (
        (f"/api/v1/admin/apps/{app_id}/publish", {"is_featured": True}),
        (f"/api/v1/admin/apps/{app_id}/unpublish", {"review_note": "temp check"}),
        (f"/api/v1/admin/apps/{app_id}/reject", {"review_note": "need fix"}),
    ):
        res = api_client.post(ep, headers=admin_hdr, json=body)
        assert res.status_code == 200, res.text
        assert res.json()["developer_id"] == dev_id
        assert res.json()["is_claimed"] is True
        assert res.json()["developer_name"] == "Bob Labs"

    with SessionLocal() as db:
        row = db.get(AppListing, app_id)
        assert row is not None
        assert row.developer_id == dev_id
        assert row.claimed_by_user_id == dev_id
        assert row.is_claimed is True
        assert row.claimed_at is not None

    # Developer still lists the claimed app
    my_apps = api_client.get(
        "/api/v1/developer/apps",
        headers={"Authorization": f"Bearer {dev_token}"},
    )
    assert my_apps.status_code == 200
    assert any(a["id"] == app_id for a in my_apps.json())


def test_admin_github_import_with_app_id_or_existing_repo_preserves_developer_ownership(api_client: TestClient):
    admin_token = _login_admin(api_client)
    _, dev_id = _register_developer(api_client, "carol_gh", "Carol Dev")
    claimed_at = datetime.now(timezone.utc)

    with SessionLocal() as db:
        app = AppListing(
            developer_id=dev_id,
            slug="carol-gh-app",
            bundle_name="com.carol.ghapp",
            name="Carol GH App",
            subtitle="Original",
            description="Original readme",
            category="效率工具",
            source_type="github_release",
            github_repo="carol-dev/ghapp",
            is_curated=False,
            is_claimed=True,
            claimed_at=claimed_at,
            claimed_by_user_id=dev_id,
            status="published",
        )
        db.add(app)
        db.commit()
        db.refresh(app)
        app_id = app.id

    fake_overview = GitHubRepoOverview(
        repo="carol-dev/ghapp",
        name="ghapp",
        description="Updated repo desc",
        readme_markdown="Updated README",
        stars=42,
        forks=3,
        is_fork=False,
    )
    fake_release = CollectedRelease(
        github_release_id=9991,
        tag_name="v2.0.0",
        version_name="2.0.0",
        version_code=200,
        release_notes="Version 2.0",
        is_prerelease=False,
        asset_name="ghapp-2.0.0.hap",
        asset_url="https://github.com/carol-dev/ghapp/releases/download/v2.0.0/ghapp-2.0.0.hap",
        asset_size=12345,
        published_at=datetime.now(timezone.utc),
    )
    fake_parsed = ParsedPackage(
        bundle_name="com.carol.ghapp",
        display_name="Carol GH App",
        version_name="2.0.0",
        version_code=200,
        min_api_version=12,
        device_types=["phone", "tablet"],
        permissions=["ohos.permission.INTERNET"],
        icon_bytes=None,
        icon_mime=None,
        sha256="a" * 64,
        file_size=12345,
        package_kind="hap",
        is_signed=False,
    )

    admin_hdr = {"Authorization": f"Bearer {admin_token}"}
    with (
        patch("qmart.routers.developer.fetch_github_repo_overview", return_value=fake_overview),
        patch("qmart.routers.developer.fetch_github_releases", return_value=[fake_release]),
        patch("qmart.routers.developer.download_and_inspect_github_asset", return_value=fake_parsed),
    ):
        # Case 1: Admin triggers wizard Step 1 with app_id
        r1 = api_client.post(
            "/api/v1/admin/apps/import-github",
            headers=admin_hdr,
            json={"app_id": app_id, "github_repo": "carol-dev/ghapp", "category": "效率工具"},
        )
        assert r1.status_code == 201, r1.text
        d1 = r1.json()
        assert d1["id"] == app_id
        assert d1["developer_id"] == dev_id
        assert d1["is_claimed"] is True
        assert d1["is_curated"] is False
        assert d1["status"] == "published"
        assert any(rel["tag_name"] == "v2.0.0" for rel in d1["releases"])

        # Case 2: Admin runs "GitHub 一键收录" WITHOUT app_id on the same developer repo
        r2 = api_client.post(
            "/api/v1/admin/apps/import-github",
            headers=admin_hdr,
            json={"github_repo": "carol-dev/ghapp", "category": "效率工具"},
        )
        assert r2.status_code == 201, r2.text
        d2 = r2.json()
        assert d2["id"] == app_id
        assert d2["developer_id"] == dev_id
        assert d2["is_claimed"] is True
        assert d2["is_curated"] is False

    with SessionLocal() as db:
        count = db.query(AppListing).filter(AppListing.bundle_name == "com.carol.ghapp").count()
        assert count == 1


def test_admin_upload_package_for_developer_bundle_preserves_ownership(api_client: TestClient):
    admin_token = _login_admin(api_client)
    _, dev_id = _register_developer(api_client, "dave_pkg", "Dave Studio")

    with SessionLocal() as db:
        app = AppListing(
            developer_id=dev_id,
            slug="dave-pkg-app",
            bundle_name="com.dave.pkgapp",
            name="Dave Pkg",
            subtitle="Original",
            description="Original",
            category="效率工具",
            source_type="manual_upload",
            is_curated=False,
            is_claimed=False,
            status="published",
        )
        db.add(app)
        db.commit()
        db.refresh(app)
        app_id = app.id

    fake_parsed = ParsedPackage(
        bundle_name="com.dave.pkgapp",
        display_name="Dave Pkg",
        version_name="1.2.0",
        version_code=120,
        min_api_version=12,
        device_types=["phone"],
        permissions=[],
        icon_bytes=None,
        icon_mime=None,
        sha256="b" * 64,
        file_size=64,
        package_kind="hap",
        is_signed=False,
    )

    admin_hdr = {"Authorization": f"Bearer {admin_token}"}
    with patch("qmart.routers.developer.inspect_package_file", return_value=fake_parsed):
        # Upload WITHOUT app_id as admin for developer's bundle -> should attach to dev's app, not create admin duplicate
        r = api_client.post(
            "/api/v1/developer/apps/upload-package",
            headers=admin_hdr,
            files={"file": ("dave-1.2.0.hap", BytesIO(b"PK\x03\x04fakehap"), "application/octet-stream")},
            data={"category": "效率工具", "release_notes": "Admin assisted upload"},
        )
        assert r.status_code == 201, r.text
        d = r.json()
        assert d["id"] == app_id
        assert d["developer_id"] == dev_id
        assert d["is_curated"] is False
        assert d["developer_name"] == "Dave Studio"

    with SessionLocal() as db:
        count = db.query(AppListing).filter(AppListing.bundle_name == "com.dave.pkgapp").count()
        assert count == 1


def test_admin_can_still_set_override_on_unclaimed_curated_app(api_client: TestClient):
    admin_token = _login_admin(api_client)
    with SessionLocal() as db:
        admin = db.query(User).filter(User.role == "admin").first()
        assert admin is not None
        app = AppListing(
            developer_id=admin.id,
            slug="curated-oss-demo",
            bundle_name="com.oss.demo",
            name="OSS Demo",
            subtitle="Sub",
            description="Desc",
            category="效率工具",
            source_type="github_release",
            github_repo="oss-org/demo",
            is_curated=True,
            is_claimed=False,
            status="published",
        )
        db.add(app)
        db.commit()
        db.refresh(app)
        app_id = app.id

    res = api_client.patch(
        f"/api/v1/admin/apps/{app_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"developer_name_override": "OSS Maintainers"},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["developer_name_override"] == "OSS Maintainers"
    assert body["developer_name"] == "OSS Maintainers"
    assert body["is_curated"] is True
    assert body["is_claimed"] is False

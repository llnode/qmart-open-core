"""Unit tests for cross-worker Google OAuth transaction persistence & Explore story token expansion."""
from __future__ import annotations

import time
from datetime import datetime, timezone

from qmart import config, qly_google_auth
from qmart.models import AppListing, AppMedia, AppRelease, User
from qmart.schemas import ExploreCardOut
from qmart.story_builder import build_explore_story_html
from scripts.backfill_explore_stories import CARD_STORIES


def test_google_login_tx_persists_across_workers(tmp_path, monkeypatch):
    state_dir = tmp_path / "state"
    media_dir = tmp_path / "media"
    media_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(qly_google_auth, "STATE_DIR", state_dir)
    monkeypatch.setattr(config, "STORAGE_DIR", media_dir)
    monkeypatch.setattr(config, "QLY_IDENTITY_URL", "https://account.example.test")
    qly_google_auth._pending.clear()

    assert qly_google_auth._get_identity_url() == "https://account.example.test"

    tx = qly_google_auth.PendingGoogleLogin(
        transaction_id="tx_cross_worker_12345678",
        claim_secret="secret_abc_987654",
        expires_at_ms=int(time.time() * 1000) + 120_000,
    )
    qly_google_auth._pending[tx.transaction_id] = tx
    qly_google_auth._persist_tx(tx)

    # Security invariant: OAuth state files live strictly under STATE_DIR, NEVER inside STORAGE_DIR (/media)
    tx_file = state_dir / "google_auth" / f"{tx.transaction_id}.json"
    assert tx_file.is_file()
    assert list(media_dir.rglob("*")) == []
    assert not str(tx_file.resolve()).startswith(str(media_dir.resolve()))

    # Simulate a second uvicorn worker with empty process memory
    qly_google_auth._pending.clear()
    loaded = qly_google_auth._load_tx(tx.transaction_id)
    assert loaded is not None
    assert loaded.transaction_id == tx.transaction_id
    assert loaded.claim_secret == tx.claim_secret

    # Cleanup removes both memory and disk file
    qly_google_auth._delete_tx(tx.transaction_id)
    qly_google_auth._pending.clear()
    assert not tx_file.exists()
    assert qly_google_auth._load_tx(tx.transaction_id) is None


def test_story_builder_expands_tokens_for_native_and_web():
    now = datetime.now(timezone.utc)
    dev = User(id=1, email="dev@example.com", username="qstudio", display_name="Q Studio", password_hash="x")
    app = AppListing(
        id=3,
        developer_id=1,
        slug="qly",
        bundle_name="net.qabc.qly",
        name="Qly",
        subtitle="重要的，自然在前",
        description="原生 AI 邮箱",
        category="效率工具",
        icon_url="/media/apps/3/icon/qly.png",
        supported_devices_csv="phone,tablet,pc_2in1",
        is_claimed=True,
        composite_rating=4.9,
        created_at=now,
        updated_at=now,
    )
    app.developer = dev
    app.releases = [
        AppRelease(
            id=1,
            app_id=3,
            tag_name="v1.1.23",
            version_name="1.1.23",
            version_code=10123,
            release_notes="",
            asset_name="qly.hap",
            asset_url="https://example.com/qly.hap",
            asset_size=12345,
        )
    ]
    app.media_items = [
        AppMedia(
            id=1,
            app_id=3,
            media_kind="image",
            device_type="phone",
            url="/media/apps/3/images/phone/s1.png",
            mime_type="image/png",
            file_size=100,
            width=400,
            height=800,
        )
    ]

    card = ExploreCardOut(
        id=2,
        card_type="hero_story",
        eyebrow="编辑精选",
        title="Qly 巧理",
        subtitle="AI 邮箱",
        accent_color="#0A389E",
        target_devices=["phone"],
        app_ids=[3],
        apps=[],
        sort_order=2,
        is_published=True,
        published_at=now,
        created_at=now,
        updated_at=now,
    )

    custom = "<section><h2>Qly</h2>{{APP_CROP:qly|phone:0|top|AI 焦点局部}}{{APP_CARD:qly}}{{DEV_UPLOAD_CTA}}</section>"
    native_res = build_explore_story_html(
        card, [app], custom_story_html=custom, mode="native", base_url="https://mart.qabc.net"
    )
    assert "qmart://app/qly" in native_res["story_html"]
    assert "qmart://install/qly" in native_res["story_html"]
    assert "qmart://upload" in native_res["story_html"]
    assert "https://mart.qabc.net/media/apps/3/images/phone/s1.png" in native_res["story_html"]
    assert "Proxima Nova" in native_res["story_html"]
    assert "LXGW WenKai Screen" in native_res["story_html"]
    assert "app-list-row" in native_res["story_html"]
    assert "{{APP_" not in native_res["story_html"]

    web_res = build_explore_story_html(
        card, [app], custom_story_html=custom, mode="web", base_url="https://mart.qabc.net"
    )
    assert 'href="/apps/qly"' in web_res["story_html"]
    assert 'href="/apps/qly#install"' in web_res["story_html"]
    assert 'href="/developer"' in web_res["story_html"]


def test_all_11_backfill_stories_defined():
    assert set(range(1, 14)).issubset(CARD_STORIES.keys())
    for cid, html_body in CARD_STORIES.items():
        assert len(html_body) >= 350, f"Card {cid} story too short"
        if cid == 11:
            assert "{{DEV_UPLOAD_CTA}}" in html_body
        else:
            assert "{{APP_CARD:" in html_body

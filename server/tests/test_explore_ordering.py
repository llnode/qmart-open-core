from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from qmart.database import SessionLocal
from qmart.models import ExploreCard
from tests.test_admin_developers import _login_admin
from tests.test_api import client as api_client  # noqa: F401


def test_explore_feed_places_all_curated_today_cards_first_in_sort_order_asc(api_client: TestClient):
    admin_token = _login_admin(api_client)
    hdr = {"Authorization": f"Bearer {admin_token}"}

    now = datetime.now(timezone.utc)
    yesterday = now - timedelta(days=2)
    old_archived = now - timedelta(days=10)

    from tests.test_api import seed_published_app

    seeded_app = seed_published_app(
        bundle_name="org.qmart.orderbase",
        slug="order-base",
        name="OrderBase",
        appgallery_url="https://appgallery.huawei.com/app/detail?id=org.qmart.orderbase",
    )
    linked_ids = f"[{seeded_app['id']}]"

    # Clear any seeded explore cards so ordering assertions are deterministic
    with SessionLocal() as db:
        db.query(ExploreCard).delete()
        db.add_all(
            [
                ExploreCard(
                    card_type="hero_story",
                    eyebrow="今日推荐",
                    title="Third Curated",
                    subtitle="sort 15",
                    target_devices_csv="phone,tablet,pc_2in1",
                    app_ids_json=linked_ids,
                    sort_order=15,
                    is_published=True,
                    published_at=now,
                ),
                ExploreCard(
                    card_type="hero_story",
                    eyebrow="今日重磅",
                    title="Qflick 1.0",
                    subtitle="sort 1",
                    target_devices_csv="phone,tablet,pc_2in1",
                    app_ids_json=linked_ids,
                    sort_order=1,
                    is_published=True,
                    published_at=now,
                ),
                ExploreCard(
                    card_type="hero_story",
                    eyebrow="今日重磅",
                    title="Qwitter 1.0",
                    subtitle="sort 2",
                    target_devices_csv="phone,tablet,pc_2in1",
                    app_ids_json=linked_ids,
                    sort_order=2,
                    is_published=True,
                    published_at=now,
                ),
                ExploreCard(
                    card_type="hero_story",
                    eyebrow="往期回顾",
                    title="History Card",
                    subtitle="2 days ago",
                    target_devices_csv="phone,tablet,pc_2in1",
                    app_ids_json=linked_ids,
                    sort_order=1,
                    is_published=True,
                    published_at=yesterday,
                ),
                ExploreCard(
                    card_type="hero_story",
                    eyebrow="归档",
                    title="Archived Card",
                    subtitle="10 days ago",
                    target_devices_csv="phone,tablet,pc_2in1",
                    app_ids_json=linked_ids,
                    sort_order=1,
                    is_published=True,
                    published_at=old_archived,
                ),
                ExploreCard(
                    card_type="hero_story",
                    eyebrow="草稿",
                    title="Unpublished Card",
                    subtitle="draft",
                    target_devices_csv="phone,tablet,pc_2in1",
                    app_ids_json=linked_ids,
                    sort_order=1,
                    is_published=False,
                    published_at=None,
                ),
            ]
        )
        db.commit()

    # 1. Public feed: curated today cards MUST occupy positions 0, 1, 2 in strict sort_order ASC (no algo card before them)
    feed_res = api_client.get("/api/v1/explore/feed?device=phone")
    assert feed_res.status_code == 200, feed_res.text
    feed = feed_res.json()

    today_titles = [c["title"] for c in feed["today_cards"][:3]]
    assert today_titles == ["Qflick 1.0", "Qwitter 1.0", "Third Curated"]
    assert all(c["id"] > 0 for c in feed["today_cards"][:3])

    all_titles_head = [c["title"] for c in feed["cards"][:3]]
    assert all_titles_head == ["Qflick 1.0", "Qwitter 1.0", "Third Curated"]

    history_titles = [c["title"] for c in feed["history_cards"]]
    assert history_titles == ["History Card"]

    # 2. Admin list: matches App display bucket & top-to-bottom order
    admin_res = api_client.get("/api/v1/admin/explore/cards", headers=hdr)
    assert admin_res.status_code == 200, admin_res.text
    admin_cards = admin_res.json()
    assert [(c["feed_bucket"], c["title"]) for c in admin_cards] == [
        ("today", "Qflick 1.0"),
        ("today", "Qwitter 1.0"),
        ("today", "Third Curated"),
        ("history_7d", "History Card"),
        ("archived", "Archived Card"),
        ("unpublished", "Unpublished Card"),
    ]


def test_admin_sees_and_reorders_all_explore_cards_including_algorithmic_and_multi_day_history(
    api_client: TestClient,
):
    admin_token = _login_admin(api_client)
    hdr = {"Authorization": f"Bearer {admin_token}"}

    # Seed 14 diverse non-Q published apps with icons so algorithmic cards are generated
    from tests.test_api import seed_published_app

    categories = [
        "效率工具", "影音娱乐", "社交通讯", "阅读资讯", "开发调试",
        "生活服务", "效率工具", "效率工具", "影音娱乐", "影音娱乐",
        "社交通讯", "阅读资讯", "开发调试", "生活服务",
    ]
    ingested_app_ids: list[int] = []
    for idx, cat in enumerate(categories, start=1):
        seeded = seed_published_app(
            bundle_name=f"org.community.app{idx}",
            slug=f"comm-app-{idx}",
            name=f"CommApp {idx}",
            subtitle=f"原生鸿蒙社区精品应用 {idx}",
            description=f"CommApp {idx} full description",
            category=cat,
            github_repo=f"owner{idx}/comm-app-{idx}",
            supported_devices=["phone", "tablet", "pc_2in1"],
            icon_url=f"/media/apps/comm-app-{idx}/icon.png",
            appgallery_url=f"https://appgallery.huawei.com/app/detail?id=org.community.app{idx}",
            github_stars=200 + idx * 50,
        )
        ingested_app_ids.append(seeded["id"])

    now = datetime.now(timezone.utc)
    day_1_ago = now - timedelta(days=1)
    day_4_ago = now - timedelta(days=4)
    day_10_ago = now - timedelta(days=10)

    with SessionLocal() as db:
        db.query(ExploreCard).delete()
        c_today_a = ExploreCard(
            card_type="hero_story",
            eyebrow="今日",
            title="Curated Today A",
            subtitle="A",
            target_devices_csv="phone,tablet,pc_2in1",
            app_ids_json=f"[{ingested_app_ids[0]}]",
            sort_order=1,
            is_published=True,
            published_at=now,
        )
        c_today_b = ExploreCard(
            card_type="hero_story",
            eyebrow="今日",
            title="Curated Today B",
            subtitle="B",
            target_devices_csv="phone,tablet,pc_2in1",
            app_ids_json=f"[{ingested_app_ids[1]}]",
            sort_order=2,
            is_published=True,
            published_at=now,
        )
        c_hist_1d = ExploreCard(
            card_type="hero_story",
            eyebrow="昨日",
            title="History 1d Ago",
            subtitle="1d",
            target_devices_csv="phone,tablet,pc_2in1",
            app_ids_json=f"[{ingested_app_ids[2]}]",
            sort_order=10,
            is_published=True,
            published_at=day_1_ago,
        )
        c_hist_4d = ExploreCard(
            card_type="hero_story",
            eyebrow="四天前",
            title="History 4d Ago",
            subtitle="4d",
            target_devices_csv="phone,tablet,pc_2in1",
            app_ids_json=f"[{ingested_app_ids[3]}]",
            sort_order=5,
            is_published=True,
            published_at=day_4_ago,
        )
        c_archived = ExploreCard(
            card_type="hero_story",
            eyebrow="十天前",
            title="Archived 10d Ago",
            subtitle="10d",
            target_devices_csv="phone,tablet,pc_2in1",
            app_ids_json=f"[{ingested_app_ids[4]}]",
            sort_order=1,
            is_published=True,
            published_at=day_10_ago,
        )
        db.add_all([c_today_a, c_today_b, c_hist_1d, c_hist_4d, c_archived])
        db.commit()
        for obj in (c_today_a, c_today_b, c_hist_1d, c_hist_4d, c_archived):
            db.refresh(obj)
        id_today_a, id_today_b = c_today_a.id, c_today_b.id
        id_hist_1d, id_hist_4d, id_archived = c_hist_1d.id, c_hist_4d.id, c_archived.id

    # 1. Admin live list MUST exactly match public Explore feed (including algorithmic & historical cards)
    pub_feed = api_client.get("/api/v1/explore/feed?device=phone").json()
    admin_live = api_client.get("/api/v1/admin/explore/cards?bucket=live", headers=hdr).json()

    assert [c["id"] for c in admin_live] == [c["id"] for c in pub_feed["cards"]]
    assert [c["display_position"] for c in admin_live] == list(range(1, len(admin_live) + 1))

    algo_ids = [c["id"] for c in pub_feed["today_cards"] if c["source"] == "algorithmic"]
    assert len(algo_ids) >= 3
    first_algo = algo_ids[0]
    last_algo = algo_ids[-1]

    # Before manual reorder, newer history (1d ago) sits above older history (4d ago)
    assert [c["id"] for c in pub_feed["history_cards"]] == [id_hist_1d, id_hist_4d]

    # 2. Reorder atomically: interleave algorithmic card to #2 in Today, AND reverse cross-day History order (4d ago above 1d ago)
    new_today_order = [id_today_a, last_algo, id_today_b] + [aid for aid in algo_ids if aid != last_algo]
    new_history_order = [id_hist_4d, id_hist_1d]
    reord = api_client.post(
        "/api/v1/admin/explore/reorder",
        headers=hdr,
        json={"today_ids": new_today_order, "history_ids": new_history_order},
    )
    assert reord.status_code == 200, reord.text

    pub_feed2 = api_client.get("/api/v1/explore/feed?device=phone").json()
    admin_live2 = api_client.get("/api/v1/admin/explore/cards?bucket=live", headers=hdr).json()
    assert [c["id"] for c in pub_feed2["today_cards"]] == new_today_order
    assert [c["id"] for c in pub_feed2["history_cards"]] == [id_hist_4d, id_hist_1d]
    assert [c["id"] for c in admin_live2] == [c["id"] for c in pub_feed2["cards"]]
    assert pub_feed2["history_cards"][0]["has_manual_order"] is True
    assert pub_feed2["history_cards"][0]["section_position"] == 1
    assert pub_feed2["history_cards"][0]["display_position"] == len(new_today_order) + 1

    # 3. Move historical card into Today, move an algorithmic card into History, and restore Archived card into History
    moved_today = [id_hist_4d, id_today_a, id_today_b] + [aid for aid in algo_ids if aid != first_algo]
    moved_history = [first_algo, id_archived, id_hist_1d]
    reord2 = api_client.post(
        "/api/v1/admin/explore/reorder",
        headers=hdr,
        json={"today_ids": moved_today, "history_ids": moved_history},
    )
    assert reord2.status_code == 200, reord2.text

    pub_feed3 = api_client.get("/api/v1/explore/feed?device=phone").json()
    assert [c["id"] for c in pub_feed3["today_cards"]] == moved_today
    assert [c["id"] for c in pub_feed3["history_cards"]] == moved_history

    # 4. Hide an algorithmic card via PATCH -> removed from public feed, preserved in Admin unpublished, public /story returns 404 (A2-14)
    hide_res = api_client.patch(
        f"/api/v1/admin/explore/cards/{first_algo}",
        headers=hdr,
        json={"is_published": False},
    )
    assert hide_res.status_code == 200, hide_res.text
    assert hide_res.json()["is_published"] is False
    assert hide_res.json()["feed_bucket"] == "unpublished"

    pub_feed4 = api_client.get("/api/v1/explore/feed?device=phone").json()
    assert first_algo not in [c["id"] for c in pub_feed4["cards"]]

    admin_unpub = api_client.get("/api/v1/admin/explore/cards?bucket=unpublished", headers=hdr).json()
    assert first_algo in [c["id"] for c in admin_unpub]

    story_hidden = api_client.get(f"/api/v1/explore/cards/{first_algo}/story?device=phone")
    assert story_hidden.status_code == 404, story_hidden.text

    # 5. Reset algorithmic overrides -> all algorithmic cards return enabled and after curated today cards
    reset_res = api_client.post("/api/v1/admin/explore/algo-slots/reset", headers=hdr)
    assert reset_res.status_code == 200, reset_res.text
    pub_feed5 = api_client.get("/api/v1/explore/feed?device=phone").json()
    today_sources = [c["source"] for c in pub_feed5["today_cards"]]
    curated_count = today_sources.count("curated")
    assert today_sources[:curated_count] == ["curated"] * curated_count
    assert first_algo in [c["id"] for c in pub_feed5["today_cards"]]

    # 6. Single-card PATCH sort_order on a cross-day historical card moves it above newer history cards
    # Move id_hist_1d (currently #2 in history behind id_archived) to sort_order=0 via PATCH
    patch_hist = api_client.patch(
        f"/api/v1/admin/explore/cards/{id_hist_1d}",
        headers=hdr,
        json={"sort_order": 0},
    )
    assert patch_hist.status_code == 200, patch_hist.text
    pub_feed6 = api_client.get("/api/v1/explore/feed?device=phone").json()
    assert pub_feed6["history_cards"][0]["id"] == id_hist_1d

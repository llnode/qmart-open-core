from __future__ import annotations

import re
from datetime import datetime, timezone

from qmart.i18n_explore import SUPPORTED_LOCALES, localize_curated_card_fields, localize_eyebrow
from qmart.models import AppListing, AppMedia, AppRelease, User
from qmart.schemas import ExploreCardOut
from qmart.story_builder import build_explore_story_html
from scripts.backfill_explore_stories import CARD_STORIES
from tests.test_api import client as api_client  # noqa: F401

CJK_RE = re.compile(r"[\u4e00-\u9fff]")


def test_explore_story_builder_all_24_locales_and_no_cjk_leak():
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
    app.media_items = []

    card = ExploreCardOut(
        id=7,
        card_type="hero_story",
        eyebrow="重磅专题",
        title="原生鸿蒙旗舰应用指南",
        subtitle="深度适配手机、平板与鸿蒙 PC",
        accent_color="#0A59F7",
        target_devices=["phone", "tablet", "pc_2in1"],
        app_ids=[3],
        apps=[],
        action_label="安装",
        action_target="app:qly",
        sort_order=1,
        is_published=True,
        created_at=now,
        updated_at=now,
    )

    # Non-CJK locales must not leak Chinese characters in the rendered story
    non_cjk_langs = [l for l in SUPPORTED_LOCALES if l not in ("zh-Hans", "zh-Hant", "ja-JP")]
    for lang in non_cjk_langs:
        res = build_explore_story_html(
            card,
            [app],
            theme="light",
            mode="native",
            custom_story_html="<h2>中文原始稿</h2><p>这是一段纯中文介绍。</p>",
            lang=lang,
        )
        html = res["story_html"]
        assert f'lang="{lang}"' in html
        expected_dir = "rtl" if lang == "ar" else "ltr"
        assert f'dir="{expected_dir}"' in html
        assert not CJK_RE.search(html), f"CJK character leaked in story HTML for lang={lang}"

    # Traditional Chinese converts simplified terms
    html_hant = build_explore_story_html(
        card,
        [app],
        theme="dark",
        mode="web",
        custom_story_html="<h2>鸿蒙原生应用体验</h2><p>支持自动签名安装与更新。</p>",
        lang="zh-Hant",
    )["story_html"]
    assert 'lang="zh-Hant"' in html_hant
    assert "鴻蒙" in html_hant and "應用" in html_hant

    # Japanese renders Japanese UI labels
    html_ja = build_explore_story_html(
        card,
        [app],
        theme="light",
        mode="native",
        lang="ja-JP",
    )["story_html"]
    assert 'lang="ja-JP"' in html_ja
    assert 'dir="ltr"' in html_ja

    # Curated card fields localization covers curated IDs 1..11
    for cid in range(1, 12):
        title, subtitle, action, _lead = localize_curated_card_fields(
            cid, "标题", "副标题", "安装", "en-US"
        )
        assert not CJK_RE.search(title), f"CJK leaked in curated card {cid} en-US title: {title}"
        assert not CJK_RE.search(subtitle), f"CJK leaked in curated card {cid} en-US subtitle: {subtitle}"
        assert not CJK_RE.search(action), f"CJK leaked in curated card {cid} en-US action: {action}"


def test_explore_feed_and_story_endpoints_multilingual(api_client):
    from tests.test_api import seed_published_app

    login = api_client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "admin@qmart.test", "password": "AdminPass123!"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    seeded = seed_published_app(
        bundle_name="org.qmart.qodex",
        slug="qodex",
        name="Qodex",
        subtitle="Native multi-device workspace",
        description="Clean native HarmonyOS productivity workspace.",
        category="效率工具",
        appgallery_url="https://appgallery.huawei.com/app/detail?id=org.qmart.qodex",
    )

    # Create a curated explore card via admin API linked to a published Open Core app
    created = api_client.post(
        "/api/v1/admin/explore/cards",
        headers=headers,
        json={
            "card_type": "hero_story",
            "eyebrow": "精选专题",
            "title": "效率工具精选指南",
            "subtitle": "原生鸿蒙三端协同办公推荐",
            "accent_color": "#0A59F7",
            "target_devices": ["phone", "tablet", "pc_2in1"],
            "app_ids": [seeded["id"]],
            "action_label": "查看专题",
            "action_target": "qodex",
            "sort_order": 1,
            "is_published": True,
        },
    )
    assert created.status_code in (200, 201), created.text
    card_id = created.json()["id"]

    # English feed
    r_en = api_client.get("/api/v1/explore/feed?device=phone&lang=en-US")
    assert r_en.status_code == 200
    cards_en = r_en.json()["cards"]
    assert len(cards_en) >= 1

    # English story JSON
    r_story_en = api_client.get(f"/api/v1/explore/cards/{card_id}/story?device=phone&theme=light&mode=native&lang=en-US")
    assert r_story_en.status_code == 200
    story_en = r_story_en.json()
    assert 'lang="en-US"' in story_en["story_html"]
    assert 'dir="ltr"' in story_en["story_html"]
    assert not CJK_RE.search(story_en["story_html"]), "CJK leaked in en-US story endpoint"

    # Arabic story HTML endpoint -> RTL + no Chinese
    r_story_ar = api_client.get(f"/api/v1/explore/cards/{card_id}/story.html?device=phone&theme=dark&mode=web&lang=ar")
    assert r_story_ar.status_code == 200
    assert 'lang="ar"' in r_story_ar.text
    assert 'dir="rtl"' in r_story_ar.text
    assert not CJK_RE.search(r_story_ar.text), "CJK leaked in ar story.html endpoint"


def test_qflick_and_qwitter_flagship_stories_all_24_locales():
    now = datetime.now(timezone.utc)
    dev = User(id=1, email="dev@example.com", username="llnode", display_name="llnode", password_hash="x")

    def _make_app(app_id: int, slug: str, name: str, sub: str, cat: str, ver: str) -> AppListing:
        app = AppListing(
            id=app_id,
            developer_id=1,
            slug=slug,
            bundle_name=f"com.cex.{slug}",
            name=name,
            subtitle=sub,
            description=sub,
            category=cat,
            icon_url=f"/media/apps/{app_id}/icon/{slug}.png",
            supported_devices_csv="phone,tablet,pc_2in1",
            is_claimed=True,
            composite_rating=4.9,
            created_at=now,
            updated_at=now,
        )
        app.developer = dev
        app.releases = [
            AppRelease(
                id=app_id,
                app_id=app_id,
                tag_name=f"v{ver}",
                version_name=ver,
                version_code=196,
                release_notes="",
                asset_name=f"{name}-{ver}-unsigned.hap",
                asset_url=f"https://example.com/{slug}.hap",
                asset_size=12345,
            )
        ]
        app.media_items = [
            AppMedia(
                id=app_id * 10 + 1,
                app_id=app_id,
                media_kind="image",
                device_type="phone",
                url=f"/media/apps/{app_id}/images/phone/1.jpg",
                mime_type="image/jpeg",
                file_size=100,
                width=400,
                height=800,
            ),
            AppMedia(
                id=app_id * 10 + 2,
                app_id=app_id,
                media_kind="image",
                device_type="phone",
                url=f"/media/apps/{app_id}/images/phone/2.jpg",
                mime_type="image/jpeg",
                file_size=100,
                width=400,
                height=800,
            ),
            AppMedia(
                id=app_id * 10 + 3,
                app_id=app_id,
                media_kind="image",
                device_type="tablet",
                url=f"/media/apps/{app_id}/images/tablet/1.jpg",
                mime_type="image/jpeg",
                file_size=100,
                width=1200,
                height=800,
            ),
        ]
        return app

    qflick = _make_app(5, "qflick", "Qflick", "开源纯血鸿蒙视频客户端", "影音娱乐", "1.0.0")
    qwitter = _make_app(89, "qwitter", "Qwitter", "开源纯血鸿蒙 X 客户端", "社交通讯", "1.0.1")

    cases = [
        (12, qflick, "里程碑更新 · 1.0.0", "Qflick 1.0：4K 硬解、极致省电与无断层后台回切", "#B71636"),
        (13, qwitter, "架构焕新 · 1.0.1", "Qwitter 1.0：ArkUI V2 重写，原生视频与液态玻璃新体验", "#382818"),
    ]

    non_cjk_langs = [l for l in SUPPORTED_LOCALES if l not in ("zh-Hans", "zh-Hant", "ja-JP")]

    for cid, app, eyebrow_zh, title_zh, accent in cases:
        card = ExploreCardOut(
            id=cid,
            card_type="hero_story",
            eyebrow=eyebrow_zh,
            title=title_zh,
            subtitle=app.subtitle,
            accent_color=accent,
            target_devices=["phone", "tablet", "pc_2in1"],
            app_ids=[app.id],
            apps=[],
            action_label="安装",
            action_target=app.slug,
            sort_order=1 if cid == 12 else 2,
            is_published=True,
            created_at=now,
            updated_at=now,
        )

        # Ensure every non-English locale has distinct native title (not silently duplicating en-US)
        en_title, _, _, _ = localize_curated_card_fields(cid, title_zh, app.subtitle, "安装", "en-US", app_slugs=[app.slug])
        seen_distinct = 0
        for lang in SUPPORTED_LOCALES:
            eb = localize_eyebrow(eyebrow_zh, lang, card_id=cid, app_slugs=[app.slug])
            loc_title, loc_sub, loc_act, loc_lead = localize_curated_card_fields(
                cid, title_zh, app.subtitle, "安装", lang, app_slugs=[app.slug]
            )
            assert eb and loc_title and loc_sub and loc_act
            if lang not in ("en-US", "en-GB"):
                assert loc_title != en_title, f"{app.slug} title fell back to en-US for {lang}"
                seen_distinct += 1

            res = build_explore_story_html(
                card,
                [app],
                custom_story_html=CARD_STORIES[cid],
                theme="light",
                mode="native",
                lang=lang,
            )
            html_out = res["story_html"]
            assert f'lang="{lang}"' in html_out
            expected_dir = "rtl" if lang == "ar" else "ltr"
            assert f'dir="{expected_dir}"' in html_out
            assert "app-list-row" in html_out
            assert "ui-slice-viewport" in html_out
            assert "ui-duo-grid" in html_out
            assert "feature-list" in html_out
            assert "story-whisper" in html_out

            if lang in non_cjk_langs:
                assert not CJK_RE.search(eb), f"CJK in {app.slug} eyebrow ({lang}): {eb}"
                assert not CJK_RE.search(loc_title), f"CJK in {app.slug} title ({lang}): {loc_title}"
                assert not CJK_RE.search(loc_sub), f"CJK in {app.slug} subtitle ({lang}): {loc_sub}"
                assert not CJK_RE.search(loc_lead or ""), f"CJK in {app.slug} lead ({lang}): {loc_lead}"
                assert not CJK_RE.search(html_out), f"CJK leaked in {app.slug} story HTML ({lang})"

        assert seen_distinct == len(SUPPORTED_LOCALES) - 2

        # Verify Traditional Chinese conversion has crisp traditional characters
        hant_html = build_explore_story_html(
            card, [app], custom_story_html=CARD_STORIES[cid], theme="dark", mode="web", lang="zh-Hant"
        )["story_html"]
        assert 'lang="zh-Hant"' in hant_html
        assert "鴻蒙" in hant_html
        assert "純血" in hant_html
        if app.slug == "qflick":
            assert "極致省電" in hant_html and "無斷層" in hant_html
            assert "錨點" in hant_html and "銳利" in hant_html
        else:
            assert "模塊化架構" in hant_html and "懸浮液態玻璃導航" in hant_html
            assert "串聯話題" in hant_html


def test_qflick_and_qwitter_explore_endpoints_multilingual(api_client):
    from qmart.database import SessionLocal
    from qmart.models import AppListing, AppRelease, User

    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        dev = db.query(User).first()
        qf = AppListing(
            developer_id=dev.id,
            slug="qflick",
            bundle_name="com.cex.qtube",
            name="Qflick",
            subtitle="开源纯血鸿蒙视频客户端",
            description="Qflick 1.0",
            category="影音娱乐",
            appgallery_url="https://appgallery.huawei.com/app/detail?id=com.cex.qtube",
            supported_devices_csv="phone,tablet,pc_2in1",
            status="published",
            is_claimed=True,
            composite_rating=4.9,
            published_at=now,
        )
        qw = AppListing(
            developer_id=dev.id,
            slug="qwitter",
            bundle_name="com.cex.qwitter",
            name="Qwitter",
            subtitle="开源纯血鸿蒙 X 客户端",
            description="Qwitter 1.0.1",
            category="社交通讯",
            appgallery_url="https://appgallery.huawei.com/app/detail?id=com.cex.qwitter",
            supported_devices_csv="phone,tablet,pc_2in1",
            status="published",
            is_claimed=True,
            composite_rating=4.9,
            published_at=now,
        )
        db.add_all([qf, qw])
        db.flush()
        db.add_all(
            [
                AppRelease(
                    app_id=qf.id,
                    tag_name="v1.0.0",
                    version_name="1.0.0",
                    version_code=196,
                    release_notes="",
                    asset_name="Qflick-1.0.0-unsigned.hap",
                    asset_url="https://example.com/qflick.hap",
                    asset_size=1024,
                ),
                AppRelease(
                    app_id=qw.id,
                    tag_name="v1.0.1",
                    version_name="1.0.1",
                    version_code=258,
                    release_notes="",
                    asset_name="Qwitter-1.0.1-unsigned.hap",
                    asset_url="https://example.com/qwitter.hap",
                    asset_size=1024,
                ),
            ]
        )
        db.commit()
        qf_id, qw_id = qf.id, qw.id

    login = api_client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "admin@qmart.test", "password": "AdminPass123!"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    c_qf = api_client.post(
        "/api/v1/admin/explore/cards",
        headers=headers,
        json={
            "card_type": "hero_story",
            "eyebrow": "里程碑更新 · 1.0.0",
            "title": "Qflick 1.0：4K 硬解、极致省电与无断层后台回切",
            "subtitle": "开源纯血鸿蒙视频客户端迈入 1.0 正式版",
            "accent_color": "#B71636",
            "target_devices": ["phone", "tablet", "pc_2in1"],
            "app_ids": [qf_id],
            "action_label": "安装",
            "action_target": "qflick",
            "story_html": CARD_STORIES[12],
            "sort_order": 1,
            "is_published": True,
        },
    )
    assert c_qf.status_code == 201, c_qf.text
    qf_card_id = c_qf.json()["id"]

    c_qw = api_client.post(
        "/api/v1/admin/explore/cards",
        headers=headers,
        json={
            "card_type": "hero_story",
            "eyebrow": "架构焕新 · 1.0.1",
            "title": "Qwitter 1.0：ArkUI V2 重写，原生视频与液态玻璃新体验",
            "subtitle": "全面升级至 ArkUI V2 模块化架构",
            "accent_color": "#382818",
            "target_devices": ["phone", "tablet", "pc_2in1"],
            "app_ids": [qw_id],
            "action_label": "安装",
            "action_target": "qwitter",
            "story_html": CARD_STORIES[13],
            "sort_order": 2,
            "is_published": True,
        },
    )
    assert c_qw.status_code == 201, c_qw.text
    qw_card_id = c_qw.json()["id"]

    sample_langs = ["zh-Hans", "zh-Hant", "en-US", "ja-JP", "ko-KR", "fr-FR", "de-DE", "es-ES", "ar", "ru-RU", "th-TH", "vi-VN"]
    for lang in sample_langs:
        feed = api_client.get(f"/api/v1/explore/feed?device=phone&lang={lang}")
        assert feed.status_code == 200
        cards_by_id = {c["id"]: c for c in feed.json()["cards"]}
        assert qf_card_id in cards_by_id and qw_card_id in cards_by_id
        for cid in (qf_card_id, qw_card_id):
            card_obj = cards_by_id[cid]
            story = api_client.get(f"/api/v1/explore/cards/{cid}/story?device=phone&theme=light&mode=native&lang={lang}")
            assert story.status_code == 200
            html_body = story.json()["story_html"]
            assert f'lang="{lang}"' in html_body
            assert f'dir="{"rtl" if lang == "ar" else "ltr"}"' in html_body
            if lang not in ("zh-Hans", "zh-Hant", "ja-JP"):
                assert not CJK_RE.search(card_obj["eyebrow"]), f"CJK eyebrow leak {cid} {lang}"
                assert not CJK_RE.search(card_obj["title"]), f"CJK title leak {cid} {lang}"
                assert not CJK_RE.search(card_obj["subtitle"]), f"CJK subtitle leak {cid} {lang}"
                assert not CJK_RE.search(html_body), f"CJK story leak {cid} {lang}"


def test_productivity_trio_stories_all_24_locales_and_endpoints(api_client):
    from qmart.database import SessionLocal
    from qmart.models import AppListing, AppRelease, User

    now = datetime.now(timezone.utc)
    dev = User(id=2, email="community@example.com", username="community", display_name="Community", password_hash="x")

    def _make_mem_app(app_id: int, slug: str, name: str, sub: str, cat: str, ver: str) -> AppListing:
        app = AppListing(
            id=app_id,
            developer_id=2,
            slug=slug,
            bundle_name=f"org.example.{slug.replace('-', '_')}",
            name=name,
            subtitle=sub,
            description=sub,
            category=cat,
            icon_url=f"/media/apps/{app_id}/icon/{slug}.png",
            supported_devices_csv="phone,tablet,pc_2in1",
            is_claimed=False,
            composite_rating=4.6,
            created_at=now,
            updated_at=now,
        )
        app.developer = dev
        app.releases = [
            AppRelease(
                id=app_id,
                app_id=app_id,
                tag_name=f"v{ver}",
                version_name=ver,
                version_code=100,
                release_notes="",
                asset_name=f"{slug}-{ver}.hap",
                asset_url=f"https://example.com/{slug}.hap",
                asset_size=1024,
            )
        ]
        app.media_items = []
        return app

    aira = _make_mem_app(99, "aira", "Aira", "Browser · 鸿蒙原生浏览器", "效率工具", "4.9.11")
    handysend = _make_mem_app(183, "handysend", "HandySend", "鸿蒙跨设备文件传输应用", "效率工具", "2.8.0")
    chengjian = _make_mem_app(431, "app-95", "澄笺", "HarmonyOS 原生 Markdown 阅读器与写作工具", "阅读资讯", "1.0.7")

    cases = [
        (14, aira, "效率神器 · 纯净浏览", "Aira：把网页掌控权还给你的开源鸿蒙原生浏览器", "#0B3B8C", 3),
        (15, handysend, "效率神器 · 跨端快传", "HandySend：Rust 原生内核，打通 LocalSend 与互传联盟", "#0B6E63", 4),
        (16, chengjian, "效率神器 · 沉浸写作", "澄笺：澄心执笔，全离线光感 Markdown 写作与阅读器", "#7A3548", 5),
    ]
    non_cjk_langs = [l for l in SUPPORTED_LOCALES if l not in ("zh-Hans", "zh-Hant", "ja-JP")]

    for cid, app, eyebrow_zh, title_zh, accent, sort_ord in cases:
        card = ExploreCardOut(
            id=cid,
            card_type="hero_story",
            eyebrow=eyebrow_zh,
            title=title_zh,
            subtitle=app.subtitle,
            accent_color=accent,
            target_devices=["phone", "tablet", "pc_2in1"],
            app_ids=[app.id],
            apps=[],
            action_label="安装",
            action_target=app.slug,
            sort_order=sort_ord,
            is_published=True,
            created_at=now,
            updated_at=now,
        )
        en_title, _, _, _ = localize_curated_card_fields(cid, title_zh, app.subtitle, "安装", "en-US", app_slugs=[app.slug])
        seen_distinct = 0
        for lang in SUPPORTED_LOCALES:
            eb = localize_eyebrow(eyebrow_zh, lang, card_id=cid, app_slugs=[app.slug])
            loc_title, loc_sub, loc_act, loc_lead = localize_curated_card_fields(
                cid, title_zh, app.subtitle, "安装", lang, app_slugs=[app.slug]
            )
            assert eb and loc_title and loc_sub and loc_act
            if lang not in ("en-US", "en-GB"):
                assert loc_title != en_title, f"{app.slug} title fell back to en-US for {lang}"
                seen_distinct += 1

            res = build_explore_story_html(
                card,
                [app],
                custom_story_html=CARD_STORIES[cid],
                theme="light",
                mode="native",
                lang=lang,
            )
            html_out = res["story_html"]
            assert f'lang="{lang}"' in html_out
            assert f'dir="{"rtl" if lang == "ar" else "ltr"}"' in html_out
            assert "app-list-row" in html_out
            assert "feature-list" in html_out
            assert "story-whisper" in html_out
            if lang in non_cjk_langs:
                assert not CJK_RE.search(eb), f"CJK in {app.slug} eyebrow ({lang}): {eb}"
                assert not CJK_RE.search(loc_title), f"CJK in {app.slug} title ({lang}): {loc_title}"
                assert not CJK_RE.search(loc_sub), f"CJK in {app.slug} subtitle ({lang}): {loc_sub}"
                assert not CJK_RE.search(loc_lead or ""), f"CJK in {app.slug} lead ({lang}): {loc_lead}"
                assert not CJK_RE.search(html_out), f"CJK leaked in {app.slug} story HTML ({lang})"

        assert seen_distinct == len(SUPPORTED_LOCALES) - 2

        hant_html = build_explore_story_html(
            card, [app], custom_story_html=CARD_STORIES[cid], theme="dark", mode="web", lang="zh-Hant"
        )["story_html"]
        assert 'lang="zh-Hant"' in hant_html
        if app.slug == "aira":
            assert "瀏覽器" in hant_html and "腳本" in hant_html and "過濾" in hant_html
        elif app.slug == "handysend":
            assert "橋接" in hant_html and "藍牙" in hant_html and "剪貼板" in hant_html
        else:
            assert "澄箋" in hant_html and "螢光筆" in hant_html and "膠囊" in hant_html

    # End-to-end API verification via Admin card creation & public feed/story endpoints
    with SessionLocal() as db:
        user = db.query(User).first()
        db_apps = [
            AppListing(
                developer_id=user.id, slug="aira", bundle_name="org.aira.browser", name="Aira",
                subtitle="Browser · 鸿蒙原生浏览器", description="Aira", category="效率工具",
                appgallery_url="https://appgallery.huawei.com/app/detail?id=org.aira.browser",
                supported_devices_csv="phone,tablet,pc_2in1", status="published", composite_rating=4.5, published_at=now,
            ),
            AppListing(
                developer_id=user.id, slug="handysend", bundle_name="com.springtwr.handysend", name="HandySend",
                subtitle="鸿蒙跨设备文件传输应用", description="HandySend", category="效率工具",
                appgallery_url="https://appgallery.huawei.com/app/detail?id=com.springtwr.handysend",
                supported_devices_csv="phone,tablet,pc_2in1", status="published", composite_rating=4.4, published_at=now,
            ),
            AppListing(
                developer_id=user.id, slug="app-95", bundle_name="com.litemdreader.lzb", name="澄笺",
                subtitle="HarmonyOS 原生 Markdown 阅读器与写作工具", description="澄笺", category="阅读资讯",
                appgallery_url="https://appgallery.huawei.com/app/detail?id=com.litemdreader.lzb",
                supported_devices_csv="phone,tablet,pc_2in1", status="published", composite_rating=4.4, published_at=now,
            ),
        ]
        db.add_all(db_apps)
        db.commit()
        db_ids = {a.slug: a.id for a in db_apps}

    login = api_client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "admin@qmart.test", "password": "AdminPass123!"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    created_ids: list[int] = []
    for cid, slug, eb_zh, t_zh, sub_zh, accent, sort_ord in [
        (14, "aira", "效率神器 · 纯净浏览", "Aira：把网页掌控权还给你的开源鸿蒙原生浏览器", "GPL-3.0 开源三端原生", "#0B3B8C", 3),
        (15, "handysend", "效率神器 · 跨端快传", "HandySend：Rust 原生内核，打通 LocalSend 与互传联盟", "纯血 ArkUI 桥接 Rust 传输核心", "#0B6E63", 4),
        (16, "app-95", "效率神器 · 沉浸写作", "澄笺：澄心执笔，全离线光感 Markdown 写作与阅读器", "纯血鸿蒙开源零账号", "#7A3548", 5),
    ]:
        r = api_client.post(
            "/api/v1/admin/explore/cards",
            headers=headers,
            json={
                "card_type": "hero_story",
                "eyebrow": eb_zh,
                "title": t_zh,
                "subtitle": sub_zh,
                "accent_color": accent,
                "target_devices": ["phone", "tablet", "pc_2in1"],
                "app_ids": [db_ids[slug]],
                "action_label": "安装",
                "action_target": slug,
                "story_html": CARD_STORIES[cid],
                "sort_order": sort_ord,
                "is_published": True,
            },
        )
        assert r.status_code == 201, r.text
        created_ids.append(r.json()["id"])

    for lang in SUPPORTED_LOCALES:
        feed = api_client.get(f"/api/v1/explore/feed?device=phone&lang={lang}")
        assert feed.status_code == 200
        cards_by_id = {c["id"]: c for c in feed.json()["cards"]}
        for created_id in created_ids:
            assert created_id in cards_by_id
            card_obj = cards_by_id[created_id]
            story = api_client.get(
                f"/api/v1/explore/cards/{created_id}/story?device=phone&theme=light&mode=native&lang={lang}"
            )
            assert story.status_code == 200
            html_body = story.json()["story_html"]
            assert f'lang="{lang}"' in html_body
            assert f'dir="{"rtl" if lang == "ar" else "ltr"}"' in html_body
            if lang in non_cjk_langs:
                assert not CJK_RE.search(card_obj["eyebrow"]), f"CJK eyebrow leak {created_id} {lang}"
                assert not CJK_RE.search(card_obj["title"]), f"CJK title leak {created_id} {lang}"
                assert not CJK_RE.search(card_obj["subtitle"]), f"CJK subtitle leak {created_id} {lang}"
                assert not CJK_RE.search(html_body), f"CJK story leak {created_id} {lang}"


def test_dsh_go_explore_card_and_story_all_24_locales(api_client):
    """Verify Card 17 (dsh-go) i18n metadata, neutral custom story HTML, RTL, zh-Hant, and 0 CJK leaks across 24 locales."""
    from qmart.database import SessionLocal

    neutral_dsh_story_html = (
        '<p class="lead-paragraph">把本机 Linux 沙盒环境与多主机 SSH 遥控工作台装进口袋，随时执行脚本、生成报表并安全分享链接。</p>'
        "{{APP_CROP:dsh-go|tablet:0|ui-wide|平板本地环境与多主机工作台}}"
        '<ul class="feature-list">'
        '<li class="feature-item"><span class="feature-dot"></span><div class="feature-copy">'
        "<strong>实时插话纠偏与多主机切换</strong> — 在开源项目执行过程中随时调整方向并切换远程主机。"
        "</div></li>"
        "</ul>"
        '<p class="story-whisper">让随身终端像桌面工作站一样从容可靠。</p>'
        "{{APP_CARD:dsh-go}}"
    )

    now = datetime.now(timezone.utc)
    dev = User(id=99, email="cc@example.com", username="ccch1mneyyy", display_name="ccch1mneyyy", password_hash="x")
    dsh_app = AppListing(
        id=691,
        developer_id=99,
        slug="dsh-go",
        bundle_name="ccchimneyyy.dsh.go",
        name="DSH Go",
        subtitle="把本机 Linux 与多主机 SSH 遥控 AI 工作台装进口袋",
        description="Official upstream ccch1mneyyy/dsh-Go",
        category="效率工具",
        icon_url="/media/apps/691/icon/dsh.png",
        appgallery_url="https://appgallery.huawei.com/app/detail?id=ccchimneyyy.dsh.go",
        supported_devices_csv="phone,tablet",
        github_repo="ccch1mneyyy/dsh-Go",
        developer_name_override="ccch1mneyyy",
        github_stars=38963,
        composite_rating=4.9,
        created_at=now,
        updated_at=now,
    )
    dsh_app.developer = dev
    dsh_app.releases = [
        AppRelease(
            id=2624,
            app_id=691,
            tag_name="v1.7.0",
            version_name="1.7.0",
            version_code=1,
            release_notes="",
            asset_name="dsh-go-1.7.0-ohos-unsigned.hap",
            asset_url="https://github.com/ccch1mneyyy/dsh-Go/releases/download/v1.7.0/dsh-go-1.7.0-ohos-unsigned.hap",
            asset_size=134002947,
        )
    ]
    dsh_app.media_items = [
        AppMedia(
            id=100 + i,
            app_id=691,
            media_kind="image",
            device_type="phone",
            file_path=f"/tmp/p{i}.jpg",
            url=f"/media/apps/691/images/p{i}.jpg",
            mime_type="image/jpeg",
            file_size=180000,
            width=1080,
            height=1920,
            sort_order=i,
        )
        for i in range(4)
    ] + [
        AppMedia(
            id=200 + i,
            app_id=691,
            media_kind="image",
            device_type="tablet",
            file_path=f"/tmp/t{i}.jpg",
            url=f"/media/apps/691/images/t{i}.jpg",
            mime_type="image/jpeg",
            file_size=240000,
            width=1920,
            height=1280,
            sort_order=i,
        )
        for i in range(2)
    ]

    card = ExploreCardOut(
        id=17,
        card_type="hero_story",
        eyebrow="重磅上架 · 效率神器",
        title="DSH Go：把本机 Linux 与多主机 AI 工作台装进口袋",
        subtitle="原作者 ccch1mneyyy 官方鸿蒙版 v1.7.0 上线",
        accent_color="#2B468B",
        target_devices=["phone", "tablet"],
        app_ids=[691],
        apps=[],
        action_label="安装",
        action_target="dsh-go",
        sort_order=6,
        is_published=True,
        created_at=now,
        updated_at=now,
    )

    non_cjk_langs = [l for l in SUPPORTED_LOCALES if l not in ("zh-Hans", "zh-Hant", "ja-JP")]
    en_title, _, _, _ = localize_curated_card_fields(17, card.title, card.subtitle, "安装", "en-US", app_slugs=["dsh-go"])
    seen_distinct = 0

    for lang in SUPPORTED_LOCALES:
        eb = localize_eyebrow(card.eyebrow, lang, card_id=17, app_slugs=["dsh-go"])
        loc_title, loc_sub, loc_act, loc_lead = localize_curated_card_fields(
            17, card.title, card.subtitle, "安装", lang, app_slugs=["dsh-go"]
        )
        assert eb and loc_title and loc_sub and loc_act
        if lang not in ("en-US", "en-GB"):
            assert loc_title != en_title, f"dsh-go title fell back to en-US for {lang}"
            seen_distinct += 1

        res = build_explore_story_html(
            card,
            [dsh_app],
            custom_story_html=neutral_dsh_story_html,
            theme="dark",
            mode="native",
            lang=lang,
        )
        html_out = res["story_html"]
        assert f'lang="{lang}"' in html_out
        assert f'dir="{"rtl" if lang == "ar" else "ltr"}"' in html_out
        assert "app-list-row" in html_out
        assert "feature-list" in html_out
        assert "story-whisper" in html_out
        assert "/media/apps/691/images/t0.jpg" in html_out
        if lang in non_cjk_langs:
            assert not CJK_RE.search(eb), f"CJK in dsh-go eyebrow ({lang}): {eb}"
            assert not CJK_RE.search(loc_title), f"CJK in dsh-go title ({lang}): {loc_title}"
            assert not CJK_RE.search(loc_sub), f"CJK in dsh-go subtitle ({lang}): {loc_sub}"
            assert not CJK_RE.search(loc_lead or ""), f"CJK in dsh-go lead ({lang}): {loc_lead}"
            assert not CJK_RE.search(html_out), f"CJK leaked in dsh-go story HTML ({lang})"

    assert seen_distinct == len(SUPPORTED_LOCALES) - 2

    hant_html = build_explore_story_html(
        card, [dsh_app], custom_story_html=neutral_dsh_story_html, theme="dark", mode="web", lang="zh-Hant"
    )["story_html"]
    assert 'lang="zh-Hant"' in hant_html
    for expected_trad in ("報表", "遙控", "糾偏", "鏈接", "環境", "項目"):
        assert expected_trad in hant_html, f"Missing expected zh-Hant term {expected_trad}"
    for forbidden_simp in ("报表", "遥控", "纠偏", "链接", "环境", "项目"):
        assert forbidden_simp not in hant_html, f"Stray simplified term {forbidden_simp} in zh-Hant"

    # End-to-end API verification via Admin card creation & public feed/story endpoints
    with SessionLocal() as db:
        user = db.query(User).first()
        db_app = AppListing(
            developer_id=user.id,
            slug="dsh-go",
            bundle_name="ccchimneyyy.dsh.go",
            name="DSH Go",
            subtitle="把本机 Linux 与多主机 SSH 遥控 AI 工作台装进口袋",
            description="DSH Go",
            category="效率工具",
            appgallery_url="https://appgallery.huawei.com/app/detail?id=ccchimneyyy.dsh.go",
            github_repo="ccch1mneyyy/dsh-Go",
            developer_name_override="ccch1mneyyy",
            supported_devices_csv="phone,tablet",
            status="published",
            composite_rating=4.9,
            published_at=now,
        )
        db.add(db_app)
        db.commit()
        db.refresh(db_app)
        db_app_id = db_app.id

    login = api_client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "admin@qmart.test", "password": "AdminPass123!"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    r = api_client.post(
        "/api/v1/admin/explore/cards",
        headers=headers,
        json={
            "card_type": "hero_story",
            "eyebrow": "重磅上架 · 效率神器",
            "title": "DSH Go：把本机 Linux 与多主机 AI 工作台装进口袋",
            "subtitle": "原作者 ccch1mneyyy 官方鸿蒙版 v1.7.0 上线",
            "accent_color": "#2B468B",
            "target_devices": ["phone", "tablet"],
            "app_ids": [db_app_id],
            "action_label": "安装",
            "action_target": "dsh-go",
            "story_html": neutral_dsh_story_html,
            "sort_order": 6,
            "is_published": True,
        },
    )
    assert r.status_code == 201, r.text
    created_id = r.json()["id"]

    for lang in SUPPORTED_LOCALES:
        feed = api_client.get(f"/api/v1/explore/feed?device=phone&lang={lang}")
        assert feed.status_code == 200
        cards_by_id = {c["id"]: c for c in feed.json()["cards"]}
        assert created_id in cards_by_id
        card_obj = cards_by_id[created_id]
        story = api_client.get(
            f"/api/v1/explore/cards/{created_id}/story?device=phone&theme=dark&mode=native&lang={lang}"
        )
        assert story.status_code == 200
        html_body = story.json()["story_html"]
        assert f'lang="{lang}"' in html_body
        assert f'dir="{"rtl" if lang == "ar" else "ltr"}"' in html_body
        if lang in non_cjk_langs:
            assert not CJK_RE.search(card_obj["eyebrow"]), f"CJK eyebrow leak dsh-go {lang}"
            assert not CJK_RE.search(card_obj["title"]), f"CJK title leak dsh-go {lang}"
            assert not CJK_RE.search(card_obj["subtitle"]), f"CJK subtitle leak dsh-go {lang}"
            assert not CJK_RE.search(html_body), f"CJK story leak dsh-go {lang}"


def test_open_core_app_i18n_and_video_spotlight_cards(api_client):
    import json
    from qmart.database import SessionLocal
    from qmart.models import ExploreCard, StoreBanner

    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        user = db.query(User).first()
        app_row = AppListing(
            developer_id=user.id,
            slug="i18n-video-demo",
            bundle_name="org.qmart.i18nvideo",
            name="I18nVideo",
            subtitle="中文副标题",
            description="中文完整应用简介",
            i18n_json=json.dumps({
                "en-US": {"subtitle": "English subtitle", "description": "English full description"},
                "ja-JP": {"subtitle": "日本語のサブタイトル", "description": "日本語の説明"},
            }, ensure_ascii=False),
            category="效率工具",
            appgallery_url="https://appgallery.huawei.com/app/detail?id=org.qmart.i18nvideo",
            appgallery_regions_csv="GLOBAL",
            supported_devices_csv="phone,tablet,pc_2in1",
            status="published",
            is_featured=True,
            composite_rating=4.9,
            published_at=now,
        )
        db.add(app_row)
        db.flush()
        db.add(
            AppRelease(
                app_id=app_row.id,
                tag_name="v1.0.0",
                version_name="1.0.0",
                version_code=10000,
                release_notes="中文更新日志",
                release_notes_i18n_json=json.dumps({"en-US": "English release notes"}, ensure_ascii=False),
                asset_name="demo.hap",
                asset_url="https://example.com/demo.hap",
                asset_size=1234,
                is_signed=False,
            )
        )
        banner_row = StoreBanner(
            scope="apps_top",
            eyebrow="重磅精选",
            title="中文横幅标题",
            subtitle="中文横幅副标题",
            i18n_json=json.dumps({
                "en-US": {
                    "eyebrow": "FEATURED",
                    "title": "English Banner Title",
                    "subtitle": "English Banner Subtitle",
                }
            }, ensure_ascii=False),
            app_id=app_row.id,
            sort_order=1,
            is_published=True,
        )
        card_row = ExploreCard(
            card_type="video_spotlight",
            eyebrow="视频精选",
            title="中文视频标题",
            subtitle="中文视频副标题",
            video_url="/media/demo/preview.mp4",
            i18n_json=json.dumps({
                "en-US": {
                    "eyebrow": "VIDEO PICK",
                    "title": "English Video Spotlight",
                    "subtitle": "Watch in action",
                    "action_label": "Install",
                }
            }, ensure_ascii=False),
            accent_color="#0A59F7",
            target_devices_csv="phone,tablet,pc_2in1",
            app_ids_json=json.dumps([app_row.id]),
            action_label="安装",
            action_target="i18n-video-demo",
            sort_order=1,
            is_published=True,
            published_at=now,
        )
        db.add_all([banner_row, card_row])
        db.commit()
        card_id = card_row.id

    # 1. Explicit ?lang=en-US on /apps/{slug} localizes subtitle/description and STILL strips unsigned releases
    detail_en = api_client.get("/api/v1/apps/i18n-video-demo?lang=en-US")
    assert detail_en.status_code == 200
    body_en = detail_en.json()
    assert body_en["subtitle"] == "English subtitle"
    assert body_en["description"] == "English full description"
    assert body_en["releases"] == []  # commercial HarmonyOS Open Core strips unsigned releases

    # 2. Accept-Language header on /apps resolves ja-JP when ?lang is omitted
    list_ja = api_client.get("/api/v1/apps?q=i18n-video-demo", headers={"Accept-Language": "ja-JP,ja;q=0.9"})
    assert list_ja.status_code == 200
    items_ja = list_ja.json()
    assert len(items_ja) == 1
    assert items_ja[0]["subtitle"] == "日本語のサブタイトル"

    # 3. Storefront apps-home localizes banner copy and app summaries
    home_en = api_client.get("/api/v1/store/apps-home?lang=en-US")
    assert home_en.status_code == 200
    banners_en = home_en.json()["hero_banners"]
    hit_banner = next((b for b in banners_en if b["title"] == "English Banner Title"), None)
    assert hit_banner is not None
    assert hit_banner["eyebrow"] == "FEATURED"
    assert hit_banner["subtitle"] == "English Banner Subtitle"

    # 4. Explore feed returns video_spotlight with video_url, DB i18n, and Open Core CTA sanitization ("Install" -> "View")
    feed_en = api_client.get("/api/v1/explore/feed?device=phone&lang=en-US")
    assert feed_en.status_code == 200
    video_card = next((c for c in feed_en.json()["cards"] if c["id"] == card_id), None)
    assert video_card is not None
    assert video_card["card_type"] == "video_spotlight"
    assert video_card["video_url"] == "/media/demo/preview.mp4"
    assert video_card["title"] == "English Video Spotlight"
    assert video_card["action_label"] == "View"


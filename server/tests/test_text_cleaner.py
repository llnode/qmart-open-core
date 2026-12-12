from __future__ import annotations

import base64
from unittest.mock import MagicMock, patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from qmart.github_collector import fetch_github_repo_overview, parse_github_releases_payload
from qmart.models import AppListing, AppRelease, Base, User
from qmart.text_cleaner import (
    clean_github_markdown_for_reading,
    clean_plain_subtitle,
    contains_raw_html,
    needs_subtitle_cleaning,
)


def test_strips_badges_shields_analytics_and_raw_img_tags():
    raw = """
# Awesome Harmony App

[![Stars](https://img.shields.io/github/stars/demo/app?style=for-the-badge)](https://github.com/demo/app/stargazers)
[![Forks](https://img.shields.io/github/forks/demo/app)](https://github.com/demo/app/network)
[![License](https://img.shields.io/github/license/demo/app)](https://github.com/demo/app/blob/main/LICENSE)
![Badgen](https://badgen.net/github/release/demo/app)
![Visitors](https://komarev.com/ghpvc/?username=demo)
![Visitor Badge](https://api.visitorbadge.io/api/visitors?path=demo/app)
![Contributors](https://contrib.rocks/image?repo=demo/app)
[![Star History Chart](https://api.star-history.com/svg?repos=demo/app&type=Date)](https://star-history.com/#demo/app&Date)

- ![Stars](https://shields.io/badge/test-123-blue)
- Real feature: offline sync and local backup.

![Main UI Screenshot](https://raw.githubusercontent.com/demo/app/main/docs/screenshot.png)
<img src="https://raw.githubusercontent.com/demo/app/main/logo.png" width="128" alt="Logo" />
"""
    cleaned = clean_github_markdown_for_reading(raw)
    assert "shields.io" not in cleaned
    assert "badgen.net" not in cleaned
    assert "komarev.com" not in cleaned
    assert "visitorbadge" not in cleaned
    assert "contrib.rocks" not in cleaned
    assert "star-history.com" not in cleaned
    assert "<img" not in cleaned
    assert "- Real feature: offline sync and local backup." in cleaned
    # Orphan bullet from removed badge must be dropped, while non-badge screenshot stays.
    assert "\n- \n" not in cleaned
    assert "![Main UI Screenshot](https://raw.githubusercontent.com/demo/app/main/docs/screenshot.png)" in cleaned


def test_strips_comments_style_and_script_blocks():
    raw = """<!--
  Multi-line HTML comment
  should never leak into output
-->
<style>
  .markdown-body h1 { color: red; }
</style>
<script>
  console.log("tracking");
</script>
<h2>Release v2.0</h2>
<p>Added hardware decoding &amp; fixed crash on launch.</p>
<!-- trailing single-line comment -->
"""
    cleaned = clean_github_markdown_for_reading(raw)
    assert "<!--" not in cleaned
    assert "Multi-line HTML comment" not in cleaned
    assert ".markdown-body" not in cleaned
    assert "console.log" not in cleaned
    assert "## Release v2.0" in cleaned
    assert "Added hardware decoding & fixed crash on launch." in cleaned
    assert not contains_raw_html(cleaned)


def test_div_center_headings_anchors_br_hr_and_formatting():
    raw = """<div align="center">
  <a href="https://github.com/demo/app/stargazers">
    <img src="https://img.shields.io/github/stars/demo/app" alt="stars" />
  </a>
  <h1><img src="logo.png" width="48"> QNote 笔记</h1>
  <p>一款 <strong>轻量</strong>、<em>原生</em> 的 <code>ArkTS</code> 应用。<br/>支持 <a href="https://example.com/docs">在线文档</a>、
  <a href="https://example.com/home">https://example.com/home</a> 与 <a href="#faq">常见问题</a>。</p>
</div>
<hr />
<h3>变更日志</h3>
<ul>
  <li><p>优化启动速度</p></li>
  <li>修复深色模式图标 &nbsp; 显示问题</li>
</ul>
"""
    cleaned = clean_github_markdown_for_reading(raw)
    assert "<div" not in cleaned
    assert "<a " not in cleaned
    assert "<img" not in cleaned
    assert "<br" not in cleaned
    assert "<hr" not in cleaned
    assert "# QNote 笔记" in cleaned
    assert "一款 **轻量**、*原生* 的 `ArkTS` 应用。" in cleaned
    assert "[在线文档](https://example.com/docs)" in cleaned
    assert "https://example.com/home" in cleaned
    assert "[https://example.com/home]" not in cleaned
    assert "常见问题" in cleaned
    assert "(#faq)" not in cleaned
    assert "---" in cleaned
    assert "### 变更日志" in cleaned
    assert "- 优化启动速度" in cleaned
    assert "- 修复深色模式图标 显示问题" in cleaned
    assert not contains_raw_html(cleaned)


def test_details_summary_and_html_tables():
    raw = """
<details>
<summary>点击展开完整快捷键与版本对比</summary>
<table>
  <thead>
    <tr>
      <th>快捷键</th>
      <th>功能说明</th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><code>Ctrl + K</code></td>
      <td>打开全局命令面板<br>支持拼音首字母检索</td>
      <td>&nbsp;</td>
    </tr>
    <tr>
      <td><img src="https://img.shields.io/badge/ok-green" /></td>
      <td><img src="https://img.shields.io/badge/skip-gray" /></td>
    </tr>
  </tbody>
</table>
</details>
"""
    cleaned = clean_github_markdown_for_reading(raw)
    assert "<details" not in cleaned
    assert "<summary" not in cleaned
    assert "<table" not in cleaned
    assert "<tr" not in cleaned
    assert "<td" not in cleaned
    assert "<th" not in cleaned
    assert "点击展开完整快捷键与版本对比" in cleaned
    assert "快捷键 | 功能说明" in cleaned
    assert "`Ctrl + K` | 打开全局命令面板 支持拼音首字母检索" in cleaned
    # Trailing empty cell shouldn't leave trailing pipe, and image-only row should be skipped.
    assert "功能说明 |" not in cleaned
    assert not contains_raw_html(cleaned)


def test_preserves_fenced_code_blocks_inline_code_and_autolinks():
    raw = """
Use `<div class="card">` and `<!-- placeholder -->` in templates.

See <https://github.com/demo/app/compare/v1.0...v1.1> for full diff.

```html
<!-- Keep raw HTML inside fenced code block -->
<div align="center">
  <img src="https://img.shields.io/badge/example-blue" />
  <p>Hello <b>World</b></p>
</div>
```

~~~python
def check_tag(html_str: str) -> bool:
    return "<script>" in html_str
~~~

<pre><code class="language-bash">npm install &amp;&amp; npm run build</code></pre>
"""
    cleaned = clean_github_markdown_for_reading(raw)
    assert "`<div class=\"card\">`" in cleaned
    assert "`<!-- placeholder -->`" in cleaned
    assert "https://github.com/demo/app/compare/v1.0...v1.1" in cleaned
    assert "<!-- Keep raw HTML inside fenced code block -->" in cleaned
    assert '<div align="center">' in cleaned
    assert '<img src="https://img.shields.io/badge/example-blue" />' in cleaned
    assert 'return "<script>" in html_str' in cleaned
    assert "```bash\nnpm install && npm run build\n```" in cleaned
    assert not contains_raw_html(cleaned)


def test_bilingual_chinese_english_readme_and_max_length():
    raw = """<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="dark.png">
    <img alt="Banner" src="light.png">
  </picture>
  <h2>QReader — 跨设备开源阅读器</h2>
  <p><font size="3">Cross-platform HarmonyOS &amp; OpenHarmony reader</font></p>
</div>

## 主要功能 Features
- <b>WebDAV</b> 同步与本地缓存
- <kbd>Space</kbd> 翻页与多端自适应布局
- Full changelog preserved: v1.0.0 -> v1.2.0
"""
    cleaned = clean_github_markdown_for_reading(raw)
    assert "<picture" not in cleaned
    assert "<source" not in cleaned
    assert "<font" not in cleaned
    assert "<kbd" not in cleaned
    assert "## QReader — 跨设备开源阅读器" in cleaned
    assert "Cross-platform HarmonyOS & OpenHarmony reader" in cleaned
    assert "## 主要功能 Features" in cleaned
    assert "- **WebDAV** 同步与本地缓存" in cleaned
    assert "- Space 翻页与多端自适应布局" in cleaned
    assert "Full changelog preserved: v1.0.0 -> v1.2.0" in cleaned
    assert len(clean_github_markdown_for_reading(raw, max_length=40)) <= 40


def test_clean_plain_subtitle_and_detection():
    assert not needs_subtitle_cleaning("轻量流畅的鸿蒙原生阅读器")
    assert needs_subtitle_cleaning("<p>Fast <b>Markdown</b> reader</p>")
    assert needs_subtitle_cleaning("![Stars](https://img.shields.io/github/stars/a/b) Fast client")
    assert needs_subtitle_cleaning("Check [Docs](https://example.com) &amp; build")

    sub = clean_plain_subtitle(
        "[![Stars](https://img.shields.io/github/stars/a/b)](https://github.com/a/b) "
        "<b>Fast</b> [Markdown](https://example.com) &amp; `ArkTS` reader\nwith offline support",
        max_length=200,
    )
    assert sub == "Fast Markdown & ArkTS reader with offline support"

    truncated = clean_plain_subtitle("A" * 250, max_length=200)
    assert len(truncated) == 200
    assert truncated.endswith("…")


def test_github_collector_cleans_readme_and_release_notes():
    releases = parse_github_releases_payload(
        [
            {
                "id": 42,
                "tag_name": "v1.2.0",
                "draft": False,
                "prerelease": False,
                "body": (
                    "<!-- release banner -->\n"
                    "<h2>What's Changed</h2>\n"
                    "<ul><li>Fixed <code>OAuth</code> redirect &amp; UI lag</li></ul>\n"
                    "<a href='https://img.shields.io/badge/ci-pass-green'>"
                    "<img src='https://img.shields.io/badge/ci-pass-green'></a>"
                ),
                "assets": [
                    {
                        "name": "Demo-1.2.0.hap",
                        "browser_download_url": "https://github.com/demo/app/releases/download/v1.2.0/Demo-1.2.0.hap",
                        "size": 1024,
                    }
                ],
            }
        ]
    )
    assert len(releases) == 1
    assert "## What's Changed" in releases[0].release_notes
    assert "- Fixed `OAuth` redirect & UI lag" in releases[0].release_notes
    assert not contains_raw_html(releases[0].release_notes)

    raw_readme = (
        "<div align='center'><h1>DemoApp</h1>"
        "<img src='https://img.shields.io/github/stars/demo/app'></div>\n"
        "<p>Clean HarmonyOS utility.</p>"
    )
    encoded = base64.b64encode(raw_readme.encode("utf-8")).decode("ascii")

    repo_resp = MagicMock(status_code=200)
    repo_resp.json.return_value = {
        "name": "app",
        "description": "Clean HarmonyOS utility",
        "stargazers_count": 10,
        "forks_count": 2,
        "fork": False,
        "owner": {"login": "demo"},
        "license": {"spdx_id": "MIT"},
    }
    readme_resp = MagicMock(status_code=200)
    readme_resp.json.return_value = {"encoding": "base64", "content": encoded}

    fake_client = MagicMock()
    fake_client.__enter__.return_value = fake_client
    fake_client.__exit__.return_value = False
    fake_client.get.side_effect = [repo_resp, readme_resp]

    with patch("qmart.github_collector.httpx.Client", return_value=fake_client):
        overview = fetch_github_repo_overview("demo/app")

    assert "# DemoApp" in overview.readme_markdown
    assert "Clean HarmonyOS utility." in overview.readme_markdown
    assert not contains_raw_html(overview.readme_markdown)


def test_clean_published_apps_text_script_dry_run_and_apply():
    from scripts.clean_published_apps_text import clean_published_apps_text

    eng = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=eng)
    Session = sessionmaker(bind=eng, autoflush=False, autocommit=False)

    with Session() as db:
        dev = User(
            email="dev@test.local",
            username="dev",
            display_name="Dev",
            password_hash="x",
            role="developer",
        )
        db.add(dev)
        db.flush()

        dirty_app = AppListing(
            developer_id=dev.id,
            slug="dirty-app",
            bundle_name="com.test.dirty",
            name="DirtyApp",
            subtitle="<b>Fast</b> [Client](https://example.com) &amp; Reader",
            description="<div align='center'><img src='https://img.shields.io/badge/a-b-c'><p>Real app description here.</p></div>",
            category="效率工具",
            status="published",
        )
        short_badge_app = AppListing(
            developer_id=dev.id,
            slug="short-app",
            bundle_name="com.test.short",
            name="ShortApp",
            subtitle="Plain clean subtitle",
            description="<img src='https://img.shields.io/badge/only-badge-red'>",
            category="效率工具",
            status="published",
        )
        draft_app = AppListing(
            developer_id=dev.id,
            slug="draft-app",
            bundle_name="com.test.draft",
            name="DraftApp",
            subtitle="Plain subtitle",
            description="<p>Draft app untouched</p>",
            category="效率工具",
            status="draft",
        )
        db.add_all([dirty_app, short_badge_app, draft_app])
        db.flush()

        dirty_rel = AppRelease(
            app_id=dirty_app.id,
            tag_name="v1.0.0",
            version_name="1.0.0",
            version_code=10000,
            release_notes="<!-- note --><h3>Changelog</h3><p>Initial release<br>More fixes</p>",
            asset_name="app.hap",
            asset_url="https://example.com/app.hap",
            asset_size=100,
        )
        db.add(dirty_rel)
        db.commit()

        # Dry run must not mutate database.
        dry = clean_published_apps_text(db, apply=False)
        assert dry["applied"] is False
        assert dry["apps_checked"] == 2
        assert dry["apps_updated"] == 1
        assert dry["subtitles_updated"] == 1
        assert dry["releases_checked"] == 1
        assert dry["releases_updated"] == 1
        assert dry["remaining_html_releases"] == 0

        db.refresh(dirty_app)
        db.refresh(dirty_rel)
        assert "<div" in dirty_app.description
        assert "<b>" in dirty_app.subtitle
        assert "<!-- note -->" in dirty_rel.release_notes

        # Apply must persist cleaned text and never empty short_badge_app's description (< 5 chars fallback).
        applied = clean_published_apps_text(db, apply=True)
        assert applied["applied"] is True
        assert applied["apps_updated"] == 1
        assert applied["subtitles_updated"] == 1
        assert applied["releases_updated"] == 1
        assert applied["remaining_html_releases"] == 0

        db.refresh(dirty_app)
        db.refresh(short_badge_app)
        db.refresh(dirty_rel)
        db.refresh(draft_app)

        assert dirty_app.description == "Real app description here."
        assert dirty_app.subtitle == "Fast Client & Reader"
        assert dirty_rel.release_notes == "### Changelog\n\nInitial release\nMore fixes"
        assert short_badge_app.description == "<img src='https://img.shields.io/badge/only-badge-red'>"
        assert draft_app.description == "<p>Draft app untouched</p>"

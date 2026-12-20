"""Editorial HTML Long-Form Story Builder for Qmart Open Core Explore Cards.

Magazine-grade, frameless editorial layout inspired by Apple App Store Today:
- Zero nested cards: continuous breathable paper/obsidian canvas.
- Security & XSS hardening (`A2-04`):
  - Custom curated HTML passes through a strict stdlib `HTMLParser` allowlist
    sanitizer (`sanitize_story_html`) BEFORE token expansion, stripping `<script>`,
    `<iframe>`, `<object>`, `<embed>`, `<form>`, `<style>`, all `on*` event
    handlers, inline `style`, and unsafe URI schemes (`javascript:`, `data:`, etc.).
  - Font stylesheets omit inline `onload` handlers and are only linked when the
    local CSS asset exists on disk under `STORAGE_DIR` (`A2-17`).
- Open Core regional compliance (`A2-10`, `A5-09`):
  - Accepts regionally filtered `app_store_links` (`app_id -> (ag_url, at_url)`)
    so unavailable AppGallery/AppTest URLs never leak into rendered stories.
  - Strips unsigned sideload version text on commercial HarmonyOS Open Core and
    emits `config.APP_DEEP_LINK_SCHEME` (`qmart-opencore://`) for native links.
"""
from __future__ import annotations

import html
import re
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from typing import Any

from . import config as _config
from .config import PUBLIC_BASE_URL
from .i18n_explore import (
    FLAGSHIP_PROFILES_EN,
    get_flagship_rich_story,
    is_rtl,
    localize_curated_card_fields,
    normalize_lang,
    t_app_intro_fallback,
    t_category,
    t_category_story_intro,
    t_device_sentence,
    t_fallback_devices_detail,
    t_fallback_latest_detail,
    t_multi_app_lead,
    to_zh_hant,
    ui_t,
)
from .i18n_flagship_stories import localize_app_display_name
from .models import AppListing, AppMedia
from .schemas import ExploreCardOut
from .serializers import resolve_developer_name
from .story_profiles import APP_STORY_PROFILES

SHANGHAI_TZ = timezone(timedelta(hours=8))

_MD_IMAGE_RE = re.compile(r"!\[[^\]]*\]\([^)]+\)")
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_BADGE_LINE_RE = re.compile(r"(?:shields\.io|badge|github\.com/.+/workflows|star-history|afdian\.com|buymeacoffee)", re.I)
_NOISE_LINE_RE = re.compile(
    r"^(?:下载|download|安装|install|许可证|license|致谢|acknowledg|免责声明|disclaimer|赞赏|赞助|捐赠|contact|反馈|qq\s*群|telegram\s*群|开源鸿蒙原生应用|包名：|versionCode)",
    re.I,
)
_MULTI_SPACE_RE = re.compile(r"[ \t]{2,}")

DEVICE_LABELS = {
    "phone": "鸿蒙手机",
    "tablet": "鸿蒙平板",
    "pc_2in1": "鸿蒙 PC",
}

CATEGORY_STORY_INTROS: dict[str, str] = {
    "效率工具": "真正称手的工具从不喧宾夺主——它们在手机、平板与电脑之间安静衔接，把一天里最耗神的切换与重复悄然化解。",
    "影音娱乐": "晚间灯光暗下来，点开一块清澈的屏幕，让画面、声音与节奏自然流动，本身就是一天里最难得的松弛。",
    "社交通讯": "少一点红点撕扯，多一点清净分寸，把真正关心的人与社区讨论留在一个顺手的地方。",
    "阅读资讯": "慢下来，给眼睛留一点呼吸的余地。好的阅读器不抢戏，只替你把零散的片刻接回完整的思绪。",
    "开发调试": "许多让人拍案叫绝的开源工具，都始于某个深夜的一句念头——「要是手边这台鸿蒙设备自己就能搞定就好了」。",
    "系统增强": "决定你是否真正离不开一台设备的，往往不是发布会上的大词，而是那些每天默默运转的系统级细节。",
    "生活服务": "把家里的一盏灯、账单里的一笔续费都安顿妥帖，日子便多了一份不慌不忙的掌控感。",
    "游戏": "无论是在掌心指尖的毫秒节奏里，还是在平板大屏的高帧世界里，原生适配总能唤回最初纯粹的快乐。",
}

_FOCUS_STYLES: dict[str, tuple[str, str]] = {
    # (aspect-ratio, object-position)
    # Showcase posters place headlines in top ~32% and actual device UI in lower ~64%!
    "top": ("16 / 10", "50% 10%"),
    "upper": ("16 / 10", "50% 34%"),
    "mid": ("16 / 10", "50% 54%"),
    "lower": ("16 / 10", "50% 78%"),
    "ui-phone": ("4 / 3", "50% 70%"),
    "ui-wide": ("16 / 10", "50% 70%"),
    "poster": ("16 / 9", "50% 50%"),
    "wide": ("16 / 10", "50% 66%"),
    "tall": ("4 / 3", "50% 62%"),
    "hero": ("16 / 9", "50% 24%"),
}


_ALLOWED_STORY_TAGS: frozenset[str] = frozenset(
    {
        "section", "article", "div", "p", "h1", "h2", "h3", "h4", "h5", "h6",
        "ul", "ol", "li", "blockquote", "strong", "b", "em", "i", "u", "s",
        "code", "pre", "span", "br", "hr", "figure", "figcaption", "img", "a",
        "table", "thead", "tbody", "tr", "th", "td", "sup", "sub", "small", "mark",
    }
)
_VOID_STORY_TAGS: frozenset[str] = frozenset({"br", "hr", "img"})
# Paired drop tags discard both the element and its inner subtree until a matching
# closing tag is popped off `_drop_stack`. Void drop tags (`<link>`, `<meta>`, `<base>`,
# `<embed>`) have no closing tag in HTML5 and must be discarded immediately without
# pushing onto `_drop_stack` (otherwise e.g. `<meta charset="utf-8">` would swallow the
# rest of the document).
_VOID_DROP_TAGS: frozenset[str] = frozenset({"link", "meta", "base", "embed"})
_DROP_CONTENT_TAGS: frozenset[str] = frozenset(
    {
        "script", "style", "iframe", "object", "form", "noscript",
        "svg", "math", "template", "textarea", "title", "head",
    }
)
_GLOBAL_SAFE_ATTRS: frozenset[str] = frozenset({"class", "title", "dir", "lang", "aria-hidden", "aria-label"})
_LOCALIZABLE_TEXT_ATTRS: frozenset[str] = frozenset({"title", "alt", "aria-label"})
_SAFE_HREF_PREFIXES: tuple[str, ...] = ("https://", "http://", "/", "qmart://", "qmart-opencore://")
_SAFE_SRC_PREFIXES: tuple[str, ...] = ("https://", "http://", "/")


def _is_safe_story_url(url: str | None, *, allowed_prefixes: tuple[str, ...]) -> bool:
    if not url:
        return False
    # Strip ASCII control characters and whitespace before scheme validation.
    cleaned = re.sub(r"[\x00-\x20\x7f]+", "", url.strip())
    if not cleaned or cleaned.startswith(("//", "/\\")):
        return False
    low = cleaned.lower()
    return any(low.startswith(prefix) for prefix in allowed_prefixes)


class _StoryHTMLSanitizer(HTMLParser):
    """Strict allowlist HTML sanitizer using Python stdlib HTMLParser (zero extra deps).

    Optional `token_pattern` + `token_expander` expands custom editorial tokens strictly
    on literal HTML text nodes in a single pass, so tokens can never break out of HTML
    attributes or trigger second-order expansion on already-rendered app metadata.
    """

    def __init__(
        self,
        *,
        token_pattern: re.Pattern[str] | None = None,
        token_expander: Callable[[re.Match[str]], str] | None = None,
        text_transform: Callable[[str], str] | None = None,
    ) -> None:
        super().__init__(convert_charrefs=True)
        self._out: list[str] = []
        self._drop_stack: list[str] = []
        self._open_tags: list[str] = []
        self._text_buf: list[str] = []
        self._token_pattern = token_pattern
        self._token_expander = token_expander
        self._text_transform = text_transform

    def _flush_text(self) -> None:
        if not self._text_buf:
            return
        raw_text = "".join(self._text_buf)
        self._text_buf.clear()
        if self._token_pattern is None or self._token_expander is None:
            text_val = self._text_transform(raw_text) if self._text_transform else raw_text
            self._out.append(html.escape(text_val, quote=False))
            return
        # Single-pass text-node-only token expansion: emit escaped literal text around
        # each token match and append the trusted rendered HTML without re-scanning it.
        last_end = 0
        for match in self._token_pattern.finditer(raw_text):
            if match.start() > last_end:
                literal = raw_text[last_end : match.start()]
                if self._text_transform:
                    literal = self._text_transform(literal)
                self._out.append(html.escape(literal, quote=False))
            self._out.append(self._token_expander(match))
            last_end = match.end()
        if last_end < len(raw_text):
            tail = raw_text[last_end:]
            if self._text_transform:
                tail = self._text_transform(tail)
            self._out.append(html.escape(tail, quote=False))

    def _clean_attrs(self, tag: str, attrs: list[tuple[str, str | None]]) -> list[tuple[str, str]]:
        cleaned: list[tuple[str, str]] = []
        has_blank_target = False
        has_rel = False
        for raw_name, raw_val in attrs:
            name = (raw_name or "").strip().lower()
            if not name or name.startswith("on") or name == "style":
                continue
            val = (raw_val or "").strip()
            if self._text_transform and name in _LOCALIZABLE_TEXT_ATTRS and val:
                val = self._text_transform(val)
            if name in _GLOBAL_SAFE_ATTRS:
                cleaned.append((name, val))
            elif tag == "a":
                if name == "href":
                    if _is_safe_story_url(val, allowed_prefixes=_SAFE_HREF_PREFIXES):
                        cleaned.append(("href", val))
                elif name == "target" and val in {"_blank", "_self"}:
                    cleaned.append(("target", val))
                    if val == "_blank":
                        has_blank_target = True
                elif name == "rel":
                    cleaned.append(("rel", "noopener noreferrer"))
                    has_rel = True
            elif tag == "img":
                if name == "src":
                    if _is_safe_story_url(val, allowed_prefixes=_SAFE_SRC_PREFIXES):
                        cleaned.append(("src", val))
                elif name in {"alt", "loading"}:
                    if name == "loading" and val not in {"lazy", "eager"}:
                        continue
                    cleaned.append((name, val))
                elif name in {"width", "height"} and val.isdigit():
                    cleaned.append((name, val))
            elif tag in {"td", "th"} and name in {"colspan", "rowspan"} and val.isdigit():
                cleaned.append((name, val))
        if tag == "a" and has_blank_target and not has_rel:
            cleaned.append(("rel", "noopener noreferrer"))
        return cleaned

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._flush_text()
        t = tag.lower()
        if t in _VOID_DROP_TAGS:
            return
        if t in _DROP_CONTENT_TAGS:
            self._drop_stack.append(t)
            return
        if self._drop_stack or t not in _ALLOWED_STORY_TAGS:
            return
        safe_attrs = self._clean_attrs(t, attrs)
        attr_str = "".join(f' {k}="{html.escape(v, quote=True)}"' for k, v in safe_attrs)
        if t in _VOID_STORY_TAGS:
            self._out.append(f"<{t}{attr_str} />")
        else:
            self._open_tags.append(t)
            self._out.append(f"<{t}{attr_str}>")

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._flush_text()
        t = tag.lower()
        if t in _VOID_DROP_TAGS or t in _DROP_CONTENT_TAGS or self._drop_stack or t not in _ALLOWED_STORY_TAGS:
            return
        safe_attrs = self._clean_attrs(t, attrs)
        attr_str = "".join(f' {k}="{html.escape(v, quote=True)}"' for k, v in safe_attrs)
        if t in _VOID_STORY_TAGS:
            self._out.append(f"<{t}{attr_str} />")
        else:
            self._out.append(f"<{t}{attr_str}></{t}>")

    def handle_endtag(self, tag: str) -> None:
        self._flush_text()
        t = tag.lower()
        if t in _VOID_DROP_TAGS:
            return
        if t in _DROP_CONTENT_TAGS:
            # Only exit drop mode when the closing tag matches an actually open drop tag,
            # preventing mismatched closers like `<svg></form><p>...</p></svg>` from escaping.
            if t in self._drop_stack:
                while self._drop_stack:
                    if self._drop_stack.pop() == t:
                        break
            return
        if self._drop_stack or t not in _ALLOWED_STORY_TAGS or t in _VOID_STORY_TAGS:
            return
        if t in self._open_tags:
            while self._open_tags:
                top = self._open_tags.pop()
                self._out.append(f"</{top}>")
                if top == t:
                    break

    def handle_comment(self, data: str) -> None:
        self._flush_text()

    def handle_decl(self, decl: str) -> None:
        self._flush_text()

    def handle_pi(self, data: str) -> None:
        self._flush_text()

    def handle_data(self, data: str) -> None:
        if self._drop_stack:
            return
        self._text_buf.append(data)

    def get_html(self) -> str:
        self._flush_text()
        while self._open_tags:
            self._out.append(f"</{self._open_tags.pop()}>")
        return "".join(self._out)


def sanitize_story_html(raw_html: str) -> str:
    """Sanitize untrusted/curated editorial HTML with a strict tag/attribute/URL allowlist."""
    if not raw_html:
        return ""
    parser = _StoryHTMLSanitizer()
    parser.feed(raw_html)
    parser.close()
    return parser.get_html()


def _native_deep_link_scheme(open_core: bool) -> str:
    """Resolve the native deep-link URI scheme (`qmart-opencore` in Open Core)."""
    if open_core:
        scheme = (_config.APP_DEEP_LINK_SCHEME or "qmart-opencore").strip()
        return "qmart-opencore" if scheme == "qmart" else scheme
    return "qmart"


def _abs_url(url: str | None, base_url: str) -> str:
    if not url:
        return ""
    u = url.strip()
    cleaned = re.sub(r"[\x00-\x20\x7f]+", "", u)
    low = cleaned.lower()
    if low.startswith(("http://", "https://")):
        return u
    if low.startswith(("javascript:", "vbscript:", "data:")) or cleaned.startswith(("//", "/\\")):
        return ""
    if u.startswith("/"):
        return f"{base_url.rstrip('/')}{u}"
    return f"{base_url.rstrip('/')}/{u}"


def _strip_md(line: str) -> str:
    s = _MD_IMAGE_RE.sub("", line)
    s = _HTML_TAG_RE.sub(" ", s)
    s = _MD_LINK_RE.sub(r"\1", s)
    s = re.sub(r"[#*_`>~]+", "", s)
    return _MULTI_SPACE_RE.sub(" ", s).strip()


def _clean_story_paragraphs(raw: str, max_paragraphs: int = 3, max_chars: int = 460) -> list[str]:
    """Extract genuine prose paragraphs from an app's README/description."""
    if not raw:
        return []
    text = raw.replace("\r\n", "\n")
    text = re.sub(r"```[\s\S]*?```", "", text)

    paragraphs: list[str] = []
    buf: list[str] = []

    def flush() -> None:
        if not buf:
            return
        joined = _strip_md(" ".join(buf))
        if (
            len(joined) >= 22
            and not _BADGE_LINE_RE.search(joined)
            and not _NOISE_LINE_RE.match(joined)
            and "http://" not in joined
            and "https://" not in joined
        ):
            paragraphs.append(joined)
        buf.clear()

    for line in text.split("\n"):
        stripped = line.strip()
        if not stripped:
            flush()
            continue
        if _BADGE_LINE_RE.search(stripped):
            continue
        if stripped.startswith(("|", "---", "===", "![", "#", "-", "*", "•")):
            flush()
            continue
        if re.match(r"^\d+\.\s+", stripped):
            flush()
            continue
        cleaned_line = _strip_md(stripped)
        if cleaned_line and not _NOISE_LINE_RE.match(cleaned_line):
            buf.append(cleaned_line)
            if sum(len(x) for x in buf) > 220:
                flush()
        if len(paragraphs) >= max_paragraphs:
            break
    flush()

    out: list[str] = []
    total = 0
    seen: set[str] = set()
    for p in paragraphs:
        key = p[:32].lower()
        if key in seen:
            continue
        seen.add(key)
        if total + len(p) > max_chars and out:
            break
        out.append(p[:240] + ("…" if len(p) > 240 else ""))
        total += len(p)
        if len(out) >= max_paragraphs:
            break
    return out


def _extract_feature_bullets(app: AppListing, max_items: int = 4) -> list[tuple[str, str]]:
    """Extract concrete, factual capability bullets from README & latest release notes."""
    sources: list[str] = []
    if app.description:
        sources.append(app.description)
    if app.releases and app.releases[0].release_notes:
        sources.append(app.releases[0].release_notes)

    items: list[tuple[str, str]] = []
    seen: set[str] = set()
    for src in sources:
        clean_src = re.sub(r"```[\s\S]*?```", "", src.replace("\r\n", "\n"))
        for raw_line in clean_src.split("\n"):
            s = raw_line.strip()
            if not re.match(r"^(?:[-*•]|\d+[.)])\s+", s):
                continue
            body = re.sub(r"^(?:[-*•]|\d+[.)])\s+", "", s)
            body = _strip_md(body)
            if (
                len(body) < 10
                or len(body) > 150
                or _BADGE_LINE_RE.search(body)
                or _NOISE_LINE_RE.match(body)
                or body.lower().endswith((".hap", ".apk", ".zip", ".app"))
                or "unsigned.hap" in body.lower()
                or "signed.hap" in body.lower()
                or "http://" in body
                or "https://" in body
            ):
                continue
            # Split into (title, detail) on Chinese/English colon or dash if present
            m = re.match(r"^([^：:—–\-]{2,22})[：:—–]\s*(.{6,})$", body)
            if m:
                title, detail = m.group(1).strip(), m.group(2).strip()
            else:
                title, detail = "", body
            dedup_key = (title or detail)[:20].lower()
            if dedup_key in seen:
                continue
            seen.add(dedup_key)
            items.append((title, detail))
            if len(items) >= max_items:
                return items
    return items


def _device_sentence(devices_csv: str) -> str:
    devs = [d.strip() for d in (devices_csv or "").split(",") if d.strip()]
    labels = [DEVICE_LABELS[d] for d in devs if d in DEVICE_LABELS]
    if not labels:
        return "鸿蒙设备"
    if len(labels) == 1:
        return labels[0]
    return "、".join(labels[:-1]) + "与" + labels[-1]


def _pick_screenshot(app: AppListing, spec: str) -> AppMedia | None:
    """Pick a screenshot by spec: e.g. '0', '1', 'phone:0', 'tablet:1', 'pc_2in1:0'."""
    imgs = [m for m in app.media_items if m.media_kind == "image"]
    if not imgs:
        return None
    spec_clean = (spec or "0").strip().lower()
    if ":" in spec_clean:
        dev_key, idx_str = spec_clean.split(":", 1)
        dev_map = {"pc": "pc_2in1", "2in1": "pc_2in1", "pc_2in1": "pc_2in1", "tablet": "tablet", "phone": "phone"}
        wanted_dev = dev_map.get(dev_key, dev_key)
        filtered = [m for m in imgs if m.device_type == wanted_dev]
        pool = filtered or imgs
        idx = int(idx_str) if idx_str.isdigit() else 0
        return pool[idx % len(pool)]
    idx = int(spec_clean) if spec_clean.isdigit() else 0
    return imgs[idx % len(imgs)]


def _render_feature_list(features: list[tuple[str, str]]) -> str:
    """Render frameless, editorial hairline capability rows (ZERO nested card boxes)."""
    if not features:
        return ""
    rows: list[str] = []
    for title, detail in features:
        if title:
            rows.append(
                f'<li class="feature-item">'
                f'<span class="feature-dot" aria-hidden="true"></span>'
                f'<div class="feature-copy"><strong>{html.escape(title)}</strong>'
                f'<span class="feature-sep"> — </span>{html.escape(detail)}</div>'
                f'</li>'
            )
        else:
            rows.append(
                f'<li class="feature-item">'
                f'<span class="feature-dot" aria-hidden="true"></span>'
                f'<div class="feature-copy">{html.escape(detail)}</div>'
                f'</li>'
            )
    return f'<ul class="feature-list">{"".join(rows)}</ul>'


def _render_app_download_row(
    app: AppListing,
    *,
    base_url: str,
    mode: str,
    lang: str = "zh-Hans",
    open_core: bool = False,
    app_store_links: dict[int, tuple[str | None, str | None]] | None = None,
) -> str:
    """Render a clean Qmart native App List Row (matches Apps tab & Detail shelves — NO nested card!)."""
    loc = normalize_lang(lang)
    icon_src = _abs_url(app.icon_url, base_url)
    display_name = localize_app_display_name(app.slug, app.name, loc)
    initial = html.escape((display_name or "Q")[:1].upper())
    name_esc = html.escape(display_name)
    cat_loc = t_category(app.category, loc)
    if loc == "zh-Hans":
        raw_sub = app.subtitle or ui_t("app_row_sub_tpl", loc, category=cat_loc)
    elif loc == "zh-Hant":
        raw_sub = to_zh_hant(app.subtitle) if app.subtitle else ui_t("app_row_sub_tpl", loc, category=cat_loc)
    else:
        # Avoid leaking raw Chinese subtitles into non-Chinese stories
        has_cjk = bool(re.search(r"[\u4e00-\u9fff]", app.subtitle or ""))
        raw_sub = ui_t("app_row_sub_tpl", loc, category=cat_loc) if (not app.subtitle or has_cjk) else app.subtitle
    sub_esc = html.escape(raw_sub)
    cat_esc = html.escape(cat_loc)
    rating_val = f"{float(app.composite_rating or app.community_rating or 4.5):.1f}"
    dl_suffix = f" · {app.download_count}" if (app.download_count or 0) > 0 else ""

    shield_html = (
        f'<span class="verified-shield" title="{html.escape(ui_t("verified_dev", loc))}">'
        '<svg viewBox="0 0 24 24" width="14" height="14" fill="none">'
        '<path d="M12 2.5L4.5 5.6v5.8c0 4.9 3.2 9.4 7.5 10.6 4.3-1.2 7.5-5.7 7.5-10.6V5.6L12 2.5z" fill="#0A59F7"/>'
        '<path d="M9.2 12.3l2 2 3.8-4.2" stroke="#fff" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>'
        "</svg></span>"
        if app.is_claimed
        else ""
    )

    if icon_src:
        icon_html = f'<img class="app-row-icon" src="{html.escape(icon_src)}" alt="{name_esc}" loading="lazy" />'
    else:
        icon_html = f'<div class="app-row-icon app-row-icon-fallback">{initial}</div>'

    scheme = _native_deep_link_scheme(open_core)
    detail_href = f"{scheme}://app/{html.escape(app.slug)}" if mode == "native" else f"/apps/{html.escape(app.slug)}"
    if open_core:
        if app_store_links is not None and app.id in app_store_links:
            raw_ag, raw_at = app_store_links[app.id]
            ag_url = (raw_ag or "").strip()
            at_url = (raw_at or "").strip()
        else:
            ag_url = (getattr(app, "appgallery_url", None) or "").strip()
            at_url = (getattr(app, "apptest_url", None) or "").strip()
        is_zh_lbl = loc in ("zh-Hans", "zh-Hant")
        if ag_url:
            install_lbl = "AppGallery"
            install_href = f"{scheme}://install/{html.escape(app.slug)}" if mode == "native" else html.escape(ag_url)
        elif at_url:
            install_lbl = "邀测" if is_zh_lbl else "AppTest"
            install_href = f"{scheme}://install/{html.escape(app.slug)}" if mode == "native" else html.escape(at_url)
        else:
            install_lbl = "查看" if is_zh_lbl else "View"
            install_href = detail_href
    else:
        install_href = f"{scheme}://install/{html.escape(app.slug)}" if mode == "native" else f"/apps/{html.escape(app.slug)}#install"
        install_lbl = html.escape(ui_t("install", loc))

    return f"""
    <div class="app-list-row">
      <a class="app-row-main" href="{detail_href}">
        {icon_html}
        <div class="app-row-meta">
          <div class="app-row-name-line">
            <span class="app-row-name">{name_esc}</span>
            {shield_html}
          </div>
          <div class="app-row-sub">{sub_esc}</div>
          <div class="app-row-stats">★ {rating_val} · {cat_esc}{dl_suffix}</div>
        </div>
      </a>
      <a class="app-row-pill" href="{install_href}">{install_lbl}</a>
    </div>
    """


def _render_app_crop_html(
    app: AppListing,
    *,
    spec: str,
    focus: str,
    caption: str,
    base_url: str,
) -> str:
    shot = _pick_screenshot(app, spec)
    if not shot:
        return ""
    aspect, pos = _FOCUS_STYLES.get((focus or "ui-phone").strip().lower(), ("16 / 10", "50% 66%"))
    src = html.escape(_abs_url(shot.url, base_url))
    alt = html.escape(caption or app.name)
    cap_html = f'<figcaption class="ui-caption">{html.escape(caption)}</figcaption>' if caption else ""
    return f"""
    <figure class="ui-slice">
      <div class="ui-slice-viewport" style="aspect-ratio:{aspect};">
        <img src="{src}" alt="{alt}" style="object-position:{pos};" loading="lazy" />
      </div>
      {cap_html}
    </figure>
    """


def _render_app_duo_html(
    app: AppListing,
    *,
    spec1: str,
    focus1: str,
    spec2: str,
    focus2: str,
    caption: str,
    base_url: str,
) -> str:
    s1 = _pick_screenshot(app, spec1)
    s2 = _pick_screenshot(app, spec2)
    if not s1 and not s2:
        return ""
    if not s2 or (s1 and s2 and s1.url == s2.url):
        return _render_app_crop_html(app, spec=spec1, focus=focus1, caption=caption, base_url=base_url)
    _, pos1 = _FOCUS_STYLES.get((focus1 or "ui-phone").strip().lower(), ("4 / 3", "50% 68%"))
    _, pos2 = _FOCUS_STYLES.get((focus2 or "ui-phone").strip().lower(), ("4 / 3", "50% 68%"))
    cap_html = f'<figcaption class="ui-caption">{html.escape(caption)}</figcaption>' if caption else ""
    return f"""
    <figure class="ui-slice ui-slice-duo">
      <div class="ui-duo-grid">
        <div class="ui-slice-viewport" style="aspect-ratio:4 / 3;">
          <img src="{html.escape(_abs_url(s1.url, base_url))}" alt="{html.escape(app.name)}" style="object-position:{pos1};" loading="lazy" />
        </div>
        <div class="ui-slice-viewport" style="aspect-ratio:4 / 3;">
          <img src="{html.escape(_abs_url(s2.url, base_url))}" alt="{html.escape(app.name)}" style="object-position:{pos2};" loading="lazy" />
        </div>
      </div>
      {cap_html}
    </figure>
    """


def _render_app_shots_html(app: AppListing, *, base_url: str) -> str:
    imgs = [m for m in app.media_items if m.media_kind == "image"]
    if not imgs:
        return ""
    if len(imgs) >= 2:
        return _render_app_duo_html(
            app,
            spec1="0",
            focus1="ui-phone",
            spec2="1",
            focus2="ui-phone",
            caption="",
            base_url=base_url,
        )
    return _render_app_crop_html(app, spec="0", focus="ui-phone", caption="", base_url=base_url)


def _render_dev_upload_cta(*, mode: str, lang: str = "zh-Hans", open_core: bool = False) -> str:
    loc = normalize_lang(lang)
    scheme = _native_deep_link_scheme(open_core)
    href = f"{scheme}://upload" if mode == "native" else "/developer"
    return f"""
    <div class="app-list-row">
      <a class="app-row-main" href="{href}">
        <div class="app-row-icon app-row-icon-fallback">Q</div>
        <div class="app-row-meta">
          <div class="app-row-name-line">
            <span class="app-row-name">{html.escape(ui_t("dev_workbench_title", loc))}</span>
          </div>
          <div class="app-row-sub">{html.escape(ui_t("dev_workbench_sub", loc))}</div>
          <div class="app-row-stats">{html.escape(ui_t("dev_workbench_stats", loc))}</div>
        </div>
      </a>
      <a class="app-row-pill" href="{href}">{html.escape(ui_t("go_publish", loc))}</a>
    </div>
    """


_CUSTOM_STORY_TOKEN_RE = re.compile(
    r"\{\{\s*(?:"
    r"(?P<duo>APP_DUO)\s*:\s*(?P<duo_arg>[^}]+)"
    r"|(?P<crop>APP_CROP)\s*:\s*(?P<crop_arg>[^}]+)"
    r"|(?P<shots>APP_SHOTS)\s*:\s*(?P<shots_arg>[a-zA-Z0-9._-]+)"
    r"|(?P<card>APP_CARD)\s*:\s*(?P<card_arg>[a-zA-Z0-9._-]+)"
    r"|(?P<cta>DEV_UPLOAD_CTA)"
    r")\s*\}\}"
)


def _expand_custom_story_tokens(
    raw_html: str,
    apps: list[AppListing],
    *,
    base_url: str,
    mode: str,
    lang: str = "zh-Hans",
    open_core: bool = False,
    app_store_links: dict[int, tuple[str | None, str | None]] | None = None,
) -> str:
    if not raw_html:
        return ""
    loc = normalize_lang(lang)
    by_key: dict[str, AppListing] = {}
    for a in apps:
        by_key[a.slug.lower()] = a
        by_key[str(a.id)] = a

    def _expand_token(m: re.Match[str]) -> str:
        if m.group("duo"):
            parts = [p.strip() for p in m.group("duo_arg").split("|")]
            if not parts:
                return ""
            app = by_key.get(parts[0].lower())
            if not app:
                return ""
            spec1 = parts[1] if len(parts) > 1 and parts[1] else "0"
            focus1 = parts[2] if len(parts) > 2 and parts[2] else "ui-phone"
            spec2 = parts[3] if len(parts) > 3 and parts[3] else "1"
            focus2 = parts[4] if len(parts) > 4 and parts[4] else "ui-phone"
            caption = parts[5] if len(parts) > 5 else ""
            if loc == "zh-Hant" and caption:
                caption = to_zh_hant(caption)
            return _render_app_duo_html(
                app,
                spec1=spec1,
                focus1=focus1,
                spec2=spec2,
                focus2=focus2,
                caption=caption,
                base_url=base_url,
            )
        if m.group("crop"):
            parts = [p.strip() for p in m.group("crop_arg").split("|")]
            if not parts:
                return ""
            app = by_key.get(parts[0].lower())
            if not app:
                return ""
            spec = parts[1] if len(parts) > 1 and parts[1] else "0"
            focus = parts[2] if len(parts) > 2 and parts[2] else "ui-phone"
            caption = parts[3] if len(parts) > 3 else ""
            if loc == "zh-Hant" and caption:
                caption = to_zh_hant(caption)
            return _render_app_crop_html(app, spec=spec, focus=focus, caption=caption, base_url=base_url)
        if m.group("shots"):
            app = by_key.get(m.group("shots_arg").strip().lower())
            if not app:
                return ""
            return _render_app_shots_html(app, base_url=base_url)
        if m.group("card"):
            app = by_key.get(m.group("card_arg").strip().lower())
            if not app:
                return ""
            return _render_app_download_row(
                app,
                base_url=base_url,
                mode=mode,
                lang=loc,
                open_core=open_core,
                app_store_links=app_store_links,
            )
        if m.group("cta"):
            return _render_dev_upload_cta(mode=mode, lang=loc, open_core=open_core)
        return ""

    # Sanitize editorial HTML and expand custom tokens strictly on text nodes in ONE pass:
    # avoids attribute-context breakout (`title="{{DEV_UPLOAD_CTA}}"`), second-order token
    # expansion inside rendered app metadata, and double-escaped `&amp;amp;` captions.
    parser = _StoryHTMLSanitizer(
        token_pattern=_CUSTOM_STORY_TOKEN_RE,
        token_expander=_expand_token,
        text_transform=to_zh_hant if loc == "zh-Hant" else None,
    )
    parser.feed(raw_html)
    parser.close()
    return parser.get_html()


def _render_dynamic_app_section(
    app: AppListing,
    *,
    idx: int,
    total_apps: int,
    base_url: str,
    mode: str,
    lang: str = "zh-Hans",
    open_core: bool = False,
    app_store_links: dict[int, tuple[str | None, str | None]] | None = None,
    strip_unsigned_releases: bool | None = None,
) -> str:
    """Build a deeply individualized, non-templated story section for an app in the requested language."""
    loc = normalize_lang(lang)
    is_zh = loc in ("zh-Hans", "zh-Hant")
    parts: list[str] = []
    if total_apps > 1:
        if idx > 0:
            parts.append('<hr class="story-divider" />')
        parts.append(f'<h2 class="app-heading">{html.escape(localize_app_display_name(app.slug, app.name, loc))}</h2>')

    slug_key = (app.slug or "").lower()
    profile = APP_STORY_PROFILES.get(slug_key)
    rich_localized = get_flagship_rich_story(slug_key, loc) if not is_zh else None
    flagship_en = FLAGSHIP_PROFILES_EN.get(slug_key)

    if is_zh and profile:
        conv = to_zh_hant if loc == "zh-Hant" else (lambda s: s)
        parts.append(f"<p>{html.escape(conv(profile.paragraphs[0]))}</p>")
        crop_html = _render_app_crop_html(app, spec="0", focus="ui-phone", caption="", base_url=base_url)
        if crop_html:
            parts.append(crop_html)
        for extra_p in profile.paragraphs[1:]:
            parts.append(f"<p>{html.escape(conv(extra_p))}</p>")
        if profile.features:
            parts.append(_render_feature_list([(conv(t), conv(d)) for t, d in profile.features]))
        if profile.whisper and (total_apps == 1 or idx == total_apps - 1):
            parts.append(f'<p class="story-whisper">{html.escape(conv(profile.whisper))}</p>')
    elif not is_zh and rich_localized:
        parts.append(f"<p>{html.escape(rich_localized.paragraphs[0])}</p>")
        wide_crop = _render_app_crop_html(
            app,
            spec="tablet:0",
            focus="ui-wide",
            caption=rich_localized.wide_caption,
            base_url=base_url,
        )
        if wide_crop:
            parts.append(wide_crop)
        for extra_p in rich_localized.paragraphs[1:]:
            parts.append(f"<p>{html.escape(extra_p)}</p>")
        if rich_localized.features:
            parts.append(_render_feature_list(list(rich_localized.features)))
        if total_apps == 1:
            duo_html = _render_app_duo_html(
                app,
                spec1="phone:0",
                focus1="ui-phone",
                spec2="phone:1",
                focus2="ui-phone",
                caption=rich_localized.duo_caption,
                base_url=base_url,
            )
            if duo_html:
                parts.append(duo_html)
        if rich_localized.whisper and (total_apps == 1 or idx == total_apps - 1):
            parts.append(f'<p class="story-whisper">{html.escape(rich_localized.whisper)}</p>')
    elif not is_zh and flagship_en:
        lead_en, feats_en, whisper_en = flagship_en
        parts.append(f"<p>{html.escape(lead_en)}</p>")
        crop_html = _render_app_crop_html(app, spec="0", focus="ui-phone", caption="", base_url=base_url)
        if crop_html:
            parts.append(crop_html)
        parts.append(_render_feature_list(feats_en))
        if whisper_en and (total_apps == 1 or idx == total_apps - 1):
            parts.append(f'<p class="story-whisper">{html.escape(whisper_en)}</p>')
    else:
        # Dynamic synthesis grounded strictly in this app's real README, release notes, and capabilities
        dev_name = resolve_developer_name(app)
        devices_txt = t_device_sentence(app.supported_devices_csv, loc)
        eff_strip_unsigned = open_core if strip_unsigned_releases is None else strip_unsigned_releases
        visible_releases = [r for r in (app.releases or []) if (r.is_signed or not eff_strip_unsigned)]
        latest_ver = visible_releases[0].version_name if visible_releases else ""
        paras = _clean_story_paragraphs(app.description, max_paragraphs=3, max_chars=480)
        bullets = _extract_feature_bullets(app, max_items=4)

        if is_zh:
            conv = to_zh_hant if loc == "zh-Hant" else (lambda s: s)
            if paras:
                parts.append(f"<p>{html.escape(conv(paras[0]))}</p>")
            elif app.subtitle:
                parts.append(f"<p><strong>{html.escape(app.name)}</strong>：{html.escape(conv(app.subtitle))}。</p>")
            else:
                parts.append(f"<p>{html.escape(t_app_intro_fallback(app.name, dev_name, app.category, devices_txt, loc))}</p>")
        else:
            # Prefer non-CJK paragraphs from English READMEs if available; otherwise use clean localized intro!
            en_paras = [p for p in paras if not re.search(r"[\u4e00-\u9fff]", p)]
            if en_paras:
                parts.append(f"<p>{html.escape(en_paras[0])}</p>")
            elif app.subtitle and not re.search(r"[\u4e00-\u9fff]", app.subtitle):
                parts.append(f"<p><strong>{html.escape(app.name)}</strong> — {html.escape(app.subtitle)}</p>")
            else:
                parts.append(f"<p>{html.escape(t_app_intro_fallback(app.name, dev_name, app.category, devices_txt, loc))}</p>")

        crop_html = _render_app_crop_html(app, spec="0", focus="ui-phone", caption="", base_url=base_url)
        if crop_html:
            parts.append(crop_html)

        if is_zh:
            conv = to_zh_hant if loc == "zh-Hant" else (lambda s: s)
            for p in paras[1:]:
                parts.append(f"<p>{html.escape(conv(p))}</p>")
        else:
            en_paras = [p for p in paras if not re.search(r"[\u4e00-\u9fff]", p)]
            for p in en_paras[1:]:
                parts.append(f"<p>{html.escape(p)}</p>")

        if open_core and app_store_links is not None and app.id in app_store_links:
            vis_ag, vis_at = app_store_links[app.id]
        else:
            vis_ag, vis_at = app.appgallery_url, app.apptest_url

        meta_bits: list[str] = [ui_t("meta_supports", loc, devices=devices_txt)]
        if latest_ver:
            meta_bits.append(ui_t("meta_synced_ver", loc, ver=latest_ver))
        if (app.github_stars or 0) >= 50:
            meta_bits.append(ui_t("meta_stars", loc, stars=f"{app.github_stars:,}"))
        if vis_ag:
            meta_bits.append(ui_t("meta_appgallery", loc))
        elif vis_at:
            meta_bits.append(ui_t("meta_apptest", loc))

        shown_bullets = (
            [(to_zh_hant(t), to_zh_hant(d)) for t, d in bullets] if loc == "zh-Hant"
            else (bullets if loc == "zh-Hans" else [(t, d) for t, d in bullets if not re.search(r"[\u4e00-\u9fff]", t + d)])
        )
        if shown_bullets:
            parts.append(_render_feature_list(shown_bullets))
        else:
            fallback_feats: list[tuple[str, str]] = [
                (ui_t("lbl_devices", loc), t_fallback_devices_detail(dev_name, devices_txt, loc)),
            ]
            if app.subtitle and (is_zh or not re.search(r"[\u4e00-\u9fff]", app.subtitle)):
                sub_val = to_zh_hant(app.subtitle) if loc == "zh-Hant" else app.subtitle
                fallback_feats.insert(0, (ui_t("lbl_core_focus", loc), sub_val))
            if latest_ver:
                fallback_feats.append((ui_t("lbl_latest_ver", loc), t_fallback_latest_detail(latest_ver, loc)))
            parts.append(_render_feature_list(fallback_feats))

        sep_end = "。" if is_zh else "."
        parts.append(
            f'<p class="app-meta-footnote">{html.escape(" · ".join(meta_bits))}{sep_end}</p>'
        )

    parts.append(
        _render_app_download_row(
            app,
            base_url=base_url,
            mode=mode,
            lang=loc,
            open_core=open_core,
            app_store_links=app_store_links,
        )
    )
    return f'<section class="story-section">{"".join(parts)}</section>'


def _build_multi_app_lead(card: ExploreCardOut, apps: list[AppListing]) -> str:
    """Craft a context-aware opening paragraph tailored to the card's actual theme & apps."""
    title = card.title or ""
    names = "、".join(a.name for a in apps[:3])
    if "游戏" in title or any(a.category == "游戏" for a in apps[:2]):
        return (
            f"原生鸿蒙上的好玩作品早已不止于小游戏——从经典主机模拟、视觉小说引擎到高帧率开放世界与音游，"
            f"这一期我们把 {names} 等 {len(apps)} 款口碑作品摆在一起，逐一拆解它们的真实玩法与鸿蒙端优化亮点。"
        )
    if "热榜" in title or "口碑" in title:
        return (
            f"榜单数字背后，是社区玩家与开发者每天用手指投出的真实偏好。"
            f"顺着这份口碑清单看下去，从 {names} 到更多高频迭代的开源新作，每一款都带着鲜明的解决之道。"
        )
    if "焕新" in title or "迭代" in title:
        return (
            f"活跃的开源社区最动人的地方，在于隔几天就会冒出让人眼前一亮的新版本。"
            f"下面这 {len(apps)} 款刚刚推送更新的鸿蒙原生应用，各自在播放体验、网络能力或日常交互里交出了扎实的新答卷。"
        )
    if "智慧生活" in title or "生活" in title:
        return (
            f"科技真正融进日常的瞬间，往往是下班随手关掉客厅顶灯、或者提前三天收到一笔自动续费提醒的那一秒。"
            f"来看看 {names} 这几款贴近生活细节的鸿蒙作品，各自是怎么把日常小事理顺的。"
        )
    if "双星" in title and len(apps) == 2:
        return (
            f"它们分属「{apps[0].category}」与「{apps[1].category}」，平时几乎不会出现在同一个文件夹里，"
            f"却同样靠扎实的开源口碑在鸿蒙社区攒下了高分评价。花两分钟看看 {apps[0].name} 与 {apps[1].name} 各自解决了什么实际问题。"
        )
    cats = list(dict.fromkeys(a.category for a in apps))
    cat_str = "、".join(cats[:3])
    return (
        f"这一期精选横跨 {cat_str}，将 {names} 等 {len(apps)} 款气质迥异的鸿蒙原生作品收进同一份专题。"
        f"不堆砌口号，下面逐一拆开看看它们的核心功能与真实上手体验。"
    )


def build_explore_story_html(
    card: ExploreCardOut,
    apps: list[AppListing],
    *,
    custom_story_html: str | None = None,
    theme: str = "light",
    mode: str = "native",
    base_url: str | None = None,
    lang: str = "zh-Hans",
    open_core: bool = False,
    app_store_links: dict[int, tuple[str | None, str | None]] | None = None,
    strip_unsigned_releases: bool | None = None,
) -> dict[str, Any]:
    """Build a frameless, magazine-quality HTML5 editorial story page localized to `lang`."""
    loc = normalize_lang(lang)
    is_zh = loc in ("zh-Hans", "zh-Hant")
    dir_attr = "rtl" if is_rtl(loc) else "ltr"
    resolved_base = (base_url or PUBLIC_BASE_URL).rstrip("/")
    accent = (card.accent_color or "#0A59F7").strip()
    if not re.match(r"^#[0-9a-fA-F]{6}$", accent):
        accent = "#0A59F7"

    pub_dt = card.published_at or card.created_at or datetime.now(timezone.utc)
    if pub_dt.tzinfo is None:
        pub_dt = pub_dt.replace(tzinfo=timezone.utc)
    pub_label = pub_dt.astimezone(SHANGHAI_TZ).strftime("%Y.%m.%d")

    cover_src = _abs_url(card.cover_url, resolved_base)
    if not cover_src and apps:
        for a in apps:
            if a.hero_cover_url and "/icon/" not in a.hero_cover_url:
                cover_src = _abs_url(a.hero_cover_url, resolved_base)
                break
            imgs = [m for m in a.media_items if m.media_kind == "image"]
            if imgs:
                cover_src = _abs_url(imgs[0].url, resolved_base)
                break

    loc_title, loc_sub, _, curated_lead = localize_curated_card_fields(
        card.id,
        card.title,
        card.subtitle or "",
        card.action_label or "",
        loc,
        app_slugs=[a.slug for a in apps],
    )
    title_esc = html.escape(loc_title)
    subtitle_esc = html.escape(loc_sub)

    # Custom curated HTML stories are written in Chinese; keep them for zh-Hans & zh-Hant (converted),
    # and for non-Chinese locales synthesize a full localized editorial story with localized leads,
    # flagship profiles, screenshots, and download rows so ZERO Chinese leaks into localized stories!
    if is_zh and custom_story_html and custom_story_html.strip():
        body_sections_html = _expand_custom_story_tokens(
            custom_story_html.strip(),
            apps,
            base_url=resolved_base,
            mode=mode,
            lang=loc,
            open_core=open_core,
            app_store_links=app_store_links,
        )
        if "app-list-row" not in body_sections_html and apps:
            rows_tail = "".join(
                _render_app_download_row(
                    a,
                    base_url=resolved_base,
                    mode=mode,
                    lang=loc,
                    open_core=open_core,
                    app_store_links=app_store_links,
                )
                for a in apps
            )
            body_sections_html += f'<div class="app-tail-group">{rows_tail}</div>'
    else:
        sections: list[str] = []

        if curated_lead:
            sections.append(f'<p class="lead-paragraph">{html.escape(curated_lead)}</p>')
        elif len(apps) == 1:
            primary = apps[0]
            lead_intro = t_category_story_intro(primary.category, loc)
            sections.append(f'<p class="lead-paragraph">{html.escape(lead_intro)}</p>')
        elif len(apps) > 1:
            lead_text = (
                _build_multi_app_lead(card, apps)
                if loc == "zh-Hans"
                else t_multi_app_lead(card.id, loc_title, [a.name for a in apps], [a.category for a in apps], loc)
            )
            sections.append(f'<p class="lead-paragraph">{html.escape(lead_text)}</p>')
        else:
            sections.append(f'<p class="lead-paragraph">{html.escape(ui_t("story_fallback_lead", loc))}</p>')

        for idx, app in enumerate(apps):
            sections.append(
                _render_dynamic_app_section(
                    app,
                    idx=idx,
                    total_apps=len(apps),
                    base_url=resolved_base,
                    mode=mode,
                    lang=loc,
                    open_core=open_core,
                    app_store_links=app_store_links,
                    strip_unsigned_releases=strip_unsigned_releases,
                )
            )
        if not apps and card.card_type == "editorial_banner":
            sections.append(_render_dev_upload_cta(mode=mode, lang=loc, open_core=open_core))

        body_sections_html = "\n".join(sections)

    is_dark = theme == "dark"
    theme_class = "theme-dark" if is_dark else "theme-light"

    hero_visual = (
        f'<div class="hero-media">'
        f'<img src="{html.escape(cover_src)}" alt="{title_esc}" />'
        f'<div class="hero-scrim"></div>'
        f'</div>'
        if cover_src
        else '<div class="hero-media hero-gradient-only"><div class="hero-scrim"></div></div>'
    )

    reading_mins = max(1, min(8, 1 + len(apps)))
    # Only emit self-hosted font <link> tags when the local CSS asset actually exists on disk,
    # avoiding 404 requests on fresh deployments and inline `onload` JS blocked by strict CSP.
    font_link_tags: list[str] = []
    for rel_font_css in ("fonts/proxima/proxima.css", "fonts/wenkai/lxgwwenkaiscreen.css"):
        if (_config.STORAGE_DIR / rel_font_css).is_file():
            css_href = html.escape(_abs_url(f"/media/{rel_font_css}", resolved_base))
            font_link_tags.append(f'<link rel="stylesheet" href="{css_href}" />')
    font_links_html = "\n".join(font_link_tags)
    story_kicker = html.escape(ui_t("qmart_story", loc))
    min_read_label = html.escape(ui_t("min_read", loc, mins=reading_mins))
    editorial_footer = html.escape(ui_t("qmart_editorial", loc))

    full_html = f"""<!doctype html>
<html lang="{html.escape(loc)}" dir="{dir_attr}" class="{theme_class}">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
<title>{title_esc} · Qmart</title>
{font_links_html}
<style>
  :root {{
    --accent: {accent};
    --bg: #FAFAF8;
    --ink: #18181B;
    --body: #2E3035;
    --muted: #6E737D;
    --hairline: rgba(24, 24, 27, 0.09);
    --pill-bg: #EAF2FF;
    --pill-ink: #0A59F7;
    /* System default font for crisp, effortless Chinese body reading */
    --font-body: 'HarmonyOS Sans SC', -apple-system, BlinkMacSystemFont, 'PingFang SC', 'Segoe UI', sans-serif;
    /* Curated self-hosted editorial font ONLY for featured headings, opening leads & whispers */
    --font-display: 'Proxima Nova', 'LXGW WenKai Screen', 'ShuS-SC', 'Songti SC', 'Noto Serif CJK SC', serif;
    /* Latin / numeric metadata accent */
    --font-latin: 'Proxima Nova', 'HarmonyOS Sans SC', -apple-system, BlinkMacSystemFont, sans-serif;
  }}
  html.theme-dark {{
    --bg: #000000;
    --ink: #F5F5F7;
    --body: #D4D4D8;
    --muted: #8E8E93;
    --hairline: rgba(255, 255, 255, 0.11);
    --pill-bg: #1B2842;
    --pill-ink: #60A5FA;
  }}
  * {{ box-sizing: border-box; -webkit-tap-highlight-color: transparent; }}
  html, body {{
    margin: 0;
    padding: 0;
    background: var(--bg);
    color: var(--ink);
  }}
  body {{
    padding-bottom: 84px;
    font-family: var(--font-body);
    line-height: 1.88;
    letter-spacing: 0.01em;
    -webkit-font-smoothing: antialiased;
    text-rendering: optimizeLegibility;
  }}

  /* Full-bleed Hero seamlessly dissolving into the page canvas (ZERO card seam) */
  .hero-header {{
    position: relative;
    width: 100%;
    min-height: 360px;
    display: flex;
    flex-direction: column;
    justify-content: flex-end;
    overflow: hidden;
    background: linear-gradient(155deg, var(--accent), #0B1222);
  }}
  @media (min-width: 760px) {{
    .hero-header {{
      min-height: 440px;
    }}
  }}
  .hero-media {{
    position: absolute;
    inset: 0;
  }}
  .hero-media img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
  }}
  .hero-scrim {{
    position: absolute;
    inset: 0;
    background: linear-gradient(
      180deg,
      rgba(8, 12, 22, 0.14) 0%,
      rgba(8, 12, 22, 0.34) 42%,
      rgba(8, 12, 22, 0.78) 76%,
      var(--bg) 100%
    );
  }}
  html.theme-light .hero-scrim {{
    background: linear-gradient(
      180deg,
      rgba(10, 14, 24, 0.14) 0%,
      rgba(10, 14, 24, 0.30) 44%,
      rgba(10, 14, 24, 0.66) 74%,
      rgba(250, 250, 248, 0.96) 94%,
      var(--bg) 100%
    );
  }}
  .hero-copy {{
    position: relative;
    z-index: 2;
    max-width: 768px;
    width: 100%;
    margin: 0 auto;
    padding: 136px 24px 30px;
    color: #FFFFFF;
  }}
  html.theme-light .hero-copy {{
    color: #FFFFFF;
    text-shadow: 0 2px 18px rgba(0, 0, 0, 0.38);
  }}
  .hero-meta {{
    font-family: var(--font-latin);
    font-size: 11.5px;
    font-weight: 600;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    opacity: 0.86;
    margin-bottom: 12px;
  }}
  .hero-copy h1 {{
    margin: 0 0 12px;
    font-family: var(--font-display);
    font-size: clamp(28px, 4.4vw, 44px);
    line-height: 1.26;
    font-weight: 700;
    letter-spacing: -0.01em;
    max-width: 780px;
  }}
  .hero-subtitle {{
    margin: 0;
    font-family: var(--font-body);
    font-size: clamp(15px, 1.8vw, 17px);
    line-height: 1.65;
    opacity: 0.92;
    font-weight: 400;
    max-width: 680px;
  }}

  /* Unconfined Magazine Canvas — prose breathes comfortably while visuals break out wide */
  .article-shell {{
    max-width: 960px;
    margin: 0 auto;
    padding: 20px 24px 0;
  }}
  .lead-paragraph,
  .article-shell p,
  .article-shell h1,
  .article-shell h2,
  .article-shell h3,
  .article-shell h4,
  .article-shell ul,
  .article-shell ol,
  .article-shell blockquote,
  .article-shell pre,
  .article-shell hr,
  .article-shell figure,
  .app-heading,
  .story-whisper,
  .editorial-accent,
  .feature-list,
  .story-divider,
  .app-list-row,
  .app-tail-group,
  .story-footer {{
    max-width: 720px;
    margin-left: auto;
    margin-right: auto;
  }}

  /* Designated editorial opening lead in curated literary font */
  .lead-paragraph {{
    margin-top: 8px;
    margin-bottom: 34px;
    font-family: var(--font-display);
    font-size: clamp(18px, 2.1vw, 20.5px);
    line-height: 2.02;
    letter-spacing: 0.02em;
    color: var(--ink);
    font-weight: 400;
  }}
  .story-section {{
    margin: 0 0 16px;
  }}
  .article-shell h2,
  .app-heading {{
    margin-top: 38px;
    margin-bottom: 16px;
    font-family: var(--font-latin);
    font-size: clamp(22px, 2.7vw, 28px);
    line-height: 1.32;
    font-weight: 700;
    color: var(--ink);
    letter-spacing: -0.01em;
  }}
  .story-section > .app-heading:first-child,
  .story-divider + .app-heading {{
    margin-top: 0;
  }}
  .article-shell h3 {{
    margin-top: 28px;
    margin-bottom: 12px;
    font-family: var(--font-latin);
    font-size: clamp(18px, 2.1vw, 22px);
    line-height: 1.38;
    font-weight: 700;
    color: var(--ink);
  }}
  .article-shell h4 {{
    margin-top: 22px;
    margin-bottom: 10px;
    font-size: 16.5px;
    line-height: 1.45;
    font-weight: 600;
    color: var(--ink);
  }}
  .article-shell ul:not(.feature-list),
  .article-shell ol {{
    margin-top: 16px;
    margin-bottom: 22px;
    padding-left: 22px;
    color: var(--body);
  }}
  .article-shell blockquote {{
    margin-top: 24px;
    margin-bottom: 24px;
    padding: 4px 0 4px 18px;
    border-left: 2.5px solid var(--accent);
    color: var(--ink);
  }}
  .article-shell pre {{
    margin-top: 20px;
    margin-bottom: 20px;
    padding: 14px 16px;
    border-radius: 12px;
    background: var(--hairline);
    overflow-x: auto;
  }}
  .article-shell hr {{
    border: 0;
    border-top: 1px solid var(--hairline);
    margin-top: 40px;
    margin-bottom: 32px;
  }}
  /* Standard Chinese body prose uses crisp native system default font */
  .article-shell p {{
    margin-top: 0;
    margin-bottom: 20px;
    font-family: var(--font-body);
    font-size: 16px;
    line-height: 1.92;
    color: var(--body);
  }}
  .article-shell p strong {{
    color: var(--ink);
    font-weight: 600;
  }}
  .article-shell code {{
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 0.9em;
    padding: 1px 5px;
    border-radius: 5px;
    background: var(--hairline);
  }}

  /* Expressive pull-quote & literary accent passages using self-hosted WenKai / Proxima Nova */
  .story-whisper,
  .editorial-accent {{
    margin-top: 28px;
    margin-bottom: 30px;
    padding: 4px 0 4px 18px;
    border-left: 2.5px solid var(--accent);
    font-family: var(--font-display);
    font-size: 17.5px;
    line-height: 1.96;
    letter-spacing: 0.02em;
    color: var(--ink);
    opacity: 0.94;
  }}

  /* Frameless Editorial Feature Highlights (hairline typography — ZERO card boxes!) */
  .feature-list {{
    list-style: none;
    padding: 0;
    margin: 22px auto 26px;
    border-top: 1px solid var(--hairline);
  }}
  .feature-item {{
    display: flex;
    align-items: flex-start;
    gap: 12px;
    padding: 12px 0;
    border-bottom: 1px solid var(--hairline);
    font-family: var(--font-body);
    font-size: 14.5px;
    line-height: 1.72;
    color: var(--body);
  }}
  .feature-dot {{
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--accent);
    margin-top: 10px;
    flex-shrink: 0;
  }}
  .feature-copy {{
    flex: 1;
    min-width: 0;
  }}
  .feature-copy strong {{
    color: var(--ink);
    font-weight: 600;
  }}
  .feature-sep {{
    color: var(--muted);
  }}
  .app-meta-footnote {{
    margin-top: -6px !important;
    margin-bottom: 18px !important;
    font-family: var(--font-latin) !important;
    font-size: 12.5px !important;
    line-height: 1.6 !important;
    color: var(--muted) !important;
  }}

  .story-divider {{
    border: 0;
    border-top: 1px solid var(--hairline);
    margin-top: 46px;
    margin-bottom: 36px;
  }}

  /* Inline UI Showcase Visuals — aligned cleanly with the 720px prose column & centered caption */
  .ui-slice {{
    max-width: 720px;
    width: 100%;
    margin: 28px auto 30px;
    padding: 0;
  }}
  @media (min-width: 760px) {{
    .ui-slice {{
      margin: 34px auto 36px;
    }}
  }}
  .article-shell figure:not(.ui-slice) {{
    width: 100%;
    margin: 28px auto 30px;
    padding: 0;
  }}
  @media (min-width: 760px) {{
    .article-shell figure:not(.ui-slice) {{
      margin: 34px auto 36px;
    }}
  }}
  .article-shell figure:not(.ui-slice) img {{
    width: 100%;
    max-width: 100%;
    height: auto;
    display: block;
    margin: 0 auto;
    border-radius: 16px;
  }}
  .ui-slice-viewport {{
    width: 100%;
    border-radius: 18px;
    overflow: hidden;
    background: rgba(128, 128, 128, 0.08);
    box-shadow: 0 14px 36px rgba(0, 0, 0, 0.09);
  }}
  html.theme-dark .ui-slice-viewport {{
    box-shadow: 0 16px 40px rgba(0, 0, 0, 0.5);
  }}
  .ui-slice-viewport img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
  }}
  .ui-duo-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
  }}
  .ui-caption,
  .article-shell figcaption {{
    max-width: 720px;
    margin: 10px auto 0;
    padding: 0 8px;
    font-family: var(--font-body);
    font-size: 12.5px;
    line-height: 1.55;
    color: var(--muted);
    text-align: center;
  }}
  @media (min-width: 760px) {{
    .ui-caption,
    .article-shell figcaption {{
      padding: 0;
    }}
  }}

  /* Native Qmart App List Row at end of each app story (matches Apps tab & Detail shelves) */
  .app-list-row {{
    margin: 26px auto 8px;
    padding: 14px 0;
    border-top: 1px solid var(--hairline);
    border-bottom: 1px solid var(--hairline);
    display: flex;
    align-items: center;
    gap: 12px;
    font-family: var(--font-body);
    letter-spacing: 0;
  }}
  .app-tail-group .app-list-row + .app-list-row {{
    margin-top: 0;
    border-top: 0;
  }}
  .app-row-main {{
    display: flex;
    align-items: center;
    gap: 12px;
    flex: 1;
    min-width: 0;
    text-decoration: none;
    color: inherit;
  }}
  .app-row-icon {{
    width: 54px;
    height: 54px;
    border-radius: 14px;
    object-fit: cover;
    display: block;
    flex-shrink: 0;
    background: transparent;
  }}
  .app-row-icon-fallback {{
    display: flex;
    align-items: center;
    justify-content: center;
    font-family: var(--font-latin);
    font-size: 21px;
    font-weight: 700;
    color: #FFFFFF;
    background: linear-gradient(135deg, #0A59F7, #3B82F6);
  }}
  .app-row-meta {{
    flex: 1;
    min-width: 0;
  }}
  .app-row-name-line {{
    display: flex;
    align-items: center;
  }}
  .app-row-name {{
    font-size: 15.5px;
    font-weight: 600;
    line-height: 1.3;
    color: var(--ink);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}
  .verified-shield {{
    display: inline-flex;
    align-items: center;
    margin-left: 10px;
    flex-shrink: 0;
  }}
  .app-row-sub {{
    margin-top: 2px;
    font-size: 12.5px;
    line-height: 1.35;
    color: var(--muted);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}
  .app-row-stats {{
    margin-top: 2px;
    font-family: var(--font-latin);
    font-size: 11.5px;
    line-height: 1.3;
    color: var(--muted);
    opacity: 0.85;
  }}
  .app-row-pill {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    height: 32px;
    min-width: 64px;
    padding: 0 18px;
    border-radius: 16px;
    background: var(--pill-bg);
    color: var(--pill-ink);
    font-family: var(--font-body);
    font-size: 13px;
    font-weight: 600;
    text-decoration: none;
    flex-shrink: 0;
    transition: transform 0.14s ease, opacity 0.14s ease;
  }}
  .app-row-pill:active {{
    transform: scale(0.95);
    opacity: 0.8;
  }}

  .story-footer {{
    margin-top: 44px;
    text-align: center;
    font-family: var(--font-latin);
    font-size: 11.5px;
    letter-spacing: 0.1em;
    color: var(--muted);
    opacity: 0.72;
  }}
</style>
</head>
<body>
  <header class="hero-header">
    {hero_visual}
    <div class="hero-copy">
      <div class="hero-meta">{story_kicker} · {pub_label} · {min_read_label}</div>
      <h1>{title_esc}</h1>
      {f'<p class="hero-subtitle">{subtitle_esc}</p>' if subtitle_esc else ''}
    </div>
  </header>
  <main class="article-shell">
    {body_sections_html}
    <div class="story-footer">{editorial_footer}</div>
  </main>
</body>
</html>"""

    return {
        "card_id": card.id,
        "card_type": card.card_type,
        "title": loc_title,
        "subtitle": loc_sub,
        "cover_url": cover_src or None,
        "accent_color": accent,
        "published_at": pub_dt,
        "reading_minutes": reading_mins,
        "story_html": full_html,
        "apps": card.apps,
    }

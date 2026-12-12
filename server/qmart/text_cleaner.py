"""Deterministic, zero-hallucination GitHub Markdown & HTML readability cleaner.

Transforms raw GitHub READMEs, Release Notes, and repository descriptions into clean,
human-readable Markdown/plain text without dropping technical content, changelogs,
fenced code blocks, or multilingual (Chinese/English) prose.
"""
from __future__ import annotations

import html
import re

_FENCE_SENTINEL_PREFIX = "\x00QMART_FENCE_"
_ICODE_SENTINEL_PREFIX = "\x00QMART_ICODE_"
_SENTINEL_SUFFIX = "\x00"

_FENCE_OPEN_RE = re.compile(r"^[ \t]{0,4}(`{3,}|~{3,})([^\n]*)$")

_KNOWN_HTML_TAGS = (
    r"a|abbr|acronym|address|align|area|article|aside|audio|b|base|bdi|bdo|big|blockquote|"
    r"body|br|button|canvas|caption|center|cite|code|col|colgroup|data|datalist|dd|del|"
    r"details|dfn|dialog|div|dl|dt|em|embed|fieldset|figcaption|figure|font|footer|form|g|"
    r"h[1-6]|head|header|hgroup|hr|html|i|iframe|img|input|ins|kbd|label|legend|li|link|"
    r"main|map|mark|marquee|menu|menuitem|meta|meter|nav|noscript|object|ol|optgroup|"
    r"option|output|p|param|path|picture|polygon|pre|progress|q|rect|relative-time|rp|rt|"
    r"ruby|s|samp|script|section|select|slot|small|source|span|strike|strong|style|sub|"
    r"summary|sup|svg|table|tbody|td|template|textarea|tfoot|th|thead|time|title|tr|"
    r"track|tt|u|ul|var|video|wbr"
)

_KNOWN_HTML_TAG_RE = re.compile(
    rf"</?(?:{_KNOWN_HTML_TAGS})\b[^>]*>",
    re.IGNORECASE,
)
_ATTR_TAG_RE = re.compile(r"<[a-zA-Z][a-zA-Z0-9:-]*\s+[^>]*?>")
_CLOSING_TAG_RE = re.compile(r"</[a-zA-Z][a-zA-Z0-9:-]*\s*>")
_TRUNCATED_TAIL_HTML_RE = re.compile(rf"<(?:{_KNOWN_HTML_TAGS})\b[^>]*$", re.IGNORECASE)

_STYLE_SCRIPT_RE = re.compile(r"<(style|script)\b[^>]*>[\s\S]*?</\1\s*>", re.IGNORECASE)
_SVG_BLOCK_RE = re.compile(r"<svg\b[^>]*>[\s\S]*?</svg\s*>", re.IGNORECASE)
_HTML_COMMENT_RE = re.compile(r"<!--[\s\S]*?-->")
_PRE_BLOCK_RE = re.compile(r"<pre\b([^>]*)>([\s\S]*?)</pre\s*>", re.IGNORECASE)
_INLINE_CODE_SPAN_RE = re.compile(r"(?<!`)(`+)(?!`)([^\n]*?)(?<!`)\1(?!`)")
_AUTOLINK_RE = re.compile(r"<((?:https?://|mailto:)[^>\s]+)>", re.IGNORECASE)

_IMG_TAG_RE = re.compile(r"<img\b[^>]*>", re.IGNORECASE)
_PICTURE_SOURCE_RE = re.compile(r"</?(?:picture|source)\b[^>]*>", re.IGNORECASE)

_HTML_CODE_RE = re.compile(r"<code\b[^>]*>([\s\S]*?)</code\s*>", re.IGNORECASE)
_HTML_STRONG_RE = re.compile(r"<(?:strong|b)\b[^>]*>([\s\S]*?)</(?:strong|b)\s*>", re.IGNORECASE)
_HTML_EM_RE = re.compile(r"<(?:em|i)\b[^>]*>([\s\S]*?)</(?:em|i)\s*>", re.IGNORECASE)
_HTML_ANCHOR_RE = re.compile(r"<a\b([^>]*)>([\s\S]*?)</a\s*>", re.IGNORECASE)
_HREF_ATTR_RE = re.compile(
    r"""\bhref\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+))""",
    re.IGNORECASE,
)
_HTML_HEADING_RE = re.compile(r"<h([1-6])\b[^>]*>([\s\S]*?)</h\1\s*>", re.IGNORECASE)
_HTML_TR_RE = re.compile(r"<tr\b[^>]*>([\s\S]*?)</tr\s*>", re.IGNORECASE)
_HTML_TD_RE = re.compile(r"<t[dh]\b[^>]*>([\s\S]*?)</t[dh]\s*>", re.IGNORECASE)

_HTML_HR_RE = re.compile(r"<hr\b[^>]*/?>", re.IGNORECASE)
_HTML_BR_RE = re.compile(r"<br\b[^>]*/?>", re.IGNORECASE)
_HTML_LI_OPEN_RE = re.compile(r"<li\b[^>]*>[ \t]*(?:<p\b[^>]*>)?", re.IGNORECASE)
_HTML_LI_CLOSE_RE = re.compile(r"</li\s*>", re.IGNORECASE)
_HTML_PARAGRAPH_BREAK_RE = re.compile(
    r"</?(?:p|details|summary|blockquote)\b[^>]*>",
    re.IGNORECASE,
)
_HTML_BLOCK_BREAK_RE = re.compile(
    r"</?(?:div|section|article|header|footer|main|aside|nav|ul|ol|dl|dt|dd|"
    r"figure|figcaption|table|thead|tbody|tfoot|tr|td|th|center)\b[^>]*>",
    re.IGNORECASE,
)

# Markdown badges: [![alt](img)](link) and ![alt](img), allowing 1 level of balanced parens in URLs.
_MD_PAREN_URL = r"(?:[^()\n]|\([^()\n]*\))+"
_MD_LINKED_IMG_RE = re.compile(
    rf"\[[ \t]*!\[([^\]\n]*)\]\(({_MD_PAREN_URL})\)[ \t]*\]\(({_MD_PAREN_URL})\)"
)
_MD_IMG_RE = re.compile(rf"!\[([^\]\n]*)\]\(({_MD_PAREN_URL})\)")
_MD_REF_DEF_RE = re.compile(r"^[ \t]{0,3}\[([^\]\n]+)\]:[ \t]*(\S+)(?:[ \t]+.*)?$", re.MULTILINE)
_MD_LINKED_REF_IMG_RE = re.compile(
    rf"\[[ \t]*!\[([^\]\n]*)\]\[([^\]\n]+)\][ \t]*\](?:\[[^\]\n]*\]|\({_MD_PAREN_URL}\))?"
)
_MD_REF_IMG_RE = re.compile(r"!\[([^\]\n]*)\]\[([^\]\n]+)\]")

_BADGE_URL_SUBSTRINGS = (
    "shields.io",
    "badgen.net",
    "badge.fury.io",
    "forthebadge.com",
    "badges.gitter.im",
    "star-history",
    "komarev.com",
    "visitor-badge",
    "visitorbadge",
    "hits.seeyoufarm.com",
    "hits.dwyl.com",
    "count.getloli.com",
    "profile-counter",
    "contrib.rocks",
    "repobeats.axiom.co",
    "github-readme-stats",
    "github-readme-streak-stats",
    "github-profile-trophy",
    "codecov.io",
    "coveralls.io",
    "sonarcloud.io",
    "goreportcard.com/badge",
    "bestpractices.coreinfrastructure.org",
    "deps.rs",
    "pepy.tech/badge",
    "pypistats.org",
    "github/stars",
    "github/forks",
    "github/license",
    "github/issues",
    "github/release",
    "github/v/release",
    "github/downloads",
    "github/last-commit",
    "github/commit-activity",
    "github/contributors",
    "github/tag",
    "/badge.svg",
    "/badge.png",
    "buymeacoffee.com/buttons",
    "ko-fi.com/img",
    "vercel.com/button",
    "heroku.com/deploy",
    "gitpod.io/button",
    "style=flat",
    "style=for-the-badge",
    "style=plastic",
    "style=social",
)

_BADGE_ALT_EXACT_RE = re.compile(
    r"^(?:"
    r"star\s*history(?:\s+chart)?|"
    r"github\s+(?:stars?|forks?|license|release|issues|contributors?|downloads?)|"
    r"stars?|forks?|license|build(?:\s+status)?|ci(?:\s+status)?|coverage|"
    r"codecov|coveralls|downloads?|latest\s+release|release|version|"
    r"contributors?|visitors?|visitor\s+count|views|hit\s*count|hits|"
    r"npm|pypi|crates\.io|go\s+report\s+card|"
    r"open\s+in\s+gitpod|deploy\s+(?:to|with)\s+(?:vercel|heroku|railway|render)|"
    r"buy\s+me\s+a\s+coffee|ko-fi"
    r")$",
    re.IGNORECASE,
)

_RAW_HTML_CHECK_RE = re.compile(
    r"<!--|<(?:div|p|img|br|hr|table|thead|tbody|tfoot|tr|td|th|details|summary|"
    r"span|a|h[1-6]|ul|ol|li|strong|em|b|i|code|pre|center|font|sub|sup|kbd|"
    r"picture|source|style|script|blockquote|align)\b|</[a-zA-Z][a-zA-Z0-9:-]*\s*>",
    re.IGNORECASE,
)

_SUBTITLE_NOISE_RE = re.compile(
    r"<!--|!\[|\[!\[|\[[^\]]+\]\([^)]+\)|`|\*\*|~~|^\s*#{1,6}\s|"
    r"&(?:nbsp|amp|lt|gt|quot|apos|#\d+|#x[0-9a-f]+);|[\r\n]",
    re.IGNORECASE | re.MULTILINE,
)


def _strip_url_title(raw_target: str) -> str:
    """Extract the URL part from a Markdown `url \"title\"` target."""
    s = (raw_target or "").strip()
    if s.startswith("<") and ">" in s:
        return s[1 : s.index(">")].strip()
    return s.split()[0] if s else ""


def _is_badge_url(url: str) -> bool:
    low = (url or "").strip().lower()
    if not low:
        return False
    if any(tok in low for tok in _BADGE_URL_SUBSTRINGS):
        return True
    if "/actions/workflows/" in low and "badge" in low:
        return True
    return False


def _is_badge_image(alt: str, img_url: str, link_url: str = "") -> bool:
    clean_img = _strip_url_title(img_url)
    clean_link = _strip_url_title(link_url)
    if _is_badge_url(clean_img) or _is_badge_url(clean_link):
        return True
    clean_alt = (alt or "").strip()
    if clean_alt and _BADGE_ALT_EXACT_RE.match(clean_alt):
        return True
    return False


def _extract_fenced_blocks(text: str) -> tuple[str, list[str]]:
    """Replace Markdown fenced code blocks (``` / ~~~) with collision-free sentinels."""
    lines = text.split("\n")
    out_lines: list[str] = []
    fences: list[str] = []

    in_fence = False
    fence_char = ""
    fence_len = 0
    fence_buf: list[str] = []

    for line in lines:
        if not in_fence:
            m = _FENCE_OPEN_RE.match(line)
            if m:
                marker, info = m.group(1), m.group(2)
                # CommonMark: backtick info strings cannot contain backticks (prevents matching inline ```foo```).
                if marker[0] == "`" and "`" in info:
                    out_lines.append(line)
                    continue
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
                fence_buf = [line]
            else:
                out_lines.append(line)
        else:
            fence_buf.append(line)
            stripped = line.lstrip(" \t")
            indent = len(line) - len(stripped)
            if (
                indent <= 4
                and stripped.startswith(fence_char * fence_len)
                and stripped.rstrip(" \t").strip(fence_char) == ""
            ):
                idx = len(fences)
                fences.append("\n".join(fence_buf))
                out_lines.append(f"{_FENCE_SENTINEL_PREFIX}{idx}{_SENTINEL_SUFFIX}")
                in_fence = False
                fence_char = ""
                fence_len = 0
                fence_buf = []

    if in_fence and fence_buf:
        idx = len(fences)
        fences.append("\n".join(fence_buf))
        out_lines.append(f"{_FENCE_SENTINEL_PREFIX}{idx}{_SENTINEL_SUFFIX}")

    return "\n".join(out_lines), fences


def _restore_sentinels(text: str, prefix: str, items: list[str]) -> str:
    if not items:
        return text
    for idx, val in enumerate(items):
        text = text.replace(f"{prefix}{idx}{_SENTINEL_SUFFIX}", val)
    return text


def _strip_tags_inline(fragment: str) -> str:
    """Strip inline HTML tags without altering sentinel tokens."""
    s = _HTML_BR_RE.sub(" ", fragment)
    s = _KNOWN_HTML_TAG_RE.sub("", s)
    s = _ATTR_TAG_RE.sub("", s)
    s = _CLOSING_TAG_RE.sub("", s)
    return s


def _convert_pre_blocks(text: str, fences: list[str]) -> str:
    """Convert HTML <pre>...</pre> blocks into protected Markdown fenced code blocks."""

    def _repl(match: re.Match[str]) -> str:
        attrs, body = match.group(1), match.group(2)
        lang = ""
        lang_match = re.search(
            r"""(?:lang\s*=\s*["']?([A-Za-z0-9_+-]+)|class\s*=\s*["'][^"']*language-([A-Za-z0-9_+-]+))""",
            f"{attrs} {body}",
            re.IGNORECASE,
        )
        if lang_match:
            lang = (lang_match.group(1) or lang_match.group(2) or "").strip()

        inner = _HTML_BR_RE.sub("\n", body)
        inner = _KNOWN_HTML_TAG_RE.sub("", inner)
        inner = _ATTR_TAG_RE.sub("", inner)
        inner = _CLOSING_TAG_RE.sub("", inner)
        inner = html.unescape(inner).strip("\n")
        if not inner.strip():
            return ""

        fence_ticks = "```"
        while fence_ticks in inner:
            fence_ticks += "`"
        block = f"{fence_ticks}{lang}\n{inner}\n{fence_ticks}"
        idx = len(fences)
        fences.append(block)
        return f"\n\n{_FENCE_SENTINEL_PREFIX}{idx}{_SENTINEL_SUFFIX}\n\n"

    return _PRE_BLOCK_RE.sub(_repl, text)


def _convert_inline_html_formatting(text: str, inlines: list[str]) -> str:
    """Convert <code>, <strong>/<b>, and <em>/<i> into Markdown equivalents."""

    def _code_repl(match: re.Match[str]) -> str:
        inner = _strip_tags_inline(match.group(1))
        inner = html.unescape(inner).replace("\u00a0", " ")
        inner = re.sub(r"\s+", " ", inner).strip()
        if not inner:
            return ""
        ticks = "`"
        while ticks in inner:
            ticks += "`"
        pad = " " if inner.startswith("`") or inner.endswith("`") else ""
        md = f"{ticks}{pad}{inner}{pad}{ticks}"
        idx = len(inlines)
        inlines.append(md)
        return f"{_ICODE_SENTINEL_PREFIX}{idx}{_SENTINEL_SUFFIX}"

    def _wrap_repl(marker: str):
        def _inner(match: re.Match[str]) -> str:
            raw_inner = match.group(1)
            stripped = raw_inner.strip()
            if not stripped:
                return ""
            # Avoid wrapping empty HTML tags like <strong><span></span></strong>
            if not _strip_tags_inline(stripped).strip():
                return ""
            lead = " " if raw_inner != raw_inner.lstrip() else ""
            trail = " " if raw_inner != raw_inner.rstrip() else ""
            return f"{lead}{marker}{stripped}{marker}{trail}"

        return _inner

    text = _HTML_CODE_RE.sub(_code_repl, text)
    text = _HTML_STRONG_RE.sub(_wrap_repl("**"), text)
    text = _HTML_EM_RE.sub(_wrap_repl("*"), text)
    return text


def _convert_anchors(text: str) -> str:
    """Convert <a href='url'>label</a> into Markdown links or plain labels; drop empty links."""

    def _repl(match: re.Match[str]) -> str:
        attrs, inner = match.group(1), match.group(2)
        href = ""
        m_href = _HREF_ATTR_RE.search(attrs)
        if m_href:
            href = html.unescape(m_href.group(1) or m_href.group(2) or m_href.group(3) or "").strip()

        label = _strip_tags_inline(inner)
        label = html.unescape(label).replace("\u00a0", " ")
        label = re.sub(r"\s+", " ", label).strip()

        # Drop links whose label is empty or consists only of empty brackets / unstripped image syntax.
        label_without_imgs = _MD_IMG_RE.sub("", label).strip()
        if not label or not label_without_imgs or label in ("[]", "()"):
            return ""

        if href.lower().startswith(("http://", "https://")) and label != href:
            return f"[{label}]({href})"
        return label

    return _HTML_ANCHOR_RE.sub(_repl, text)


def _convert_headings(text: str) -> str:
    """Convert HTML <h1>..<h6> to Markdown headings."""

    def _repl(match: re.Match[str]) -> str:
        level = int(match.group(1))
        inner = _strip_tags_inline(match.group(2))
        inner = html.unescape(inner).replace("\u00a0", " ")
        inner = re.sub(r"\s+", " ", inner).strip()
        if not inner:
            return ""
        return f"\n\n{'#' * level} {inner}\n\n"

    return _HTML_HEADING_RE.sub(_repl, text)


def _convert_table_rows(text: str) -> str:
    """Convert HTML <tr><td>/<th> rows into pipe-separated lines, skipping empty cells."""

    def _repl(match: re.Match[str]) -> str:
        row_html = match.group(1)
        raw_cells = _HTML_TD_RE.findall(row_html)
        if not raw_cells:
            return "\n"
        cells: list[str] = []
        for cell in raw_cells:
            c = _HTML_BR_RE.sub(" ", cell)
            c = _HTML_BLOCK_BREAK_RE.sub(" ", c)
            c = _HTML_PARAGRAPH_BREAK_RE.sub(" ", c)
            c = _strip_tags_inline(c)
            c = html.unescape(c).replace("\u00a0", " ").replace("\u200b", "").replace("\ufeff", "")
            c = re.sub(r"\s+", " ", c).strip()
            if c:
                cells.append(c)
        if not cells:
            return ""
        return "\n" + " | ".join(cells) + "\n"

    return _HTML_TR_RE.sub(_repl, text)


def _remove_markdown_badges(text: str) -> str:
    """Remove badge/shield/analytics/star-history/contributor Markdown images and links."""
    ref_urls: dict[str, str] = {}
    for m in _MD_REF_DEF_RE.finditer(text):
        ref_urls[m.group(1).strip().lower()] = m.group(2).strip()

    badge_refs = {ref_id for ref_id, url in ref_urls.items() if _is_badge_url(url)}

    def _linked_repl(match: re.Match[str]) -> str:
        alt, img_url, link_url = match.group(1), match.group(2), match.group(3)
        return "" if _is_badge_image(alt, img_url, link_url) else match.group(0)

    def _img_repl(match: re.Match[str]) -> str:
        alt, img_url = match.group(1), match.group(2)
        return "" if _is_badge_image(alt, img_url, "") else match.group(0)

    def _linked_ref_repl(match: re.Match[str]) -> str:
        alt, ref_id = match.group(1), match.group(2).strip().lower()
        if ref_id in badge_refs or _BADGE_ALT_EXACT_RE.match((alt or "").strip()):
            return ""
        return match.group(0)

    def _ref_img_repl(match: re.Match[str]) -> str:
        alt, ref_id = match.group(1), match.group(2).strip().lower()
        if ref_id in badge_refs or _BADGE_ALT_EXACT_RE.match((alt or "").strip()):
            return ""
        return match.group(0)

    text = _MD_LINKED_IMG_RE.sub(_linked_repl, text)
    text = _MD_IMG_RE.sub(_img_repl, text)
    if badge_refs or "[" in text:
        text = _MD_LINKED_REF_IMG_RE.sub(_linked_ref_repl, text)
        text = _MD_REF_IMG_RE.sub(_ref_img_repl, text)
        if badge_refs:
            def _drop_badge_ref_def(match: re.Match[str]) -> str:
                return "" if match.group(1).strip().lower() in badge_refs else match.group(0)

            text = _MD_REF_DEF_RE.sub(_drop_badge_ref_def, text)
    return text


def clean_github_markdown_for_reading(raw: str | None, *, max_length: int | None = None) -> str:
    """Clean raw GitHub README / Release Notes HTML+Markdown for human reading.

    Preserves fenced code blocks, inline code, real technical prose, changelogs, and
    multilingual text while stripping HTML comments, style/script blocks, badges/analytics,
    and raw HTML tags.
    """
    if not raw:
        return ""
    text = str(raw).replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    if not text.strip():
        return ""

    # 1. Protect fenced code blocks untouched.
    text, fences = _extract_fenced_blocks(text)

    # 2. Protect inline code spans untouched before stripping comments/tags.
    inlines: list[str] = []

    def _protect_icode(match: re.Match[str]) -> str:
        idx = len(inlines)
        inlines.append(match.group(0))
        return f"{_ICODE_SENTINEL_PREFIX}{idx}{_SENTINEL_SUFFIX}"

    text = _INLINE_CODE_SPAN_RE.sub(_protect_icode, text)

    # 3. Convert HTML <pre>...</pre> to protected fenced code blocks.
    text = _convert_pre_blocks(text, fences)

    # 4. Strip <style>, <script>, inline <svg>, and HTML comments (including unclosed <!--).
    text = _STYLE_SCRIPT_RE.sub("", text)
    text = _SVG_BLOCK_RE.sub("", text)
    text = _HTML_COMMENT_RE.sub("", text)
    text = text.replace("<!--", "")

    # 5. Preserve Markdown <https://...> / <mailto:...> autolinks before HTML tag stripping.
    text = _AUTOLINK_RE.sub(r"\1", text)

    # 6. Strip all raw HTML <img ...>, <picture>, and <source> tags so raw HTML never leaks.
    text = _IMG_TAG_RE.sub("", text)
    text = _PICTURE_SOURCE_RE.sub("", text)

    # 7. Remove Markdown badge/shield/analytics/star-history/contributor images & links.
    text = _remove_markdown_badges(text)

    # 8. Convert HTML inline formatting & anchors & headings & tables.
    text = _convert_inline_html_formatting(text, inlines)
    text = _convert_anchors(text)
    text = _convert_headings(text)
    text = _convert_table_rows(text)

    # 9. Convert structural HTML line-break / list / block tags into clean newlines & bullets.
    text = _HTML_HR_RE.sub("\n\n---\n\n", text)
    text = _HTML_BR_RE.sub("\n", text)
    text = _HTML_LI_OPEN_RE.sub("\n- ", text)
    text = _HTML_LI_CLOSE_RE.sub("\n", text)
    text = _HTML_PARAGRAPH_BREAK_RE.sub("\n\n", text)
    text = _HTML_BLOCK_BREAK_RE.sub("\n", text)

    # 10. Strip all remaining raw HTML tags while preserving readable inner text.
    text = _KNOWN_HTML_TAG_RE.sub("", text)
    text = _ATTR_TAG_RE.sub("", text)
    text = _CLOSING_TAG_RE.sub("", text)
    text = _TRUNCATED_TAIL_HTML_RE.sub("", text)

    # 11. Decode HTML entities and normalize non-breaking/zero-width spaces.
    text = html.unescape(text)
    text = text.replace("\u00a0", " ").replace("\u200b", "").replace("\ufeff", "")

    # 12. Drop empty Markdown link/image leftovers and orphan bullets/pipe rows.
    text = re.sub(r"!\[\s*\]\(\s*\)", "", text)
    text = re.sub(r"\[\s*\]\(\s*[^)\n]*\)", "", text)

    cleaned_lines: list[str] = []
    for line in text.split("\n"):
        s = re.sub(r"(?<=\S)[ \t]{2,}(?=\S)", " ", line.rstrip(" \t"))
        if re.match(r"^[ \t]*(?:[-*+]|\d+\.)[ \t]*$", s):
            continue
        if re.match(r"^[ \t]*\|(?:[ \t]*\|)*[ \t]*$", s):
            continue
        cleaned_lines.append(s)

    text = "\n".join(cleaned_lines)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()

    # 13. Restore protected inline code spans and fenced code blocks.
    text = _restore_sentinels(text, _ICODE_SENTINEL_PREFIX, inlines)
    text = _restore_sentinels(text, _FENCE_SENTINEL_PREFIX, fences)

    if max_length is not None and max_length > 0 and len(text) > max_length:
        text = text[:max_length].rstrip()
    return text


def clean_plain_subtitle(raw: str | None, *, max_length: int = 240) -> str:
    """Clean a short subtitle/tagline into single-line plain text without HTML or Markdown."""
    if not raw:
        return ""
    text = clean_github_markdown_for_reading(raw)
    if not text:
        return ""

    # Strip remaining Markdown images, links, inline code, emphasis, headings, and list markers.
    text = _MD_LINKED_IMG_RE.sub("", text)
    text = _MD_IMG_RE.sub(lambda m: (m.group(1) or "").strip(), text)
    text = re.sub(rf"\[([^\]\n]+)\]\(({_MD_PAREN_URL})\)", r"\1", text)
    text = re.sub(r"`+([^`\n]+?)`+", r"\1", text)
    text = re.sub(r"\*\*([^\n*]+?)\*\*", r"\1", text)
    text = re.sub(r"__([^\n_]+?)__", r"\1", text)
    text = re.sub(r"~~([^\n~]+?)~~", r"\1", text)
    text = re.sub(r"(?<!\*)\*([^\n*]+?)\*(?!\*)", r"\1", text)
    text = re.sub(r"(?:^|(?<=\s))_([^\n_]+?)_(?:$|(?=\s))", r"\1", text)
    text = re.sub(r"(?m)^[ \t]*#{1,6}[ \t]+", "", text)
    text = re.sub(r"(?m)^[ \t]*>[ \t]*", "", text)
    text = re.sub(r"(?m)^[ \t]*(?:[-*+]|\d+\.)[ \t]+", "", text)

    text = re.sub(r"\s+", " ", text).strip()
    if max_length > 0 and len(text) > max_length:
        if max_length >= 4:
            text = text[: max_length - 1].rstrip(" ,，、;；:：") + "…"
        else:
            text = text[:max_length]
    return text


def contains_raw_html(text: str | None) -> bool:
    """Return True if text contains raw HTML tags/comments outside fenced/inline code."""
    if not text:
        return False
    norm = str(text).replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    no_fences, _ = _extract_fenced_blocks(norm)
    no_code = _INLINE_CODE_SPAN_RE.sub("", no_fences)
    return bool(_RAW_HTML_CHECK_RE.search(no_code))


def needs_subtitle_cleaning(text: str | None) -> bool:
    """Return True when a subtitle contains HTML/Markdown tags, entities, or badge syntax."""
    if not text:
        return False
    s = str(text)
    return contains_raw_html(s) or bool(_SUBTITLE_NOISE_RE.search(s))

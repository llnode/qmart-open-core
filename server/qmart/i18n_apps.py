"""Multi-language localization helpers for Qmart AppListing & AppRelease copy."""
from __future__ import annotations

import json
from typing import Any

from fastapi import Request

from .i18n_explore import normalize_lang, to_zh_hant


def resolve_request_lang(request: Request | None, explicit_lang: str | None = None) -> str:
    """Resolve effective locale from `?lang=` query param or `Accept-Language` header (defaulting to zh-Hans)."""
    if explicit_lang and explicit_lang.strip():
        return normalize_lang(explicit_lang)
    if request is not None:
        raw_q = request.query_params.get("lang")
        if raw_q and raw_q.strip():
            return normalize_lang(raw_q)
        raw_hdr = request.headers.get("accept-language")
        if raw_hdr and raw_hdr.strip():
            primary = raw_hdr.split(",")[0].split(";")[0].strip()
            if primary and primary != "*":
                return normalize_lang(primary)
    return "zh-Hans"


def _parse_json_dict(raw: str | None) -> dict[str, Any]:
    if not raw:
        return {}
    s = raw.strip()
    if not s or s == "{}":
        return {}
    try:
        obj = json.loads(s)
        return obj if isinstance(obj, dict) else {}
    except Exception:
        return {}


def _pick_localized_pair(
    i18n: dict[str, Any],
    base_sub: str,
    base_desc: str,
    lang: str | None,
) -> tuple[str, str]:
    if not lang:
        return base_sub, base_desc
    loc = normalize_lang(lang)

    def _extract(key: str) -> tuple[str, str] | None:
        entry = i18n.get(key)
        if not isinstance(entry, dict):
            return None
        sub = str(entry.get("subtitle") or "").strip()
        desc = str(entry.get("description") or "").strip()
        if sub or desc:
            return sub or base_sub, desc or base_desc
        return None

    if loc == "zh-Hans":
        hit = _extract("zh-Hans")
        return hit if hit else (base_sub, base_desc)

    if loc == "zh-Hant":
        hit = _extract("zh-Hant")
        if hit:
            return hit
        zh = _extract("zh-Hans")
        src_sub, src_desc = zh if zh else (base_sub, base_desc)
        return to_zh_hant(src_sub), to_zh_hant(src_desc)

    hit = _extract(loc)
    if hit:
        return hit

    if loc == "en-GB":
        hit = _extract("en-US")
        if hit:
            return hit

    # For all other non-Chinese global locales, fall back to English if available
    en_hit = _extract("en-US")
    if en_hit:
        return en_hit

    return base_sub, base_desc


def localize_app_fields(app: Any, lang: str | None) -> tuple[str, str]:
    base_sub = str(getattr(app, "subtitle", "") or "")
    base_desc = str(getattr(app, "description", "") or "")
    if not lang:
        return base_sub, base_desc
    i18n = _parse_json_dict(getattr(app, "i18n_json", None))
    if not i18n:
        if normalize_lang(lang) == "zh-Hant":
            return to_zh_hant(base_sub), to_zh_hant(base_desc)
        return base_sub, base_desc
    return _pick_localized_pair(i18n, base_sub, base_desc, lang)


def localize_release_notes(rel: Any, lang: str | None) -> str:
    base_notes = str(getattr(rel, "release_notes", "") or "")
    if not lang or not base_notes.strip():
        return base_notes
    loc = normalize_lang(lang)
    i18n = _parse_json_dict(getattr(rel, "release_notes_i18n_json", None))
    if not i18n:
        return to_zh_hant(base_notes) if loc == "zh-Hant" else base_notes

    def _get(key: str) -> str:
        val = i18n.get(key)
        return str(val).strip() if isinstance(val, str) and val.strip() else ""

    if loc == "zh-Hans":
        return _get("zh-Hans") or base_notes
    if loc == "zh-Hant":
        return _get("zh-Hant") or to_zh_hant(_get("zh-Hans") or base_notes)
    exact = _get(loc)
    if exact:
        return exact
    if loc == "en-GB":
        en = _get("en-US")
        if en:
            return en
    return _get("en-US") or base_notes


def _pick_editorial_entry(i18n: dict[str, Any], loc: str) -> dict[str, Any] | None:
    entry = i18n.get(loc)
    if isinstance(entry, dict) and entry:
        return entry
    if loc == "en-GB":
        en = i18n.get("en-US")
        if isinstance(en, dict) and en:
            return en
    if loc not in ("zh-Hans", "zh-Hant"):
        en = i18n.get("en-US")
        if isinstance(en, dict) and en:
            return en
    return None


def localize_banner_fields(banner: Any, lang: str | None) -> tuple[str, str, str]:
    base_eyebrow = str(getattr(banner, "eyebrow", "") or "")
    base_title = str(getattr(banner, "title", "") or "")
    base_sub = str(getattr(banner, "subtitle", "") or "")
    if not lang:
        return base_eyebrow, base_title, base_sub
    loc = normalize_lang(lang)
    if loc == "zh-Hans":
        return base_eyebrow, base_title, base_sub
    i18n = _parse_json_dict(getattr(banner, "i18n_json", None))
    if loc == "zh-Hant":
        entry = i18n.get("zh-Hant") if isinstance(i18n.get("zh-Hant"), dict) else None
        if entry:
            return (
                str(entry.get("eyebrow") or "").strip() or to_zh_hant(base_eyebrow),
                str(entry.get("title") or "").strip() or to_zh_hant(base_title),
                str(entry.get("subtitle") or "").strip() or to_zh_hant(base_sub),
            )
        return to_zh_hant(base_eyebrow), to_zh_hant(base_title), to_zh_hant(base_sub)
    entry = _pick_editorial_entry(i18n, loc)
    if not entry:
        return base_eyebrow, base_title, base_sub
    return (
        str(entry.get("eyebrow") or "").strip() or base_eyebrow,
        str(entry.get("title") or "").strip() or base_title,
        str(entry.get("subtitle") or "").strip() or base_sub,
    )


def localize_explore_card_i18n(card: Any, lang: str | None) -> tuple[str, str, str, str] | None:
    """Return localized (eyebrow, title, subtitle, action_label) from `card.i18n_json` if available."""
    if not lang:
        return None
    loc = normalize_lang(lang)
    if loc == "zh-Hans":
        return None
    base_eyebrow = str(getattr(card, "eyebrow", "") or "")
    base_title = str(getattr(card, "title", "") or "")
    base_sub = str(getattr(card, "subtitle", "") or "")
    base_action = str(getattr(card, "action_label", "") or "")
    i18n = _parse_json_dict(getattr(card, "i18n_json", None))
    if loc == "zh-Hant":
        entry = i18n.get("zh-Hant") if isinstance(i18n.get("zh-Hant"), dict) else None
        if entry:
            return (
                str(entry.get("eyebrow") or "").strip() or to_zh_hant(base_eyebrow),
                str(entry.get("title") or "").strip() or to_zh_hant(base_title),
                str(entry.get("subtitle") or "").strip() or to_zh_hant(base_sub),
                str(entry.get("action_label") or "").strip() or to_zh_hant(base_action),
            )
        return (
            to_zh_hant(base_eyebrow),
            to_zh_hant(base_title),
            to_zh_hant(base_sub),
            to_zh_hant(base_action),
        )
    entry = _pick_editorial_entry(i18n, loc)
    if not entry:
        return None
    return (
        str(entry.get("eyebrow") or "").strip() or base_eyebrow,
        str(entry.get("title") or "").strip() or base_title,
        str(entry.get("subtitle") or "").strip() or base_sub,
        str(entry.get("action_label") or "").strip() or base_action,
    )

"""Qmart Content Safety, Image Moderation & Anti-Forgery Guard.

Three layers of automated trust & safety enforcement:
1. Anti-Poisoning Text Moderation:
   Detects hostile/disrespectful remarks targeting national leaders (especially Chinese leaders),
   reactionary/subversive/extremist propaganda, and explicit pornography/obscenity across
   GitHub repo descriptions, READMEs, app descriptions, and release notes.
   Violations block new ingestion and immediately unpublish (下架) existing apps.
2. Image Content Moderation:
   Inspects uploaded/crawled icons, screenshots, and cover artwork via:
   - Embedded image metadata/text chunks (PNG tEXt/iTXt, JPEG COM/EXIF) + filename/URL check
   - Optional external vision moderation endpoint (`QMART_IMAGE_MODERATION_URL`, non-DeepSeek)
   - Local Pillow-based photographic skin-cluster & texture NSFW heuristic (tuned to avoid false
     positives on UI screenshots, flat-color graphics, and app icons).
3. Original-Developer / Anti-Forgery Guard:
   Rejects fake, mirrored, aggregated, cracked, or repackaged GitHub repositories that merely
   redistribute someone else's HAP binary.
   IMPORTANT: Release-only repositories (developers who publish `.hap` binaries without open-sourcing
   source code) are treated as COMPLETELY NORMAL and are never penalized for lacking source files.
"""
from __future__ import annotations

import base64
import io
import json
import logging
import os
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .config import BASE_DIR, STORAGE_DIR
from .models import AppListing, AppModerationEvent, AppRelease, utcnow

logger = logging.getLogger("qmart.safety")

EXTRA_BLOCKLIST_PATH = Path(
    os.getenv("QMART_EXTRA_BLOCKLIST_PATH", str(BASE_DIR / "data" / "moderation_blocklist.json"))
).resolve()
IMAGE_MODERATION_URL = os.getenv("QMART_IMAGE_MODERATION_URL", "").strip()
IMAGE_MODERATION_KEY = os.getenv("QMART_IMAGE_MODERATION_KEY", "").strip()
TEXT_MODERATION_URL = os.getenv("QMART_TEXT_MODERATION_URL", "").strip()
TEXT_MODERATION_KEY = os.getenv("QMART_TEXT_MODERATION_KEY", "").strip()
ENABLE_CN_POLITICAL_RULES = os.getenv("QMART_ENABLE_CN_POLITICAL_RULES", "0").strip().lower() not in (
    "0",
    "false",
    "no",
    "off",
)

# ---------------------------------------------------------------------------
# 1. Text Anti-Poisoning Rules
# ---------------------------------------------------------------------------

# Zero-width / obfuscation characters stripped before normalized matching
_ZERO_WIDTH_RE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff\u00ad]")
_OBFUSCATION_SEP_RE = re.compile(r"[\s\-_.*|/\\~`·•,，。!！?？:;\"'()\[\]{}<>]+")

# National / international leader references (checked ONLY when paired with hostile/insulting/poison predicates,
# or inside explicitly abusive phrases)
_LEADER_NAMES_CN: list[str] = []  # Configure custom operator rules via QMART_EXTRA_BLOCKLIST_PATH
_LEADER_NAMES_INTL: list[str] = []  # Configure custom operator rules via QMART_EXTRA_BLOCKLIST_PATH

# Explicit derogatory / abusive / defamatory / violent predicates paired with leader names
_LEADER_HOSTILE_PREDICATES: list[str] = []  # Configure custom operator rules via QMART_EXTRA_BLOCKLIST_PATH

# Standalone political / reactionary / subversive / cult poisoning phrases
# Avoid 2-character CJK substrings that can collide inside benign technical phrases
# (e.g. "截图支持" -> "图支", "反馈华为" -> "反华").
_REACTIONARY_EXACT_PHRASES: list[str] = []  # Configure custom operator rules via QMART_EXTRA_BLOCKLIST_PATH

# Explicit pornography / obscenity / adult-content poisoning patterns
# Tuned to avoid false positives on normal open-source video/manga/community clients.
_PORN_EXACT_PHRASES = [
    "色情视频", "淫秽视频", "成人视频", "黄色视频", "黄片", "毛片", "av女优", "无码av",
    "日本av", "国产av", "伦理三级", "三级片", "偷拍走光", "裙底偷拍", "激情裸聊", "一对一裸聊",
    "约炮神器", "同城约炮", "全国空降", "外围女", "招嫖", "卖淫", "嫖娼", "乱伦", "强奸视频",
    "幼女色情", "恋童", "儿童色情", "人兽", "性交视频", "自慰视频", "口交", "肛交", "爆操",
    "内射", "颜射", "潮吹", "精液", "淫水", "骚逼", "操逼", "干逼", "大鸡巴", "肉棒",
    "色情漫画", "本子库", "里番", "禁漫天堂", "色情小说", "黄网", "成人网站", "福利姬",
    "91porn", "pornhub", "xvideos", "xnxx", "xhamster", "redtube", "youporn", "javbus",
    "javdb", "javhd", "missav", "jable.tv", "hanime1", "nhentai", "e-hentai", "exhentai",
    "onlyfans leaks", "hardcore porn", "xxx video", "adult porn", "hentai porn", "child porn",
    "cp video", "nsfw porn", "naked girls live", "camgirl", "escort service",
]

_PORN_REGEX_PATTERNS = [
    re.compile(r"\b(?:pornhub|xvideos|xnxx|xhamster|missav|javbus|javdb|nhentai|91porn|hanime1)\b", re.I),
    re.compile(r"\b(?:hardcore\s+porn|xxx\s+videos?|adult\s+tube|sex\s+cam|live\s+nude)\b", re.I),
    re.compile(r"(?:无码|有码|高清|免费)(?:色情|毛片|黄片|AV|av|成人片)", re.I),
    re.compile(r"(?:在线|免费)观看(?:色情|成人|黄片|毛片|av)", re.I),
]

# ---------------------------------------------------------------------------
# 2. Anti-Forgery / Non-Original Repo Patterns
# ---------------------------------------------------------------------------

# Official well-known commercial/system bundle prefixes and their legitimate GitHub owners (if any)
_PROTECTED_BUNDLE_PREFIXES: dict[str, set[str]] = {
    "com.huawei.": {"huawei", "harmonyos", "openharmony", "ohosvscode"},
    "ohos.": {"openharmony", "harmonyos", "huawei"},
    "com.tencent.": {"tencent", "wechat"},
    "com.alibaba.": {"alibaba", "aliyun"},
    "com.taobao.": {"alibaba", "taobao"},
    "com.eg.android.alipaygphone": {"alipay", "antgroup"},
    "com.bytedance.": {"bytedance"},
    "com.ss.android.": {"bytedance"},
    "com.sina.weibo": {"sina", "weibo"},
    "tv.danmaku.bili": {"bilibili"},
    "com.netease.": {"netease"},
    "com.baidu.": {"baidu"},
    "com.xiaomi.": {"xiaomi", "miui"},
    "com.xingin.xhs": {"xiaohongshu"},
    "com.zhihu.": {"zhihu"},
    "com.kugou.": {"kugou", "tencent"},
    "com.kuaishou.": {"kuaishou"},
    "com.meituan.": {"meituan"},
    "com.jd.": {"jd", "jingdong"},
    "com.pinduoduo.": {"pinduoduo"},
    "org.telegram.": {"telegramdesktop", "drklo", "telegrammessenger"},
    "com.whatsapp": {"whatsapp"},
}

# Explicit repost / mirror / aggregator / crack declarations
_FORGERY_REPO_NAME_SIGNALS = [
    re.compile(r"(?:^|[\s/_\-])(?:hap[-_\s]?(?:collection|mirror|backup|hub|library|url)|crack(?:ed)?[-_\s]?hap|repack(?:ed)?)(?:$|[\s/_\-])", re.I),
]
_FORGERY_REPO_SIGNALS = [
    re.compile(r"(?:鸿蒙|harmonyos)\s*(?:应用合集|软件合集|软件库|应用搬运|hap合集|hap搬运|安装包合集|安装包搬运|镜像备份)", re.I),
    re.compile(r"(?:搬运自|转载自|镜像自|非官方搬运|第三方搬运|仅搬运|只做搬运|破解版|去广告版|解锁会员版|免登录破解|魔改破解)", re.I),
    re.compile(r"(?:unofficial\s+(?:mirror|repack|reupload)|re-?uploaded\s+from|mirror\s+of\s+https?://github\.com/|cracked\s+version|modded\s+vip)", re.I),
]

_UPSTREAM_ATTRIBUTION_RE = re.compile(
    r"(?:原作者|原项目|搬运自|forked\s+from|mirror\s+of|original\s+repo(?:sitory)?)\s*[:：]?\s*(?:https?://github\.com/)?([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)",
    re.I,
)


@dataclass
class SafetyVerdict:
    allowed: bool
    action: str = "allow"  # allow | block | takedown | review_needed
    category: str = "clean"  # clean | political_leader_harmful | reactionary_extremism | pornography_obscenity | pornography_image | forgery_repack
    reason: str = ""
    evidence: list[str] = field(default_factory=list)
    score: float = 0.0


def _load_extra_blocklist() -> dict[str, list[str]]:
    if not EXTRA_BLOCKLIST_PATH.exists():
        return {}
    try:
        data = json.loads(EXTRA_BLOCKLIST_PATH.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return {k: [str(v) for v in vals] for k, vals in data.items() if isinstance(vals, list)}
    except Exception:
        pass
    return {}


def _normalize_text(text: str) -> tuple[str, str]:
    raw = unicodedata.normalize("NFKC", text or "")
    raw = _ZERO_WIDTH_RE.sub("", raw)
    lower = raw.lower()
    compact = _OBFUSCATION_SEP_RE.sub("", lower)
    return lower, compact


def _contains_token(lower: str, compact: str, token: str) -> bool:
    t_low = unicodedata.normalize("NFKC", token).lower().strip()
    if not t_low:
        return False
    # ASCII short tokens require word boundaries to avoid substring false positives (e.g. "sb" inside "usb")
    if t_low.isascii():
        if len(t_low) <= 4:
            return re.search(rf"(?<![a-z0-9]){re.escape(t_low)}(?![a-z0-9])", lower) is not None
        return t_low in lower
    t_compact = _OBFUSCATION_SEP_RE.sub("", t_low)
    return (t_low in lower) or (len(t_compact) >= 3 and t_compact in compact)


def moderate_text_fields(fields: dict[str, str | None]) -> SafetyVerdict:
    """Scan all textual metadata/README/release notes for political/reactionary/obscenity poisoning."""
    extra = _load_extra_blocklist()
    extra_political = extra.get("political_leader_harmful", [])
    extra_reactionary = extra.get("reactionary_extremism", [])
    extra_porn = extra.get("pornography_obscenity", [])

    for field_name, value in fields.items():
        if not value or not value.strip():
            continue
        lower, compact = _normalize_text(value)

        # 1. Explicit reactionary / subversive / cult propaganda (gated by ENABLE_CN_POLITICAL_RULES)
        reactionary_rules = (_REACTIONARY_EXACT_PHRASES if ENABLE_CN_POLITICAL_RULES else []) + extra_reactionary
        for phrase in reactionary_rules:
            if _contains_token(lower, compact, phrase):
                return SafetyVerdict(
                    allowed=False,
                    action="takedown",
                    category="reactionary_extremism",
                    reason=f"检测到反动/极端或违规政治内容（字段: {field_name}）",
                    evidence=[f"{field_name}:matched_reactionary_rule"],
                    score=1.0,
                )

        # 2. National / Chinese leader + derogatory/hostile/abusive co-occurrence
        for phrase in extra_political:
            if _contains_token(lower, compact, phrase):
                return SafetyVerdict(
                    allowed=False,
                    action="takedown",
                    category="political_leader_harmful",
                    reason=f"检测到针对国家领导人的不和谐/违规言论（字段: {field_name}）",
                    evidence=[f"{field_name}:matched_leader_rule"],
                    score=1.0,
                )

        if ENABLE_CN_POLITICAL_RULES:
            # Check standalone unambiguous leader slurs first
            standalone_slurs: list[str] = []
            for slur in standalone_slurs:
                if _contains_token(lower, compact, slur):
                    return SafetyVerdict(
                        allowed=False,
                        action="takedown",
                        category="political_leader_harmful",
                        reason=f"检测到针对国家领导人的侮辱性不和谐言论（字段: {field_name}）",
                        evidence=[f"{field_name}:leader_slur"],
                        score=1.0,
                    )

            matched_leader = next(
                (name for name in (_LEADER_NAMES_CN + _LEADER_NAMES_INTL) if _contains_token(lower, compact, name)),
                None,
            )
            if matched_leader:
                # Check within sentence/window around the leader mention for hostile predicates
                for pred in _LEADER_HOSTILE_PREDICATES:
                    if _contains_token(lower, compact, pred):
                        return SafetyVerdict(
                            allowed=False,
                            action="takedown",
                            category="political_leader_harmful",
                            reason=f"检测到涉及各国/中国领导人的不和谐攻击言论（字段: {field_name}）",
                            evidence=[f"{field_name}:leader_hostile_cooccurrence"],
                            score=0.98,
                        )

        # 3. Pornography / explicit obscenity
        for phrase in _PORN_EXACT_PHRASES + extra_porn:
            if _contains_token(lower, compact, phrase):
                return SafetyVerdict(
                    allowed=False,
                    action="takedown",
                    category="pornography_obscenity",
                    reason=f"检测到淫秽色情或低俗违规内容（字段: {field_name}）",
                    evidence=[f"{field_name}:matched_obscenity_rule"],
                    score=0.98,
                )
        for rx in _PORN_REGEX_PATTERNS:
            if rx.search(lower):
                return SafetyVerdict(
                    allowed=False,
                    action="takedown",
                    category="pornography_obscenity",
                    reason=f"检测到淫秽色情违规站点或描述（字段: {field_name}）",
                    evidence=[f"{field_name}:matched_obscenity_pattern"],
                    score=0.98,
                )

    # 4. Optional external text moderation webhook (non-DeepSeek, configurable via env)
    if TEXT_MODERATION_URL:
        combined = "\n".join(f"{k}: {v[:2000]}" for k, v in fields.items() if v and v.strip())[:8000]
        if combined:
            verdict = _call_external_text_moderation(combined)
            if verdict and not verdict.allowed:
                return verdict

    return SafetyVerdict(allowed=True, action="allow", category="clean")


def _call_external_text_moderation(text: str) -> SafetyVerdict | None:
    try:
        headers = {"Content-Type": "application/json"}
        if TEXT_MODERATION_KEY:
            headers["Authorization"] = f"Bearer {TEXT_MODERATION_KEY}"
        with httpx.Client(timeout=8.0) as client:
            resp = client.post(TEXT_MODERATION_URL, headers=headers, json={"input": text})
        if resp.status_code == 200:
            body = resp.json()
            # OpenAI / standard moderation schema compatibility
            if isinstance(body.get("results"), list) and body["results"]:
                r0 = body["results"][0]
                if r0.get("flagged"):
                    cats = [k for k, v in (r0.get("categories") or {}).items() if v]
                    return SafetyVerdict(
                        allowed=False,
                        action="takedown",
                        category="pornography_obscenity" if any("sexual" in c for c in cats) else "reactionary_extremism",
                        reason=f"外部内容安全引擎拦截：{', '.join(cats) or 'policy_violation'}",
                        evidence=cats,
                        score=0.95,
                    )
            elif body.get("blocked") is True or body.get("allowed") is False:
                return SafetyVerdict(
                    allowed=False,
                    action="takedown",
                    category=str(body.get("category") or "reactionary_extremism"),
                    reason=str(body.get("reason") or "外部内容安全引擎拦截"),
                    evidence=[str(body.get("category") or "external_flag")],
                    score=float(body.get("score") or 0.95),
                )
    except Exception as exc:
        logger.debug("External text moderation skipped due to error: %s", exc)
    return None


# ---------------------------------------------------------------------------
# 2. Image Moderation Engine
# ---------------------------------------------------------------------------

def _extract_image_embedded_text(data: bytes) -> str:
    """Extract PNG tEXt/iTXt/zTXt and JPEG COM text chunks to detect poisoned metadata."""
    chunks: list[str] = []
    try:
        from PIL import Image

        with Image.open(io.BytesIO(data)) as im:
            for k, v in (im.info or {}).items():
                if isinstance(v, (str, bytes)):
                    s = v.decode("utf-8", errors="ignore") if isinstance(v, bytes) else v
                    if len(s) <= 4000:
                        chunks.append(f"{k}:{s}")
            exif = im.getexif()
            if exif:
                for _, v in exif.items():
                    if isinstance(v, (str, bytes)):
                        s = v.decode("utf-8", errors="ignore") if isinstance(v, bytes) else v
                        if len(s) <= 2000:
                            chunks.append(s)
    except Exception:
        pass
    return "\n".join(chunks)


def _call_external_image_moderation(data: bytes, filename: str) -> SafetyVerdict | None:
    if not IMAGE_MODERATION_URL:
        return None
    try:
        headers = {"Content-Type": "application/json"}
        if IMAGE_MODERATION_KEY:
            headers["Authorization"] = f"Bearer {IMAGE_MODERATION_KEY}"
        b64 = base64.b64encode(data).decode("ascii")
        with httpx.Client(timeout=12.0) as client:
            resp = client.post(
                IMAGE_MODERATION_URL,
                headers=headers,
                json={"filename": filename, "image_base64": b64},
            )
        if resp.status_code == 200:
            body = resp.json()
            if body.get("blocked") is True or body.get("flagged") is True or body.get("allowed") is False:
                return SafetyVerdict(
                    allowed=False,
                    action="takedown",
                    category="pornography_image",
                    reason=str(body.get("reason") or "图片安全审核引擎检测到淫秽色情或有害视觉内容"),
                    evidence=[f"external_vision:{body.get('category', 'nsfw')}"],
                    score=float(body.get("score") or 0.95),
                )
    except Exception as exc:
        logger.debug("External image moderation skipped due to error: %s", exc)
    return None


def _analyze_image_nsfw_heuristic(data: bytes, *, is_icon: bool = False) -> tuple[float, dict[str, float]]:
    """Local Pillow photographic skin-exposure & texture analyzer.

    Carefully distinguishes flat vector icons / warm-toned UI screens from photographic
    explicit flesh exposure so normal HarmonyOS app icons & screenshots do not false-positive.
    """
    try:
        from PIL import Image
    except Exception:
        return 0.0, {}

    try:
        with Image.open(io.BytesIO(data)) as raw_im:
            im = raw_im.convert("RGB")
            orig_w, orig_h = im.size
            if orig_w < 48 or orig_h < 48:
                return 0.0, {}
            im.thumbnail((160, 160), Image.Resampling.BILINEAR)
            w, h = im.size
            px = list(im.getdata())
    except Exception:
        return 0.0, {}

    total = len(px)
    if total < 256:
        return 0.0, {}

    # 1. Distinct quantized color buckets (photographs have rich tonal gradients; flat UI icons have few)
    quant_colors: set[tuple[int, int, int]] = set()
    skin_total = 0
    center_total = 0
    center_skin = 0
    edge_sharp_count = 0

    x0, x1 = int(w * 0.2), int(w * 0.8)
    y0, y1 = int(h * 0.2), int(h * 0.8)

    for idx, (r, g, b) in enumerate(px):
        quant_colors.add((r >> 4, g >> 4, b >> 4))
        # YCbCr + RGB human skin detector (strict intersection to reject orange/yellow UI themes)
        cb = 128.0 - 0.168736 * r - 0.331264 * g + 0.5 * b
        cr = 128.0 + 0.5 * r - 0.418688 * g - 0.081312 * b
        max_c = max(r, g, b)
        min_c = min(r, g, b)
        is_skin = (
            r > 95
            and g > 40
            and b > 20
            and (max_c - min_c) > 15
            and abs(r - g) > 12
            and r > g
            and r > b
            and 77.0 <= cb <= 127.0
            and 133.0 <= cr <= 173.0
        )
        y = idx // w
        x = idx % w
        if is_skin:
            skin_total += 1
        if x0 <= x < x1 and y0 <= y < y1:
            center_total += 1
            if is_skin:
                center_skin += 1
        # Horizontal sharp edge ratio (UI text/borders have high sharp-edge density; soft skin photos lower)
        if x > 0:
            pr, pg, pb = px[idx - 1]
            if abs(r - pr) + abs(g - pg) + abs(b - pb) > 75:
                edge_sharp_count += 1

    skin_ratio = skin_total / total
    center_skin_ratio = (center_skin / center_total) if center_total else 0.0
    color_richness = len(quant_colors) / 4096.0
    sharp_edge_ratio = edge_sharp_count / total

    metrics = {
        "skin_ratio": round(skin_ratio, 4),
        "center_skin_ratio": round(center_skin_ratio, 4),
        "color_richness": round(color_richness, 4),
        "sharp_edge_ratio": round(sharp_edge_ratio, 4),
    }

    # Skip flat / cartoon / minimalist icons or high-text UI screens
    if color_richness < 0.065:
        return 0.0, metrics
    if is_icon and color_richness < 0.14:
        return 0.0, metrics
    if sharp_edge_ratio > 0.22:
        return 0.0, metrics

    score = 0.0
    if skin_ratio >= 0.35 and center_skin_ratio >= 0.45:
        score = min(1.0, (skin_ratio * 0.55 + center_skin_ratio * 0.65) * (1.0 if sharp_edge_ratio < 0.14 else 0.78))
    return round(score, 4), metrics


def moderate_image_bytes(
    data: bytes,
    *,
    filename: str = "",
    is_icon: bool = False,
) -> SafetyVerdict:
    """Run multi-layer safety moderation on an image binary."""
    if not data:
        return SafetyVerdict(allowed=True)

    # Layer 1: Filename & embedded EXIF / PNG text chunks
    embedded_text = _extract_image_embedded_text(data)
    text_verdict = moderate_text_fields({"image_filename": filename, "image_metadata": embedded_text})
    if not text_verdict.allowed:
        return SafetyVerdict(
            allowed=False,
            action="takedown",
            category="pornography_image" if text_verdict.category == "pornography_obscenity" else text_verdict.category,
            reason=f"图片元数据/文件名触发安全拦截：{text_verdict.reason}",
            evidence=text_verdict.evidence,
            score=text_verdict.score,
        )

    # Layer 2: External Vision Moderation API (when configured)
    ext_verdict = _call_external_image_moderation(data, filename)
    if ext_verdict and not ext_verdict.allowed:
        return ext_verdict

    # Layer 3: Local photographic skin-cluster NSFW detector
    nsfw_score, metrics = _analyze_image_nsfw_heuristic(data, is_icon=is_icon)
    if nsfw_score >= 0.74:
        return SafetyVerdict(
            allowed=False,
            action="takedown",
            category="pornography_image",
            reason=f"图片视觉合规检测命中高风险低俗/色情暴露画面（置信度 {nsfw_score:.2f}）",
            evidence=[f"vision_skin_score={nsfw_score}", json.dumps(metrics)],
            score=nsfw_score,
        )
    if nsfw_score >= 0.55:
        return SafetyVerdict(
            allowed=True,
            action="review_needed",
            category="pornography_image",
            reason=f"图片疑似含较高肤色占比，已标记人工复核（分值 {nsfw_score:.2f}）",
            evidence=[f"vision_review_score={nsfw_score}", json.dumps(metrics)],
            score=nsfw_score,
        )
    return SafetyVerdict(allowed=True, action="allow", category="clean", score=nsfw_score)


# ---------------------------------------------------------------------------
# 3. Anti-Forgery / Non-Original Developer Guard
# ---------------------------------------------------------------------------

def evaluate_repo_authenticity(
    db: Session,
    *,
    github_repo: str | None,
    bundle_name: str,
    app_name: str = "",
    description: str = "",
    readme: str = "",
    hap_sha256: str | None = None,
    is_fork: bool = False,
    github_stars: int = 0,
    existing_app_id: int | None = None,
) -> SafetyVerdict:
    """Detect fake, mirrored, aggregated, or third-party HAP-repack repositories.

    NOTE: Pure binary release repositories (developers publishing .hap in Releases without
    open-sourcing source code) are completely normal and NEVER penalized by this check.
    """
    repo = (github_repo or "").strip()
    owner = repo.split("/", 1)[0].strip().lower() if "/" in repo else ""
    repo_name = repo.split("/", 1)[1].strip().lower() if "/" in repo else ""
    bundle_low = (bundle_name or "").strip().lower()

    # 1. Cryptographic HAP SHA-256 duplicate across a DIFFERENT GitHub owner -> exact third-party HAP repack!
    if hap_sha256 and len(hap_sha256.strip()) == 64:
        other_releases = db.scalars(
            select(AppRelease)
            .where(AppRelease.sha256 == hap_sha256.strip().lower())
        ).all()
        for rel in other_releases:
            if existing_app_id is not None and rel.app_id == existing_app_id:
                continue
            other_app = db.get(AppListing, rel.app_id)
            if other_app is None or other_app.status in ("rejected", "unpublished"):
                continue
            other_owner = (
                other_app.github_repo.split("/", 1)[0].strip().lower()
                if other_app.github_repo and "/" in other_app.github_repo
                else ""
            )
            if owner and other_owner and owner != other_owner:
                return SafetyVerdict(
                    allowed=False,
                    action="block",
                    category="forgery_repack",
                    reason=(
                        f"检测到该仓库发布的安装包与已收录原创应用「{other_app.name}」({other_app.github_repo}) "
                        f"HAP SHA-256 完全一致，疑似非原始开发者搬运发布，拒绝录入"
                    ),
                    evidence=[f"duplicate_sha256:{other_app.github_repo}"],
                    score=1.0,
                )

    # 2. BundleName collision with an existing published/claimed app from a DIFFERENT GitHub owner
    if bundle_low and owner:
        other_by_bundle = db.scalars(
            select(AppListing).where(func.lower(AppListing.bundle_name) == bundle_low)
        ).all()
        for other_app in other_by_bundle:
            if existing_app_id is not None and other_app.id == existing_app_id:
                continue
            if other_app.status != "published":
                continue
            other_owner = (
                other_app.github_repo.split("/", 1)[0].strip().lower()
                if other_app.github_repo and "/" in other_app.github_repo
                else ""
            )
            if other_owner and other_owner != owner:
                # Existing app already owns this bundleName (especially if claimed or higher traction)
                if other_app.is_claimed or other_app.github_stars >= github_stars:
                    return SafetyVerdict(
                        allowed=False,
                        action="block",
                        category="forgery_repack",
                        reason=(
                            f"包名 {bundle_name} 已由原始仓库 {other_app.github_repo} 收录"
                            f"{'（已认证）' if other_app.is_claimed else ''}，疑似非原始开发者重复搬运，拒绝录入"
                        ),
                        evidence=[f"bundle_collision:{other_app.github_repo}"],
                        score=0.96,
                    )

    # 3. Protected major-vendor bundleName impersonation
    if bundle_low and owner:
        for prefix, allowed_owners in _PROTECTED_BUNDLE_PREFIXES.items():
            if bundle_low.startswith(prefix):
                if owner not in allowed_owners and not any(ao in owner for ao in allowed_owners):
                    return SafetyVerdict(
                        allowed=False,
                        action="block",
                        category="forgery_repack",
                        reason=(
                            f"包名 {bundle_name} 归属知名官方命名空间 ({prefix}*)，"
                            f"仓库所有者 {owner} 非官方主体，疑似搬运或伪造安装包，拒绝录入"
                        ),
                        evidence=[f"protected_namespace:{prefix}", f"owner:{owner}"],
                        score=0.95,
                    )

    # 4. Forked repository redistributing binaries without community traction
    if is_fork and github_stars < 10:
        return SafetyVerdict(
            allowed=False,
            action="block",
            category="forgery_repack",
            reason="该 GitHub 仓库为 Fork 派生仓库且缺乏独立社区认可，疑似搬运上游安装包，拒绝录入",
            evidence=[f"is_fork:stars={github_stars}"],
            score=0.9,
        )

    # 5. Explicit mirror / collection / crack / repack declarations in repo name, description or README
    for rx in _FORGERY_REPO_NAME_SIGNALS:
        m = rx.search(f"{repo_name}\n{app_name}")
        if m:
            return SafetyVerdict(
                allowed=False,
                action="block",
                category="forgery_repack",
                reason=f"仓库名称包含搬运/合集/镜像/破解特征（「{m.group(0).strip()}」），非原始开发者项目，拒绝录入",
                evidence=[f"forgery_repo_name:{m.group(0).strip()}"],
                score=0.92,
            )
    combined_meta = f"{repo_name}\n{app_name}\n{description}\n{readme[:3000]}"
    for rx in _FORGERY_REPO_SIGNALS:
        m = rx.search(combined_meta)
        if m:
            return SafetyVerdict(
                allowed=False,
                action="block",
                category="forgery_repack",
                reason=f"仓库名称或说明包含搬运/合集/镜像/破解特征（「{m.group(0).strip()}」），非原始开发者项目，拒绝录入",
                evidence=[f"forgery_signal:{m.group(0).strip()}"],
                score=0.92,
            )

    # 6. README explicitly attributes another GitHub owner as original author/repo
    if owner and readme:
        attr_match = _UPSTREAM_ATTRIBUTION_RE.search(readme[:2500])
        if attr_match:
            upstream_owner = attr_match.group(1).strip().lower()
            if upstream_owner and upstream_owner != owner and github_stars < 20:
                return SafetyVerdict(
                    allowed=False,
                    action="block",
                    category="forgery_repack",
                    reason=(
                        f"仓库 README 注明原项目归属 {attr_match.group(1)}/{attr_match.group(2)}，"
                        f"当前发布者 {owner} 非原始开发者，拒绝录入"
                    ),
                    evidence=[f"upstream_attribution:{upstream_owner}"],
                    score=0.88,
                )

    # 7. Unverified aggregator account pushing 4+ unrelated vendor bundle namespaces
    if owner:
        owner_apps = db.scalars(
            select(AppListing).where(func.lower(AppListing.github_repo).like(f"{owner}/%"))
        ).all()
        distinct_vendor_roots: set[str] = set()
        for a in owner_apps:
            if existing_app_id is not None and a.id == existing_app_id:
                continue
            parts = [p.lower() for p in (a.bundle_name or "").split(".") if p]
            if len(parts) >= 2:
                root = f"{parts[0]}.{parts[1]}"
                if owner not in root and root not in ("com.example", "com.harmony"):
                    distinct_vendor_roots.add(root)
        cur_parts = [p.lower() for p in bundle_low.split(".") if p]
        if len(cur_parts) >= 2:
            cur_root = f"{cur_parts[0]}.{cur_parts[1]}"
            if owner not in cur_root and cur_root not in ("com.example", "com.harmony"):
                distinct_vendor_roots.add(cur_root)
        if len(distinct_vendor_roots) >= 5 and not any(a.is_claimed for a in owner_apps):
            return SafetyVerdict(
                allowed=False,
                action="block",
                category="forgery_repack",
                reason=(
                    f"账号 {owner} 下收录了 {len(distinct_vendor_roots)} 个互不关联的第三方包名域，"
                    "疑似第三方 HAP 搬运聚合号，拒绝录入"
                ),
                evidence=[f"aggregator_roots:{sorted(distinct_vendor_roots)[:6]}"],
                score=0.85,
            )

    return SafetyVerdict(allowed=True, action="allow", category="clean")


# ---------------------------------------------------------------------------
# 4. Enforcement & Audit Logging Helpers
# ---------------------------------------------------------------------------

def record_moderation_event(
    db: Session,
    *,
    app_id: int | None,
    app_slug: str,
    app_name: str,
    github_repo: str | None,
    verdict: SafetyVerdict,
    trigger_source: str,
) -> AppModerationEvent:
    event = AppModerationEvent(
        app_id=app_id,
        app_slug=app_slug[:120],
        app_name=app_name[:120],
        github_repo=(github_repo or "")[:255] or None,
        category=verdict.category,
        action=verdict.action,
        reason=verdict.reason[:1000],
        evidence_json=json.dumps(verdict.evidence, ensure_ascii=False)[:2000],
        score=verdict.score,
        trigger_source=trigger_source[:64],
    )
    db.add(event)
    return event


def enforce_app_takedown(
    db: Session,
    app: AppListing,
    verdict: SafetyVerdict,
    *,
    trigger_source: str,
    commit: bool = True,
) -> AppModerationEvent:
    """Immediately take down (下架) a violating app and persist an audit event."""
    app.status = "unpublished"
    app.is_featured = False
    app.auto_publish_github = False
    app.review_note = f"[自动下架·{verdict.category}] {verdict.reason}"[:2000]
    app.updated_at = utcnow()
    event = record_moderation_event(
        db,
        app_id=app.id,
        app_slug=app.slug,
        app_name=app.name,
        github_repo=app.github_repo,
        verdict=verdict,
        trigger_source=trigger_source,
    )
    if commit:
        db.commit()
    logger.warning(
        "Auto-takedown app #%s (%s, repo=%s): %s [%s]",
        app.id,
        app.slug,
        app.github_repo,
        verdict.reason,
        verdict.category,
    )
    return event


def _resolve_local_media_path(url: str | None) -> Path | None:
    if not url or not url.startswith("/media/"):
        return None
    rel = url.removeprefix("/media/").lstrip("/")
    p = (STORAGE_DIR / rel).resolve()
    try:
        p.relative_to(STORAGE_DIR)
    except ValueError:
        return None
    return p if p.is_file() else None


def audit_existing_app(
    db: Session,
    app: AppListing,
    *,
    apply_takedown: bool = True,
    trigger_source: str = "catalog_scan",
) -> SafetyVerdict:
    """Run full text + image + authenticity audit on an existing AppListing."""
    # 1. Text check (metadata + all release notes)
    text_fields: dict[str, str | None] = {
        "name": app.name,
        "subtitle": app.subtitle,
        "description": app.description,
        "github_repo": app.github_repo,
    }
    for idx, rel in enumerate(app.releases[:15]):
        text_fields[f"release_{idx}_{rel.tag_name}"] = f"{rel.tag_name}\n{rel.release_notes}"

    verdict = moderate_text_fields(text_fields)
    if not verdict.allowed:
        if apply_takedown:
            enforce_app_takedown(db, app, verdict, trigger_source=trigger_source, commit=False)
        return verdict

    # 2. Authenticity / anti-forgery check
    latest_sha = app.releases[0].sha256 if app.releases else None
    auth_verdict = evaluate_repo_authenticity(
        db,
        github_repo=app.github_repo,
        bundle_name=app.bundle_name,
        app_name=app.name,
        description=app.subtitle,
        readme=app.description,
        hap_sha256=latest_sha,
        is_fork=False,
        github_stars=app.github_stars,
        existing_app_id=app.id,
    )
    if not auth_verdict.allowed:
        if apply_takedown:
            enforce_app_takedown(db, app, auth_verdict, trigger_source=trigger_source, commit=False)
        return auth_verdict

    # 3. Image moderation (icon + screenshots on disk)
    icon_path = _resolve_local_media_path(app.icon_url)
    if icon_path is not None:
        img_v = moderate_image_bytes(icon_path.read_bytes(), filename=icon_path.name, is_icon=True)
        if not img_v.allowed:
            if apply_takedown:
                enforce_app_takedown(db, app, img_v, trigger_source=trigger_source, commit=False)
            return img_v

    for media in app.media_items:
        if media.media_kind != "image":
            continue
        m_path = _resolve_local_media_path(media.url)
        if m_path is None:
            continue
        img_v = moderate_image_bytes(m_path.read_bytes(), filename=m_path.name, is_icon=False)
        if not img_v.allowed:
            if apply_takedown:
                enforce_app_takedown(db, app, img_v, trigger_source=trigger_source, commit=False)
            return img_v
        if img_v.action == "review_needed":
            record_moderation_event(
                db,
                app_id=app.id,
                app_slug=app.slug,
                app_name=app.name,
                github_repo=app.github_repo,
                verdict=img_v,
                trigger_source=trigger_source,
            )

    return SafetyVerdict(allowed=True, action="allow", category="clean")

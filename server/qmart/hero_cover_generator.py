"""Tailored App Detail top background image generator for Qmart Open Core.

Generates crisp 1280x720 widescreen editorial backdrops combining:
1. Real multi-hue color harmony extracted from the app's icon + theme_color
2. Semantic/functional visual motifs inferred from the app's category, name, subtitle, and description
3. Layered Apple/HarmonyOS liquid-glass geometry, smooth aurora meshes, micro-grain anti-banding,
   and a clean lower luminance zone so app header icons, titles, and badges remain crisp.

Security invariant:
- `remove_stored_media_file(media_url, expected_app_id=...)` enforces strict per-app
  path containment under `STORAGE_DIR/apps/<expected_app_id>/hero/` so a crafted or
  reused `hero_cover_url` on one app can never delete another app's media on disk.
"""
from __future__ import annotations

import colorsys
import hashlib
import io
import math
import random
import re
import uuid
from pathlib import Path
from typing import TYPE_CHECKING

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from . import config as _config
from .hap_parser import extract_theme_color

if TYPE_CHECKING:
    from .models import AppListing

HERO_WIDTH = 1280
HERO_HEIGHT = 720
MESH_W = 320
MESH_H = 180

# Curated fallback palettes per category (primary_hex, secondary_hex)
CATEGORY_FALLBACK_HEX: dict[str, tuple[str, str]] = {
    "效率工具": ("#1D63ED", "#38BDF8"),
    "影音娱乐": ("#9333EA", "#F43F5E"),
    "社交通讯": ("#0284C7", "#14B8A6"),
    "阅读资讯": ("#0F766E", "#F59E0B"),
    "开发调试": ("#2563EB", "#10B981"),
    "系统增强": ("#3B82F6", "#6366F1"),
    "生活服务": ("#EA580C", "#F59E0B"),
    "游戏": ("#E11D48", "#8B5CF6"),
}

# Ordered domain classifiers (specific functional keywords; short ASCII tokens match on word boundaries!)
DOMAIN_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    (
        "security_network",
        (
            "vpn", "proxy", "clash", "sing-box", "xray", "v2ray", "wireguard", "shadowsocks",
            "password", "vault", "keepass", "bitwarden", "totp", "2fa", "otp", "authenticator",
            "safehouse", "encrypt", "decrypt", "dns", "firewall", "privacy", "tunnel", "tailscale",
            "密码", "保险箱", "加密", "安全", "代理", "节点", "验证器", "令牌", "隐私", "密钥", "防窥",
        ),
    ),
    (
        "code_dev",
        (
            "ssh", "terminal", "termux", "ide", "compiler", "interpreter", "python", "rust",
            "linux", "docker", "json", "debugger", "qodex", "codex", "cli", "shell", "vim",
            "hex", "regex", "sql", "hdc", "adb", "postman", "wireshark", "decompil", "git client",
            "代码", "终端", "编程", "调试", "脚本", "抓包", "命令行", "反编译", "接口调试", "开发者工具",
        ),
    ),
    (
        "video_cinema",
        (
            "video", "mpv", "vlc", "anime", "bilibili", "youtube", "qtube", "qflick", "movie", "cinema",
            "iptv", "emby", "jellyfin", "plex", "danmaku", "stream", "douyin", "tiktok", "vod",
            "m3u8", "anich", "kazumi", "bangumi", "kodi", "player",
            "视频", "播放", "影视", "电影", "番剧", "动漫", "弹幕", "直播", "追剧", "影院", "短剧", "投屏", "电视",
        ),
    ),
    (
        "music_audio",
        (
            "music", "audio", "song", "podcast", "radio", "spotify", "flac", "mp3", "sound",
            "midi", "synth", "guitar", "metronome", "lyric", "subsonic", "navidrome", "netease",
            "音乐", "听歌", "播客", "音频", "电台", "歌词", "无损", "唱片", "声波", "有声书", "节拍", "钢琴", "吉他",
        ),
    ),
    (
        "mail_comm",
        (
            "mail", "email", "imap", "smtp", "qly", "qilo", "whatsapp", "telegram", "matrix",
            "discord", "slack", "irc", "chat", "messenger", "twitter", "qwitter", "quitter", "mastodon",
            "bluesky", "reddit", "forum", "tieba", "weibo", "zhihu", "v2ex", "social", "bbs",
            "邮件", "邮箱", "聊天", "消息", "通讯", "社交", "社区", "论坛", "微聊", "即时通信", "私信", "动态",
        ),
    ),
    (
        "reading_books",
        (
            "book", "novel", "reader", "epub", "comic", "manga", "ehviewer", "tachiyomi", "rss",
            "feed", "news", "wiki", "markdown", "blog", "arxiv", "pdf", "kindle", "legado",
            "阅读", "小说", "书架", "漫画", "轻小说", "资讯", "新闻", "订阅", "电子书", "听书", "百科", "报刊", "文库",
        ),
    ),
    (
        "games_play",
        (
            "game", "emulator", "retro", "nes", "gba", "psp", "nds", "ps2", "minecraft",
            "chess", "sudoku", "tetris", "2048", "puzzle", "rpg", "arcade", "mahjong", "steam",
            "genshin", "starrail", "honkai", "minecraft", "roguelike",
            "游戏", "模拟器", "像素", "棋牌", "数独", "象棋", "围棋", "战绩", "手柄", "街机", "解谜", "抽卡", "小游戏",
        ),
    ),
    (
        "cloud_files",
        (
            "cloud", "nas", "webdav", "sftp", "ftp", "smb", "dropbox", "alist", "openlist",
            "onedrive", "nextcloud", "file", "sync", "backup", "download", "aria2", "torrent",
            "magnet", "transfer", "localsend",
            "网盘", "文件", "云盘", "同步", "传输", "备份", "下载", "磁力", "局域网互传", "存储", "快传",
        ),
    ),
    (
        "browser_web",
        (
            "browser", "chrome", "firefox", "webkit", "bookmark", "adblock",
            "浏览器", "网页", "搜索引擎", "书签", "无痕",
        ),
    ),
    (
        "photo_design",
        (
            "photo", "gallery", "image", "camera", "draw", "paint", "sketch", "pixel", "color",
            "svg", "filter", "crop", "ocr", "exif", "wallpaper", "canvas",
            "相册", "图片", "修图", "相机", "绘画", "画板", "壁纸", "滤镜", "拼图", "设计", "配色", "摄影", "截图",
        ),
    ),
    (
        "smarthome_iot",
        (
            "home assistant", "homeassistant", "iot", "mqtt", "bluetooth", "ble", "remote",
            "smart home", "mihome", "esp32", "arduino", "obd", "drone",
            "智能家居", "遥控", "蓝牙", "物联网", "家居", "车载", "设备控制", "红外", "传感器", "米家",
        ),
    ),
    (
        "finance_life",
        (
            "budget", "finance", "bill", "expense", "money", "stock", "weather", "forecast",
            "map", "transit", "bus", "metro", "train", "flight", "travel", "food", "recipe",
            "health", "fitness", "sleep", "habit", "shop", "coupon", "express", "ledger",
            "记账", "账单", "理财", "天气", "地图", "公交", "地铁", "出行", "旅行", "美食", "菜谱",
            "健康", "运动", "睡眠", "打卡", "习惯", "快递", "购物", "汇率", "纪念日", "倒数日", "生活", "闹钟",
        ),
    ),
    (
        "system_tuning",
        (
            "system", "monitor", "cpu", "gpu", "battery", "device", "benchmark", "shizuku",
            "launcher", "widget", "keyboard", "clipboard", "cleaner", "sensor", "perf",
            "系统", "监控", "性能", "电池", "硬件", "桌面", "小组件", "输入法", "剪贴板", "清理", "工具箱", "极客", "测速",
        ),
    ),
    (
        "notes_productivity",
        (
            "note", "todo", "task", "pomodoro", "focus", "timer", "calendar", "schedule",
            "calc", "calculator", "translate", "dict", "anki", "flashcard", "llm", "chatgpt",
            "笔记", "待办", "清单", "番茄", "专注", "计时", "日历", "日程", "计算器", "翻译", "词典",
            "背单词", "效率", "文档", "思维导图", "白板", "助手", "备忘", "课表",
        ),
    ),
]

_URL_STRIP_RE = re.compile(r"https?://\S+", re.I)
_BOILERPLATE_RE = re.compile(r"来自\s*github[^\n]*", re.I)
_ASCII_ONLY_RE = re.compile(r"^[a-z0-9 _.-]+$")
_KW_PATTERNS: dict[str, re.Pattern[str]] = {}

CATEGORY_DEFAULT_DOMAIN: dict[str, str] = {
    "效率工具": "notes_productivity",
    "影音娱乐": "video_cinema",
    "社交通讯": "mail_comm",
    "阅读资讯": "reading_books",
    "开发调试": "code_dev",
    "系统增强": "system_tuning",
    "生活服务": "finance_life",
    "游戏": "games_play",
}


def _hex_to_rgb(hex_str: str | None) -> tuple[int, int, int] | None:
    if not hex_str:
        return None
    s = hex_str.strip().lstrip("#")
    if len(s) != 6:
        return None
    try:
        return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
    except ValueError:
        return None


def _hsv_rgb(h: float, s: float, v: float) -> tuple[int, int, int]:
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, max(0.0, min(1.0, s)), max(0.0, min(1.0, v)))
    return (int(round(r * 255)), int(round(g * 255)), int(round(b * 255)))


def _hue_dist(h1: float, h2: float) -> float:
    d = abs((h1 % 1.0) - (h2 % 1.0))
    return min(d, 1.0 - d)


def _kw_in_text(kw: str, text: str) -> bool:
    if _ASCII_ONLY_RE.match(kw):
        pat = _KW_PATTERNS.get(kw)
        if pat is None:
            pat = re.compile(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])", re.I)
            _KW_PATTERNS[kw] = pat
        return pat.search(text) is not None
    return kw in text


def classify_app_domain(name: str, subtitle: str, description: str, category: str) -> str:
    """Classify app functional motif from name, subtitle, description, and category."""
    clean_sub = _BOILERPLATE_RE.sub("", _URL_STRIP_RE.sub("", subtitle or ""))
    clean_desc = _BOILERPLATE_RE.sub("", _URL_STRIP_RE.sub("", (description or "")[:700]))
    primary_text = f"{name or ''} {clean_sub}".lower()
    desc_text = clean_desc.lower()

    cat_default = CATEGORY_DEFAULT_DOMAIN.get((category or "").strip(), "notes_productivity")
    scores: dict[str, int] = {cat_default: 3}

    for domain, keywords in DOMAIN_KEYWORDS:
        score = scores.get(domain, 0)
        for kw in keywords:
            if _kw_in_text(kw, primary_text):
                score += 5
            elif _kw_in_text(kw, desc_text):
                score += 2
        scores[domain] = score

    best_domain = max(scores.items(), key=lambda kv: (kv[1], 1 if kv[0] == cat_default else 0))[0]
    return best_domain


def _resolve_local_icon_bytes(icon_url: str | None) -> bytes | None:
    if not icon_url or not icon_url.startswith("/media/"):
        return None
    rel = icon_url.removeprefix("/media/").lstrip("/")
    if not rel or ".." in rel:
        return None
    path = (_config.STORAGE_DIR / rel).resolve()
    try:
        path.relative_to(_config.STORAGE_DIR.resolve())
    except ValueError:
        return None
    if path.is_file() and path.stat().st_size <= 8 * 1024 * 1024:
        return path.read_bytes()
    return None


def extract_app_palette(
    *,
    icon_bytes: bytes | None,
    theme_color: str | None,
    category: str,
    rng: random.Random,
) -> dict[str, tuple[int, int, int]]:
    """Extract a rich, cohesive 4-color studio palette from the app icon or fallback theme."""
    extracted_hsv: list[tuple[float, float, float, float]] = []

    if icon_bytes:
        try:
            img = Image.open(io.BytesIO(icon_bytes)).convert("RGBA").resize((56, 56), Image.Resampling.BILINEAR)
            hue_bins: dict[int, list[float]] = {}  # bin -> [weight, h_cos, h_sin, s_sum, v_sum]
            for r, g, b, a in img.getdata():
                if a < 110:
                    continue
                h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
                if v < 0.12 or (v > 0.92 and s < 0.12) or s < 0.08:
                    continue
                b_idx = int((h * 24.0) % 24)
                w = (0.3 + (s ** 1.35) * 2.5) * (0.85 if 0.22 <= v <= 0.88 else 0.35)
                acc = hue_bins.get(b_idx)
                ang = h * 2.0 * math.pi
                if acc is None:
                    hue_bins[b_idx] = [w, math.cos(ang) * w, math.sin(ang) * w, s * w, v * w]
                else:
                    acc[0] += w
                    acc[1] += math.cos(ang) * w
                    acc[2] += math.sin(ang) * w
                    acc[3] += s * w
                    acc[4] += v * w

            for acc in sorted(hue_bins.values(), key=lambda x: x[0], reverse=True):
                w = acc[0]
                if w <= 0:
                    continue
                mean_h = (math.atan2(acc[2], acc[1]) / (2.0 * math.pi)) % 1.0
                mean_s = acc[3] / w
                mean_v = acc[4] / w
                extracted_hsv.append((w, mean_h, mean_s, mean_v))
        except Exception:
            extracted_hsv = []

    fb_p_hex, fb_s_hex = CATEGORY_FALLBACK_HEX.get(category, ("#1D63ED", "#38BDF8"))
    theme_rgb = _hex_to_rgb(theme_color)

    if extracted_hsv:
        _, h1, s1, v1 = extracted_hsv[0]
        # Look for a genuinely distinct secondary hue from the icon itself
        h2 = None
        s2 = s1
        for _, cand_h, cand_s, _ in extracted_hsv[1:]:
            if _hue_dist(h1, cand_h) >= 0.09 and cand_s >= 0.22:
                h2 = cand_h
                s2 = cand_s
                break
        if h2 is None:
            shift = rng.choice([-1, 1]) * rng.uniform(0.08, 0.15)
            h2 = (h1 + shift) % 1.0
            s2 = max(0.45, min(0.85, s1 * 0.95))
    elif theme_rgb:
        h1, s1, v1 = colorsys.rgb_to_hsv(theme_rgb[0] / 255.0, theme_rgb[1] / 255.0, theme_rgb[2] / 255.0)
        shift = rng.choice([-1, 1]) * rng.uniform(0.075, 0.135)
        h2 = (h1 + shift) % 1.0
        s2 = max(0.5, min(0.85, s1))
    else:
        p_rgb = _hex_to_rgb(fb_p_hex) or (29, 99, 237)
        s_rgb = _hex_to_rgb(fb_s_hex) or (56, 189, 248)
        h1, s1, v1 = colorsys.rgb_to_hsv(p_rgb[0] / 255.0, p_rgb[1] / 255.0, p_rgb[2] / 255.0)
        h2, s2, _ = colorsys.rgb_to_hsv(s_rgb[0] / 255.0, s_rgb[1] / 255.0, s_rgb[2] / 255.0)
        jitter = rng.uniform(-0.045, 0.045)
        h1 = (h1 + jitter) % 1.0
        h2 = (h2 + jitter * 1.3) % 1.0

    # Harmonize into a cohesive Apple/HarmonyOS deep-luminous studio palette
    primary_sat = max(0.52, min(0.86, s1 if extracted_hsv else 0.72))
    secondary_sat = max(0.48, min(0.86, s2))

    # Avoid sickly muddy yellow-brown in dark bases by nudging hue slightly warmer/cooler
    deep_h = h1
    if 0.11 <= deep_h <= 0.19:
        deep_h = 0.08 if deep_h < 0.15 else 0.56

    deep_base = _hsv_rgb(deep_h, max(0.48, min(0.74, primary_sat * 0.85)), rng.uniform(0.15, 0.22))
    mid_base = _hsv_rgb(h1, max(0.55, min(0.82, primary_sat)), rng.uniform(0.36, 0.48))
    primary_glow = _hsv_rgb(h1, max(0.58, min(0.86, primary_sat)), rng.uniform(0.68, 0.84))
    secondary_glow = _hsv_rgb(h2, max(0.52, min(0.85, secondary_sat)), rng.uniform(0.72, 0.90))
    accent_hue = (h2 + rng.choice([-1, 1]) * 0.07) % 1.0
    highlight = _hsv_rgb(accent_hue, max(0.22, min(0.46, secondary_sat * 0.52)), 0.98)

    return {
        "deep_base": deep_base,
        "mid_base": mid_base,
        "primary_glow": primary_glow,
        "secondary_glow": secondary_glow,
        "highlight": highlight,
    }


def _build_aurora_mesh(palette: dict[str, tuple[int, int, int]], rng: random.Random) -> Image.Image:
    """Create a velvety smooth multi-stop aurora studio backdrop."""
    # Start with a subtle vertical + diagonal base gradient at small resolution
    base = Image.new("RGB", (MESH_W, MESH_H), palette["deep_base"])
    px = base.load()
    d_r, d_g, d_b = palette["deep_base"]
    m_r, m_g, m_b = palette["mid_base"]
    diag_dir = rng.choice([-1.0, 1.0])
    if px is not None:
        for y in range(MESH_H):
            ty = y / max(1, MESH_H - 1)
            for x in range(MESH_W):
                tx = x / max(1, MESH_W - 1)
                t = max(0.0, min(1.0, (1.0 - ty) * 0.65 + (tx if diag_dir > 0 else (1.0 - tx)) * 0.35))
                r = int(d_r + (m_r - d_r) * t * 0.85)
                g = int(d_g + (m_g - d_g) * t * 0.85)
                b = int(d_b + (m_b - d_b) * t * 0.85)
                px[x, y] = (r, g, b)

    mesh = base.convert("RGBA")
    blobs = Image.new("RGBA", (MESH_W, MESH_H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(blobs)

    # Rich primary bloom on upper-right (framing the motif)
    p1x = int(MESH_W * rng.uniform(0.58, 0.86))
    p1y = int(MESH_H * rng.uniform(0.14, 0.44))
    r1x = int(MESH_W * rng.uniform(0.32, 0.46))
    r1y = int(MESH_H * rng.uniform(0.45, 0.64))
    draw.ellipse((p1x - r1x, p1y - r1y, p1x + r1x, p1y + r1y), fill=(*palette["primary_glow"], 215))

    # Secondary luminous sweep (contrasting corner)
    p2x = int(MESH_W * rng.uniform(0.10, 0.38))
    p2y = int(MESH_H * rng.uniform(0.05, 0.36))
    r2x = int(MESH_W * rng.uniform(0.28, 0.42))
    r2y = int(MESH_H * rng.uniform(0.38, 0.56))
    draw.ellipse((p2x - r2x, p2y - r2y, p2x + r2x, p2y + r2y), fill=(*palette["secondary_glow"], 185))

    # Warm/luminous highlight core near upper center-right
    p3x = int(MESH_W * rng.uniform(0.64, 0.90))
    p3y = int(MESH_H * rng.uniform(0.06, 0.30))
    r3x = int(MESH_W * rng.uniform(0.14, 0.24))
    r3y = int(MESH_H * rng.uniform(0.22, 0.34))
    draw.ellipse((p3x - r3x, p3y - r3y, p3x + r3x, p3y + r3y), fill=(*palette["highlight"], 140))

    # Subtle deep anchor on bottom-left so app icon + white typography always pop cleanly
    p4x = int(MESH_W * rng.uniform(0.06, 0.28))
    p4y = int(MESH_H * rng.uniform(0.78, 1.02))
    r4x = int(MESH_W * rng.uniform(0.36, 0.50))
    r4y = int(MESH_H * rng.uniform(0.38, 0.52))
    draw.ellipse((p4x - r4x, p4y - r4y, p4x + r4x, p4y + r4y), fill=(*palette["deep_base"], 220))

    blobs = blobs.filter(ImageFilter.GaussianBlur(radius=38))
    mesh = Image.alpha_composite(mesh, blobs)
    return mesh.resize((HERO_WIDTH, HERO_HEIGHT), Image.Resampling.BICUBIC)


def _draw_light_ribbons(
    canvas: Image.Image,
    palette: dict[str, tuple[int, int, int]],
    rng: random.Random,
) -> Image.Image:
    """Add soft architectural refractive ribbons and ambient floating bokeh orbs."""
    layer = Image.new("RGBA", (HERO_WIDTH, HERO_HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)

    # Sweeping translucent diagonal glass ribbon
    x0 = int(HERO_WIDTH * rng.uniform(0.14, 0.38))
    w_band = int(HERO_WIDTH * rng.uniform(0.14, 0.24))
    slant = int(HERO_WIDTH * rng.uniform(0.18, 0.30))
    poly1 = [(x0, -40), (x0 + w_band, -40), (x0 + w_band - slant, HERO_HEIGHT + 40), (x0 - slant, HERO_HEIGHT + 40)]
    draw.polygon(poly1, fill=(*palette["highlight"], 24))

    x1 = x0 + w_band + int(HERO_WIDTH * rng.uniform(0.05, 0.14))
    w2 = int(HERO_WIDTH * rng.uniform(0.06, 0.12))
    poly2 = [(x1, -40), (x1 + w2, -40), (x1 + w2 - slant, HERO_HEIGHT + 40), (x1 - slant, HERO_HEIGHT + 40)]
    draw.polygon(poly2, fill=(*palette["secondary_glow"], 30))

    # Soft ambient bokeh spheres in upper-left/midground for balanced 16:9 depth
    for _ in range(3):
        bx = int(HERO_WIDTH * rng.uniform(0.08, 0.46))
        by = int(HERO_HEIGHT * rng.uniform(0.08, 0.46))
        br = int(rng.uniform(42, 108))
        col = rng.choice([palette["highlight"], palette["secondary_glow"], palette["primary_glow"]])
        draw.ellipse((bx - br, by - br, bx + br, by + br), fill=(*col, rng.randint(24, 46)))

    blurred = layer.filter(ImageFilter.GaussianBlur(radius=24))
    return Image.alpha_composite(canvas, blurred)


def _draw_frosted_panel(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    *,
    radius: int,
    fill: tuple[int, int, int, int],
    border: tuple[int, int, int, int],
    border_width: int = 2,
    shadow_draw: ImageDraw.ImageDraw | None = None,
) -> None:
    if shadow_draw is not None:
        x0, y0, x1, y1 = box
        shadow_draw.rounded_rectangle((x0 + 8, y0 + 18, x1 + 8, y1 + 24), radius=radius, fill=(4, 8, 18, 88))
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=border, width=border_width)
    # Subtle top specular glass glint
    x0, y0, x1, y1 = box
    inset = max(radius, 24)
    if x1 - x0 > inset * 2 + 20:
        draw.line([(x0 + inset, y0 + border_width), (x1 - inset, y0 + border_width)], fill=(255, 255, 255, 110), width=border_width)


def _draw_domain_motif(
    canvas: Image.Image,
    domain: str,
    palette: dict[str, tuple[int, int, int]],
    rng: random.Random,
) -> Image.Image:
    """Render an iconic, text-free liquid-glass functional motif with 2x supersampled anti-aliasing."""
    scale = 2
    sw, sh = HERO_WIDTH * scale, HERO_HEIGHT * scale
    shadow_layer = Image.new("RGBA", (HERO_WIDTH, HERO_HEIGHT), (0, 0, 0, 0))
    glow_layer = Image.new("RGBA", (HERO_WIDTH, HERO_HEIGHT), (0, 0, 0, 0))
    crisp_hi = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow_layer)
    g_draw = ImageDraw.Draw(glow_layer)
    c_raw = ImageDraw.Draw(crisp_hi)

    # Lightweight 2x coordinate wrapper so every drawing call gets razor-sharp Lanczos anti-aliasing
    class _AA2xDraw:
        def _pt(self, p):
            return (p[0] * scale, p[1] * scale)

        def _box(self, b):
            return (b[0] * scale, b[1] * scale, b[2] * scale, b[3] * scale)

        def ellipse(self, xy, fill=None, outline=None, width=1):
            c_raw.ellipse(self._box(xy), fill=fill, outline=outline, width=width * scale)

        def arc(self, xy, start, end, fill=None, width=1):
            c_raw.arc(self._box(xy), start=start, end=end, fill=fill, width=width * scale)

        def rounded_rectangle(self, xy, radius=0, fill=None, outline=None, width=1):
            c_raw.rounded_rectangle(self._box(xy), radius=radius * scale, fill=fill, outline=outline, width=width * scale)

        def polygon(self, xy, fill=None, outline=None, width=1):
            pts = [self._pt(p) for p in xy]
            c_raw.polygon(pts, fill=fill, outline=outline, width=width * scale)

        def line(self, xy, fill=None, width=1, joint=None):
            pts = [self._pt(p) for p in xy]
            c_raw.line(pts, fill=fill, width=width * scale, joint=joint or "curve")

    c_draw = _AA2xDraw()  # type: ignore[assignment]

    hi = palette["highlight"]
    sec = palette["secondary_glow"]
    pri = palette["primary_glow"]
    deep = palette["deep_base"]

    # Focal anchor sits cleanly in upper-right/center-right so lower-left App Header never crowds it
    cx = int(HERO_WIDTH * rng.uniform(0.67, 0.77))
    cy = int(HERO_HEIGHT * rng.uniform(0.36, 0.46))

    # Subtle ambient stage halo behind motif
    g_draw.ellipse((cx - 290, cy - 240, cx + 290, cy + 240), fill=(*hi, 48))

    if domain == "code_dev":
        for gx in range(HERO_WIDTH // 2 - 40, HERO_WIDTH - 30, 36):
            for gy in range(36, HERO_HEIGHT - 140, 36):
                dist = math.hypot(gx - cx, gy - cy)
                if dist < 410:
                    alpha = int(max(8, 34 * (1.0 - dist / 410.0)))
                    c_draw.ellipse((gx - 2, gy - 2, gx + 2, gy + 2), fill=(*hi, alpha))

        _draw_frosted_panel(
            c_draw,
            (cx - 250, cy - 170, cx + 190, cy + 120),
            radius=28,
            fill=(*deep, 78),
            border=(*hi, 82),
            border_width=2,
            shadow_draw=s_draw,
        )
        fx0, fy0, fx1, fy1 = cx - 190, cy - 115, cx + 245, cy + 175
        _draw_frosted_panel(
            c_draw,
            (fx0, fy0, fx1, fy1),
            radius=28,
            fill=(255, 255, 255, 28),
            border=(*hi, 138),
            border_width=2,
            shadow_draw=s_draw,
        )
        for i, col in enumerate((sec, hi, pri)):
            dx = fx0 + 32 + i * 22
            c_draw.ellipse((dx - 6, fy0 + 24, dx + 6, fy0 + 36), fill=(*col, 205))
        line_specs = [
            (0, 145, hi, 160),
            (28, 220, sec, 175),
            (28, 175, (255, 255, 255), 120),
            (56, 255, hi, 145),
            (56, 130, pri, 195),
            (28, 195, (255, 255, 255), 110),
            (0, 110, sec, 155),
        ]
        for idx, (indent, length, col, al) in enumerate(line_specs):
            ly = fy0 + 66 + idx * 29
            c_draw.rounded_rectangle((fx0 + 34 + indent, ly, fx0 + 34 + indent + length, ly + 12), radius=6, fill=(*col, al))
        kx, ky = fx1 - 72, fy1 - 68
        g_draw.ellipse((kx - 60, ky - 60, kx + 60, ky + 60), fill=(*sec, 115))
        c_draw.line([(kx - 14, ky - 22), (kx - 36, ky), (kx - 14, ky + 22)], fill=(*hi, 235), width=6)
        c_draw.line([(kx + 14, ky - 22), (kx + 36, ky), (kx + 14, ky + 22)], fill=(*hi, 235), width=6)
        c_draw.line([(kx + 6, ky - 25), (kx - 6, ky + 25)], fill=(255, 255, 255, 225), width=5)

    elif domain == "video_cinema":
        for rad, al in ((255, 42), (195, 72), (138, 112)):
            c_draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), outline=(*hi, al), width=2)
        _draw_frosted_panel(
            c_draw,
            (cx - 260, cy - 148, cx + 235, cy + 148),
            radius=32,
            fill=(255, 255, 255, 26),
            border=(*hi, 132),
            border_width=2,
            shadow_draw=s_draw,
        )
        for sx in range(cx - 215, cx + 205, 54):
            c_draw.rounded_rectangle((sx, cy - 134, sx + 26, cy - 124), radius=4, fill=(*hi, 92))
            c_draw.rounded_rectangle((sx, cy + 124, sx + 26, cy + 134), radius=4, fill=(*hi, 92))
        g_draw.ellipse((cx - 95, cy - 95, cx + 95, cy + 95), fill=(*sec, 128))
        c_draw.ellipse((cx - 72, cy - 72, cx + 72, cy + 72), fill=(255, 255, 255, 44), outline=(*hi, 195), width=3)
        tri = [(cx - 20, cy - 33), (cx - 20, cy + 33), (cx + 38, cy)]
        c_draw.polygon(tri, fill=(255, 255, 255, 240))
        c_draw.rounded_rectangle((cx - 170, cy + 92, cx + 170, cy + 100), radius=4, fill=(255, 255, 255, 68))
        c_draw.rounded_rectangle((cx - 170, cy + 92, cx + 20, cy + 100), radius=4, fill=(*hi, 220))
        c_draw.ellipse((cx + 12, cy + 86, cx + 30, cy + 104), fill=(255, 255, 255, 245))

    elif domain == "music_audio":
        # Continuous full-bleed acoustic sine waves flowing smoothly across the full 1280px width
        for wave_i in range(4):
            amp = 32 + wave_i * 17
            freq = 0.0078 + wave_i * 0.0017
            phase = rng.uniform(0, 6.28) + wave_i * 0.72
            y_base = cy + (wave_i - 1.5) * 30
            pts = [
                (x, y_base + math.sin(x * freq + phase) * amp * (0.28 + 0.72 * math.exp(-((x - cx) / 560.0) ** 2)))
                for x in range(-10, HERO_WIDTH + 20, 10)
            ]
            col = hi if wave_i % 2 == 0 else sec
            g_draw.line(pts, fill=(*col, 88), width=11 - wave_i * 2)
            c_draw.line(pts, fill=(*col, 165 - wave_i * 24), width=3)

        s_draw.ellipse((cx - 142, cy - 130, cx + 154, cy + 166), fill=(4, 8, 18, 92))
        c_draw.ellipse((cx - 148, cy - 148, cx + 148, cy + 148), fill=(255, 255, 255, 28), outline=(*hi, 155), width=3)
        for rr, al in ((116, 82), (86, 72), (54, 140)):
            c_draw.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(*hi, al), width=2)
        c_draw.ellipse((cx - 34, cy - 34, cx + 34, cy + 34), fill=(*sec, 205), outline=(255, 255, 255, 220), width=3)
        bar_heights = [38, 72, 108, 62, 124, 84, 48]
        for bi, bh in enumerate(bar_heights):
            bx = cx - 260 + bi * 22
            c_draw.rounded_rectangle((bx, cy + 120 - bh, bx + 12, cy + 120), radius=6, fill=(*hi, 155))

    elif domain == "mail_comm":
        c_draw.arc((cx - 310, cy - 220, cx + 310, cy + 220), start=195, end=350, fill=(*hi, 95), width=3)
        c_draw.arc((cx - 245, cy - 180, cx + 245, cy + 180), start=15, end=155, fill=(*sec, 105), width=3)
        _draw_frosted_panel(
            c_draw,
            (cx - 240, cy - 165, cx + 120, cy + 15),
            radius=32,
            fill=(255, 255, 255, 24),
            border=(*hi, 115),
            border_width=2,
            shadow_draw=s_draw,
        )
        c_draw.line([(cx - 215, cy - 135), (cx - 60, cy - 52), (cx + 95, cy - 135)], fill=(*hi, 165), width=4)
        _draw_frosted_panel(
            c_draw,
            (cx - 85, cy - 10, cx + 245, cy + 155),
            radius=36,
            fill=(255, 255, 255, 36),
            border=(*hi, 165),
            border_width=2,
            shadow_draw=s_draw,
        )
        g_draw.ellipse((cx - 56, cy + 28, cx + 10, cy + 94), fill=(*sec, 130))
        c_draw.ellipse((cx - 48, cy + 36, cx + 2, cy + 86), fill=(*sec, 215), outline=(255, 255, 255, 210), width=2)
        c_draw.rounded_rectangle((cx + 22, cy + 44, cx + 195, cy + 58), radius=7, fill=(255, 255, 255, 200))
        c_draw.rounded_rectangle((cx + 22, cy + 72, cx + 152, cy + 84), radius=6, fill=(*hi, 150))
        c_draw.rounded_rectangle((cx + 22, cy + 100, cx + 210, cy + 112), radius=6, fill=(255, 255, 255, 115))

    elif domain == "reading_books":
        _draw_frosted_panel(
            c_draw,
            (cx - 235, cy - 160, cx + 15, cy + 165),
            radius=26,
            fill=(255, 255, 255, 24),
            border=(*hi, 108),
            border_width=2,
            shadow_draw=s_draw,
        )
        _draw_frosted_panel(
            c_draw,
            (cx - 25, cy - 175, cx + 235, cy + 155),
            radius=26,
            fill=(255, 255, 255, 36),
            border=(*hi, 160),
            border_width=2,
            shadow_draw=s_draw,
        )
        g_draw.line([(cx - 12, cy - 175), (cx - 12, cy + 165)], fill=(*hi, 140), width=14)
        c_draw.line([(cx - 12, cy - 165), (cx - 12, cy + 155)], fill=(255, 255, 255, 185), width=3)
        bm = [(cx + 150, cy - 173), (cx + 192, cy - 173), (cx + 192, cy - 72), (cx + 171, cy - 92), (cx + 150, cy - 72)]
        c_draw.polygon(bm, fill=(*sec, 215), outline=(255, 255, 255, 185), width=2)
        for i in range(6):
            ly = cy - 95 + i * 36
            lw = 155 if i % 3 != 2 else 108
            c_draw.rounded_rectangle((cx - 198, ly, cx - 198 + lw, ly + 10), radius=5, fill=(255, 255, 255, 112))
        for i in range(5):
            ly = cy - 35 + i * 34
            lw = 175 if i != 4 else 115
            c_draw.rounded_rectangle((cx + 20, ly, cx + 20 + lw, ly + 11), radius=5, fill=(*hi, 160))

    elif domain == "security_network":
        # Draw orbit rings and outer satellite connectors FIRST so they sit cleanly behind the crystalline shield
        for rad, al in ((245, 48), (185, 82), (125, 115)):
            c_draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), outline=(*hi, al), width=2)
        for ang_deg, dist in ((25, 245), (155, 245), (215, 185), (320, 185)):
            nx = cx + math.cos(math.radians(ang_deg)) * dist
            ny = cy + math.sin(math.radians(ang_deg)) * dist
            sx = cx + math.cos(math.radians(ang_deg)) * 145
            sy = cy + math.sin(math.radians(ang_deg)) * 145
            c_draw.line([(sx, sy), (nx, ny)], fill=(*hi, 90), width=2)
            c_draw.ellipse((nx - 9, ny - 9, nx + 9, ny + 9), fill=(*hi, 230))
        shield_r = 152
        hex_pts = [
            (cx + math.cos(math.radians(60 * k - 90)) * shield_r, cy + math.sin(math.radians(60 * k - 90)) * shield_r)
            for k in range(6)
        ]
        s_draw.polygon([(p[0] + 6, p[1] + 16) for p in hex_pts], fill=(4, 8, 18, 92))
        g_draw.polygon(hex_pts, fill=(*sec, 72))
        c_draw.polygon(hex_pts, fill=(255, 255, 255, 32), outline=(*hi, 185), width=3)
        inner_r = 102
        inner_hex = [
            (cx + math.cos(math.radians(60 * k - 90)) * inner_r, cy + math.sin(math.radians(60 * k - 90)) * inner_r)
            for k in range(6)
        ]
        c_draw.polygon(inner_hex, fill=(*pri, 68), outline=(255, 255, 255, 175), width=2)
        # Clean crystalline padlock core
        c_draw.arc((cx - 26, cy - 52, cx + 26, cy + 4), start=180, end=360, fill=(255, 255, 255, 240), width=7)
        c_draw.line([(cx - 26, cy - 24), (cx - 26, cy - 14)], fill=(255, 255, 255, 240), width=7)
        c_draw.line([(cx + 26, cy - 24), (cx + 26, cy - 14)], fill=(255, 255, 255, 240), width=7)
        c_draw.rounded_rectangle((cx - 38, cy - 18, cx + 38, cy + 42), radius=14, fill=(255, 255, 255, 235))
        c_draw.ellipse((cx - 8, cy + 2, cx + 8, cy + 18), fill=(*deep, 230))
        c_draw.rounded_rectangle((cx - 3, cy + 12, cx + 3, cy + 26), radius=2, fill=(*deep, 230))

    elif domain == "cloud_files":
        for idx, dy in enumerate((-85, -18, 50)):
            w_h = 195 + idx * 24
            h_h = 56
            pts = [(cx, cy + dy - h_h), (cx + w_h, cy + dy), (cx, cy + dy + h_h), (cx - w_h, cy + dy)]
            al = 46 - idx * 8
            c_draw.polygon(pts, fill=(255, 255, 255, al), outline=(*hi, 165 - idx * 25), width=2)
        for ci, off in enumerate((-38, 0)):
            yy = cy - 118 + off
            g_draw.line([(cx - 42, yy + 22), (cx, yy - 16), (cx + 42, yy + 22)], fill=(*sec, 130), width=12)
            c_draw.line([(cx - 42, yy + 22), (cx, yy - 16), (cx + 42, yy + 22)], fill=(255, 255, 255, 225 - ci * 55), width=5)

    elif domain == "browser_web":
        rad = 168
        g_draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(*sec, 62))
        c_draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(255, 255, 255, 24), outline=(*hi, 175), width=3)
        for rx in (110, 56):
            c_draw.ellipse((cx - rx, cy - rad, cx + rx, cy + rad), outline=(*hi, 115), width=2)
        for ry in (-86, 0, 86):
            half_w = int(math.sqrt(max(1, rad * rad - ry * ry)))
            c_draw.line([(cx - half_w, cy + ry), (cx + half_w, cy + ry)], fill=(*hi, 110), width=2)
        needle = [(cx + 82, cy - 82), (cx + 16, cy + 16), (cx - 82, cy + 82), (cx - 16, cy - 16)]
        c_draw.polygon(needle, fill=(255, 255, 255, 205), outline=(*hi, 240), width=2)

    elif domain == "games_play":
        tile_offsets = [(-135, -75, 110), (45, -105, 125), (-45, 35, 135), (145, 15, 96)]
        for ox, oy, sz in tile_offsets:
            tx, ty = cx + ox, cy + oy
            diamond = [(tx, ty - sz * 0.62), (tx + sz, ty), (tx, ty + sz * 0.62), (tx - sz, ty)]
            g_draw.polygon(diamond, fill=(*sec, 62))
            c_draw.polygon(diamond, fill=(255, 255, 255, 30), outline=(*hi, 165), width=2)
        px, py = cx - 45, cy + 35
        c_draw.rounded_rectangle((px - 44, py - 14, px + 44, py + 14), radius=7, fill=(255, 255, 255, 225))
        c_draw.rounded_rectangle((px - 14, py - 44, px + 14, py + 44), radius=7, fill=(255, 255, 255, 225))
        for dx, dy, col in ((95, -24, hi), (122, 2, sec), (95, 28, (255, 255, 255)), (68, 2, pri)):
            c_draw.ellipse((cx + dx - 11, cy + dy - 11, cx + dx + 11, cy + dy + 11), fill=(*col, 230))

    elif domain == "photo_design":
        _draw_frosted_panel(
            c_draw,
            (cx - 220, cy - 155, cx + 90, cy + 120),
            radius=32,
            fill=(*sec, 52),
            border=(*hi, 135),
            border_width=2,
            shadow_draw=s_draw,
        )
        _draw_frosted_panel(
            c_draw,
            (cx - 90, cy - 110, cx + 225, cy + 165),
            radius=32,
            fill=(255, 255, 255, 34),
            border=(*hi, 175),
            border_width=2,
            shadow_draw=s_draw,
        )
        ax, ay = cx + 68, cy + 28
        for rr, al in ((98, 175), (68, 130), (36, 215)):
            c_draw.ellipse((ax - rr, ay - rr, ax + rr, ay + rr), outline=(255, 255, 255, al), width=3)
        for k in range(6):
            a1 = math.radians(k * 60)
            a2 = math.radians(k * 60 + 42)
            c_draw.line(
                [(ax + math.cos(a1) * 38, ay + math.sin(a1) * 38), (ax + math.cos(a2) * 94, ay + math.sin(a2) * 94)],
                fill=(*hi, 175),
                width=3,
            )

    elif domain == "smarthome_iot":
        for rr, al in ((240, 52), (185, 88), (130, 132)):
            c_draw.arc((cx - rr, cy - rr, cx + rr, cy + rr), start=195, end=345, fill=(*hi, al), width=4)
        _draw_frosted_panel(
            c_draw,
            (cx - 145, cy - 85, cx + 145, cy + 165),
            radius=48,
            fill=(255, 255, 255, 32),
            border=(*hi, 165),
            border_width=2,
            shadow_draw=s_draw,
        )
        g_draw.ellipse((cx - 72, cy - 32, cx + 72, cy + 112), fill=(*sec, 125))
        c_draw.ellipse((cx - 56, cy - 16, cx + 56, cy + 96), fill=(255, 255, 255, 38), outline=(255, 255, 255, 215), width=4)
        c_draw.ellipse((cx - 18, cy + 22, cx + 18, cy + 58), fill=(255, 255, 255, 240))

    elif domain == "finance_life":
        _draw_frosted_panel(
            c_draw,
            (cx - 245, cy - 155, cx + 235, cy + 155),
            radius=32,
            fill=(255, 255, 255, 26),
            border=(*hi, 138),
            border_width=2,
            shadow_draw=s_draw,
        )
        g_draw.ellipse((cx + 75, cy - 125, cx + 195, cy - 5), fill=(*sec, 125))
        c_draw.ellipse((cx + 95, cy - 105, cx + 175, cy - 25), fill=(*hi, 195), outline=(255, 255, 255, 225), width=2)
        pts = [
            (cx - 205, cy + 98),
            (cx - 135, cy + 54),
            (cx - 65, cy + 72),
            (cx + 12, cy + 8),
            (cx + 90, cy + 26),
            (cx + 185, cy - 48),
        ]
        g_draw.line(pts, fill=(*hi, 150), width=14)
        c_draw.line(pts, fill=(255, 255, 255, 240), width=5)
        for px_i, py_i in pts[1:]:
            c_draw.ellipse((px_i - 8, py_i - 8, px_i + 8, py_i + 8), fill=(255, 255, 255, 245))
        c_draw.rounded_rectangle((cx - 205, cy - 112, cx - 55, cy - 94), radius=9, fill=(255, 255, 255, 180))
        c_draw.rounded_rectangle((cx - 205, cy - 78, cx - 105, cy - 64), radius=7, fill=(*hi, 130))

    elif domain == "system_tuning":
        for rr, al in ((230, 46), (178, 98), (128, 135)):
            c_draw.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(*hi, al), width=2)
        g_draw.arc((cx - 178, cy - 178, cx + 178, cy + 178), start=135, end=375, fill=(*sec, 150), width=18)
        c_draw.arc((cx - 178, cy - 178, cx + 178, cy + 178), start=135, end=375, fill=(*hi, 230), width=7)
        _draw_frosted_panel(
            c_draw,
            (cx - 76, cy - 76, cx + 76, cy + 76),
            radius=24,
            fill=(255, 255, 255, 36),
            border=(255, 255, 255, 200),
            border_width=3,
            shadow_draw=s_draw,
        )
        for offset in (-42, -14, 14, 42):
            c_draw.rounded_rectangle((cx + offset - 4, cy - 104, cx + offset + 4, cy - 76), radius=3, fill=(*hi, 190))
            c_draw.rounded_rectangle((cx + offset - 4, cy + 76, cx + offset + 4, cy + 104), radius=3, fill=(*hi, 190))
            c_draw.rounded_rectangle((cx - 104, cy + offset - 4, cx - 76, cy + offset + 4), radius=3, fill=(*hi, 190))
            c_draw.rounded_rectangle((cx + 76, cy + offset - 4, cx + 104, cy + offset + 4), radius=3, fill=(*hi, 190))
        c_draw.rounded_rectangle((cx - 34, cy - 34, cx + 34, cy + 34), radius=12, fill=(*sec, 195))

    else:
        _draw_frosted_panel(
            c_draw,
            (cx - 245, cy - 165, cx + 145, cy + 115),
            radius=28,
            fill=(255, 255, 255, 22),
            border=(*hi, 102),
            border_width=2,
            shadow_draw=s_draw,
        )
        _draw_frosted_panel(
            c_draw,
            (cx - 165, cy - 105, cx + 245, cy + 170),
            radius=30,
            fill=(255, 255, 255, 36),
            border=(*hi, 162),
            border_width=2,
            shadow_draw=s_draw,
        )
        for idx in range(4):
            ry = cy - 52 + idx * 50
            is_done = idx < 2
            c_draw.ellipse(
                (cx - 122, ry, cx - 94, ry + 28),
                fill=(*sec, 220) if is_done else (255, 255, 255, 48),
                outline=(255, 255, 255, 195),
                width=2,
            )
            if is_done:
                c_draw.line([(cx - 114, ry + 14), (cx - 108, ry + 20), (cx - 100, ry + 8)], fill=(255, 255, 255, 245), width=3)
            bar_w = 240 if idx % 2 == 0 else 185
            c_draw.rounded_rectangle((cx - 76, ry + 7, cx - 76 + bar_w, ry + 21), radius=7, fill=(255, 255, 255, 180 if is_done else 120))

    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=20))
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=28))
    crisp_layer = crisp_hi.resize((HERO_WIDTH, HERO_HEIGHT), Image.Resampling.LANCZOS)
    out = Image.alpha_composite(canvas, shadow_layer)
    out = Image.alpha_composite(out, glow_layer)
    out = Image.alpha_composite(out, crisp_layer)
    return out


def _apply_readability_scrim_and_grain(
    canvas: Image.Image,
    palette: dict[str, tuple[int, int, int]],
    rng: random.Random,
) -> Image.Image:
    """Add soft bottom-left contrast anchor + ultra-fine anti-banding film grain."""
    scrim_strip = Image.new("RGBA", (1, HERO_HEIGHT), (0, 0, 0, 0))
    d_r, d_g, d_b = palette["deep_base"]
    sp = scrim_strip.load()
    if sp is not None:
        for y in range(HERO_HEIGHT):
            t = y / max(1, HERO_HEIGHT - 1)
            if t < 0.48:
                alpha = 0
            else:
                norm = (t - 0.48) / 0.52
                alpha = int((norm ** 1.65) * 145)
            sp[0, y] = (d_r, d_g, d_b, alpha)
    scrim = scrim_strip.resize((HERO_WIDTH, HERO_HEIGHT), Image.Resampling.BILINEAR)
    composed = Image.alpha_composite(canvas, scrim).convert("RGB")

    # Ultra-fine +/-2 grain tile to eliminate 8-bit gradient banding while staying silky smooth
    tile_sz = 128
    noise_vals = bytes(rng.randint(126, 130) for _ in range(tile_sz * tile_sz))
    tile = Image.frombytes("L", (tile_sz, tile_sz), noise_vals)
    noise_rgb = Image.new("RGB", (HERO_WIDTH, HERO_HEIGHT))
    tile_rgb = Image.merge("RGB", (tile, tile, tile))
    for y in range(0, HERO_HEIGHT, tile_sz):
        for x in range(0, HERO_WIDTH, tile_sz):
            noise_rgb.paste(tile_rgb, (x, y))

    return ImageChops.add(composed, noise_rgb, scale=1.0, offset=-128)


def render_app_hero_cover_bytes(
    *,
    app_id: int,
    slug: str,
    name: str,
    subtitle: str,
    description: str,
    category: str,
    theme_color: str | None = None,
    icon_bytes: bytes | None = None,
) -> tuple[bytes, str, str]:
    """Generate a bespoke 1280x720 JPEG hero cover and return (jpeg_bytes, domain, resolved_theme_hex)."""
    seed_digest = hashlib.sha256(f"qmart-hero-v1:{app_id}:{slug}:{name}".encode("utf-8")).digest()
    rng = random.Random(int.from_bytes(seed_digest[:8], "big"))

    resolved_theme = theme_color
    if icon_bytes and (not resolved_theme or resolved_theme.upper() == "#0A59F7"):
        resolved_theme = extract_theme_color(icon_bytes, fallback=resolved_theme or "#0A59F7")

    domain = classify_app_domain(name, subtitle, description, category)
    palette = extract_app_palette(
        icon_bytes=icon_bytes,
        theme_color=resolved_theme,
        category=category,
        rng=rng,
    )

    if not resolved_theme:
        pr, pg, pb = palette["mid_base"]
        resolved_theme = f"#{pr:02X}{pg:02X}{pb:02X}"

    canvas = _build_aurora_mesh(palette, rng)
    canvas = _draw_light_ribbons(canvas, palette, rng)
    canvas = _draw_domain_motif(canvas, domain, palette, rng)
    final_rgb = _apply_readability_scrim_and_grain(canvas, palette, rng)

    buf = io.BytesIO()
    final_rgb.save(buf, format="JPEG", quality=90, optimize=True, progressive=True)
    return buf.getvalue(), domain, resolved_theme


def save_hero_cover_bytes(app_id: int, raw: bytes, ext: str = ".jpg") -> str:
    """Persist hero cover image bytes under STORAGE_DIR/apps/{app_id}/hero/ and return /media URL."""
    clean_ext = ext if ext.startswith(".") else f".{ext}"
    rel_path = Path("apps") / str(app_id) / "hero" / f"{uuid.uuid4().hex}{clean_ext}"
    abs_path = _config.STORAGE_DIR / rel_path
    abs_path.parent.mkdir(parents=True, exist_ok=True)
    abs_path.write_bytes(raw)
    return f"/media/{rel_path.as_posix()}"


def remove_stored_media_file(
    media_url: str | None,
    expected_app_id: int | None = None,
) -> None:
    """Safely unlink an old stored /media/ file inside STORAGE_DIR (only under apps/{id}/hero/).

    Security invariant (A2-03): When `expected_app_id` is supplied, the resolved
    filesystem path MUST sit strictly inside `STORAGE_DIR/apps/<expected_app_id>/hero/`.
    This prevents cross-app file deletion even if a stale or spoofed `/media/apps/...`
    URL were ever persisted on a different AppListing.
    """
    if not media_url or not media_url.startswith("/media/apps/") or "/hero/" not in media_url:
        return
    rel = media_url.removeprefix("/media/").lstrip("/")
    if not rel or ".." in rel:
        return
    storage_root = _config.STORAGE_DIR.resolve()
    target = (storage_root / rel).resolve()
    try:
        target.relative_to(storage_root)
    except ValueError:
        return
    if expected_app_id is not None:
        expected_dir = (storage_root / "apps" / str(int(expected_app_id)) / "hero").resolve()
        try:
            rel_to_hero = target.relative_to(expected_dir)
        except ValueError:
            return
        if not rel_to_hero.parts:
            return
    if target.is_file():
        target.unlink(missing_ok=True)


def ensure_app_hero_cover(
    app: "AppListing",
    *,
    force: bool = False,
    icon_bytes: bytes | None = None,
) -> bool:
    """Ensure an AppListing has a hero_cover_url; never overwrites custom covers unless force=True.

    Returns True if a new generated cover was created and assigned to `app`.
    """
    if not force:
        if app.hero_cover_source in {"custom", "ai"} and app.hero_cover_url:
            return False
        if app.hero_cover_url and app.hero_cover_source == "generated":
            # Verify the file actually exists on disk inside STORAGE_DIR
            rel = app.hero_cover_url.removeprefix("/media/").lstrip("/")
            if app.hero_cover_url.startswith("/media/") and ".." not in rel:
                storage_root = _config.STORAGE_DIR.resolve()
                candidate = (storage_root / rel).resolve()
                try:
                    candidate.relative_to(storage_root)
                    if candidate.is_file():
                        return False
                except ValueError:
                    pass

    raw_icon = icon_bytes if icon_bytes is not None else _resolve_local_icon_bytes(app.icon_url)
    jpeg_bytes, _domain, resolved_theme = render_app_hero_cover_bytes(
        app_id=app.id or 0,
        slug=app.slug or "app",
        name=app.name or "",
        subtitle=app.subtitle or "",
        description=app.description or "",
        category=app.category or "效率工具",
        theme_color=app.theme_color,
        icon_bytes=raw_icon,
    )
    old_url = app.hero_cover_url
    app.hero_cover_url = save_hero_cover_bytes(app.id, jpeg_bytes, ".jpg")
    app.hero_cover_source = "generated"
    if resolved_theme and (not app.theme_color or app.theme_color.upper() == "#0A59F7"):
        app.theme_color = resolved_theme
    if old_url and old_url != app.hero_cover_url:
        remove_stored_media_file(old_url, expected_app_id=app.id)
    return True

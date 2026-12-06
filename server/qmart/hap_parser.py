"""Bounded HarmonyOS HAP / APP / ZIP package inspector.

Modeled on thx853068675-dev/QSStore (MIT) `package_archive.py` and `collector.py`:
- Safe ZIP bounds (no traversal, no encrypted members, zip-bomb ratio guard <= 200x)
- Authoritative metadata from `pack.info` with fallback to `module.json`
- RestoolV2 and Restool 6 `resources.index` string/icon resolution
- Launcher icon extraction including HarmonyOS `layered-image` compositing
- Device form-factor mapping & HarmonyOS permission extraction with Chinese labels
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import struct
import tempfile
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None  # type: ignore[assignment]

MAX_ARCHIVE_TOTAL_BYTES = 2 * 1024 * 1024 * 1024  # 2 GiB
MAX_NESTED_PACKAGES = 32
MAX_COMPRESSION_RATIO = 200
MAX_MANIFEST_BYTES = 2 * 1024 * 1024
MAX_RESOURCE_INDEX_BYTES = 4 * 1024 * 1024
MAX_ICON_BYTES = 4 * 1024 * 1024

BUNDLE_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+$")

PERMISSION_LABELS: dict[str, str] = {
    "ohos.permission.INTERNET": "访问互联网",
    "ohos.permission.GET_NETWORK_INFO": "获取网络状态",
    "ohos.permission.GET_WIFI_INFO": "获取 Wi-Fi 信息",
    "ohos.permission.KEEP_BACKGROUND_RUNNING": "后台长时运行",
    "ohos.permission.PUBLISH_AGENT_REMINDER": "发送代理提醒/通知",
    "ohos.permission.CAMERA": "使用相机",
    "ohos.permission.MICROPHONE": "使用麦克风",
    "ohos.permission.READ_MEDIA": "读取媒体文件",
    "ohos.permission.WRITE_MEDIA": "写入媒体文件",
    "ohos.permission.READ_IMAGEVIDEO": "读取图片与视频",
    "ohos.permission.WRITE_IMAGEVIDEO": "保存图片与视频",
    "ohos.permission.APPROXIMATELY_LOCATION": "获取大致位置",
    "ohos.permission.LOCATION": "获取精确位置",
    "ohos.permission.READ_PASTEBOARD": "读取剪贴板",
    "ohos.permission.ACCESS_BIOMETRIC": "使用生物识别认证",
    "ohos.permission.VIBRATE": "控制设备振动",
    "ohos.permission.ACCESS_BLUETOOTH": "访问蓝牙设备",
    "ohos.permission.DISTRIBUTED_DATASYNC": "多设备协同同步",
    "ohos.permission.FILE_ACCESS_PERSIST": "持久化访问已授权文件",
    "ohos.permission.CUSTOM_SCREEN_CAPTURE": "自定义截屏",
    "ohos.permission.PRIVACY_WINDOW": "防截屏隐私窗口",
    "ohos.permission.GET_BUNDLE_INFO": "读取应用信息",
    "ohos.permission.RUNNING_LOCK": "保持屏幕/系统唤醒",
}

DEVICE_MAP: dict[str, str] = {
    "phone": "phone",
    "default": "phone",
    "tablet": "tablet",
    "2in1": "pc_2in1",
    "pc": "pc_2in1",
}


class PackageParseError(ValueError):
    """Raised when an uploaded or downloaded HAP/APP/ZIP package is invalid or unsafe."""


@dataclass
class ParsedPackage:
    bundle_name: str
    display_name: str
    version_name: str
    version_code: int
    min_api_version: int | None
    device_types: list[str]
    permissions: list[str]
    package_kind: str  # hap | app | zip
    file_size: int
    sha256: str
    is_signed: bool = False
    icon_bytes: bytes | None = None
    icon_mime: str | None = None
    module_name: str = ""
    warnings: list[str] = field(default_factory=list)


def describe_permission(name: str) -> str:
    if name in PERMISSION_LABELS:
        return PERMISSION_LABELS[name]
    short = name.rsplit(".", 1)[-1].replace("_", " ").title()
    return short


def _safe_zip_member(item: zipfile.ZipInfo) -> None:
    name = item.filename
    if (
        not name
        or len(name) > 1024
        or name.startswith("/")
        or any(ch in name for ch in ("\\", "\0", ":"))
        or any(part in ("", ".", "..") for part in name.split("/"))
    ):
        raise PackageParseError(f"压缩包包含不安全路径: {name}")
    if item.flag_bits & 1:
        raise PackageParseError("不支持加密的压缩包或安装包")
    if item.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
        raise PackageParseError("安装包使用了不受支持的压缩算法")
    if item.compress_size > 0 and item.file_size // item.compress_size > MAX_COMPRESSION_RATIO:
        raise PackageParseError("安装包压缩比异常，已拒绝解析")


def _sha256_file(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    total = 0
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
            total += len(chunk)
    return digest.hexdigest(), total


def _resource_string(data: bytes, resource_id: int, max_len: int = 120) -> str:
    """Resolve an app label or resource path from HarmonyOS RestoolV2 / Restool 6 index."""
    def u32(pos: int) -> int:
        if pos < 0 or pos + 4 > len(data):
            raise ValueError("offset")
        return struct.unpack_from("<I", data, pos)[0]

    try:
        if len(data) > MAX_RESOURCE_INDEX_BYTES or len(data) < 140:
            return ""
        if u32(128) != len(data):
            return ""
        key_count = u32(132)
        if key_count > 256:
            return ""

        if data.startswith(b"Restool 6."):
            pos = 136
            sections: list[int] = []
            for _ in range(key_count):
                if data[pos : pos + 4] != b"KEYS":
                    return ""
                sections.append(u32(pos + 4))
                cfg_count = u32(pos + 8)
                if cfg_count > 64:
                    return ""
                pos += 12 + cfg_count * 8
                if pos > len(data):
                    return ""
            for sec in sections:
                if data[sec : sec + 4] != b"IDSS":
                    continue
                count = u32(sec + 4)
                if count > 10000 or sec + 8 + count * 8 > len(data):
                    continue
                for n in range(count):
                    rid = u32(sec + 8 + n * 8)
                    if rid != resource_id:
                        continue
                    offset = u32(sec + 12 + n * 8)
                    if u32(offset + 8) != rid or offset + 14 > len(data):
                        return ""
                    size = struct.unpack_from("<H", data, offset + 12)[0]
                    if size == 0 or size > 512 or offset + 14 + size > len(data):
                        return ""
                    return data[offset + 14 : offset + 14 + size].rstrip(b"\0").decode("utf-8")[:max_len]
            return ""

        if not data.startswith(b"RestoolV2"):
            return ""
        pos = 140
        for _ in range(key_count):
            if data[pos : pos + 4] != b"KEYS":
                return ""
            count = u32(pos + 8)
            pos += 12 + count * 8
            if pos > len(data):
                return ""
        if data[pos : pos + 4] != b"IDSS":
            return ""
        type_count = u32(pos + 8)
        if type_count > 256:
            return ""
        pos += 16
        for _ in range(type_count):
            entry_count = u32(pos + 8)
            pos += 12
            for _ in range(entry_count):
                rid, offset, name_len = struct.unpack_from("<III", data, pos)
                pos += 12 + name_len
                if pos > len(data):
                    return ""
                if rid != resource_id:
                    continue
                if u32(offset) != rid:
                    return ""
                value_count = u32(offset + 8)
                fallback = ""
                for i in range(min(value_count, 64)):
                    cfg_id = u32(offset + 12 + i * 8)
                    val_at = u32(offset + 16 + i * 8)
                    size = struct.unpack_from("<H", data, val_at)[0]
                    if size > 512 or val_at + 2 + size > len(data):
                        continue
                    val = data[val_at + 2 : val_at + 2 + size].decode("utf-8")
                    if val and cfg_id == 0:
                        return val[:max_len]
                    if val and not fallback:
                        fallback = val[:max_len]
                return fallback
    except (ValueError, UnicodeError, struct.error):
        return ""
    return ""


def _resolve_icon_member(archive: zipfile.ZipFile, reference: str, index_bytes: bytes) -> str:
    value = reference.strip()
    if value.startswith("$media:"):
        value = value[7:]
    if value.isdecimal() and index_bytes:
        value = _resource_string(index_bytes, int(value), 512)
    if value.startswith("entry/resources/"):
        value = value[len("entry/") :]
    names = archive.namelist()
    if value.startswith("resources/"):
        # If Restool returned a dark-mode path (resources/dark/media/...), prefer base (light) sibling if present
        if "/dark/media/" in value:
            base_sibling = value.replace("/dark/media/", "/base/media/", 1)
            if base_sibling in names:
                return base_sibling
        return value if "/media/" in value and value in names else ""
    if not value or "/" in value or "\\" in value or value.startswith("."):
        return ""
    base = value.rsplit(".", 1)[0]
    matches = [
        name
        for name in names
        if name.startswith("resources/")
        and "/media/" in name
        and (
            name.rsplit("/", 1)[-1] == value
            or name.rsplit("/", 1)[-1].rsplit(".", 1)[0].split("@", 1)[0] == base
        )
    ]
    if not matches:
        return ""
    # Strictly prefer resources/base/media/ (Light/Default) over dark/ or qualifier directories
    return min(
        matches,
        key=lambda n: (
            0 if n.startswith("resources/base/media/") else (2 if "/dark/" in n else 1),
            n,
        ),
    )


def _parse_hex_rgba(raw: str) -> tuple[int, int, int, int] | None:
    s = raw.strip().lstrip("#")
    if len(s) == 6 and all(c in "0123456789abcdefABCDEF" for c in s):
        return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)
    if len(s) == 8 and all(c in "0123456789abcdefABCDEF" for c in s):
        # HarmonyOS color JSON uses #AARRGGBB
        return (int(s[2:4], 16), int(s[4:6], 16), int(s[6:8], 16), int(s[0:2], 16))
    return None


def _resolve_color_resource(reference: str, index_bytes: bytes) -> tuple[int, int, int, int] | None:
    val = reference.strip()
    if val.startswith("#"):
        return _parse_hex_rgba(val)
    if val.startswith("$color:"):
        val = val[7:]
    if val.isdecimal() and index_bytes:
        resolved = _resource_string(index_bytes, int(val), 64)
        if resolved:
            return _parse_hex_rgba(resolved)
    return None


def _read_image_member(archive: zipfile.ZipFile, member_name: str) -> tuple[str, bytes] | None:
    if not member_name:
        return None
    low = member_name.lower()
    if not low.endswith((".png", ".jpg", ".jpeg", ".webp")):
        return None
    info = archive.getinfo(member_name)
    _safe_zip_member(info)
    if info.file_size < 32 or info.file_size > MAX_ICON_BYTES:
        return None
    raw = archive.read(info)
    mime = "image/png" if low.endswith(".png") else "image/webp" if low.endswith(".webp") else "image/jpeg"
    return mime, raw


def _icon_light_visibility(raw: bytes) -> tuple[float, float, float]:
    """Return (non_white_on_light_ratio, opaque_ratio, white_fg_ratio) in [0.0, 1.0]."""
    if Image is None:
        return (0.5, 1.0, 0.0)
    try:
        img = Image.open(io.BytesIO(raw)).convert("RGBA").resize((64, 64), Image.Resampling.BILINEAR)
        pixels = list(img.getdata())
        total = len(pixels) or 1
        non_white_on_light = 0
        opaque = 0
        white_fg = 0
        for r, g, b, a in pixels:
            if a >= 24:
                opaque += 1
                if r >= 220 and g >= 220 and b >= 220:
                    white_fg += 1
            af = a / 255.0
            cr = r * af + 255.0 * (1.0 - af)
            cg = g * af + 255.0 * (1.0 - af)
            cb = b * af + 255.0 * (1.0 - af)
            if cr < 236 or cg < 236 or cb < 236:
                non_white_on_light += 1
        return (non_white_on_light / total, opaque / total, white_fg / total)
    except Exception:
        return (0.0, 0.0, 0.0)


def _compose_white_fg_backdrop(raw: bytes) -> bytes | None:
    """When an icon is purely a white/bright glyph on transparent, place it over a clean dark-slate backdrop."""
    if Image is None:
        return None
    try:
        fg = Image.open(io.BytesIO(raw)).convert("RGBA")
        size = max(192, min(512, max(fg.width, fg.height)))
        if fg.size != (size, size):
            fg = fg.resize((size, size), Image.Resampling.LANCZOS)
        # Subtle vertical slate-blue HarmonyOS backdrop so white glyph pops clearly in BOTH Light and Dark Mode
        bg = Image.new("RGBA", (size, size), (24, 34, 56, 255))
        px = bg.load()
        if px is not None:
            for y in range(size):
                t = y / max(1, size - 1)
                r = int(28 + (15 - 28) * t)
                g = int(45 + (23 - 45) * t)
                b = int(78 + (42 - 78) * t)
                for x in range(size):
                    px[x, y] = (r, g, b, 255)
        composed = Image.alpha_composite(bg, fg).convert("RGB")
        buf = io.BytesIO()
        composed.save(buf, format="PNG", optimize=True)
        return buf.getvalue()
    except Exception:
        return None


def extract_theme_color(icon_bytes: bytes | None, fallback: str = "#0A59F7") -> str:
    """Extract a rich, balanced dominant theme hex color from an app icon."""
    if not icon_bytes or Image is None:
        return fallback
    try:
        import colorsys

        img = Image.open(io.BytesIO(icon_bytes)).convert("RGBA").resize((48, 48), Image.Resampling.BILINEAR)
        buckets: dict[tuple[int, int, int], float] = {}
        for r, g, b, a in img.getdata():
            if a < 120:
                continue
            h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
            # Skip near-white and near-black pixels when picking brand color
            if v < 0.14 or (v > 0.90 and s < 0.14):
                continue
            key = (r // 16 * 16 + 8, g // 16 * 16 + 8, b // 16 * 16 + 8)
            weight = 0.35 + (s ** 1.3) * 2.4 + (0.6 if 0.25 <= v <= 0.85 else 0.15)
            buckets[key] = buckets.get(key, 0.0) + weight
        if not buckets:
            return fallback
        best_r, best_g, best_b = max(buckets.items(), key=lambda kv: kv[1])[0]
        # Clamp extreme brightness so white hero text stays readable over theme scrim
        h, s, v = colorsys.rgb_to_hsv(best_r / 255.0, best_g / 255.0, best_b / 255.0)
        v = max(0.22, min(0.72, v))
        s = max(0.28, min(0.88, s))
        nr, ng, nb = colorsys.hsv_to_rgb(h, s, v)
        return f"#{int(nr * 255):02X}{int(ng * 255):02X}{int(nb * 255):02X}"
    except Exception:
        return fallback


def _compose_layered_json(
    archive: zipfile.ZipFile,
    member: str,
    index_bytes: bytes,
) -> tuple[str, bytes] | None:
    info = archive.getinfo(member)
    _safe_zip_member(info)
    if info.file_size > 16 * 1024:
        return None
    try:
        layers = json.loads(archive.read(info)).get("layered-image") or {}
    except Exception:
        return None
    bg_ref = str(layers.get("background") or "")
    fg_ref = str(layers.get("foreground") or "")
    bg_member = _resolve_icon_member(archive, bg_ref, index_bytes)
    fg_member = _resolve_icon_member(archive, fg_ref, index_bytes)
    bg = _read_image_member(archive, bg_member) if bg_member else None
    fg = _read_image_member(archive, fg_member) if fg_member else None
    bg_color = _resolve_color_resource(bg_ref, index_bytes) if bg is None else None

    if Image is not None:
        if bg and fg:
            try:
                bg_img = Image.open(io.BytesIO(bg[1])).convert("RGBA")
                fg_img = Image.open(io.BytesIO(fg[1])).convert("RGBA")
                target_size = (
                    min(512, max(bg_img.width, fg_img.width)),
                    min(512, max(bg_img.height, fg_img.height)),
                )
                if bg_img.size != target_size:
                    bg_img = bg_img.resize(target_size, Image.Resampling.LANCZOS)
                if fg_img.size != target_size:
                    fg_img = fg_img.resize(target_size, Image.Resampling.LANCZOS)
                composed = Image.alpha_composite(bg_img, fg_img)
                buf = io.BytesIO()
                composed.save(buf, format="PNG", optimize=True)
                return "image/png", buf.getvalue()
            except Exception:
                return fg
        if bg_color and fg:
            try:
                fg_img = Image.open(io.BytesIO(fg[1])).convert("RGBA")
                target_size = (min(512, fg_img.width), min(512, fg_img.height))
                if fg_img.size != target_size:
                    fg_img = fg_img.resize(target_size, Image.Resampling.LANCZOS)
                bg_img = Image.new("RGBA", target_size, bg_color)
                composed = Image.alpha_composite(bg_img, fg_img)
                buf = io.BytesIO()
                composed.save(buf, format="PNG", optimize=True)
                return "image/png", buf.getvalue()
            except Exception:
                return fg
    if fg:
        return fg
    if bg:
        return bg
    return None


def _extract_hap_icon(archive: zipfile.ZipFile, manifest: dict[str, Any], index_bytes: bytes) -> tuple[str, bytes] | None:
    app = manifest.get("app") or {}
    module_info = manifest.get("module") or {}
    abilities = [a for a in module_info.get("abilities") or [] if isinstance(a, dict)]
    main_name = str(module_info.get("mainElement") or "")

    def launcher_rank(ability: dict[str, Any]) -> tuple[int, int]:
        skills = ability.get("skills") or []
        is_home = any(
            "entity.system.home" in (s.get("entities") or [])
            or "action.system.home" in (s.get("actions") or [])
            for s in skills
            if isinstance(s, dict)
        )
        return (0 if is_home else 1, 0 if ability.get("name") == main_name else 1)

    extracted_candidates: list[tuple[str, bytes]] = []
    seen_members: set[str] = set()

    # 1. Manifest-declared candidates (EntryAbility launcher icon + AppScope icon)
    for source in sorted(abilities, key=launcher_rank) + [app]:
        ref = source.get("icon") or ""
        if isinstance(ref, dict):
            ref = ref.get("name") or ""
        if not isinstance(ref, str):
            continue
        icon_id = source.get("iconId")
        resolved = _resolve_icon_member(archive, str(icon_id), index_bytes) if type(icon_id) is int else ""
        member = resolved or _resolve_icon_member(archive, ref, index_bytes)
        if not member or member in seen_members:
            continue
        seen_members.add(member)
        pair = _compose_layered_json(archive, member, index_bytes) if member.lower().endswith(".json") else _read_image_member(archive, member)
        if pair:
            extracted_candidates.append(pair)

    # 2. Common fallback media icons inside HAP (handles apps with broken clear-layer default icons like Petrel/EhViewer)
    names = archive.namelist()
    if "resources/base/media/background.png" in names and "resources/base/media/foreground.png" in names and Image is not None:
        bg = _read_image_member(archive, "resources/base/media/background.png")
        fg = _read_image_member(archive, "resources/base/media/foreground.png")
        if bg and fg:
            try:
                bg_img = Image.open(io.BytesIO(bg[1])).convert("RGBA")
                fg_img = Image.open(io.BytesIO(fg[1])).convert("RGBA")
                sz = (min(512, max(bg_img.width, fg_img.width)), min(512, max(bg_img.height, fg_img.height)))
                composed = Image.alpha_composite(
                    bg_img.resize(sz, Image.Resampling.LANCZOS),
                    fg_img.resize(sz, Image.Resampling.LANCZOS),
                )
                buf = io.BytesIO()
                composed.save(buf, format="PNG", optimize=True)
                extracted_candidates.append(("image/png", buf.getvalue()))
            except Exception:
                pass

    for fallback_stem in ("iconprev_default", "app_icon", "appIcon", "AppIcon", "icon", "startIcon", "start_window_icon", "logo"):
        m = _resolve_icon_member(archive, fallback_stem, index_bytes)
        if m and m not in seen_members and not m.lower().endswith(".json"):
            seen_members.add(m)
            pair = _read_image_member(archive, m)
            if pair:
                extracted_candidates.append(pair)

    if not extracted_candidates:
        return None

    # 3. Prefer the first candidate clearly visible on Light Mode (not blank/empty/pure-white-on-transparent)
    best_fallback: tuple[float, tuple[str, bytes]] | None = None
    for pair in extracted_candidates:
        non_white, opaque, white_fg = _icon_light_visibility(pair[1])
        # Good full-color / light-visible icon
        if non_white >= 0.08 and opaque >= 0.06:
            return pair
        score = non_white * 2.0 + opaque + white_fg * 0.5
        if best_fallback is None or score > best_fallback[0]:
            best_fallback = (score, pair)

    # 4. If all candidates were white-glyph-on-transparent (invisible on white Light Mode),
    #    composite onto a clean dark-slate backdrop so it never looks blank!
    chosen = best_fallback[1] if best_fallback else extracted_candidates[0]
    non_white, opaque, white_fg = _icon_light_visibility(chosen[1])
    if non_white < 0.08 and opaque >= 0.02 and white_fg >= 0.015:
        fixed = _compose_white_fg_backdrop(chosen[1])
        if fixed:
            return "image/png", fixed
    return chosen


def _detect_signed_hap(path: Path, filename_hint: str) -> bool:
    low = filename_hint.lower()
    if "unsigned" in low:
        return False
    # HarmonyOS HAP v2 signing block magic: "HAP Sig Block 42" near EOCD
    try:
        size = path.stat().st_size
        with path.open("rb") as fh:
            fh.seek(max(0, size - 65536))
            tail = fh.read()
        if b"HAP Sig Block" in tail:
            return True
    except OSError:
        pass
    return False


def _inspect_single_hap(path: Path, *, filename_hint: str, outer_sha256: str, outer_size: int, kind: str) -> ParsedPackage:
    try:
        archive = zipfile.ZipFile(path)
    except zipfile.BadZipFile as exc:
        raise PackageParseError("上传的文件不是有效的 HAP/ZIP 安装包") from exc

    with archive:
        names = set(archive.namelist())
        if "module.json" not in names:
            raise PackageParseError("HAP 安装包缺少必需的 module.json")

        for req_name in ("module.json", "pack.info"):
            if req_name in names:
                info = archive.getinfo(req_name)
                _safe_zip_member(info)
                if info.file_size > MAX_MANIFEST_BYTES:
                    raise PackageParseError(f"{req_name} 体积超过安全上限")

        manifest = json.loads(archive.read("module.json"))
        app_sec = manifest.get("app") or {}
        mod_sec = manifest.get("module") or {}

        bundle_name = str(app_sec.get("bundleName") or "").strip()
        version_code = int(app_sec.get("versionCode") or 0)
        version_name = str(app_sec.get("versionName") or "").strip()
        min_api_raw = app_sec.get("minAPIVersion")
        min_api_version = int(min_api_raw) if min_api_raw is not None else None
        module_name = str(mod_sec.get("name") or "").strip()

        # Authoritative override from pack.info if present
        if "pack.info" in names:
            try:
                pack = json.loads(archive.read("pack.info"))
                summary_app = (pack.get("summary") or {}).get("app") or {}
                bundle_name = str(summary_app.get("bundleName") or bundle_name).strip()
                ver = summary_app.get("version") or {}
                if isinstance(ver, dict):
                    version_code = int(ver.get("code") or version_code)
                    version_name = str(ver.get("name") or version_name).strip()
            except Exception:
                pass

        if not BUNDLE_NAME_RE.fullmatch(bundle_name):
            raise PackageParseError(f"安装包中的 bundleName 无效: {bundle_name or '(空)'}")
        if version_code <= 0:
            version_code = 1
        if not version_name:
            version_name = str(version_code)

        index_bytes = b""
        if "resources.index" in names:
            idx_info = archive.getinfo("resources.index")
            _safe_zip_member(idx_info)
            if idx_info.file_size <= MAX_RESOURCE_INDEX_BYTES:
                index_bytes = archive.read(idx_info)

        display_name = ""
        raw_label = str(app_sec.get("label") or "").strip()
        if raw_label and not raw_label.startswith("$string:"):
            display_name = raw_label
        elif index_bytes and app_sec.get("labelId"):
            display_name = _resource_string(index_bytes, int(app_sec["labelId"]))
        if not display_name:
            display_name = bundle_name.rsplit(".", 1)[-1]

        # Supported devices
        raw_devices = mod_sec.get("deviceTypes") or ["phone"]
        mapped_devices: list[str] = []
        for d in raw_devices:
            mapped = DEVICE_MAP.get(str(d).strip().lower())
            if mapped and mapped not in mapped_devices:
                mapped_devices.append(mapped)
        if not mapped_devices:
            mapped_devices = ["phone"]

        # Permissions
        perms: list[str] = []
        for item in mod_sec.get("requestPermissions") or []:
            if isinstance(item, dict) and item.get("name"):
                pname = str(item["name"]).strip()
                if pname and pname not in perms:
                    perms.append(pname)

        icon_pair = _extract_hap_icon(archive, manifest, index_bytes)
        icon_mime = icon_pair[0] if icon_pair else None
        icon_bytes = icon_pair[1] if icon_pair else None

    return ParsedPackage(
        bundle_name=bundle_name,
        display_name=display_name,
        version_name=version_name,
        version_code=version_code,
        min_api_version=min_api_version,
        device_types=mapped_devices,
        permissions=perms,
        package_kind=kind,
        file_size=outer_size,
        sha256=outer_sha256,
        is_signed=_detect_signed_hap(path, filename_hint),
        icon_bytes=icon_bytes,
        icon_mime=icon_mime,
        module_name=module_name,
    )


def _extract_member_bounded(archive: zipfile.ZipFile, item: zipfile.ZipInfo, dest: Path) -> None:
    _safe_zip_member(item)
    copied = 0
    with archive.open(item) as src, dest.open("wb") as dst:
        while True:
            chunk = src.read(1024 * 1024)
            if not chunk:
                break
            copied += len(chunk)
            if copied > item.file_size:
                raise PackageParseError("压缩包解压长度异常")
            dst.write(chunk)
        if copied != item.file_size:
            raise PackageParseError("压缩包解压不完整")


def inspect_package_file(path: Path, *, filename_hint: str = "") -> ParsedPackage:
    """Inspect a local `.hap`, `.app`, `.hsp`, or `.zip` archive containing `.hap`/`.app`."""
    hint = filename_hint or path.name
    sha256, outer_size = _sha256_file(path)

    try:
        zf = zipfile.ZipFile(path)
    except zipfile.BadZipFile as exc:
        raise PackageParseError("文件不是有效的 HarmonyOS 安装包 (.hap / .app / .zip)") from exc

    with zf:
        names = zf.namelist()
        # Direct HAP / HSP
        if "module.json" in names:
            kind = "hsp" if hint.lower().endswith(".hsp") else "hap"
            return _inspect_single_hap(
                path,
                filename_hint=hint,
                outer_sha256=sha256,
                outer_size=outer_size,
                kind=kind,
            )

        # APP bundle or ZIP archive containing .hap / .app files
        nested = [
            info
            for info in zf.infolist()
            if not info.is_dir() and info.filename.lower().endswith((".hap", ".app"))
        ]
        if not nested:
            raise PackageParseError("压缩包内未找到有效的 .hap 或 .app 安装包")
        if len(nested) > MAX_NESTED_PACKAGES:
            raise PackageParseError(f"压缩包内包含的安装包数量超过上限 ({MAX_NESTED_PACKAGES})")

        total_unpacked = sum(i.file_size for i in nested)
        if total_unpacked > MAX_ARCHIVE_TOTAL_BYTES:
            raise PackageParseError("压缩包解压总大小超过 2 GiB 上限")

        with tempfile.TemporaryDirectory(prefix="qmart-pkg-") as tmp_dir:
            tmp_root = Path(tmp_dir)
            # If .app is nested inside a .zip, inspect the first .app recursively
            app_members = [i for i in nested if i.filename.lower().endswith(".app")]
            hap_members = [i for i in nested if i.filename.lower().endswith(".hap")]

            if hap_members:
                parsed_modules: list[ParsedPackage] = []
                for idx, item in enumerate(hap_members):
                    staged = tmp_root / f"mod_{idx}.hap"
                    _extract_member_bounded(zf, item, staged)
                    parsed_modules.append(
                        _inspect_single_hap(
                            staged,
                            filename_hint=item.filename,
                            outer_sha256=sha256,
                            outer_size=outer_size,
                            kind="app" if hint.lower().endswith(".app") else "zip",
                        )
                    )
                primary = next((m for m in parsed_modules if m.module_name == "entry"), parsed_modules[0])
                if hint.lower().endswith(".app"):
                    for mod in parsed_modules:
                        if (mod.bundle_name, mod.version_code) != (primary.bundle_name, primary.version_code):
                            raise PackageParseError(".app 内各 HAP 模块的包名或版本号不一致")
                # Union supported devices & permissions across modules
                all_devices: list[str] = []
                all_perms: list[str] = []
                for mod in parsed_modules:
                    for d in mod.device_types:
                        if d not in all_devices:
                            all_devices.append(d)
                    for p in mod.permissions:
                        if p not in all_perms:
                            all_perms.append(p)
                primary.device_types = all_devices or primary.device_types
                primary.permissions = all_perms
                return primary

            if app_members:
                staged_app = tmp_root / "nested.app"
                _extract_member_bounded(zf, app_members[0], staged_app)
                inner = inspect_package_file(staged_app, filename_hint=app_members[0].filename)
                inner.sha256 = sha256
                inner.file_size = outer_size
                inner.package_kind = "zip"
                return inner

    raise PackageParseError("无法解析该安装包格式")

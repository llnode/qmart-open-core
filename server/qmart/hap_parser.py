"""Bounded HarmonyOS HAP / APP / HSP / ZIP package inspector.

Modeled on thx853068675-dev/QSStore (MIT) `package_archive.py` and `collector.py`, hardened
for untrusted uploads and upstream GitHub release assets:
  - Bounded streaming decompression (`_read_member_bounded` / `_extract_member_bounded`) that
    enforces hard byte caps and compression-ratio limits on ACTUAL decompressed bytes even if
    the ZIP Central Directory header spoofs `file_size` or `compress_size`.
  - Recursion depth cap (`max_depth=2`) on nested `.zip` -> `.app` -> `.hap` archives.
  - Strict ZIP EOCD / ZIP64 EOCD + Central Directory (`PK\x01\x02`) verification in
    `_locate_zip_cd_offset()` and structural OpenHarmony HAP Signing Block v2 (`HAP Sig Block 42`)
    / v3 (`<hap sign block>`) sub-block validation (`type`, `length`, `offset`, plus signature
    sub-block `0x20000000`) in `_detect_signed_hap()`. Note: this verifies signing-block structure
    and prevents ZIP-comment or 32-byte trailer spoofing; cryptographic certificate-chain
    verification is enforced by the target OS installer (`bm`).
  - Authoritative metadata from `pack.info` with fallback to `module.json`, strict type checks.
  - Restool 6 and RestoolV2 `resources.index` binary parsers for app labels and icon paths.
  - HarmonyOS `layered-image` (background + foreground / `$color:...`) icon compositing and
    Light Mode visibility enhancement.
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import struct
import tempfile
import zipfile
import zlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    from PIL import Image

    Image.MAX_IMAGE_PIXELS = 33_554_432
except ImportError:  # pragma: no cover
    Image = None  # type: ignore[assignment]

MAX_ARCHIVE_TOTAL_BYTES = 2 * 1024 * 1024 * 1024  # 2 GiB
MAX_NESTED_PACKAGES = 32
MAX_COMPRESSION_RATIO = 200
_COMPRESSION_RATIO_MIN_BYTES = 1024 * 1024  # Skip 200:1 ratio check on tiny (<1 MiB) members; byte caps still apply.
MAX_MANIFEST_BYTES = 2 * 1024 * 1024
MAX_RESOURCE_INDEX_BYTES = 4 * 1024 * 1024
MAX_ICON_BYTES = 4 * 1024 * 1024
MAX_LAYERED_JSON_BYTES = 16 * 1024
_STREAM_CHUNK_BYTES = 64 * 1024

_ZIP_CD_SIG = b"PK\x01\x02"
_ZIP_EOCD_SIG = b"PK\x05\x06"
_ZIP64_EOCD_SIG = b"PK\x06\x06"
_ZIP64_LOCATOR_SIG = b"PK\x06\x07"
_HAP_SIG_MAGIC_V2 = b"HAP Sig Block 42"
_HAP_SIG_MAGIC_V3 = b"<hap sign block>"
_HAP_SIG_SUBBLOCK_TYPE_SIGNATURE = 0x20000000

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
    package_kind: str  # hap | app | hsp | zip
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
    """Validate ZIP member path, flags, compression method, and header zip-bomb ratios."""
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
    if item.file_size < 0 or item.compress_size < 0:
        raise PackageParseError("压缩包成员尺寸元数据无效")
    # Reject spoofed zero compressed size on a non-empty entry (classic zip-bomb header trick).
    if item.compress_size == 0 and item.file_size > 0:
        raise PackageParseError("压缩包成员压缩尺寸异常，已拒绝解析")
    if (
        item.file_size >= _COMPRESSION_RATIO_MIN_BYTES
        and item.compress_size > 0
        and item.file_size // item.compress_size > MAX_COMPRESSION_RATIO
    ):
        raise PackageParseError("安装包压缩比异常，已拒绝解析")


def _read_member_bounded(archive: zipfile.ZipFile, info: zipfile.ZipInfo, max_bytes: int) -> bytes:
    """Stream-decompress a ZIP member with a hard cap on ACTUAL output bytes.

    Never relies solely on `info.file_size` because a crafted ZIP can lie in its Central Directory
    and expand to gigabytes when read with `archive.read()`.
    """
    _safe_zip_member(info)
    if info.file_size > max_bytes:
        raise PackageParseError(f"{info.filename} 体积超过安全上限")

    buf = bytearray()
    try:
        with archive.open(info, "r") as src:
            while True:
                chunk = src.read(_STREAM_CHUNK_BYTES)
                if not chunk:
                    break
                buf.extend(chunk)
                if len(buf) > max_bytes:
                    raise PackageParseError(f"{info.filename} 实际解压体积超过安全上限")
                if (
                    len(buf) >= _COMPRESSION_RATIO_MIN_BYTES
                    and info.compress_size > 0
                    and len(buf) // info.compress_size > MAX_COMPRESSION_RATIO
                ):
                    raise PackageParseError(f"{info.filename} 实际压缩比超过安全上限")
    except (zipfile.BadZipFile, zlib.error, RuntimeError, OSError) as exc:
        raise PackageParseError(f"读取压缩包成员 {info.filename} 失败") from exc
    return bytes(buf)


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


def _iter_pixels(img: Any) -> list[Any]:
    """Read flattened RGBA/RGB pixel tuples without Pillow 14 `getdata()` deprecation warnings."""
    if hasattr(img, "get_flattened_data"):
        return list(img.get_flattened_data())
    return list(img.getdata())


def _resource_string(data: bytes, resource_id: int, max_len: int = 120) -> str:
    """Resolve a UTF-8 string or media path from HarmonyOS `resources.index`.

    Binary layout overview:
      Header (0..136):
        - [0..128):  version magic (`b"Restool 6."` or `b"RestoolV2"`, zero-padded)
        - [128..132): uint32 LE total file size (must equal `len(data)`)
        - [132..136): uint32 LE `key_count` (number of KEYS qualifier tables, capped at 256)

      Restool 6 (`b"Restool 6."`, body starts at offset 136):
        - `key_count` KEYS blocks: `"KEYS" (4) | idss_offset (4) | cfg_count (4) | cfg_pairs (cfg_count*8)`
        - Each referenced IDSS section: `"IDSS" (4) | count (4) | (res_id (4), entry_offset (4)) * count`
        - Entry at `entry_offset`: `... | res_id (4 at +8) | size (uint16 at +12) | utf8_bytes[size]`

      RestoolV2 (`b"RestoolV2"`, body starts at offset 140):
        - `key_count` KEYS blocks followed immediately by a single `"IDSS"` block:
          `"IDSS" (4) | ... | type_count (4 at +8)` -> type tables -> `(rid, offset, name_len)`
        - Entry at `offset`: `rid (4) | ... | value_count (4 at +8) | (cfg_id (4), val_offset (4)) * value_count`
        - Value at `val_offset`: `size (uint16) | utf8_bytes[size]`; prefers default config `cfg_id == 0`.
    """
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
        # If Restool returned a dark-mode path (resources/dark/media/...), prefer base (light) sibling if present.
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
    # Strictly prefer `resources/base/media/` (Light/Default) over `dark/` or qualifier directories.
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
        # HarmonyOS color JSON encodes 8-digit hex as `#AARRGGBB`.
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
    if info.file_size < 32 or info.file_size > MAX_ICON_BYTES:
        return None
    raw = _read_member_bounded(archive, info, MAX_ICON_BYTES)
    if len(raw) < 32:
        return None
    mime = "image/png" if low.endswith(".png") else "image/webp" if low.endswith(".webp") else "image/jpeg"
    return mime, raw


def _icon_light_visibility(raw: bytes) -> tuple[float, float, float]:
    """Return `(non_white_on_light_ratio, opaque_ratio, white_fg_ratio)` in `[0.0, 1.0]`."""
    if Image is None:
        return (0.5, 1.0, 0.0)
    try:
        img = Image.open(io.BytesIO(raw)).convert("RGBA").resize((64, 64), Image.Resampling.BILINEAR)
        pixels = _iter_pixels(img)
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
        for r, g, b, a in _iter_pixels(img):
            if a < 120:
                continue
            h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
            # Skip near-white and near-black pixels when picking brand color.
            if v < 0.14 or (v > 0.90 and s < 0.14):
                continue
            key = (r // 16 * 16 + 8, g // 16 * 16 + 8, b // 16 * 16 + 8)
            weight = 0.35 + (s ** 1.3) * 2.4 + (0.6 if 0.25 <= v <= 0.85 else 0.15)
            buckets[key] = buckets.get(key, 0.0) + weight
        if not buckets:
            return fallback
        best_r, best_g, best_b = max(buckets.items(), key=lambda kv: kv[1])[0]
        # Clamp brightness/saturation so white hero text stays readable over theme scrim.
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
    """Composite a HarmonyOS adaptive `layered-image` JSON icon (`background` + `foreground`).

    HarmonyOS Stage apps frequently declare `layered_image.json` referencing either two raster
    assets (`$media:background` + `$media:foreground`) or a solid color resource (`$color:...`)
    paired with a transparent foreground glyph. We alpha-composite both layers up to 512x512 PNG.
    """
    info = archive.getinfo(member)
    if info.file_size > MAX_LAYERED_JSON_BYTES:
        return None
    try:
        raw_json = _read_member_bounded(archive, info, MAX_LAYERED_JSON_BYTES)
        parsed = json.loads(raw_json)
        layers = parsed.get("layered-image") if isinstance(parsed, dict) else {}
        if not isinstance(layers, dict):
            layers = {}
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
    app = manifest.get("app") if isinstance(manifest.get("app"), dict) else {}
    module_info = manifest.get("module") if isinstance(manifest.get("module"), dict) else {}
    abilities = [a for a in (module_info.get("abilities") or []) if isinstance(a, dict)]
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

    # 1. Manifest-declared candidates (EntryAbility launcher icon + AppScope icon).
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
        pair = (
            _compose_layered_json(archive, member, index_bytes)
            if member.lower().endswith(".json")
            else _read_image_member(archive, member)
        )
        if pair:
            extracted_candidates.append(pair)

    # 2. Common fallback media icons inside HAP.
    names = archive.namelist()
    if (
        "resources/base/media/background.png" in names
        and "resources/base/media/foreground.png" in names
        and Image is not None
    ):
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

    for fallback_stem in (
        "iconprev_default",
        "app_icon",
        "appIcon",
        "AppIcon",
        "icon",
        "startIcon",
        "start_window_icon",
        "logo",
    ):
        m = _resolve_icon_member(archive, fallback_stem, index_bytes)
        if m and m not in seen_members and not m.lower().endswith(".json"):
            seen_members.add(m)
            pair = _read_image_member(archive, m)
            if pair:
                extracted_candidates.append(pair)

    if not extracted_candidates:
        return None

    # 3. Prefer the first candidate clearly visible on Light Mode.
    best_fallback: tuple[float, tuple[str, bytes]] | None = None
    for pair in extracted_candidates:
        non_white, opaque, white_fg = _icon_light_visibility(pair[1])
        if non_white >= 0.08 and opaque >= 0.06:
            return pair
        score = non_white * 2.0 + opaque + white_fg * 0.5
        if best_fallback is None or score > best_fallback[0]:
            best_fallback = (score, pair)

    # 4. Composite white-glyph-on-transparent icons over a slate backdrop so they never look blank.
    chosen = best_fallback[1] if best_fallback else extracted_candidates[0]
    non_white, opaque, white_fg = _icon_light_visibility(chosen[1])
    if non_white < 0.08 and opaque >= 0.02 and white_fg >= 0.015:
        fixed = _compose_white_fg_backdrop(chosen[1])
        if fixed:
            return "image/png", fixed
    return chosen


def _locate_zip_cd_offset(fh: Any, file_size: int) -> int | None:
    """Parse ZIP / ZIP64 End-of-Central-Directory (EOCD) and verify `PK\\x01\\x02` at `cd_offset`.

    EOCD binary layout (22 bytes + 0..65535-byte comment at EOF):
      - [0..4):   `b"PK\\x05\\x06"` signature
      - [12..16): uint32 LE `cd_size`
      - [16..20): uint32 LE `cd_offset` (`0xFFFFFFFF` -> resolve via ZIP64 locator `PK\\x06\\x07` + EOCD `PK\\x06\\x06`)
      - [20..22): uint16 LE `comment_len` (must satisfy `eocd_pos + 22 + comment_len == file_size`)
    """
    if file_size < 22:
        return None
    window_size = min(file_size, 22 + 65535)
    window_start = file_size - window_size
    fh.seek(window_start)
    tail = fh.read(window_size)

    search_end = len(tail)
    while True:
        idx = tail.rfind(_ZIP_EOCD_SIG, 0, search_end)
        if idx < 0:
            return None
        if idx + 22 <= len(tail):
            cd_size, cd_offset, comment_len = struct.unpack_from("<IIH", tail, idx + 12)
            eocd_abs = window_start + idx
            if eocd_abs + 22 + comment_len == file_size:
                upper_bound = eocd_abs
                resolved_offset = cd_offset
                resolved_size = cd_size
                valid = True

                # Support ZIP64 EOCD Locator (`PK\x06\x07`, 20 bytes) + ZIP64 EOCD (`PK\x06\x06`, >=56 bytes).
                if cd_offset == 0xFFFFFFFF or cd_size == 0xFFFFFFFF:
                    valid = False
                    if eocd_abs >= 20:
                        fh.seek(eocd_abs - 20)
                        locator = fh.read(20)
                        if len(locator) == 20 and locator[:4] == _ZIP64_LOCATOR_SIG:
                            zip64_eocd_offset = struct.unpack_from("<Q", locator, 8)[0]
                            if zip64_eocd_offset + 56 <= eocd_abs - 20:
                                fh.seek(zip64_eocd_offset)
                                z64 = fh.read(56)
                                if len(z64) == 56 and z64[:4] == _ZIP64_EOCD_SIG:
                                    z64_rec_size = struct.unpack_from("<Q", z64, 4)[0]
                                    z64_cd_size, z64_cd_offset = struct.unpack_from("<QQ", z64, 40)
                                    if z64_rec_size >= 44:
                                        resolved_size = z64_cd_size
                                        resolved_offset = z64_cd_offset
                                        upper_bound = zip64_eocd_offset
                                        valid = True

                if valid and resolved_size >= 4 and resolved_offset <= upper_bound and resolved_offset + resolved_size <= upper_bound:
                    fh.seek(resolved_offset)
                    if fh.read(4) == _ZIP_CD_SIG:
                        return resolved_offset
        search_end = idx


def _detect_signed_hap(path: Path, filename_hint: str) -> bool:
    """Structurally verify an OpenHarmony HAP Signing Block (v2 or v3) directly before `cd_offset`.

    OpenHarmony `hapsigntool` signing block layout sits strictly between ZIP local entries and the
    verified Central Directory (`PK\\x01\\x02` at `cd_offset`), NEVER inside the ZIP comment:
      - Sub-block descriptor table at `[block_start : block_start + block_count * 12]`, where
        `block_start = cd_offset - block_size`, containing `block_count` 12-byte little-endian entries:
          `type (uint32 LE) | length (uint32 LE) | offset (uint32 LE relative to block_start)`
      - Sub-block payload region at `[block_start + block_count * 12 : cd_offset - 32]`:
          every sub-block must have `length > 0` and stay strictly within `[block_count * 12, block_size - 32]`,
          and at least one signature sub-block (`type == 0x20000000`) must be present.
      - 32-byte `HapSigningBlockHead` footer at `[cd_offset - 32 : cd_offset]`:
          `block_count (uint32 LE) | block_size (uint64 LE) | magic (16B) | version (uint32 LE)`
          * V2: `magic == b"HAP Sig Block 42"` with `version == 2`
          * V3 (OpenHarmony API 8+ / HarmonyOS NEXT): `magic == b"<hap sign block>"` with `version == 3`

    Scope note: performs structural integrity verification to prevent ZIP-comment or 32-byte
    trailer spoofing; full PKCS#7/CMS certificate-chain verification is performed by the device OS.
    """
    low = filename_hint.lower()
    if "unsigned" in low:
        return False

    try:
        file_size = path.stat().st_size
        with path.open("rb") as fh:
            cd_offset = _locate_zip_cd_offset(fh, file_size)
            if cd_offset is None or cd_offset < 32:
                return False

            fh.seek(cd_offset - 32)
            footer = fh.read(32)
            if len(footer) != 32:
                return False

            magic = footer[12:28]
            block_count, block_size = struct.unpack_from("<IQ", footer, 0)
            version = struct.unpack_from("<I", footer, 28)[0]

            valid_magic_version = (
                (magic == _HAP_SIG_MAGIC_V2 and version == 2)
                or (magic == _HAP_SIG_MAGIC_V3 and version == 3)
            )
            if not valid_magic_version:
                return False

            if not (1 <= block_count <= 32):
                return False
            header_table_len = block_count * 12
            if not (32 + header_table_len <= block_size <= cd_offset):
                return False

            block_start = cd_offset - block_size
            fh.seek(block_start)
            raw_headers = fh.read(header_table_len)
            if len(raw_headers) != header_table_len:
                return False

            data_end = block_size - 32
            has_signature_subblock = False
            for idx in range(block_count):
                sub_type, sub_len, sub_offset = struct.unpack_from("<III", raw_headers, idx * 12)
                if sub_len == 0:
                    return False
                if sub_offset < header_table_len or sub_offset + sub_len > data_end:
                    return False
                if sub_type == _HAP_SIG_SUBBLOCK_TYPE_SIGNATURE:
                    has_signature_subblock = True

            return has_signature_subblock
    except (OSError, struct.error):
        return False


def _safe_int(raw: Any, *, field_name: str, default: int | None = None) -> int | None:
    if raw is None:
        return default
    if isinstance(raw, bool):
        raise PackageParseError(f"module.json 字段 {field_name} 类型无效")
    try:
        return int(raw)
    except (ValueError, TypeError) as exc:
        raise PackageParseError(f"module.json 字段 {field_name} 必须是整数") from exc


def _inspect_single_hap(
    path: Path,
    *,
    filename_hint: str,
    outer_sha256: str,
    outer_size: int,
    kind: str,
) -> ParsedPackage:
    try:
        archive = zipfile.ZipFile(path)
    except zipfile.BadZipFile as exc:
        raise PackageParseError("上传的文件不是有效的 HAP/ZIP 安装包") from exc

    with archive:
        names = set(archive.namelist())
        if "module.json" not in names:
            raise PackageParseError("HAP 安装包缺少必需的 module.json")

        mod_raw = _read_member_bounded(archive, archive.getinfo("module.json"), MAX_MANIFEST_BYTES)
        try:
            manifest = json.loads(mod_raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise PackageParseError("HAP 安装包中的 module.json 格式无效") from exc
        if not isinstance(manifest, dict):
            raise PackageParseError("HAP 安装包中的 module.json 根节点必须是 JSON 对象")

        app_sec = manifest.get("app")
        mod_sec = manifest.get("module")
        if not isinstance(app_sec, dict) or not isinstance(mod_sec, dict):
            raise PackageParseError("module.json 缺少有效的 app 或 module 对象")

        bundle_name = str(app_sec.get("bundleName") or "").strip()
        version_code = _safe_int(app_sec.get("versionCode"), field_name="app.versionCode", default=0) or 0
        version_name = str(app_sec.get("versionName") or "").strip()
        min_api_version = _safe_int(app_sec.get("minAPIVersion"), field_name="app.minAPIVersion", default=None)
        module_name = str(mod_sec.get("name") or "").strip()

        # Authoritative override from `pack.info` if present and well-formed.
        if "pack.info" in names:
            try:
                pack_raw = _read_member_bounded(archive, archive.getinfo("pack.info"), MAX_MANIFEST_BYTES)
                pack = json.loads(pack_raw.decode("utf-8"))
                if isinstance(pack, dict):
                    summary = pack.get("summary")
                    summary_app = summary.get("app") if isinstance(summary, dict) else None
                    if isinstance(summary_app, dict):
                        bundle_name = str(summary_app.get("bundleName") or bundle_name).strip()
                        ver = summary_app.get("version")
                        if isinstance(ver, dict):
                            parsed_code = _safe_int(ver.get("code"), field_name="pack.info.version.code", default=None)
                            if parsed_code is not None and parsed_code > 0:
                                version_code = parsed_code
                            version_name = str(ver.get("name") or version_name).strip()
            except PackageParseError:
                raise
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
            if idx_info.file_size <= MAX_RESOURCE_INDEX_BYTES:
                index_bytes = _read_member_bounded(archive, idx_info, MAX_RESOURCE_INDEX_BYTES)

        display_name = ""
        raw_label = str(app_sec.get("label") or "").strip()
        if raw_label and not raw_label.startswith("$string:"):
            display_name = raw_label
        elif index_bytes and app_sec.get("labelId") is not None:
            label_id = _safe_int(app_sec.get("labelId"), field_name="app.labelId", default=None)
            if label_id is not None:
                display_name = _resource_string(index_bytes, label_id)
        if not display_name:
            display_name = bundle_name.rsplit(".", 1)[-1]

        # Supported device form factors.
        raw_devices = mod_sec.get("deviceTypes")
        if not isinstance(raw_devices, list) or not raw_devices:
            raw_devices = ["phone"]
        mapped_devices: list[str] = []
        for d in raw_devices:
            mapped = DEVICE_MAP.get(str(d).strip().lower())
            if mapped and mapped not in mapped_devices:
                mapped_devices.append(mapped)
        if not mapped_devices:
            mapped_devices = ["phone"]

        # Requested HarmonyOS permissions.
        perms: list[str] = []
        raw_perms = mod_sec.get("requestPermissions")
        if isinstance(raw_perms, list):
            for item in raw_perms:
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


def _extract_member_bounded(
    archive: zipfile.ZipFile,
    item: zipfile.ZipInfo,
    dest: Path,
    *,
    max_bytes: int = MAX_ARCHIVE_TOTAL_BYTES,
) -> None:
    """Safely extract a single ZIP member to `dest` with strict byte & compression-ratio caps."""
    _safe_zip_member(item)
    if item.file_size > max_bytes:
        raise PackageParseError("压缩包成员解压体积超过安全上限")
    copied = 0
    try:
        with archive.open(item, "r") as src, dest.open("wb") as dst:
            while True:
                chunk = src.read(1024 * 1024)
                if not chunk:
                    break
                copied += len(chunk)
                if copied > item.file_size or copied > max_bytes:
                    raise PackageParseError("压缩包解压长度异常")
                if (
                    copied >= _COMPRESSION_RATIO_MIN_BYTES
                    and item.compress_size > 0
                    and copied // item.compress_size > MAX_COMPRESSION_RATIO
                ):
                    raise PackageParseError("压缩包实际压缩比超过安全上限")
                dst.write(chunk)
            if copied != item.file_size:
                raise PackageParseError("压缩包解压不完整")
    except (zipfile.BadZipFile, zlib.error, RuntimeError, OSError) as exc:
        raise PackageParseError(f"解压压缩包成员 {item.filename} 失败") from exc


def inspect_package_file(
    path: Path,
    *,
    filename_hint: str = "",
    _depth: int = 0,
    max_depth: int = 2,
) -> ParsedPackage:
    """Inspect a local `.hap`, `.app`, `.hsp`, or `.zip` archive containing `.hap`/`.app`."""
    if _depth > max_depth:
        raise PackageParseError("压缩包嵌套层级超过安全上限")

    hint = filename_hint or path.name
    sha256, outer_size = _sha256_file(path)

    try:
        zf = zipfile.ZipFile(path)
    except zipfile.BadZipFile as exc:
        raise PackageParseError("文件不是有效的 HarmonyOS 安装包 (.hap / .app / .zip)") from exc

    with zf:
        names = zf.namelist()
        # Direct HAP / HSP package.
        if "module.json" in names:
            kind = "hsp" if hint.lower().endswith(".hsp") else "hap"
            return _inspect_single_hap(
                path,
                filename_hint=hint,
                outer_sha256=sha256,
                outer_size=outer_size,
                kind=kind,
            )

        # APP bundle or ZIP archive containing nested `.hap` / `.app` packages.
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
            app_members = [i for i in nested if i.filename.lower().endswith(".app")]
            hap_members = [i for i in nested if i.filename.lower().endswith(".hap")]

            if hap_members:
                parsed_modules: list[ParsedPackage] = []
                remaining_budget = MAX_ARCHIVE_TOTAL_BYTES
                for idx, item in enumerate(hap_members):
                    staged = tmp_root / f"mod_{idx}.hap"
                    _extract_member_bounded(zf, item, staged, max_bytes=remaining_budget)
                    remaining_budget = max(0, remaining_budget - item.file_size)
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
                # Union supported devices & permissions across modules.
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
                _extract_member_bounded(zf, app_members[0], staged_app, max_bytes=MAX_ARCHIVE_TOTAL_BYTES)
                inner = inspect_package_file(
                    staged_app,
                    filename_hint=app_members[0].filename,
                    _depth=_depth + 1,
                    max_depth=max_depth,
                )
                inner.sha256 = sha256
                inner.file_size = outer_size
                inner.package_kind = "zip"
                return inner

    raise PackageParseError("无法解析该安装包格式")

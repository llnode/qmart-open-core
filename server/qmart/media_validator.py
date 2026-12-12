"""Binary header parsers and multi-device media validators (PNG, JPEG, WebP, MP4).

Security invariants:
  - PNG parsing requires both the 8-byte PNG signature AND a valid leading `IHDR` chunk
    (`length == 13`, chunk type `b"IHDR"` at bytes 12..16).
  - Image dimension & pixel-count caps (`MAX_IMAGE_DIMENSION = 8192`,
    `MAX_IMAGE_PIXELS = 33_554_432`, ~33.5 MP) block decompression bombs before Pillow
    allocates pixel buffers (`Image.MAX_IMAGE_PIXELS` is also capped accordingly).
  - MP4 video validation rejects zero/negative-duration or missing-`mvhd` containers so
    crafted headers cannot bypass the 90-second duration limit.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass

from .config import MEDIA_SPEC

try:
    from PIL import Image as _PILImage

    _PILImage.MAX_IMAGE_PIXELS = 33_554_432
except ImportError:  # pragma: no cover
    _PILImage = None

MAX_IMAGE_DIMENSION = int(MEDIA_SPEC["images"].get("max_dimension", 8192))
MAX_IMAGE_PIXELS = 33_554_432  # 33.5 MP ceiling (~134 MB uncompressed RGBA)


class MediaValidationError(ValueError):
    """Raised when an uploaded image or video violates Qmart media rules."""


@dataclass
class ImageInfo:
    mime_type: str
    width: int
    height: int
    file_size: int


@dataclass
class VideoInfo:
    mime_type: str
    width: int
    height: int
    duration_sec: float
    file_size: int


def _validate_image_bounds(info: ImageInfo) -> ImageInfo:
    """Enforce non-zero dimensions and anti-decompression-bomb pixel caps."""
    if info.width <= 0 or info.height <= 0:
        raise MediaValidationError("无法读取有效图片分辨率")
    if info.width > MAX_IMAGE_DIMENSION or info.height > MAX_IMAGE_DIMENSION:
        raise MediaValidationError(
            f"图片单边分辨率 {info.width}x{info.height} 超过安全上限 ({MAX_IMAGE_DIMENSION}px)"
        )
    if info.width * info.height > MAX_IMAGE_PIXELS:
        raise MediaValidationError(
            f"图片总像素数 ({info.width}x{info.height}) 超过安全上限 ({MAX_IMAGE_PIXELS:,} px)"
        )
    return info


def parse_image_bytes(data: bytes) -> ImageInfo:
    """Parse PNG, WebP, or JPEG header dimensions directly from binary container bytes."""
    size = len(data)
    if size < 16:
        raise MediaValidationError("图片文件过小或已损坏")

    # PNG layout:
    #   [0..8):   signature `\x89PNG\r\n\x1a\n`
    #   [8..12):  IHDR payload length (uint32 BE, must be 13)
    #   [12..16): chunk type `b"IHDR"`
    #   [16..24): width (uint32 BE), height (uint32 BE)
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        ihdr_len = struct.unpack(">I", data[8:12])[0]
        if data[12:16] != b"IHDR" or ihdr_len != 13:
            raise MediaValidationError("无效的 PNG 文件头（缺少合法 IHDR 块）")
        width, height = struct.unpack(">II", data[16:24])
        return _validate_image_bounds(ImageInfo(mime_type="image/png", width=width, height=height, file_size=size))

    # WebP RIFF layout:
    #   [0..4):   `b"RIFF"`, [4..8): file size - 8, [8..12): `b"WEBP"`, [12..16): FourCC chunk
    #   - `VP8X` (extended): 24-bit LE `(width - 1)` at [24..27), `(height - 1)` at [27..30)
    #   - `VP8 ` (lossy):    start code `\x9d\x01\x2a` at [23..26), 14-bit LE width [26..28), height [28..30)
    #   - `VP8L` (lossless): signature byte `0x2f` at [20], 28-bit packed uint32 LE at [21..25)
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP" and len(data) >= 25:
        chunk = data[12:16]
        if chunk == b"VP8X" and len(data) >= 30:
            w = 1 + int.from_bytes(data[24:27], "little")
            h = 1 + int.from_bytes(data[27:30], "little")
            return _validate_image_bounds(ImageInfo(mime_type="image/webp", width=w, height=h, file_size=size))
        if chunk == b"VP8 " and len(data) >= 30 and data[23:26] == b"\x9d\x01\x2a":
            w = struct.unpack("<H", data[26:28])[0] & 0x3FFF
            h = struct.unpack("<H", data[28:30])[0] & 0x3FFF
            return _validate_image_bounds(ImageInfo(mime_type="image/webp", width=w, height=h, file_size=size))
        if chunk == b"VP8L" and len(data) >= 25 and data[20] == 0x2F:
            bits = struct.unpack("<I", data[21:25])[0]
            w = (bits & 0x3FFF) + 1
            h = ((bits >> 14) & 0x3FFF) + 1
            return _validate_image_bounds(ImageInfo(mime_type="image/webp", width=w, height=h, file_size=size))

    # JPEG layout:
    #   Starts with SOI (`\xff\xd8`), followed by TLV segments `0xFF <marker> <len:u16 BE> <payload>`.
    #   Start-Of-Frame (SOF) markers (`0xC0..0xCF` excluding DHT `C4`, JPG `C8`, DAC `CC`) store:
    #   [+2]: precision (1B), [+3..+5): height (u16 BE), [+5..+7): width (u16 BE).
    if data[:2] == b"\xff\xd8":
        i = 2
        n = len(data)
        sof_markers = {
            0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
            0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF,
        }
        while i + 4 < n:
            while i < n and data[i] != 0xFF:
                i += 1
            while i < n and data[i] == 0xFF:
                i += 1
            if i >= n:
                break
            marker = data[i]
            i += 1
            # Stop immediately at Start-of-Scan (0xDA) or End-of-Image (0xD9) so entropy-coded
            # scan bytes are never misinterpreted as fake SOF dimension headers.
            if marker in (0xDA, 0xD9):
                break
            if marker in (0xD8, 0x01) or (0xD0 <= marker <= 0xD7):
                continue
            if i + 2 > n:
                break
            seg_len = struct.unpack(">H", data[i : i + 2])[0]
            if seg_len < 2 or i + seg_len > n:
                break
            if marker in sof_markers and i + 7 <= n:
                height, width = struct.unpack(">HH", data[i + 3 : i + 7])
                return _validate_image_bounds(ImageInfo(mime_type="image/jpeg", width=width, height=height, file_size=size))
            i += seg_len

    raise MediaValidationError("仅支持 PNG、JPEG 或 WebP 格式的有效图片")


def validate_icon_bytes(data: bytes) -> ImageInfo:
    """Validate an uploaded app icon against size, dimension, and pixel-bomb limits."""
    spec = MEDIA_SPEC["icon"]
    if len(data) > spec["max_bytes"]:
        raise MediaValidationError(f"图标文件不能超过 {spec['max_bytes'] // (1024 * 1024)} MB")
    info = parse_image_bytes(data)
    min_sz = int(spec["min_size"])
    max_sz = int(spec["max_size"])
    if info.width < min_sz or info.height < min_sz:
        raise MediaValidationError(f"图标分辨率 {info.width}x{info.height} 过小，最低要求 {min_sz}x{min_sz}")
    if info.width > max_sz or info.height > max_sz:
        raise MediaValidationError(f"图标分辨率 {info.width}x{info.height} 过大，最大允许 {max_sz}x{max_sz}")
    return info


def validate_image_for_device(data: bytes, device_type: str) -> ImageInfo:
    spec = MEDIA_SPEC["images"]
    if device_type not in spec["devices"]:
        raise MediaValidationError(f"不支持的设备形态: {device_type}")
    if len(data) > spec["max_bytes"]:
        raise MediaValidationError(f"单张图片不能超过 {spec['max_bytes'] // (1024 * 1024)} MB")

    info = parse_image_bytes(data)
    ratio = info.width / info.height
    dev = spec["devices"][device_type]

    if device_type == "phone":
        p = dev["portrait"]
        l = dev["landscape"]
        is_portrait_ok = (
            info.width < info.height
            and min(info.width, info.height) >= p["min_short"]
            and p["min_ratio"] <= ratio <= p["max_ratio"]
        )
        is_landscape_ok = (
            info.width > info.height
            and max(info.width, info.height) >= l["min_long"]
            and l["min_ratio"] <= ratio <= l["max_ratio"]
        )
        if not (is_portrait_ok or is_landscape_ok):
            raise MediaValidationError(
                f"手机截图分辨率 {info.width}x{info.height} 不符合规范，推荐使用 1080x1920 或 1260x2720（竖屏短边 ≥ 720px，比例 9:16~9:19.5；或横屏 1920x1080）"
            )
    elif device_type == "tablet":
        l = dev["landscape"]
        if not (
            info.width > info.height
            and max(info.width, info.height) >= l["min_long"]
            and l["min_ratio"] <= ratio <= l["max_ratio"]
        ):
            raise MediaValidationError(
                f"平板截图分辨率 {info.width}x{info.height} 不符合规范，推荐使用横屏 2560x1600 或 1920x1200（长边 ≥ 1600px，比例 4:3~16:9）"
            )
    elif device_type == "pc_2in1":
        l = dev["landscape"]
        if not (
            info.width > info.height
            and max(info.width, info.height) >= l["min_long"]
            and l["min_ratio"] <= ratio <= l["max_ratio"]
        ):
            raise MediaValidationError(
                f"PC/2in1 截图分辨率 {info.width}x{info.height} 不符合规范，推荐使用横屏 2560x1440 或 1920x1080（长边 ≥ 1920px，比例 3:2~16:9）"
            )

    return info


def _iter_mp4_boxes(data: bytes, start: int, end: int):
    """Yield `(box_type, body_start, body_end)` for ISO-BMFF (MP4) boxes in `[start, end)`.

    Each box begins with `size (u32 BE) | fourcc (4B)`. `size == 1` indicates a 64-bit extended
    size at `[pos+8..pos+16)`; `size == 0` extends to the end of the enclosing container.
    """
    pos = start
    while pos + 8 <= end:
        size, box_type = struct.unpack(">I4s", data[pos : pos + 8])
        header = 8
        if size == 1:
            if pos + 16 > end:
                break
            size = struct.unpack(">Q", data[pos + 8 : pos + 16])[0]
            header = 16
        elif size == 0:
            size = end - pos
        if size < header or pos + size > end:
            break
        yield box_type, pos + header, pos + size
        pos += size


def parse_mp4_bytes(data: bytes) -> VideoInfo:
    """Parse MP4 (`ftyp` + `moov`/`mvhd`/`trak`/`tkhd`) dimensions and playback duration.

    ISO-BMFF box field offsets (relative to box body start):
      - `mvhd` v0: `timescale (u32 BE)` at +12, `duration (u32 BE)` at +16
      - `mvhd` v1: `timescale (u32 BE)` at +20, `duration (u64 BE)` at +24
      - `tkhd` v0: 16.16 fixed-point `width, height (u32 BE, u32 BE)` at +76
      - `tkhd` v1: 16.16 fixed-point `width, height (u32 BE, u32 BE)` at +88
    """
    size = len(data)
    if size < 32:
        raise MediaValidationError("视频文件过小或不是有效的 MP4")

    has_ftyp = False
    duration_sec = 0.0
    width = 0
    height = 0

    for box_type, body_start, body_end in _iter_mp4_boxes(data, 0, size):
        if box_type == b"ftyp":
            has_ftyp = True
        elif box_type == b"moov":
            for child_type, c_start, c_end in _iter_mp4_boxes(data, body_start, body_end):
                if child_type == b"mvhd" and c_end - c_start >= 20:
                    version = data[c_start]
                    if version == 0 and c_end - c_start >= 20:
                        timescale, duration = struct.unpack(">II", data[c_start + 12 : c_start + 20])
                        if timescale > 0:
                            duration_sec = duration / timescale
                    elif version == 1 and c_end - c_start >= 32:
                        timescale, duration = struct.unpack(">IQ", data[c_start + 20 : c_start + 32])
                        if timescale > 0:
                            duration_sec = duration / timescale
                elif child_type == b"trak":
                    for t_type, t_start, t_end in _iter_mp4_boxes(data, c_start, c_end):
                        if t_type == b"tkhd" and t_end - t_start >= 84:
                            version = data[t_start]
                            if version not in (0, 1):
                                continue
                            offset = 76 if version == 0 else 88
                            if t_start + offset + 8 <= t_end:
                                w_fp, h_fp = struct.unpack(">II", data[t_start + offset : t_start + offset + 8])
                                w_px = w_fp >> 16
                                h_px = h_fp >> 16
                                if w_px > 0 and h_px > 0 and (w_px * h_px > width * height):
                                    width, height = w_px, h_px

    if not has_ftyp:
        raise MediaValidationError("仅支持标准 MP4 (H.264/AVC) 格式视频")
    if width <= 0 or height <= 0:
        raise MediaValidationError("无法从 MP4 文件中解析视频分辨率（请确保视频包含完整 moov/tkhd 头信息）")
    return VideoInfo(
        mime_type="video/mp4",
        width=width,
        height=height,
        duration_sec=round(duration_sec, 2),
        file_size=size,
    )


def validate_video_for_device(data: bytes, device_type: str) -> VideoInfo:
    spec = MEDIA_SPEC["videos"]
    if device_type not in spec["devices"]:
        raise MediaValidationError(f"不支持的视频设备形态: {device_type}")
    if len(data) > spec["max_bytes"]:
        raise MediaValidationError(f"视频文件不能超过 {spec['max_bytes'] // (1024 * 1024)} MB")

    info = parse_mp4_bytes(data)
    if info.duration_sec <= 0:
        raise MediaValidationError("无法解析有效视频时长（MP4 mvhd 时长必须大于 0 秒）")
    if info.duration_sec > spec["max_duration_sec"]:
        raise MediaValidationError(f"视频时长 {info.duration_sec:.1f}s 超过上限 {spec['max_duration_sec']:.0f}s")

    ratio = info.width / info.height
    dev = spec["devices"][device_type]

    if device_type in ("phone", "universal"):
        if min(info.width, info.height) < dev["min_short"]:
            raise MediaValidationError(
                f"视频分辨率 {info.width}x{info.height} 过低，推荐使用 1080x1920 或 1920x1080（短边 ≥ 720px）"
            )
    elif device_type == "tablet":
        if not (
            info.width > info.height
            and max(info.width, info.height) >= dev["min_long"]
            and dev["min_ratio"] <= ratio <= dev["max_ratio"]
        ):
            raise MediaValidationError(
                f"平板视频分辨率 {info.width}x{info.height} 不符合规范，推荐使用横屏 1920x1200 或 1920x1080"
            )
    elif device_type == "pc_2in1":
        if not (
            info.width > info.height
            and max(info.width, info.height) >= dev["min_long"]
            and dev["min_ratio"] <= ratio <= dev["max_ratio"]
        ):
            raise MediaValidationError(
                f"PC/2in1 视频分辨率 {info.width}x{info.height} 不符合规范，推荐使用横屏 1920x1080 或 2560x1440"
            )

    return info

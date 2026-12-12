"""GitHub repository overview, release parser, and SSRF-hardened asset inspector.

Security invariants:
  - `normalize_github_repo()` validates strict GitHub owner (`[A-Za-z0-9][A-Za-z0-9-]{0,38}`)
    and repo (`[A-Za-z0-9_.-]{1,100}`, rejecting `.`, `..`, leading/trailing dots, and traversal).
  - `derive_version_code()` clamps segments to avoid carry-over collisions (`1.100.0 != 2.0.0`)
    and 32-bit signed integer overflow (`<= 2_147_483_647`).
  - `download_and_inspect_github_asset()` enforces `https://`, restricts hosts to official
    GitHub asset domains (`github.com`, `objects.githubusercontent.com`,
    `release-assets.githubusercontent.com`, `codeload.github.com`), resolves DNS to confirm
    globally routable public IPs, and follows redirects manually re-validating every hop.
"""
from __future__ import annotations

import base64
import ipaddress
import json
import re
import socket
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx

from . import config
from .hap_parser import PackageParseError, ParsedPackage, inspect_package_file
from .text_cleaner import clean_github_markdown_for_reading

PRIMARY_EXTENSIONS = (".hap", ".app", ".hsp")
ARCHIVE_EXTENSIONS = (".hap", ".app", ".hsp", ".zip")

# Strict GitHub owner/repo pattern (owner: 1..39 chars alphanumeric/hyphen; repo: 1..100 safe chars).
REPO_RE = re.compile(
    r"^(?:https?://github\.com/)?([A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))/([A-Za-z0-9_.-]{1,100}?)(?:\.git)?/?$"
)

ALLOWED_GITHUB_DOWNLOAD_HOSTS: frozenset[str] = frozenset(
    {
        "github.com",
        "objects.githubusercontent.com",
        "release-assets.githubusercontent.com",
        "codeload.github.com",
    }
)
_MAX_DOWNLOAD_REDIRECTS = 5
_MAX_INT32 = 2_147_483_647
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")


class GitHubCollectorError(RuntimeError):
    """Raised when fetching, validating, or parsing GitHub releases fails."""


@dataclass
class CollectedRelease:
    github_release_id: int | None
    tag_name: str
    version_name: str
    version_code: int
    release_notes: str
    is_prerelease: bool
    asset_name: str
    asset_url: str
    asset_size: int
    published_at: datetime | None


@dataclass
class GitHubRepoOverview:
    repo: str
    name: str
    description: str
    readme_markdown: str
    stars: int = 0
    forks: int = 0
    is_fork: bool = False
    owner_login: str = ""
    license_name: str = ""


def _github_headers() -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "Qmart-Store/0.2.0",
    }
    if config.GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {config.GITHUB_TOKEN}"
    return headers


def normalize_github_repo(raw: str) -> str:
    """Validate and normalize a GitHub repository identifier into `owner/repo`."""
    cleaned = (raw or "").strip()
    match = REPO_RE.match(cleaned)
    if not match:
        raise GitHubCollectorError("GitHub 仓库格式无效，请使用 owner/repo 或 https://github.com/owner/repo")
    owner, repo = match.group(1), match.group(2)
    if owner.endswith("-") or "--" in owner:
        raise GitHubCollectorError("GitHub 仓库所有者格式无效")
    if repo in (".", "..") or repo.startswith(".") or repo.endswith(".") or ".." in repo:
        raise GitHubCollectorError("GitHub 仓库名称包含非法路径段")
    return f"{owner}/{repo}"


def derive_version_code(tag_or_version: str) -> int:
    """Pack up to 4 numeric version segments into a monotonic 32-bit signed integer.

    Clamps `minor`, `patch`, and `build` to `[0, 99]` so high minor numbers never carry into
    `major` (`1.100.0` != `2.0.0`), and clamps `major <= 2146` so CalVer tags (e.g. `2026.01.01 > 2025.12.01`)
    preserve ordering without exceeding 32-bit signed integer max (`2_147_483_647`).
    """
    nums = [int(x) for x in re.findall(r"\d+", tag_or_version)]
    if not nums:
        return 1
    major = min(nums[0], 2146) if len(nums) > 0 else 0
    minor = min(nums[1], 99) if len(nums) > 1 else 0
    patch = min(nums[2], 99) if len(nums) > 2 else 0
    build = min(nums[3], 99) if len(nums) > 3 else 0
    code = major * 1_000_000 + minor * 10_000 + patch * 100 + build
    return max(1, min(code, _MAX_INT32))


def _extract_version_name(tag: str, prefix: str = "") -> str:
    cleaned = tag.strip()
    if prefix and cleaned.lower().startswith(prefix.lower()):
        cleaned = cleaned[len(prefix) :].lstrip("-_/")
    m = re.search(r"v?(\d+(?:\.\d+)+(?:[-+][A-Za-z0-9.]+)?)", cleaned)
    if m:
        return m.group(1)
    return cleaned.lstrip("vV") or tag


def validate_github_download_url(url: str) -> str:
    """Verify `url` uses HTTPS on an allowlisted GitHub download host resolving only to public IPs."""
    if not url or _CONTROL_CHARS_RE.search(url):
        raise GitHubCollectorError("Release 资产下载链接包含非法控制字符")
    cleaned = url.strip()
    if not cleaned:
        raise GitHubCollectorError("Release 资产下载链接不能为空")
    try:
        parsed = urlparse(cleaned)
        port = parsed.port
    except ValueError as exc:
        raise GitHubCollectorError("Release 资产下载链接格式无效") from exc

    if parsed.scheme.lower() != "https":
        raise GitHubCollectorError("Release 资产下载链接必须使用 HTTPS 协议")
    if "@" in (parsed.netloc or "") or parsed.username is not None or parsed.password is not None:
        raise GitHubCollectorError("Release 资产下载链接不允许包含内嵌凭据")
    if port not in (None, 443):
        raise GitHubCollectorError("Release 资产下载链接仅允许标准 HTTPS 端口 (443)")
    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_GITHUB_DOWNLOAD_HOSTS:
        raise GitHubCollectorError(f"不允许从非 GitHub 官方域名下载资产: {host or '(空)'}")

    try:
        infos = socket.getaddrinfo(host, port or 443, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise GitHubCollectorError(f"无法解析 GitHub 下载域名 {host}: {exc}") from exc
    if not infos:
        raise GitHubCollectorError(f"GitHub 下载域名无有效解析记录: {host}")

    for _, _, _, _, sockaddr in infos:
        ip_raw = sockaddr[0]
        try:
            ip_obj = ipaddress.ip_address(ip_raw)
        except ValueError as exc:
            raise GitHubCollectorError(f"解析到无效目标 IP: {ip_raw}") from exc
        if isinstance(ip_obj, ipaddress.IPv6Address) and ip_obj.ipv4_mapped is not None:
            ip_obj = ip_obj.ipv4_mapped
        if (
            not ip_obj.is_global
            or ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_multicast
            or ip_obj.is_reserved
        ):
            raise GitHubCollectorError(f"已拦截非公网目标地址 ({host} -> {ip_obj})")

    return cleaned


def parse_github_releases_payload(
    releases: list[dict[str, Any]],
    *,
    include_prerelease: bool = False,
    tag_or_asset_prefix: str = "",
    limit: int = 10,
) -> list[CollectedRelease]:
    prefix_clean = tag_or_asset_prefix.strip().lower()
    results: list[CollectedRelease] = []
    for rel in releases:
        if rel.get("draft"):
            continue
        is_pre = bool(rel.get("prerelease"))
        if is_pre and not include_prerelease:
            continue

        tag = str(rel.get("tag_name") or "").strip()
        if not tag:
            continue

        assets = rel.get("assets") or []
        primary = [
            a
            for a in assets
            if str(a.get("name", "")).lower().endswith(PRIMARY_EXTENSIONS)
            and a.get("browser_download_url")
        ]
        if not primary:
            primary = [
                a
                for a in assets
                if str(a.get("name", "")).lower().endswith(ARCHIVE_EXTENSIONS)
                and a.get("browser_download_url")
            ]
        if not primary:
            continue

        if prefix_clean:
            tag_matches = tag.lower().startswith(prefix_clean)
            if not tag_matches:
                primary = [a for a in primary if str(a.get("name", "")).lower().startswith(prefix_clean)]
            if not primary:
                continue

        version_name = _extract_version_name(tag, tag_or_asset_prefix.strip())
        published_raw = rel.get("published_at") or rel.get("created_at")
        published_at: datetime | None = None
        if published_raw:
            try:
                published_at = datetime.fromisoformat(str(published_raw).replace("Z", "+00:00"))
            except ValueError:
                published_at = None

        for asset in primary:
            results.append(
                CollectedRelease(
                    github_release_id=int(rel["id"]) if rel.get("id") is not None else None,
                    tag_name=tag,
                    version_name=version_name,
                    version_code=derive_version_code(version_name),
                    release_notes=clean_github_markdown_for_reading(str(rel.get("body") or "")),
                    is_prerelease=is_pre,
                    asset_name=str(asset["name"]),
                    asset_url=str(asset["browser_download_url"]),
                    asset_size=int(asset.get("size") or 0),
                    published_at=published_at,
                )
            )
        if len(results) >= limit:
            break

    return results[:limit]


def fetch_github_repo_overview(repo: str, *, timeout: float = 12.0) -> GitHubRepoOverview:
    normalized = normalize_github_repo(repo)
    headers = _github_headers()
    try:
        with httpx.Client(timeout=timeout, follow_redirects=True) as client:
            repo_resp = client.get(f"https://api.github.com/repos/{normalized}", headers=headers)
            if repo_resp.status_code == 404:
                raise GitHubCollectorError(f"未找到 GitHub 仓库或无权访问: {normalized}")
            if repo_resp.status_code == 403:
                raise GitHubCollectorError("GitHub API 速率受限，请配置 QMART_GITHUB_TOKEN 后重试")
            if repo_resp.status_code >= 400:
                raise GitHubCollectorError(f"读取 GitHub 仓库信息失败 ({repo_resp.status_code})")
            try:
                repo_json = repo_resp.json()
            except (json.JSONDecodeError, ValueError) as exc:
                raise GitHubCollectorError("GitHub 仓库信息响应不是有效的 JSON") from exc
            if not isinstance(repo_json, dict):
                raise GitHubCollectorError("GitHub 仓库信息响应格式异常")

            readme_md = ""
            readme_resp = client.get(f"https://api.github.com/repos/{normalized}/readme", headers=headers)
            if readme_resp.status_code == 200:
                try:
                    rj = readme_resp.json()
                except (json.JSONDecodeError, ValueError) as exc:
                    raise GitHubCollectorError("GitHub README 响应不是有效的 JSON") from exc
                if isinstance(rj, dict) and rj.get("encoding") == "base64" and rj.get("content"):
                    try:
                        decoded = base64.b64decode(str(rj["content"])).decode("utf-8", errors="replace")
                        readme_md = clean_github_markdown_for_reading(decoded, max_length=20000)
                    except Exception:
                        readme_md = ""
    except httpx.HTTPError as exc:
        raise GitHubCollectorError(f"请求 GitHub API 失败: {exc}") from exc

    license_info = repo_json.get("license") or {}
    owner_info = repo_json.get("owner") or {}
    return GitHubRepoOverview(
        repo=normalized,
        name=str(repo_json.get("name") or normalized.split("/")[-1]),
        description=str(repo_json.get("description") or "").strip(),
        readme_markdown=readme_md,
        stars=int(repo_json.get("stargazers_count") or 0),
        forks=int(repo_json.get("forks_count") or 0),
        is_fork=bool(repo_json.get("fork")),
        owner_login=str(owner_info.get("login") or normalized.split("/")[0]),
        license_name=str(license_info.get("spdx_id") or license_info.get("name") or ""),
    )


def fetch_github_releases(
    repo: str,
    *,
    include_prerelease: bool = False,
    tag_or_asset_prefix: str = "",
    limit: int = 10,
    timeout: float = 15.0,
) -> list[CollectedRelease]:
    normalized = normalize_github_repo(repo)
    url = f"https://api.github.com/repos/{normalized}/releases?per_page=30"

    try:
        with httpx.Client(timeout=timeout, follow_redirects=True) as client:
            resp = client.get(url, headers=_github_headers())
    except httpx.HTTPError as exc:
        raise GitHubCollectorError(f"请求 GitHub API 失败: {exc}") from exc

    if resp.status_code == 404:
        raise GitHubCollectorError(f"未找到 GitHub 仓库或无权访问: {normalized}")
    if resp.status_code == 403:
        raise GitHubCollectorError("GitHub API 速率受限，请配置 QMART_GITHUB_TOKEN 后重试")
    if resp.status_code >= 400:
        raise GitHubCollectorError(f"GitHub API 返回错误状态 {resp.status_code}")

    try:
        payload = resp.json()
    except (json.JSONDecodeError, ValueError) as exc:
        raise GitHubCollectorError("GitHub Release 响应不是有效的 JSON") from exc
    if not isinstance(payload, list):
        raise GitHubCollectorError("GitHub Release 响应格式异常")
    return parse_github_releases_payload(
        payload,
        include_prerelease=include_prerelease,
        tag_or_asset_prefix=tag_or_asset_prefix,
        limit=limit,
    )


def download_and_inspect_github_asset(
    asset_url: str,
    asset_name: str,
    *,
    timeout: float = 90.0,
) -> ParsedPackage:
    """Download a GitHub Release package asset into a bounded temp file and parse HAP/APP metadata & icon.

    SSRF guard: validates `https://`, allowlisted GitHub asset hosts, and public IP DNS targets
    before the initial request AND on every manual redirect hop (`follow_redirects=False`).
    """
    raw_suffix = Path(asset_name or "").suffix.lower()
    suffix = raw_suffix if raw_suffix in ARCHIVE_EXTENSIONS else ".hap"
    current_url = validate_github_download_url(asset_url)
    max_bytes = config.MAX_PACKAGE_UPLOAD_BYTES

    with tempfile.TemporaryDirectory(prefix="qmart-gh-") as tmp_dir:
        dest = Path(tmp_dir) / f"asset{suffix}"
        total = 0
        try:
            with httpx.Client(timeout=timeout, follow_redirects=False) as client:
                for _hop in range(_MAX_DOWNLOAD_REDIRECTS + 1):
                    with client.stream(
                        "GET",
                        current_url,
                        headers={"User-Agent": "Qmart-Store/0.2.0"},
                    ) as resp:
                        if resp.status_code in (301, 302, 303, 307, 308):
                            loc = (resp.headers.get("location") or "").strip()
                            if not loc:
                                raise GitHubCollectorError("GitHub 资产下载重定向缺少 Location 头")
                            current_url = validate_github_download_url(urljoin(current_url, loc))
                            continue

                        if resp.status_code >= 400:
                            raise GitHubCollectorError(f"下载 Release 资产失败 ({resp.status_code})")

                        with dest.open("wb") as fh:
                            for chunk in resp.iter_bytes(chunk_size=512 * 1024):
                                total += len(chunk)
                                if total > max_bytes:
                                    raise GitHubCollectorError("Release 安装包体积超过上限限制")
                                fh.write(chunk)
                        break
                else:
                    raise GitHubCollectorError("下载 Release 资产重定向次数过多")
        except GitHubCollectorError:
            raise
        except httpx.HTTPError as exc:
            raise GitHubCollectorError(f"下载 GitHub Release 资产失败: {exc}") from exc

        try:
            return inspect_package_file(dest, filename_hint=asset_name)
        except PackageParseError as exc:
            raise GitHubCollectorError(f"解析 Release 安装包失败: {exc}") from exc

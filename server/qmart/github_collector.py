from __future__ import annotations

import base64
import re
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx

from .config import GITHUB_TOKEN, MAX_PACKAGE_UPLOAD_BYTES
from .hap_parser import PackageParseError, ParsedPackage, inspect_package_file

PRIMARY_EXTENSIONS = (".hap", ".app", ".hsp")
ARCHIVE_EXTENSIONS = (".hap", ".app", ".hsp", ".zip")
REPO_RE = re.compile(r"^(?:https?://github\.com/)?([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$")


class GitHubCollectorError(RuntimeError):
    """Raised when fetching or parsing GitHub releases fails."""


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
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    return headers


def normalize_github_repo(raw: str) -> str:
    cleaned = raw.strip()
    match = REPO_RE.match(cleaned)
    if not match:
        raise GitHubCollectorError("GitHub 仓库格式无效，请使用 owner/repo 或 https://github.com/owner/repo")
    return f"{match.group(1)}/{match.group(2)}"


def derive_version_code(tag_or_version: str) -> int:
    nums = [int(x) for x in re.findall(r"\d+", tag_or_version)]
    if not nums:
        return 1
    major = nums[0] if len(nums) > 0 else 0
    minor = nums[1] if len(nums) > 1 else 0
    patch = nums[2] if len(nums) > 2 else 0
    build = nums[3] if len(nums) > 3 else 0
    return major * 1_000_000 + minor * 10_000 + patch * 100 + min(build, 99)


def _extract_version_name(tag: str, prefix: str = "") -> str:
    cleaned = tag.strip()
    if prefix and cleaned.lower().startswith(prefix.lower()):
        cleaned = cleaned[len(prefix) :].lstrip("-_/")
    m = re.search(r"v?(\d+(?:\.\d+)+(?:[-+][A-Za-z0-9.]+)?)", cleaned)
    if m:
        return m.group(1)
    return cleaned.lstrip("vV") or tag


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
                    release_notes=str(rel.get("body") or "").strip(),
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
            repo_json = repo_resp.json()

            readme_md = ""
            readme_resp = client.get(f"https://api.github.com/repos/{normalized}/readme", headers=headers)
            if readme_resp.status_code == 200:
                rj = readme_resp.json()
                if rj.get("encoding") == "base64" and rj.get("content"):
                    try:
                        decoded = base64.b64decode(str(rj["content"])).decode("utf-8", errors="replace")
                        readme_md = decoded[:20000].strip()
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

    payload = resp.json()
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
    """Download a GitHub Release package asset into a bounded temp file and parse HAP/APP metadata & icon."""
    suffix = Path(asset_name).suffix.lower() or ".hap"
    with tempfile.TemporaryDirectory(prefix="qmart-gh-") as tmp_dir:
        dest = Path(tmp_dir) / f"asset{suffix}"
        total = 0
        try:
            with httpx.Client(timeout=timeout, follow_redirects=True) as client:
                with client.stream("GET", asset_url, headers={"User-Agent": "Qmart-Store/0.2.0"}) as resp:
                    if resp.status_code >= 400:
                        raise GitHubCollectorError(f"下载 Release 资产失败 ({resp.status_code})")
                    with dest.open("wb") as fh:
                        for chunk in resp.iter_bytes(chunk_size=512 * 1024):
                            total += len(chunk)
                            if total > MAX_PACKAGE_UPLOAD_BYTES:
                                raise GitHubCollectorError("Release 安装包体积超过 512 MB 限制")
                            fh.write(chunk)
        except httpx.HTTPError as exc:
            raise GitHubCollectorError(f"下载 GitHub Release 资产失败: {exc}") from exc

        try:
            return inspect_package_file(dest, filename_hint=asset_name)
        except PackageParseError as exc:
            raise GitHubCollectorError(f"解析 Release 安装包失败: {exc}") from exc

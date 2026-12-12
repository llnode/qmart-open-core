"""Pydantic request/response schemas for Qmart Open Core API endpoints.

Organized by domain:
  - Auth & Users (`RegisterRequest`, `LoginRequest`, `UserOut`, Google OAuth)
  - Apps, Releases & Media (`AppSummaryOut`, `AppDetailOut`, `GitHubImportRequest`)
  - Explore & Storefront (`ExploreCardOut`, `StoreBanner*`, `AppReviews*`)
  - Ownership Claims & GitHub Actions OIDC (`AppClaim*`, `GitHubOidcClaim*`)
  - Push & Update Freshness (`WebPushSubscribeRequest`, `PushWatchAppRequest`, `AppUpdateHintRequest`)
  - Moderation, Volunteers, Email & Telemetry (`ModerationEventOut`, `Volunteer*`, `Telemetry*`)
  - Legal Compliance & Takedowns (`RegionInfoOut`, `Takedown*`)
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

_SAFE_EMAIL_RE = re.compile(r"^[^\s@<>\"',;\x00-\x1f]+@[^\s@<>\"',;\x00-\x1f]+\.[^\s@<>\"',;\x00-\x1f]{2,}$")


def _validate_email_syntax(v: str) -> str:
    cleaned = v.strip()
    if not _SAFE_EMAIL_RE.match(cleaned):
        raise ValueError("Invalid email address format")
    return cleaned


DeviceType = Literal["phone", "tablet", "pc_2in1"]
VideoDeviceType = Literal["phone", "tablet", "pc_2in1", "universal"]
AppStatus = Literal["draft", "pending_review", "published", "rejected", "unpublished"]


def _validate_non_blank(v: str, *, min_len: int = 1) -> str:
    cleaned = v.strip()
    if len(cleaned) < min_len:
        raise ValueError(f"Must contain at least {min_len} non-whitespace character(s)")
    return cleaned


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    username: str = Field(..., min_length=2, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    display_name: str = Field(..., min_length=1, max_length=120)
    password: str = Field(..., min_length=8, max_length=128)
    github_username: str | None = Field(default=None, max_length=100)

    @field_validator("email")
    @classmethod
    def _check_email(cls, v: str) -> str:
        return _validate_email_syntax(v)

    @field_validator("display_name")
    @classmethod
    def _check_display_name(cls, v: str) -> str:
        return _validate_non_blank(v, min_len=1)


class LoginRequest(BaseModel):
    email_or_username: str = Field(..., min_length=2, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class UserOut(BaseModel):
    id: int
    email: str
    username: str
    display_name: str
    role: str
    github_username: str | None = None
    avatar_url: str | None = None
    auth_provider: str = "email"
    created_at: datetime

    model_config = {"from_attributes": True}


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class GoogleLoginStartResponse(BaseModel):
    transaction_id: str
    authorization_url: str
    expires_at: int


class GoogleLoginPollRequest(BaseModel):
    transaction_id: str = Field(..., min_length=8, max_length=256)


class GoogleLoginPollResponse(BaseModel):
    status: Literal["pending", "complete"]
    access_token: str | None = None
    token_type: str | None = None
    user: UserOut | None = None


class PermissionItemOut(BaseModel):
    name: str
    label: str


class AppCreateRequest(BaseModel):
    bundle_name: str = Field(..., min_length=3, max_length=200)
    name: str = Field(..., min_length=1, max_length=120)
    subtitle: str = Field(default="", max_length=200)
    description: str = Field(default="", max_length=20000)
    category: str = Field(default="效率工具", max_length=64)
    icon_url: str | None = Field(default=None, max_length=500)
    hero_cover_url: str | None = Field(default=None, max_length=500)
    appgallery_url: str | None = Field(default=None, max_length=500)
    apptest_url: str | None = Field(default=None, max_length=500)
    appgallery_regions: list[str] | None = None
    apptest_regions: list[str] | None = None
    github_repo: str | None = Field(default=None, max_length=255)
    include_prerelease: bool = False
    supported_devices: list[DeviceType] = Field(default_factory=lambda: ["phone", "tablet", "pc_2in1"])

    @field_validator("name")
    @classmethod
    def _check_name(cls, v: str) -> str:
        return _validate_non_blank(v, min_len=1)


class GitHubImportRequest(BaseModel):
    app_id: int | None = None
    github_repo: str = Field(..., min_length=3, max_length=255)
    release_tag_prefix: str | None = Field(default=None, max_length=120)
    category: str = Field(default="效率工具", max_length=64)
    include_prerelease: bool = False
    auto_publish_github: bool = False
    appgallery_url: str | None = Field(default=None, max_length=500)
    apptest_url: str | None = Field(default=None, max_length=500)
    appgallery_regions: list[str] | None = None
    apptest_regions: list[str] | None = None


class AppUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    subtitle: str | None = Field(default=None, max_length=200)
    description: str | None = Field(default=None, max_length=20000)
    category: str | None = Field(default=None, max_length=64)
    icon_url: str | None = Field(default=None, max_length=500)
    hero_cover_url: str | None = Field(default=None, max_length=500)
    appgallery_url: str | None = Field(default=None, max_length=500)
    apptest_url: str | None = Field(default=None, max_length=500)
    appgallery_regions: list[str] | None = None
    apptest_regions: list[str] | None = None
    github_repo: str | None = Field(default=None, max_length=255)
    release_tag_prefix: str | None = Field(default=None, max_length=120)
    include_prerelease: bool | None = None
    supported_devices: list[DeviceType] | None = None


class ManualReleaseCreateRequest(BaseModel):
    tag_name: str = Field(..., min_length=1, max_length=120)
    version_name: str = Field(..., min_length=1, max_length=64)
    version_code: int = Field(default=1, ge=1)
    release_notes: str = Field(default="", max_length=20000)
    is_prerelease: bool = False
    asset_name: str = Field(..., min_length=1, max_length=255)
    asset_url: str = Field(..., min_length=5, max_length=1000)
    asset_size: int = Field(default=0, ge=0)
    sha256: str | None = Field(default=None, max_length=64)
    min_api_version: int | None = Field(default=None, ge=1)


class AppMediaOut(BaseModel):
    id: int
    media_kind: str
    device_type: str
    url: str
    poster_url: str | None = None
    mime_type: str
    file_size: int
    width: int
    height: int
    duration_sec: float | None = None
    sort_order: int
    created_at: datetime

    model_config = {"from_attributes": True}


class AppReleaseOut(BaseModel):
    id: int
    tag_name: str
    version_name: str
    version_code: int
    release_notes: str
    is_prerelease: bool
    asset_name: str
    asset_url: str
    asset_size: int
    sha256: str | None = None
    min_api_version: int | None = None
    package_kind: str = "hap"
    is_signed: bool = False
    source: str
    published_at: datetime | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AppSummaryOut(BaseModel):
    id: int
    slug: str
    bundle_name: str
    name: str
    subtitle: str
    category: str
    icon_url: str | None = None
    hero_cover_url: str | None = None
    hero_cover_source: str = "none"
    theme_color: str | None = None
    appgallery_url: str | None = None
    apptest_url: str | None = None
    appgallery_regions: list[str] = Field(default_factory=list)
    apptest_regions: list[str] = Field(default_factory=list)
    source_type: str = "github_release"
    github_repo: str | None = None
    release_tag_prefix: str | None = None
    supported_devices: list[str]
    min_api_version: int | None = None
    auto_publish_github: bool = False
    is_curated: bool = False
    is_claimed: bool = False
    claimed_at: datetime | None = None
    killer_score: int = 0
    is_killer_app: bool = False
    github_stars: int = 0
    github_forks: int = 0
    community_rating: float = 0.0
    user_rating_avg: float = 0.0
    user_rating_count: int = 0
    composite_rating: float = 0.0
    status: str
    review_note: str | None = None
    is_featured: bool
    featured_rank: int
    download_count: int
    developer_id: int | None = None
    developer_name: str
    developer_name_override: str | None = None
    owner_display_name: str | None = None
    owner_role: str | None = None
    latest_version: str | None = None
    published_at: datetime | None = None
    updated_at: datetime


class AppDetailOut(AppSummaryOut):
    description: str
    include_prerelease: bool
    is_recommended: bool = False
    featured_cover_url: str | None = None
    # Read-only release freshness metadata (always safe to expose without binary URLs
    # so crowdsourced GitHub release probes recognize already-indexed tags in Open Core).
    latest_release_tag: str | None = None
    latest_release_version: str | None = None
    permissions: list[PermissionItemOut]
    releases: list[AppReleaseOut]
    screenshots: dict[str, list[AppMediaOut]]
    videos: dict[str, list[AppMediaOut]]


class MediaReorderRequest(BaseModel):
    media_ids: list[int] = Field(..., min_length=1)


class AdminPublishRequest(BaseModel):
    is_featured: bool | None = None
    featured_rank: int | None = Field(default=None, ge=1, le=9999)
    auto_publish_github: bool | None = None
    review_note: str | None = Field(default=None, max_length=2000)


class AdminTrustedSourceRequest(BaseModel):
    auto_publish_github: bool


class AdminRejectRequest(BaseModel):
    review_note: str = Field(..., min_length=2, max_length=2000)


class AdminUnpublishRequest(BaseModel):
    review_note: str | None = Field(default=None, max_length=2000)


class GitHubSyncResponse(BaseModel):
    repo: str
    synced_count: int
    auto_published: bool = False
    releases: list[AppReleaseOut]


ExploreCardType = Literal[
    "hero_story",
    "hero_multi_dock",
    "video_spotlight",
    "compact_app_card",
    "spotlight_app",
    "screenshot_showcase",
    "app_list_shelf",
    "collection_grid",
    "horizontal_carousel",
    "two_column_pair",
    "rank_chart",
    "editorial_banner",
]


class ExploreCardCreateRequest(BaseModel):
    card_type: ExploreCardType
    eyebrow: str = Field(default="", max_length=80)
    title: str = Field(..., min_length=1, max_length=160)
    subtitle: str = Field(default="", max_length=300)
    cover_url: str | None = Field(default=None, max_length=500)
    video_url: str | None = Field(default=None, max_length=500)
    accent_color: str = Field(default="#0A59F7", max_length=32)
    target_devices: list[DeviceType] = Field(default_factory=lambda: ["phone", "tablet", "pc_2in1"])
    app_ids: list[int] = Field(default_factory=list)
    action_label: str = Field(default="", max_length=64)
    action_target: str = Field(default="", max_length=255)
    story_html: str | None = Field(default=None, max_length=100000)
    sort_order: int = Field(default=100, ge=0, le=9999)
    is_published: bool = True
    published_at: datetime | None = None


ExploreFeedBucket = Literal["today", "history_7d", "archived", "unpublished"]
ExploreCardSource = Literal["curated", "algorithmic"]
ExploreLiveSection = Literal["today", "history_7d"]


class ExploreCardUpdateRequest(BaseModel):
    card_type: ExploreCardType | None = None
    eyebrow: str | None = Field(default=None, max_length=80)
    title: str | None = Field(default=None, min_length=1, max_length=160)
    subtitle: str | None = Field(default=None, max_length=300)
    cover_url: str | None = Field(default=None, max_length=500)
    video_url: str | None = Field(default=None, max_length=500)
    accent_color: str | None = Field(default=None, max_length=32)
    target_devices: list[DeviceType] | None = None
    app_ids: list[int] | None = None
    action_label: str | None = Field(default=None, max_length=64)
    action_target: str | None = Field(default=None, max_length=255)
    story_html: str | None = Field(default=None, max_length=100000)
    sort_order: int | None = Field(default=None, ge=0, le=9999)
    is_published: bool | None = None
    published_at: datetime | None = None
    feed_section: ExploreLiveSection | None = None


class ExploreCardAppPreview(AppSummaryOut):
    preview_screenshots: list[AppMediaOut] = Field(default_factory=list)


class ExploreCardOut(BaseModel):
    id: int
    card_type: str
    eyebrow: str
    title: str
    subtitle: str
    cover_url: str | None = None
    video_url: str | None = None
    accent_color: str
    target_devices: list[str]
    app_ids: list[int]
    apps: list[ExploreCardAppPreview] = Field(default_factory=list)
    action_label: str = ""
    action_target: str = ""
    story_html: str | None = None
    sort_order: int
    is_published: bool
    published_at: datetime | None = None
    age_days: int = 0
    feed_bucket: ExploreFeedBucket = "today"
    source: ExploreCardSource = "curated"
    display_position: int | None = None
    section_position: int | None = None
    has_manual_order: bool = False
    created_at: datetime
    updated_at: datetime


class ExploreCardsReorderRequest(BaseModel):
    today_ids: list[int] | None = None
    history_ids: list[int] | None = None
    lang: str = Field(default="zh-Hans", max_length=24)


class ExploreFeedResponse(BaseModel):
    device: str
    cards: list[ExploreCardOut]
    today_cards: list[ExploreCardOut] = Field(default_factory=list)
    history_cards: list[ExploreCardOut] = Field(default_factory=list)
    categories: list[str]


class AdminAppUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    subtitle: str | None = Field(default=None, max_length=200)
    description: str | None = Field(default=None, max_length=20000)
    category: str | None = Field(default=None, max_length=64)
    icon_url: str | None = Field(default=None, max_length=500)
    hero_cover_url: str | None = Field(default=None, max_length=500)
    appgallery_url: str | None = Field(default=None, max_length=500)
    apptest_url: str | None = Field(default=None, max_length=500)
    appgallery_regions: list[str] | None = None
    apptest_regions: list[str] | None = None
    github_repo: str | None = Field(default=None, max_length=255)
    release_tag_prefix: str | None = Field(default=None, max_length=120)
    include_prerelease: bool | None = None
    supported_devices: list[DeviceType] | None = None
    developer_name_override: str | None = Field(default=None, max_length=120)
    is_featured: bool | None = None
    featured_rank: int | None = Field(default=None, ge=1, le=9999)
    auto_publish_github: bool | None = None
    status: AppStatus | None = None
    review_note: str | None = Field(default=None, max_length=2000)
    github_stars: int | None = Field(default=None, ge=0)
    github_forks: int | None = Field(default=None, ge=0)


class AppReviewCreateRequest(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    title: str = Field(default="", max_length=120)
    content: str = Field(default="", max_length=4000)
    device_type: Literal["phone", "tablet", "pc_2in1", "web"] = "phone"
    app_version: str = Field(default="", max_length=64)
    is_verified_download: bool = False


class AppReviewOut(BaseModel):
    id: int
    app_id: int
    user_id: int
    author_name: str
    author_avatar: str | None = None
    rating: int
    title: str
    content: str
    device_type: str
    app_version: str
    is_verified_download: bool
    is_flagged_anomaly: bool
    created_at: datetime
    updated_at: datetime


class AppReviewsSummaryOut(BaseModel):
    app_id: int
    composite_rating: float
    community_rating: float
    user_rating_avg: float
    user_rating_count: int
    github_stars: int = 0
    github_forks: int = 0
    has_github_source: bool = False
    distribution: dict[str, int]
    rating_policy_note: str
    reviews: list[AppReviewOut]


BannerScope = Literal["apps_top", "category_top"]


class StoreBannerCreateRequest(BaseModel):
    scope: BannerScope = "apps_top"
    category: str | None = Field(default=None, max_length=64)
    eyebrow: str = Field(default="重磅精选", max_length=80)
    title: str = Field(..., min_length=1, max_length=160)
    subtitle: str = Field(default="", max_length=300)
    cover_url: str | None = Field(default=None, max_length=500)
    video_url: str | None = Field(default=None, max_length=500)
    accent_color: str = Field(default="#0A59F7", max_length=32)
    app_id: int | None = None
    sort_order: int = Field(default=10, ge=0, le=9999)
    is_published: bool = True


class StoreBannerUpdateRequest(BaseModel):
    scope: BannerScope | None = None
    category: str | None = Field(default=None, max_length=64)
    eyebrow: str | None = Field(default=None, max_length=80)
    title: str | None = Field(default=None, min_length=1, max_length=160)
    subtitle: str | None = Field(default=None, max_length=300)
    cover_url: str | None = Field(default=None, max_length=500)
    video_url: str | None = Field(default=None, max_length=500)
    accent_color: str | None = Field(default=None, max_length=32)
    app_id: int | None = None
    sort_order: int | None = Field(default=None, ge=0, le=9999)
    is_published: bool | None = None


class StoreBannerOut(BaseModel):
    id: int
    scope: str
    category: str | None = None
    eyebrow: str
    title: str
    subtitle: str
    cover_url: str | None = None
    video_url: str | None = None
    accent_color: str
    app_id: int | None = None
    app: AppSummaryOut | None = None
    sort_order: int
    is_published: bool
    created_at: datetime
    updated_at: datetime


class CategoryCountItem(BaseModel):
    name: str
    count: int


class AppsHomeResponse(BaseModel):
    device: str
    hero_banners: list[StoreBannerOut]
    worth_trying: list[AppSummaryOut]
    fresh_apps: list[AppSummaryOut]
    popular_apps: list[AppSummaryOut]
    categories: list[CategoryCountItem]


class CategoryHubResponse(BaseModel):
    category: str
    device: str
    total_count: int
    hero_banners: list[StoreBannerOut]
    fresh_apps: list[AppSummaryOut]
    top_downloads: list[AppSummaryOut]
    top_rated: list[AppSummaryOut]


class AppRelatedResponse(BaseModel):
    app_id: int
    developer_name: str
    related_collections: list[ExploreCardOut]
    more_by_developer: list[AppSummaryOut]
    similar_apps: list[AppSummaryOut]


ClaimMethod = Literal["github_file", "github_release", "dns_txt", "hap_cert", "manual"]
ClaimStatus = Literal[
    "pending_proof",
    "needs_more_info",
    "pending_admin",
    "approved",
    "rejected",
    "expired",
    "revoked",
]
OfficialConfirmStatus = Literal["not_sent", "sent", "confirmed", "denied", "expired"]


class AppClaimStatusOut(BaseModel):
    app_id: int
    app_slug: str
    app_name: str
    github_repo: str | None = None
    bundle_name: str
    is_claimed: bool
    claimed_at: datetime | None = None
    owner_display_name: str
    supported_methods: list[ClaimMethod]


class AppClaimCreateRequest(BaseModel):
    method: ClaimMethod = "github_file"
    proof_detail: str = Field(default="", max_length=2000)
    proof_url: str | None = Field(default=None, max_length=500)


class AppClaimVerifyRequest(BaseModel):
    proof_detail: str | None = Field(default=None, max_length=2000)
    proof_url: str | None = Field(default=None, max_length=500)


class AppClaimReviewRequest(BaseModel):
    review_note: str = Field(default="", max_length=2000)


class AppClaimOfficialEmailRequest(BaseModel):
    official_email: str = Field(..., min_length=5, max_length=255)
    source_note: str = Field(..., min_length=2, max_length=200)
    note: str = Field(default="", max_length=1000)


class AppClaimOfficialDecisionRequest(BaseModel):
    decision: Literal["confirm", "deny"]
    note: str = Field(default="", max_length=1000)


class AppClaimRevokeRequest(BaseModel):
    reason: str = Field(..., min_length=2, max_length=2000)


class AppClaimOut(BaseModel):
    id: int
    app_id: int
    app_name: str
    app_slug: str
    github_repo: str | None = None
    bundle_name: str
    claimant_user_id: int
    claimant_name: str
    claimant_email: str
    method: str
    challenge_token: str
    proof_detail: str
    proof_url: str | None = None
    status: str
    expires_at: datetime
    verified_at: datetime | None = None
    review_note: str | None = None
    official_contact_email: str | None = None
    official_email_source: str | None = None
    official_confirm_status: str = "not_sent"
    official_confirm_sent_at: datetime | None = None
    official_confirm_expires_at: datetime | None = None
    official_confirmed_at: datetime | None = None
    official_confirm_note: str | None = None
    revoked_at: datetime | None = None
    revoke_reason: str | None = None
    auto_verified: bool = False
    requires_admin_only: bool = False
    verification_instructions: str = ""
    created_at: datetime
    updated_at: datetime


class AppClaimOfficialEmailResponse(BaseModel):
    claim: AppClaimOut
    email_sent: bool
    delivery_status: str
    delivery_detail: str
    confirm_url: str


class AppClaimOfficialPublicOut(BaseModel):
    app_name: str
    app_slug: str
    bundle_name: str
    github_repo: str | None = None
    claimant_name: str
    claimant_email_masked: str
    method: str
    challenge_token: str
    official_email_masked: str
    official_email_source: str
    official_confirm_status: str
    claim_status: str
    expires_at: datetime | None = None
    confirmed_at: datetime | None = None
    confirm_note: str | None = None
    can_respond: bool = False


class VapidPublicKeyOut(BaseModel):
    public_key: str
    subject: str


class InstalledBundleItem(BaseModel):
    bundle_name: str = Field(..., min_length=2, max_length=200)
    version_code: int = Field(default=0, ge=0)
    version_name: str = Field(default="", max_length=64)


class WebPushSubscribeRequest(BaseModel):
    client_id: str = Field(..., min_length=6, max_length=128)
    channel: Literal["webpush", "meow", "native"] = "webpush"
    endpoint: str | None = Field(default=None, max_length=1000)
    p256dh: str | None = Field(default=None, max_length=255)
    auth: str | None = Field(default=None, max_length=255)
    meow_nickname: str | None = Field(default=None, max_length=128)
    device_name: str = Field(default="", max_length=120)
    enabled: bool = True
    installed: list[InstalledBundleItem] | None = Field(default=None, max_length=200)


class MeowChallengeRequest(BaseModel):
    client_id: str = Field(..., min_length=6, max_length=128)
    nickname: str = Field(..., min_length=1, max_length=64)
    device_name: str = Field(default="", max_length=120)


class MeowChallengeOut(BaseModel):
    ok: bool = True
    client_id: str
    nickname: str
    expires_in_sec: int
    message: str = "验证码已发送到 MeoW，10 分钟内有效"


class MeowConfirmRequest(BaseModel):
    client_id: str = Field(..., min_length=6, max_length=128)
    code: str = Field(..., min_length=4, max_length=12)
    device_name: str = Field(default="", max_length=120)
    enabled: bool = True
    installed: list[InstalledBundleItem] | None = Field(default=None, max_length=200)


class PushUnsubscribeRequest(BaseModel):
    client_id: str = Field(..., min_length=6, max_length=128)


class PushStatusOut(BaseModel):
    configured: bool
    client_id: str
    channel: str = ""
    enabled: bool = False
    endpoint_host: str = ""
    meow_nickname: str = ""
    meow_verified: bool = False
    watched_count: int = 0
    last_notified_at: datetime | None = None


class SyncInstalledRequest(BaseModel):
    client_id: str = Field(..., min_length=4, max_length=128)
    device_name: str = Field(default="", max_length=120)
    installed: list[InstalledBundleItem] = Field(default_factory=list, max_length=200)


class PushWatchAppRequest(BaseModel):
    """Explicit opt-in per-app update watch for Open Core (replaces local package scanning)."""

    client_id: str = Field(..., min_length=4, max_length=128)
    slug_or_bundle: str = Field(..., min_length=1, max_length=200)
    action: Literal["watch", "unwatch"] = "watch"
    version_code: int = Field(default=0, ge=0)
    version_name: str = Field(default="", max_length=64)


class AvailableUpdateItem(BaseModel):
    app_id: int
    slug: str
    name: str
    bundle_name: str
    icon_url: str | None = None
    installed_version_name: str = ""
    installed_version_code: int = 0
    latest_version_name: str
    latest_version_code: int
    tag_name: str = ""
    release_notes: str = ""
    asset_url: str = ""
    asset_size: int = 0
    published_at: datetime | None = None


class SyncInstalledResponse(BaseModel):
    checked_count: int
    update_count: int
    updates: list[AvailableUpdateItem]


class AppUpdateHintRequest(BaseModel):
    observed_tag: str = Field(..., min_length=1, max_length=128)
    source: str = Field(default="client_probe", max_length=40)
    client_id: str | None = Field(default=None, max_length=128)


class AppCheckUpdateResponse(BaseModel):
    checked: bool
    updated: bool
    reason: str
    latest_version: str = ""
    latest_version_code: int = 0
    new_releases_count: int = 0
    notified_count: int = 0
    app: AppDetailOut


class QmartLatestReleaseOut(BaseModel):
    repo: str
    tag_name: str
    version_name: str
    version_code: int
    release_notes: str = ""
    html_url: str
    asset_name: str = ""
    asset_url: str = ""
    asset_size: int = 0
    sha256: str | None = None
    published_at: str | None = None
    source: str = "github"


class ExploreCardStoryOut(BaseModel):
    card_id: int
    card_type: str
    title: str
    subtitle: str = ""
    cover_url: str | None = None
    video_url: str | None = None
    accent_color: str = "#0A59F7"
    published_at: datetime | None = None
    reading_minutes: int = 2
    story_html: str
    apps: list[ExploreCardAppPreview] = Field(default_factory=list)


class ModerationEventOut(BaseModel):
    id: int
    app_id: int | None = None
    app_slug: str = ""
    app_name: str = ""
    github_repo: str | None = None
    category: str
    action: str
    reason: str
    evidence_json: str = "[]"
    score: float = 0.0
    trigger_source: str = ""
    resolved_at: datetime | None = None
    resolved_by_user_id: int | None = None
    resolution_note: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ModerationEventResolveRequest(BaseModel):
    note: str = Field(default="", max_length=1000)


class AdminFlaggedReviewOut(BaseModel):
    id: int
    app_id: int
    app_name: str
    app_slug: str
    user_id: int
    author_name: str
    author_email: str = ""
    rating: int
    title: str
    content: str
    device_type: str
    app_version: str
    trust_weight: float
    is_verified_download: bool
    is_flagged_anomaly: bool
    status: str
    created_at: datetime
    updated_at: datetime


class AdminReviewModerateRequest(BaseModel):
    note: str = Field(default="", max_length=1000)


class AdminReviewQueuesSummaryOut(BaseModel):
    pending_apps_count: int = 0
    pending_claims_count: int = 0
    pending_moderation_count: int = 0
    pending_reviews_count: int = 0
    pending_takedowns_count: int = 0
    total_pending_count: int = 0


class ModerationScanResponse(BaseModel):
    scanned: int
    flagged: int
    taken_down: int
    dry_run: bool
    findings: list[dict[str, object]] = Field(default_factory=list)


class ClientHeartbeatRequest(BaseModel):
    client_id: str = Field(..., min_length=4, max_length=128)
    device_type: str = Field(default="phone", max_length=24)
    device_name: str = Field(default="", max_length=120)
    app_version: str = Field(default="", max_length=32)
    version_code: int = Field(default=0, ge=0)
    os_version: str = Field(default="", max_length=64)
    locale: str = Field(default="zh-Hans", max_length=32)
    client_ip: str = Field(default="", max_length=64)


class ClientHeartbeatResponse(BaseModel):
    ok: bool = True
    recorded: bool = True
    launch_count: int = 1
    client_ip: str = ""
    country_code: str = ""


class ClientDeviceSummaryOut(BaseModel):
    client_id_masked: str
    device_type: str
    device_name: str
    app_version: str
    version_code: int
    os_version: str
    locale: str
    last_ip: str = ""
    country_code: str = ""
    launch_count: int
    first_seen_at: datetime
    last_seen_at: datetime


class CountryInstallStatItem(BaseModel):
    country_code: str
    count: int
    active_7d: int = 0


class DailyInstallTrendItem(BaseModel):
    date: str
    new_installs: int
    active_devices: int


class AdminInstallStatsResponse(BaseModel):
    total_unique_devices: int
    native_heartbeat_devices: int
    push_registered_devices: int
    active_today: int
    active_7d: int
    active_30d: int
    total_launches: int
    store_total_app_downloads: int
    qmart_github_downloads: int
    known_country_count: int = 0
    by_device_type: dict[str, int]
    by_version: list[dict[str, object]]
    by_country: list[CountryInstallStatItem] = Field(default_factory=list)
    daily_trend_14d: list[DailyInstallTrendItem]
    recent_devices: list[ClientDeviceSummaryOut]


# ===== Qmart Community Volunteer Lifecycle Schemas =====


class VolunteerInviteCreateRequest(BaseModel):
    email: str | None = Field(default=None, max_length=255)
    invited_name: str = Field(default="", max_length=120)
    note: str = Field(default="", max_length=1000)
    expires_in_days: int = Field(default=7, ge=1, le=30)


class VolunteerInviteOut(BaseModel):
    id: int
    token: str
    invite_code: str
    invite_url: str
    email: str | None = None
    invited_name: str = ""
    note: str = ""
    status: str
    invited_by_name: str = ""
    accepted_by_name: str | None = None
    accepted_by_email: str | None = None
    expires_at: datetime
    accepted_at: datetime | None = None
    revoked_at: datetime | None = None
    created_at: datetime


class VolunteerInvitePreviewOut(BaseModel):
    valid: bool
    status: str
    invite_code: str
    invited_name: str = ""
    email_bound: bool = False
    masked_email: str | None = None
    inviter_name: str = ""
    note: str = ""
    expires_at: datetime
    reason: str = ""


class VolunteerRegisterAcceptRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    username: str = Field(..., min_length=2, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    display_name: str = Field(..., min_length=1, max_length=120)
    password: str = Field(..., min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def _check_email(cls, v: str) -> str:
        return _validate_email_syntax(v)


class VolunteerOffboardRequest(BaseModel):
    reason: str = Field(default="", max_length=1000)


class VolunteerMemberOut(BaseModel):
    membership_id: int
    user_id: int
    email: str
    username: str
    display_name: str
    avatar_url: str | None = None
    role: str
    status: str  # active | offboarded
    title: str
    note: str = ""
    invited_by_name: str = ""
    joined_at: datetime
    offboarded_at: datetime | None = None
    offboard_type: str | None = None
    offboard_reason: str | None = None
    offboarded_by_name: str | None = None
    actions_count: int = 0


class StaffAuditLogOut(BaseModel):
    id: int
    actor_user_id: int | None = None
    actor_name: str
    actor_role: str
    action: str
    target_type: str
    target_id: int | None = None
    summary: str
    created_at: datetime

    model_config = {"from_attributes": True}


class VolunteerOverviewResponse(BaseModel):
    active_volunteers: list[VolunteerMemberOut]
    offboarded_volunteers: list[VolunteerMemberOut]
    invites: list[VolunteerInviteOut]
    recent_audit_logs: list[StaffAuditLogOut]


class VolunteerMeOut(BaseModel):
    user: UserOut
    is_volunteer: bool
    membership: VolunteerMemberOut | None = None
    recent_actions: list[StaffAuditLogOut] = Field(default_factory=list)


class VolunteerOffboardResponse(BaseModel):
    ok: bool = True
    message: str
    membership: VolunteerMemberOut


class AdminDeveloperRegistrationDayOut(BaseModel):
    date: str
    count: int = 0
    developers: int = 0


class AdminDeveloperItemOut(BaseModel):
    id: int
    email: str
    username: str
    display_name: str
    role: str
    auth_provider: str = "email"
    github_username: str | None = None
    avatar_url: str | None = None
    is_active: bool = True
    created_at: datetime
    apps_total: int = 0
    apps_published: int = 0
    apps_pending: int = 0
    apps_draft: int = 0
    claimed_apps_count: int = 0
    pending_claims_count: int = 0
    reviews_count: int = 0
    total_downloads: int = 0


class AdminDeveloperClaimSummaryOut(BaseModel):
    id: int
    app_id: int
    app_name: str
    app_slug: str
    method: str
    status: str
    created_at: datetime


class AdminDeveloperDetailOut(BaseModel):
    developer: AdminDeveloperItemOut
    apps: list[AppSummaryOut] = Field(default_factory=list)
    recent_claims: list[AdminDeveloperClaimSummaryOut] = Field(default_factory=list)


class AdminDevelopersOverviewOut(BaseModel):
    total_users: int = 0
    total_developers: int = 0
    total_volunteers: int = 0
    total_admins: int = 0
    active_users: int = 0
    disabled_users: int = 0
    registered_today: int = 0
    registered_7d: int = 0
    registered_30d: int = 0
    developers_with_apps: int = 0
    developers_with_published_apps: int = 0
    developers_with_claimed_apps: int = 0
    by_auth_provider: dict[str, int] = Field(default_factory=dict)
    daily_registrations_14d: list[AdminDeveloperRegistrationDayOut] = Field(default_factory=list)
    developers: list[AdminDeveloperItemOut] = Field(default_factory=list)


class AdminDeveloperUpdateRequest(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    github_username: str | None = Field(default=None, max_length=100)
    is_active: bool | None = None
    revoke_sessions: bool = False
    reason: str | None = Field(default=None, max_length=500)


class AdminReviewHistoryItemOut(BaseModel):
    id: str
    source: str  # "staff_review" | "auto_moderation" | "status_snapshot"
    outcome: str  # "approved" | "rejected" | "unpublished" | "blocked"
    app_id: int | None = None
    app_name: str
    app_slug: str | None = None
    bundle_name: str | None = None
    github_repo: str | None = None
    current_status: str | None = None
    category: str | None = None
    actor_name: str
    actor_role: str
    reason: str = ""
    trigger_source: str | None = None
    created_at: datetime


class AdminReviewHistoryOut(BaseModel):
    total: int = 0
    approved_count: int = 0
    rejected_count: int = 0
    unpublished_count: int = 0
    blocked_count: int = 0
    items: list[AdminReviewHistoryItemOut] = Field(default_factory=list)


EmailTemplateKey = Literal["app_published", "app_claimed"]


class EmailLocaleOptionOut(BaseModel):
    locale: str
    name: str


class AdminEmailDeliveryLogOut(BaseModel):
    id: int
    app_id: int | None = None
    app_name: str = ""
    recipient_email: str
    template_key: str
    locale: str
    subject: str
    status: str
    provider_message_id: str | None = None
    error_detail: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AdminEmailSettingsOut(BaseModel):
    provider: str = "cloudflare"
    cloudflare_account_id: str = ""
    api_token_configured: bool = False
    api_token_preview: str = ""
    sending_domain: str = "example.com"
    from_email: str = "noreply@example.com"
    from_name: str = "Qmart Open Core"
    reply_to_email: str = "noreply@example.com"
    default_locale: str = "auto"
    auto_send_on_publish: bool = False
    auto_send_on_claim: bool = False
    updated_at: datetime | None = None
    supported_locales: list[EmailLocaleOptionOut] = Field(default_factory=list)
    recent_logs: list[AdminEmailDeliveryLogOut] = Field(default_factory=list)


class AdminEmailSettingsUpdateRequest(BaseModel):
    cloudflare_account_id: str | None = Field(default=None, max_length=128)
    cloudflare_api_token: str | None = Field(default=None, max_length=512)
    clear_api_token: bool = False
    sending_domain: str | None = Field(default=None, max_length=255)
    from_email: str | None = Field(default=None, max_length=255)
    from_name: str | None = Field(default=None, max_length=120)
    reply_to_email: str | None = Field(default=None, max_length=255)
    default_locale: str | None = Field(default=None, max_length=16)
    auto_send_on_publish: bool | None = None
    auto_send_on_claim: bool | None = None


class AdminEmailPreviewRequest(BaseModel):
    template_key: EmailTemplateKey = "app_published"
    locale: str = Field(default="zh-Hans", max_length=16)
    app_id: int | None = None
    developer_name: str | None = Field(default=None, max_length=120)
    app_name: str | None = Field(default=None, max_length=120)
    version_name: str | None = Field(default=None, max_length=64)
    is_featured: bool = False
    claim_method: ClaimMethod = "github_file"
    review_note: str | None = Field(default=None, max_length=500)


class AdminEmailPreviewOut(BaseModel):
    locale: str
    subject: str
    preheader: str
    html: str
    text: str


class AdminEmailVerifyOut(BaseModel):
    valid: bool
    status: str = ""
    discovered_account_id: str | None = None
    detail: str = ""


class AdminEmailTestRequest(BaseModel):
    to_email: str = Field(..., min_length=5, max_length=255)
    template_key: EmailTemplateKey = "app_published"
    locale: str = Field(default="zh-Hans", max_length=16)
    is_featured: bool = False
    claim_method: ClaimMethod = "github_file"


class AdminEmailTestOut(BaseModel):
    ok: bool
    locale: str
    subject: str
    message_id: str | None = None
    detail: str = ""


class TelemetryOptOutRequest(BaseModel):
    client_id: str = Field(..., min_length=4, max_length=128)


class TelemetryOptOutResponse(BaseModel):
    ok: bool = True
    scrubbed: bool = False
    detail: str = ""


class RegionInfoOut(BaseModel):
    edition: Literal["qmart", "open_core"] = "qmart"
    country_code: str = "UNKNOWN"
    service_available: bool = True
    mainland_china_restricted: bool = False
    notice: str = ""


TakedownReportType = Literal["dmca", "trademark", "malware", "illegal_content", "privacy"]
TakedownResolutionStatus = Literal["under_review", "taken_down", "rejected", "counter_notice"]


class TakedownCreateRequest(BaseModel):
    app_slug: str = Field(default="", max_length=128)
    report_type: TakedownReportType = "dmca"
    reporter_name: str = Field(..., min_length=2, max_length=120)
    reporter_email: str = Field(..., min_length=5, max_length=255)
    reporter_org: str = Field(default="", max_length=160)
    copyrighted_work: str = Field(default="", max_length=4000)
    infringing_url: str = Field(default="", max_length=600)
    description: str = Field(..., min_length=10, max_length=6000)
    statement_good_faith: bool = False
    statement_accuracy: bool = False
    signature: str = Field(default="", max_length=160)

    @field_validator("reporter_email")
    @classmethod
    def _check_reporter_email(cls, v: str) -> str:
        return _validate_email_syntax(v)

    @field_validator("reporter_name")
    @classmethod
    def _check_reporter_name(cls, v: str) -> str:
        return _validate_non_blank(v, min_len=2)

    @field_validator("description")
    @classmethod
    def _check_description(cls, v: str) -> str:
        return _validate_non_blank(v, min_len=10)


class TakedownPublicOut(BaseModel):
    reference_id: str
    app_slug: str
    report_type: str
    status: str
    reporter_email_masked: str
    resolution_note: str | None = None
    created_at: datetime
    resolved_at: datetime | None = None


class TakedownAdminOut(BaseModel):
    id: int
    reference_id: str
    app_id: int | None = None
    app_slug: str
    report_type: str
    reporter_name: str
    reporter_email: str
    reporter_org: str
    copyrighted_work: str
    infringing_url: str
    description: str
    statement_good_faith: bool
    statement_accuracy: bool
    signature: str
    status: str
    resolution_note: str | None = None
    created_at: datetime
    resolved_at: datetime | None = None


class TakedownResolveRequest(BaseModel):
    decision: TakedownResolutionStatus
    resolution_note: str = Field(default="", max_length=4000)
    # Optional explicit app linkage when a reporter submitted only an infringing_url.
    app_id: int | None = None


class GitHubOidcClaimRequest(BaseModel):
    app_slug: str = Field(..., min_length=1, max_length=128)
    oidc_token: str = Field(..., min_length=32, max_length=16384)
    tag_name: str | None = Field(default=None, max_length=128)
    appgallery_url: str | None = Field(default=None, max_length=500)
    apptest_url: str | None = Field(default=None, max_length=500)
    appgallery_regions: list[str] | None = None
    apptest_regions: list[str] | None = None


class GitHubOidcClaimResponse(BaseModel):
    ok: bool = True
    app_id: int
    app_slug: str
    github_repo: str
    repository_owner: str
    claimed: bool = True
    release_synced: bool = False
    latest_version: str = ""
    detail: str = ""

"""SQLAlchemy ORM models for Qmart Open Core.

Domain groups:
  1. Accounts & RBAC: `User`, `VolunteerInvite`, `VolunteerMembership`, `StaffAuditLog`
  2. Catalog & Releases: `AppListing`, `AppRelease`, `AppMedia`, `AppUpdateEvent`
  3. Storefront & Discovery: `ExploreCard`, `ExploreAlgoCardConfig`, `StoreBanner`
  4. Governance & Trust: `AppClaimRequest`, `AppReview`, `AppModerationEvent`, `TakedownRequest`
  5. Privacy-First Telemetry & Notifications: `ClientInstall`, `PushSubscription`,
     `EmailNotificationSettings`, `EmailDeliveryLog`
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import BigInteger, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from . import config as _config
from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="developer", nullable=False)  # developer | volunteer | admin
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    token_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    github_username: Mapped[str | None] = mapped_column(String(100), nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    google_subject: Mapped[str | None] = mapped_column(String(255), unique=True, index=True, nullable=True)
    auth_provider: Mapped[str] = mapped_column(String(32), default="email", nullable=False)  # email | google | both
    preferred_locale: Mapped[str | None] = mapped_column(String(16), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    apps: Mapped[list["AppListing"]] = relationship(
        "AppListing",
        back_populates="developer",
        foreign_keys="AppListing.developer_id",
    )


class AppListing(Base):
    __tablename__ = "app_listings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    developer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    bundle_name: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    subtitle: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    i18n_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    category: Mapped[str] = mapped_column(String(64), default="效率工具", index=True, nullable=False)
    icon_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    hero_cover_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    hero_cover_source: Mapped[str] = mapped_column(String(16), default="none", nullable=False)  # none | generated | custom
    source_type: Mapped[str] = mapped_column(String(32), default="github_release", nullable=False)  # github_release | manual_upload
    github_repo: Mapped[str | None] = mapped_column(String(255), nullable=True)  # owner/repo
    # Immutable GitHub numeric repository ID bound on first verified OIDC claim (prevents repo-jacking).
    github_repo_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    release_tag_prefix: Mapped[str | None] = mapped_column(String(120), nullable=True)
    include_prerelease: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    supported_devices_csv: Mapped[str] = mapped_column(String(120), default="phone,tablet,pc_2in1", nullable=False)
    permissions_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    min_api_version: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Admin-controlled trusted GitHub source, curation, discovery & ownership claim flags
    auto_publish_github: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_curated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_claimed: Mapped[bool] = mapped_column(Boolean, default=False, index=True, nullable=False)
    claimed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    claimed_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    killer_score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_killer_app: Mapped[bool] = mapped_column(Boolean, default=False, index=True, nullable=False)
    github_stars: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    github_forks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    community_rating: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    user_rating_avg: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    user_rating_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    composite_rating: Mapped[float] = mapped_column(Float, default=0.0, index=True, nullable=False)
    developer_name_override: Mapped[str | None] = mapped_column(String(120), nullable=True)
    theme_color: Mapped[str | None] = mapped_column(String(16), nullable=True)
    appgallery_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    apptest_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    appgallery_regions_csv: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    apptest_regions_csv: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    github_etag: Mapped[str | None] = mapped_column(String(128), nullable=True)

    # draft | pending_review | published | rejected | unpublished
    status: Mapped[str] = mapped_column(String(32), default="draft", index=True, nullable=False)
    review_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False, index=True, nullable=False)
    featured_rank: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    download_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    developer: Mapped[User] = relationship(
        "User",
        back_populates="apps",
        foreign_keys=[developer_id],
    )
    claimed_by: Mapped[User | None] = relationship("User", foreign_keys=[claimed_by_user_id])
    releases: Mapped[list["AppRelease"]] = relationship(
        "AppRelease",
        back_populates="app",
        cascade="all, delete-orphan",
        # Order newest published_at first; break equal/null timestamp ties by newest row id.
        order_by="desc(AppRelease.published_at), AppRelease.id.desc()",
    )
    media_items: Mapped[list["AppMedia"]] = relationship(
        "AppMedia",
        back_populates="app",
        cascade="all, delete-orphan",
        order_by="AppMedia.sort_order.asc(), AppMedia.id.asc()",
    )


class AppRelease(Base):
    __tablename__ = "app_releases"
    __table_args__ = (UniqueConstraint("app_id", "tag_name", "asset_name", name="uq_app_release_tag_asset"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    app_id: Mapped[int] = mapped_column(ForeignKey("app_listings.id", ondelete="CASCADE"), index=True, nullable=False)
    github_release_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    tag_name: Mapped[str] = mapped_column(String(120), nullable=False)
    version_name: Mapped[str] = mapped_column(String(64), nullable=False)
    version_code: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    release_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    release_notes_i18n_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    is_prerelease: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    asset_name: Mapped[str] = mapped_column(String(255), nullable=False)
    asset_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    asset_size: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    min_api_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    package_kind: Mapped[str] = mapped_column(String(16), default="hap", nullable=False)
    is_signed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    local_file_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    source: Mapped[str] = mapped_column(String(32), default="github_release", nullable=False)  # github_release | manual_upload

    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    app: Mapped[AppListing] = relationship("AppListing", back_populates="releases")


class AppMedia(Base):
    __tablename__ = "app_media"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    app_id: Mapped[int] = mapped_column(ForeignKey("app_listings.id", ondelete="CASCADE"), index=True, nullable=False)
    media_kind: Mapped[str] = mapped_column(String(16), index=True, nullable=False)  # image | video
    device_type: Mapped[str] = mapped_column(String(16), index=True, nullable=False)  # phone | tablet | pc_2in1 | universal
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    poster_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    mime_type: Mapped[str] = mapped_column(String(64), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    width: Mapped[int] = mapped_column(Integer, nullable=False)
    height: Mapped[int] = mapped_column(Integer, nullable=False)
    duration_sec: Mapped[float | None] = mapped_column(Float, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    app: Mapped[AppListing] = relationship("AppListing", back_populates="media_items")


class ExploreCard(Base):
    """Modular AppGallery / Apple App Store style editorial recommendation unit."""

    __tablename__ = "explore_cards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # hero_story | spotlight_app | app_list_shelf | collection_grid | horizontal_carousel | rank_chart | editorial_banner
    card_type: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    eyebrow: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    subtitle: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    i18n_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    cover_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    video_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    accent_color: Mapped[str] = mapped_column(String(32), default="#0A59F7", nullable=False)
    target_devices_csv: Mapped[str] = mapped_column(String(80), default="phone,tablet,pc_2in1", nullable=False)
    app_ids_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    action_label: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    action_target: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    story_html: Mapped[str | None] = mapped_column(Text, nullable=True)
    i18n_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=100, index=True, nullable=False)
    history_sort_order: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class ExploreAlgoCardConfig(Base):
    """Admin ordering, section placement, and visibility overrides for algorithmic Explore cards (-101..-108)."""

    __tablename__ = "explore_algo_card_configs"

    slot_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=1000, nullable=False)
    feed_section: Mapped[str] = mapped_column(String(24), default="today", nullable=False)  # today | history_7d
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    has_custom_order: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class AppClaimRequest(Base):
    """Ownership verification & claiming workflow for community-curated apps."""

    __tablename__ = "app_claim_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    app_id: Mapped[int] = mapped_column(ForeignKey("app_listings.id", ondelete="CASCADE"), index=True, nullable=False)
    claimant_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    # github_file | github_release | dns_txt | hap_cert | manual
    method: Mapped[str] = mapped_column(String(32), default="github_file", nullable=False)
    challenge_token: Mapped[str] = mapped_column(String(96), unique=True, index=True, nullable=False)
    proof_detail: Mapped[str] = mapped_column(Text, default="", nullable=False)
    proof_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # pending_proof | needs_more_info | pending_admin | approved | rejected | expired | revoked
    status: Mapped[str] = mapped_column(String(32), default="pending_proof", index=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reviewed_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    review_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Out-of-band official developer email confirmation (for manual / hap_cert claims)
    official_contact_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    official_email_source: Mapped[str | None] = mapped_column(String(200), nullable=True)
    official_confirm_token: Mapped[str | None] = mapped_column(String(96), unique=True, index=True, nullable=True)
    # not_sent | sent | confirmed | denied | expired
    official_confirm_status: Mapped[str] = mapped_column(String(24), default="not_sent", nullable=False)
    official_confirm_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    official_confirm_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    official_confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    official_confirm_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Ownership snapshot & revocation audit trail
    previous_owner_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    previous_developer_name_override: Mapped[str | None] = mapped_column(String(120), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    revoke_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    app: Mapped[AppListing] = relationship("AppListing")
    claimant: Mapped[User] = relationship("User", foreign_keys=[claimant_user_id])
    reviewer: Mapped[User | None] = relationship("User", foreign_keys=[reviewed_by_user_id])


class AppReview(Base):
    """User rating & review with anti-shill human-factor trust weight."""

    __tablename__ = "app_reviews"
    __table_args__ = (UniqueConstraint("app_id", "user_id", name="uq_app_review_app_user"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    app_id: Mapped[int] = mapped_column(ForeignKey("app_listings.id", ondelete="CASCADE"), index=True, nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)  # 1..5
    title: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    content: Mapped[str] = mapped_column(Text, default="", nullable=False)
    device_type: Mapped[str] = mapped_column(String(24), default="phone", nullable=False)
    app_version: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    trust_weight: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    is_verified_download: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_flagged_anomaly: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="published", index=True, nullable=False)  # published | hidden
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    app: Mapped[AppListing] = relationship("AppListing")
    user: Mapped[User] = relationship("User")


class StoreBanner(Base):
    """Admin-configurable multi-item Featured Hero Banners for Apps Home & per-Category pages."""

    __tablename__ = "store_banners"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # apps_top | category_top
    scope: Mapped[str] = mapped_column(String(32), default="apps_top", index=True, nullable=False)
    category: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    eyebrow: Mapped[str] = mapped_column(String(80), default="重磅精选", nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    subtitle: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    i18n_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    cover_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    accent_color: Mapped[str] = mapped_column(String(32), default="#0A59F7", nullable=False)
    app_id: Mapped[int | None] = mapped_column(ForeignKey("app_listings.id", ondelete="SET NULL"), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=10, index=True, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    app: Mapped[AppListing | None] = relationship("AppListing")


class PushSubscription(Base):
    """WebPush (RFC 8291 VAPID), MeoW (HarmonyOS push), and native client update-watch subscriptions."""

    __tablename__ = "push_subscriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    client_id: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    channel: Mapped[str] = mapped_column(String(24), default="webpush", index=True, nullable=False)  # webpush | meow | native
    endpoint: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    p256dh: Mapped[str | None] = mapped_column(String(255), nullable=True)
    auth: Mapped[str | None] = mapped_column(String(255), nullable=True)
    meow_nickname: Mapped[str | None] = mapped_column(String(128), nullable=True)
    meow_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    meow_pending_nickname: Mapped[str | None] = mapped_column(String(128), nullable=True)
    meow_challenge_code_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    meow_challenge_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    meow_challenge_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    meow_challenge_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    device_name: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    watched_bundles_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)
    last_notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class AppUpdateEvent(Base):
    """Audit log of newly detected upstream app releases for push notifications & badges."""

    __tablename__ = "app_update_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    app_id: Mapped[int] = mapped_column(ForeignKey("app_listings.id", ondelete="CASCADE"), index=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(120), nullable=False)
    app_name: Mapped[str] = mapped_column(String(120), nullable=False)
    bundle_name: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    old_version: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    new_version: Mapped[str] = mapped_column(String(64), nullable=False)
    version_code: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    tag_name: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)


class AppModerationEvent(Base):
    """Audit trail for anti-poisoning text/image takedowns and anti-forgery rejections."""

    __tablename__ = "app_moderation_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    app_id: Mapped[int | None] = mapped_column(ForeignKey("app_listings.id", ondelete="SET NULL"), index=True, nullable=True)
    app_slug: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    app_name: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    github_repo: Mapped[str | None] = mapped_column(String(255), nullable=True)
    category: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    action: Mapped[str] = mapped_column(String(32), index=True, nullable=False)  # block | takedown | review_needed
    reason: Mapped[str] = mapped_column(Text, default="", nullable=False)
    evidence_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    trigger_source: Mapped[str] = mapped_column(String(64), default="runtime", nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    resolved_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)


class ClientInstall(Base):
    """Anonymous Qmart native client device install & activity telemetry."""

    __tablename__ = "client_installs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    client_id: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    device_type: Mapped[str] = mapped_column(String(24), default="phone", index=True, nullable=False)  # phone | tablet | pc_2in1 | unknown
    device_name: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    app_version: Mapped[str] = mapped_column(String(32), default="", index=True, nullable=False)
    version_code: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    os_version: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    locale: Mapped[str] = mapped_column(String(32), default="zh-Hans", nullable=False)
    last_ip: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    last_ip_recorded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    country_code: Mapped[str] = mapped_column(String(8), default="", index=True, nullable=False)
    # Persisted opt-out flag so late retries from a client do not re-store IP data.
    opted_out: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    launch_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)


class TakedownRequest(Base):
    """DMCA & EU DSA Notice-and-Action legal takedown / abuse report record."""

    __tablename__ = "takedown_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reference_id: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    app_id: Mapped[int | None] = mapped_column(ForeignKey("app_listings.id", ondelete="SET NULL"), nullable=True, index=True)
    app_slug: Mapped[str] = mapped_column(String(128), default="", index=True, nullable=False)
    report_type: Mapped[str] = mapped_column(String(32), default="dmca", index=True, nullable=False)  # dmca | trademark | malware | illegal_content | privacy
    reporter_name: Mapped[str] = mapped_column(String(120), nullable=False)
    reporter_email: Mapped[str] = mapped_column(String(255), nullable=False)
    reporter_org: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    copyrighted_work: Mapped[str] = mapped_column(Text, default="", nullable=False)
    infringing_url: Mapped[str] = mapped_column(String(600), default="", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    statement_good_faith: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    statement_accuracy: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    signature: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="submitted", index=True, nullable=False)  # submitted | under_review | taken_down | rejected | counter_notice
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolved_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class VolunteerInvite(Base):
    """Admin-issued single-use invitation to join as a Qmart Community Volunteer."""

    __tablename__ = "volunteer_invites"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    token: Mapped[str] = mapped_column(String(96), unique=True, index=True, nullable=False)
    invite_code: Mapped[str] = mapped_column(String(24), unique=True, index=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), index=True, nullable=True)
    invited_name: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    # pending | accepted | revoked | expired
    status: Mapped[str] = mapped_column(String(24), default="pending", index=True, nullable=False)
    invited_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    accepted_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)

    invited_by: Mapped[User | None] = relationship("User", foreign_keys=[invited_by_user_id])
    accepted_by: Mapped[User | None] = relationship("User", foreign_keys=[accepted_by_user_id])


class VolunteerMembership(Base):
    """Active & historical tenure record for Qmart Community Volunteers (supports offboarding & re-joining)."""

    __tablename__ = "volunteer_memberships"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    invite_id: Mapped[int | None] = mapped_column(ForeignKey("volunteer_invites.id", ondelete="SET NULL"), nullable=True)
    # active | offboarded
    status: Mapped[str] = mapped_column(String(24), default="active", index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(80), default="Qmart Community Volunteer", nullable=False)
    note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)
    offboarded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    offboarded_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    # admin_removed | self_resigned
    offboard_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    offboard_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    user: Mapped[User] = relationship("User", foreign_keys=[user_id])
    invite: Mapped[VolunteerInvite | None] = relationship("VolunteerInvite", foreign_keys=[invite_id])
    offboarded_by: Mapped[User | None] = relationship("User", foreign_keys=[offboarded_by_user_id])


class StaffAuditLog(Base):
    """Audit trail of admin and Qmart Community Volunteer operational actions."""

    __tablename__ = "staff_audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True)
    actor_name: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    actor_role: Mapped[str] = mapped_column(String(32), default="admin", index=True, nullable=False)
    action: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    target_type: Mapped[str] = mapped_column(String(32), default="app", nullable=False)
    target_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)


class EmailNotificationSettings(Base):
    """Singleton configuration for Cloudflare Email Sending notifications."""

    __tablename__ = "email_notification_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False, default=1)
    provider: Mapped[str] = mapped_column(String(32), default="cloudflare", nullable=False)
    cloudflare_account_id: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    cloudflare_api_token: Mapped[str] = mapped_column(String(512), default="", nullable=False)
    sending_domain: Mapped[str] = mapped_column(String(255), default=lambda: _config.CF_EMAIL_SENDING_DOMAIN, nullable=False)
    from_email: Mapped[str] = mapped_column(String(255), default=lambda: _config.CF_EMAIL_FROM_ADDRESS, nullable=False)
    from_name: Mapped[str] = mapped_column(String(120), default=lambda: _config.CF_EMAIL_FROM_NAME, nullable=False)
    reply_to_email: Mapped[str] = mapped_column(String(255), default=lambda: _config.CF_EMAIL_REPLY_TO, nullable=False)
    default_locale: Mapped[str] = mapped_column(String(16), default="auto", nullable=False)
    auto_send_on_publish: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    auto_send_on_claim: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    updated_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class EmailDeliveryLog(Base):
    """Audit log for transactional developer emails sent via Cloudflare Email Sending."""

    __tablename__ = "email_delivery_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    app_id: Mapped[int | None] = mapped_column(ForeignKey("app_listings.id", ondelete="SET NULL"), index=True, nullable=True)
    app_name: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    recipient_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True)
    recipient_email: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    template_key: Mapped[str] = mapped_column(String(64), default="app_published", index=True, nullable=False)
    locale: Mapped[str] = mapped_column(String(16), default="zh-Hans", nullable=False)
    subject: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    # sent | failed | skipped
    status: Mapped[str] = mapped_column(String(24), default="skipped", index=True, nullable=False)
    provider_message_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    error_detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)


class OidcConsumedJti(Base):
    """Persistent single-use JWT ID (jti) replay guard across multi-worker processes."""

    __tablename__ = "oidc_consumed_jtis"

    jti_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

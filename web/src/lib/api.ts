export function getApiBase(): string {
  const envBase = process.env.NEXT_PUBLIC_QMART_API_BASE;
  if (envBase !== undefined && envBase.trim() !== "") {
    return envBase.trim().replace(/\/$/, "");
  }
  if (typeof window !== "undefined") {
    const { hostname, port } = window.location;
    if ((hostname === "localhost" || hostname === "127.0.0.1") && port === "3000" && envBase === undefined) {
      return "http://localhost:8000";
    }
    return "";
  }
  return "";
}

export const API_BASE = getApiBase();

export type DeviceType = "phone" | "tablet" | "pc_2in1";
export type VideoDeviceType = DeviceType | "universal";

export interface UserInfo {
  id: number;
  email: string;
  username: string;
  display_name: string;
  role: "developer" | "volunteer" | "admin";
  github_username?: string | null;
  avatar_url?: string | null;
  auth_provider?: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: UserInfo;
}

export interface GoogleLoginStart {
  transaction_id: string;
  authorization_url: string;
  expires_at: number;
}

export interface GoogleLoginPoll {
  status: "pending" | "complete";
  access_token?: string | null;
  token_type?: string | null;
  user?: UserInfo | null;
}

export interface PermissionItem {
  name: string;
  label: string;
}

export interface AppMediaItem {
  id: number;
  media_kind: "image" | "video";
  device_type: VideoDeviceType;
  url: string;
  poster_url?: string | null;
  mime_type: string;
  file_size: number;
  width: number;
  height: number;
  duration_sec?: number | null;
  sort_order: number;
}

export interface AppReleaseItem {
  id: number;
  tag_name: string;
  version_name: string;
  version_code: number;
  release_notes: string;
  is_prerelease: boolean;
  asset_name: string;
  asset_url: string;
  asset_size: number;
  sha256?: string | null;
  min_api_version?: number | null;
  package_kind?: string;
  is_signed?: boolean;
  source: string;
  published_at?: string | null;
  created_at?: string;
}

export interface AppSummary {
  id: number;
  slug: string;
  bundle_name: string;
  name: string;
  subtitle: string;
  category: string;
  icon_url?: string | null;
  hero_cover_url?: string | null;
  hero_cover_source?: "none" | "generated" | "custom" | string;
  theme_color?: string | null;
  appgallery_url?: string | null;
  apptest_url?: string | null;
  appgallery_regions?: string[];
  apptest_regions?: string[];
  source_type?: string;
  github_repo?: string | null;
  release_tag_prefix?: string | null;
  supported_devices: string[];
  min_api_version?: number | null;
  auto_publish_github?: boolean;
  is_curated?: boolean;
  is_claimed?: boolean;
  claimed_at?: string | null;
  killer_score?: number;
  is_killer_app?: boolean;
  github_stars?: number;
  github_forks?: number;
  community_rating?: number;
  user_rating_avg?: number;
  user_rating_count?: number;
  composite_rating?: number;
  status: string;
  review_note?: string | null;
  is_featured: boolean;
  featured_rank: number;
  download_count: number;
  developer_id?: number | null;
  developer_name: string;
  developer_name_override?: string | null;
  owner_display_name?: string | null;
  owner_role?: string | null;
  latest_version?: string | null;
  published_at?: string | null;
  updated_at: string;
}

export interface AppDetail extends AppSummary {
  description: string;
  include_prerelease: boolean;
  is_recommended?: boolean;
  featured_cover_url?: string | null;
  permissions: PermissionItem[];
  releases: AppReleaseItem[];
  screenshots: Record<DeviceType, AppMediaItem[]>;
  videos: Record<VideoDeviceType, AppMediaItem[]>;
}

export type ClaimMethod = "github_file" | "github_release" | "dns_txt" | "hap_cert" | "manual";

export interface AppClaimStatus {
  app_id: number;
  app_slug: string;
  app_name: string;
  github_repo?: string | null;
  bundle_name: string;
  is_claimed: boolean;
  claimed_at?: string | null;
  owner_display_name: string;
  supported_methods: ClaimMethod[];
}

export type OfficialConfirmStatus = "not_sent" | "sent" | "confirmed" | "denied" | "expired";

export interface AppClaimItem {
  id: number;
  app_id: number;
  app_name: string;
  app_slug: string;
  github_repo?: string | null;
  bundle_name: string;
  claimant_user_id: number;
  claimant_name: string;
  claimant_email: string;
  method: ClaimMethod;
  challenge_token: string;
  proof_detail: string;
  proof_url?: string | null;
  status: "pending_proof" | "needs_more_info" | "pending_admin" | "approved" | "rejected" | "expired" | "revoked";
  expires_at: string;
  verified_at?: string | null;
  review_note?: string | null;
  official_contact_email?: string | null;
  official_email_source?: string | null;
  official_confirm_status?: OfficialConfirmStatus;
  official_confirm_sent_at?: string | null;
  official_confirm_expires_at?: string | null;
  official_confirmed_at?: string | null;
  official_confirm_note?: string | null;
  revoked_at?: string | null;
  revoke_reason?: string | null;
  auto_verified?: boolean;
  requires_admin_only?: boolean;
  verification_instructions: string;
  created_at: string;
  updated_at: string;
}

export interface AppClaimOfficialEmailResult {
  claim: AppClaimItem;
  email_sent: boolean;
  delivery_status: string;
  delivery_detail: string;
  confirm_url: string;
}

export interface AppClaimOfficialPublicInfo {
  app_name: string;
  app_slug: string;
  bundle_name: string;
  github_repo?: string | null;
  claimant_name: string;
  claimant_email_masked: string;
  method: ClaimMethod;
  challenge_token: string;
  official_email_masked: string;
  official_email_source: string;
  official_confirm_status: OfficialConfirmStatus;
  claim_status: string;
  expires_at?: string | null;
  confirmed_at?: string | null;
  confirm_note?: string | null;
  can_respond: boolean;
}

export interface AppReviewItem {
  id: number;
  app_id: number;
  user_id: number;
  author_name: string;
  author_avatar?: string | null;
  rating: number;
  title: string;
  content: string;
  device_type: string;
  app_version: string;
  is_verified_download: boolean;
  is_flagged_anomaly: boolean;
  created_at: string;
  updated_at: string;
}

export interface AppReviewsSummary {
  app_id: number;
  composite_rating: number;
  community_rating: number;
  user_rating_avg: number;
  user_rating_count: number;
  github_stars: number;
  github_forks: number;
  has_github_source: boolean;
  distribution: Record<string, number>;
  rating_policy_note: string;
  reviews: AppReviewItem[];
}

export interface StoreBannerItem {
  id: number;
  scope: "apps_top" | "category_top";
  category?: string | null;
  eyebrow: string;
  title: string;
  subtitle: string;
  cover_url?: string | null;
  accent_color: string;
  app_id?: number | null;
  app?: AppSummary | null;
  sort_order: number;
  is_published: boolean;
  created_at: string;
  updated_at: string;
}

export interface CategoryCountItem {
  name: string;
  count: number;
}

export interface AppsHomeData {
  device: string;
  hero_banners: StoreBannerItem[];
  worth_trying: AppSummary[];
  fresh_apps: AppSummary[];
  popular_apps: AppSummary[];
  categories: CategoryCountItem[];
}

export interface CategoryHubData {
  category: string;
  device: string;
  total_count: number;
  hero_banners: StoreBannerItem[];
  fresh_apps: AppSummary[];
  top_downloads: AppSummary[];
  top_rated: AppSummary[];
}

export interface ExploreCardFeedItem {
  id: number;
  card_type: string;
  eyebrow: string;
  title: string;
  subtitle: string;
  cover_url?: string | null;
  accent_color: string;
  target_devices: string[];
  app_ids: number[];
  apps: AppSummary[];
  action_label: string;
  action_target: string;
  sort_order: number;
  is_published: boolean;
  published_at?: string | null;
  age_days?: number;
  feed_bucket?: string;
  source?: "curated" | "algorithmic";
  display_position?: number | null;
  section_position?: number | null;
  has_manual_order?: boolean;
}

export interface AppRelatedData {
  app_id: number;
  developer_name: string;
  related_collections: ExploreCardFeedItem[];
  more_by_developer: AppSummary[];
  similar_apps: AppSummary[];
}

export interface ExploreCardStoryData {
  card_id: number;
  card_type: string;
  title: string;
  subtitle: string;
  cover_url?: string | null;
  accent_color: string;
  published_at?: string | null;
  reading_minutes: number;
  story_html: string;
  apps: AppSummary[];
}

export interface AdminInstallStats {
  total_unique_devices: number;
  native_heartbeat_devices: number;
  push_registered_devices: number;
  active_today: number;
  active_7d: number;
  active_30d: number;
  total_launches: number;
  store_total_app_downloads: number;
  qmart_github_downloads: number;
  known_country_count?: number;
  by_device_type: Record<string, number>;
  by_version: { version: string; count: number }[];
  by_country?: { country_code: string; count: number; active_7d: number }[];
  daily_trend_14d: { date: string; new_installs: number; active_devices: number }[];
  recent_devices: {
    client_id_masked: string;
    device_type: string;
    device_name: string;
    app_version: string;
    version_code: number;
    os_version: string;
    locale: string;
    last_ip?: string;
    country_code?: string;
    launch_count: number;
    first_seen_at: string;
    last_seen_at: string;
  }[];
}

export interface VolunteerInviteItem {
  id: number;
  token: string;
  invite_code: string;
  invite_url: string;
  email?: string | null;
  invited_name: string;
  note: string;
  status: "pending" | "accepted" | "revoked" | "expired" | string;
  invited_by_name: string;
  accepted_by_name?: string | null;
  accepted_by_email?: string | null;
  expires_at: string;
  accepted_at?: string | null;
  revoked_at?: string | null;
  created_at: string;
}

export interface VolunteerInvitePreview {
  valid: boolean;
  status: string;
  invite_code: string;
  invited_name: string;
  email_bound: boolean;
  masked_email?: string | null;
  inviter_name: string;
  note: string;
  expires_at: string;
  reason: string;
}

export interface VolunteerMemberItem {
  membership_id: number;
  user_id: number;
  email: string;
  username: string;
  display_name: string;
  avatar_url?: string | null;
  role: string;
  status: "active" | "offboarded" | string;
  title: string;
  note: string;
  invited_by_name: string;
  joined_at: string;
  offboarded_at?: string | null;
  offboard_type?: "admin_removed" | "self_resigned" | string | null;
  offboard_reason?: string | null;
  offboarded_by_name?: string | null;
  actions_count: number;
}

export interface StaffAuditLogItem {
  id: number;
  actor_user_id?: number | null;
  actor_name: string;
  actor_role: string;
  action: string;
  target_type: string;
  target_id?: number | null;
  summary: string;
  created_at: string;
}

export interface VolunteerOverviewData {
  active_volunteers: VolunteerMemberItem[];
  offboarded_volunteers: VolunteerMemberItem[];
  invites: VolunteerInviteItem[];
  recent_audit_logs: StaffAuditLogItem[];
}

export interface VolunteerMeData {
  user: UserInfo;
  is_volunteer: boolean;
  membership?: VolunteerMemberItem | null;
  recent_actions: StaffAuditLogItem[];
}

export interface VolunteerOffboardResult {
  ok: boolean;
  message: string;
  membership: VolunteerMemberItem;
}

export interface AdminDeveloperRegistrationDay {
  date: string;
  count: number;
  developers: number;
}

export interface AdminDeveloperItem {
  id: number;
  email: string;
  username: string;
  display_name: string;
  role: "developer" | "volunteer" | "admin" | string;
  auth_provider: "email" | "google" | "both" | string;
  github_username?: string | null;
  avatar_url?: string | null;
  is_active: boolean;
  created_at: string;
  apps_total: number;
  apps_published: number;
  apps_pending: number;
  apps_draft: number;
  claimed_apps_count: number;
  pending_claims_count: number;
  reviews_count: number;
  total_downloads: number;
}

export interface AdminDeveloperClaimSummary {
  id: number;
  app_id: number;
  app_name: string;
  app_slug: string;
  method: string;
  status: string;
  created_at: string;
}

export interface AdminDeveloperDetail {
  developer: AdminDeveloperItem;
  apps: AppSummary[];
  recent_claims: AdminDeveloperClaimSummary[];
}

export interface AdminDevelopersOverview {
  total_users: number;
  total_developers: number;
  total_volunteers: number;
  total_admins: number;
  active_users: number;
  disabled_users: number;
  registered_today: number;
  registered_7d: number;
  registered_30d: number;
  developers_with_apps: number;
  developers_with_published_apps: number;
  developers_with_claimed_apps: number;
  by_auth_provider: Record<string, number>;
  daily_registrations_14d: AdminDeveloperRegistrationDay[];
  developers: AdminDeveloperItem[];
}

export function mediaUrl(path?: string | null): string {
  if (!path) return "";
  if (path.startsWith("http://") || path.startsWith("https://")) return path;
  return `${getApiBase()}${path}`;
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null
): Promise<T> {
  const headers = new Headers(options.headers || {});
  if (!headers.has("X-Qmart-Edition")) {
    headers.set("X-Qmart-Edition", "open_core");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const resp = await fetch(`${getApiBase()}${path}`, {
    ...options,
    headers,
    cache: "no-store",
  });
  if (!resp.ok) {
    let message = `请求失败 (${resp.status})`;
    try {
      const err = await resp.json();
      if (err?.detail) {
        message = typeof err.detail === "string" ? err.detail : JSON.stringify(err.detail);
      }
    } catch {
      // ignore non-json error body
    }
    throw new Error(message);
  }
  if (resp.status === 204) {
    return undefined as T;
  }
  return resp.json() as Promise<T>;
}

export function formatBytes(bytes: number): string {
  if (!bytes || bytes <= 0) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  let value = bytes;
  let idx = 0;
  while (value >= 1024 && idx < units.length - 1) {
    value /= 1024;
    idx += 1;
  }
  return `${value.toFixed(idx === 0 ? 0 : 1)} ${units[idx]}`;
}

export interface AdminReviewHistoryItem {
  id: string;
  source: "staff_review" | "auto_moderation" | "status_snapshot" | string;
  outcome: "approved" | "rejected" | "unpublished" | "blocked" | string;
  app_id?: number | null;
  app_name: string;
  app_slug?: string | null;
  bundle_name?: string | null;
  github_repo?: string | null;
  current_status?: string | null;
  category?: string | null;
  actor_name: string;
  actor_role: string;
  reason: string;
  trigger_source?: string | null;
  created_at: string;
}

export interface AdminReviewHistory {
  total: number;
  approved_count: number;
  rejected_count: number;
  unpublished_count: number;
  blocked_count: number;
  items: AdminReviewHistoryItem[];
}

export interface EmailLocaleOption {
  locale: string;
  name: string;
}

export interface AdminEmailDeliveryLog {
  id: number;
  app_id?: number | null;
  app_name: string;
  recipient_email: string;
  template_key: string;
  locale: string;
  subject: string;
  status: "sent" | "failed" | "skipped" | string;
  provider_message_id?: string | null;
  error_detail?: string | null;
  created_at: string;
}

export interface AdminEmailSettings {
  provider: string;
  cloudflare_account_id: string;
  api_token_configured: boolean;
  api_token_preview: string;
  sending_domain: string;
  from_email: string;
  from_name: string;
  reply_to_email: string;
  default_locale: string;
  auto_send_on_publish: boolean;
  auto_send_on_claim?: boolean;
  updated_at?: string | null;
  supported_locales: EmailLocaleOption[];
  recent_logs: AdminEmailDeliveryLog[];
}

export interface AdminEmailPreview {
  locale: string;
  subject: string;
  preheader: string;
  html: string;
  text: string;
}

export interface AdminEmailVerifyResult {
  valid: boolean;
  status: string;
  discovered_account_id?: string | null;
  detail: string;
}

export interface AdminEmailTestResult {
  ok: boolean;
  locale: string;
  subject: string;
  message_id?: string | null;
  detail: string;
}

export interface QmartLatestRelease {
  repo: string;
  tag_name: string;
  version_name: string;
  version_code: number;
  release_notes: string;
  html_url: string;
  asset_name: string;
  asset_url: string;
  asset_size: number;
  sha256?: string | null;
  published_at?: string | null;
  source?: string;
}

let qmartLatestCache: Promise<QmartLatestRelease> | null = null;

export function fetchQmartLatest(forceRefresh = false): Promise<QmartLatestRelease> {
  if (forceRefresh || !qmartLatestCache) {
    const path = forceRefresh ? "/api/v1/qmart/latest?refresh=true" : "/api/v1/qmart/latest";
    const req = apiFetch<QmartLatestRelease>(path).catch((err) => {
      qmartLatestCache = null;
      throw err;
    });
    qmartLatestCache = req;
  }
  return qmartLatestCache;
}

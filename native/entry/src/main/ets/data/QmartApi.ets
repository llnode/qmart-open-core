import { common } from '@kit.AbilityKit';
import { preferences } from '@kit.ArkData';
import { util } from '@kit.ArkTS';
import { http } from '@kit.NetworkKit';
import { errorText } from '../jobs/ErrorText';
import { QmartI18n } from './QmartI18n';
import { QmartUpdateService } from './QmartUpdateService';

/**
 * Qmart Open Core — Native HarmonyOS HTTP API Client & Session / Telemetry Store.
 *
 * Architectural & compliance invariants:
 *   1. Every storefront request pins `edition=open_core&os_family=harmonyos` and
 *      header `X-Qmart-Edition: open_core` so the server enforces regional Huawei
 *      AppGallery / AppTest filtering and never returns unsigned binary URLs.
 *   2. Anonymous public catalog reads, telemetry endpoints (`/api/v1/telemetry/*`),
 *      crowdsourced hints (`/api/v1/apps/{slug}/update-hint`), and all push endpoints
 *      (`/api/v1/push/*`) NEVER carry the logged-in developer's `Authorization: Bearer`
 *      token (`includeAuth=false`), preventing correlation between developer identity,
 *      anonymous `client_id`, and everyday store browsing.
 *   3. A single client identifier (`qmart_client_id`) is shared across telemetry and
 *      explicit opt-in update-watch features; any legacy IDs are preserved before
 *      unifying and scrubbed together on opt-out, and disabling telemetry never mints a new ID.
 *   4. Self-hosted operators may configure a custom HTTPS catalog server URL in Settings;
 *      switching servers purges caches, dev sessions, watched slugs, cached WebPush keys,
 *      and pending telemetry sync queues so zero cross-server state leaks.
 */
export const QMART_DEFAULT_BASE_URL: string = 'https://mart.qabc.net';
const DEV_SESSION_STORE: string = 'qmart-dev-session';
const PUSH_CLIENT_STORE: string = 'qmart-opencore-update-push';
const LEGACY_PUSH_CLIENT_STORE: string = 'qmart-update-push';

// ==========================================================================
// Data Transfer Objects (Catalog, Reviews, Claims, Push, Auth, Moderation)
// ==========================================================================

export interface QmartMediaItem {
  id: number;
  media_kind: string;
  device_type: string;
  url: string;
  mime_type: string;
  file_size: number;
  width: number;
  height: number;
  duration_sec?: number;
}

export interface QmartPermissionItem {
  name: string;
  label: string;
}

export interface QmartReleaseItem {
  id: number;
  tag_name: string;
  version_name: string;
  version_code: number;
  release_notes: string;
  is_prerelease: boolean;
  asset_name: string;
  asset_url: string;
  asset_size: number;
  sha256?: string;
  min_api_version?: number;
  package_kind?: string;
  is_signed?: boolean;
  source: string;
  published_at?: string;
  created_at?: string;
}

export interface QmartBundleManifestItem {
  slug: string;
  bundle_name: string;
  github_repo?: string;
  release_tag_prefix?: string;
  latest_version?: string;
  latest_release_tag?: string;
  include_prerelease?: boolean;
}

export interface QmartRegionInfo {
  edition: string;
  country_code: string;
  service_available: boolean;
  mainland_china_restricted: boolean;
  notice: string;
}

export interface QmartAppSummary {
  id: number;
  slug: string;
  bundle_name: string;
  name: string;
  subtitle: string;
  category: string;
  icon_url?: string;
  hero_cover_url?: string;
  hero_cover_source?: string;
  theme_color?: string;
  appgallery_url?: string;
  apptest_url?: string;
  appgallery_regions?: string[];
  apptest_regions?: string[];
  github_repo?: string;
  release_tag_prefix?: string;
  supported_devices: string[];
  min_api_version?: number;
  status: string;
  is_featured: boolean;
  download_count: number;
  developer_id?: number;
  developer_name: string;
  latest_version?: string;
  latest_release_tag?: string;
  latest_release_version?: string;
  is_claimed?: boolean;
  github_stars?: number;
  github_forks?: number;
  community_rating?: number;
  user_rating_avg?: number;
  user_rating_count?: number;
  composite_rating?: number;
  preview_screenshots?: QmartMediaItem[];
}

export interface QmartAppDetail extends QmartAppSummary {
  description: string;
  include_prerelease: boolean;
  is_recommended?: boolean;
  featured_cover_url?: string;
  permissions: QmartPermissionItem[];
  releases: QmartReleaseItem[];
  screenshots: Record<string, QmartMediaItem[]>;
  videos: Record<string, QmartMediaItem[]>;
}

export interface QmartExploreCard {
  id: number;
  card_type: string;
  eyebrow: string;
  title: string;
  subtitle: string;
  cover_url?: string;
  video_url?: string;
  accent_color: string;
  target_devices: string[];
  app_ids: number[];
  apps: QmartAppSummary[];
  action_label: string;
  action_target: string;
  sort_order: number;
  is_published: boolean;
  published_at?: string;
  age_days?: number;
  feed_bucket?: string;
}

export interface QmartExploreFeed {
  device: string;
  cards: QmartExploreCard[];
  today_cards?: QmartExploreCard[];
  history_cards?: QmartExploreCard[];
  categories: string[];
}

export interface QmartExploreCardStory {
  card_id: number;
  card_type: string;
  title: string;
  subtitle: string;
  cover_url?: string;
  video_url?: string;
  accent_color: string;
  published_at?: string;
  reading_minutes: number;
  story_html: string;
  apps: QmartAppSummary[];
}

export interface QmartStoreBanner {
  id: number;
  scope: string;
  category?: string;
  eyebrow: string;
  title: string;
  subtitle: string;
  cover_url?: string;
  video_url?: string;
  accent_color: string;
  app_id?: number;
  app?: QmartAppSummary;
  sort_order: number;
  is_published: boolean;
}

export interface QmartCategoryCount {
  name: string;
  count: number;
}

export interface QmartStoreShelfSection {
  key: string;
  title: string;
  subtitle?: string;
  show_rank?: boolean;
  target_type?: string;
  target_value?: string;
  total_count?: number;
  apps: QmartAppSummary[];
}

export interface QmartAppsHomeData {
  device: string;
  hero_banners: QmartStoreBanner[];
  worth_trying: QmartAppSummary[];
  fresh_apps: QmartAppSummary[];
  popular_apps: QmartAppSummary[];
  sections?: QmartStoreShelfSection[];
  categories: QmartCategoryCount[];
}

export interface QmartCategoryHubData {
  category: string;
  device: string;
  total_count: number;
  hero_banners: QmartStoreBanner[];
  fresh_apps: QmartAppSummary[];
  top_downloads: QmartAppSummary[];
  top_rated: QmartAppSummary[];
}

export interface QmartAppRelatedData {
  app_id: number;
  developer_name: string;
  related_collections: QmartExploreCard[];
  more_by_developer: QmartAppSummary[];
  similar_apps: QmartAppSummary[];
}

export interface QmartReviewItem {
  id: number;
  app_id: number;
  user_id: number;
  author_name: string;
  rating: number;
  title: string;
  content: string;
  device_type: string;
  app_version: string;
  is_verified_download: boolean;
  is_flagged_anomaly: boolean;
  created_at: string;
}

export interface QmartReviewsSummary {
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
  reviews: QmartReviewItem[];
}

export interface QmartReviewSubmitPayload {
  rating: number;
  title: string;
  content: string;
  device_type: string;
  app_version: string;
}

export interface QmartClaimStatus {
  app_id: number;
  is_claimed: boolean;
  claimed_by_user_id?: number;
  owner_display_name: string;
  github_repo?: string;
  supported_methods: string[];
}

export interface QmartClaimItem {
  id: number;
  app_id: number;
  method: string;
  challenge_token: string;
  proof_detail: string;
  status: string;
  verification_instructions: string;
}

export interface QmartClaimCreatePayload {
  method: string;
  proof_detail: string;
}

export interface QmartClaimVerifyPayload {
  proof_detail?: string;
}

export interface QmartDeveloperUser {
  id: number;
  email: string;
  username: string;
  display_name: string;
  role: string;
  avatar_url?: string;
  auth_provider?: string;
}

export interface QmartAuthResult {
  access_token: string;
  user: QmartDeveloperUser;
}

export interface QmartLoginPayload {
  email_or_username: string;
  password: string;
}

export interface QmartRegisterPayload {
  email: string;
  username: string;
  display_name: string;
  password: string;
  github_username?: string;
}

export interface QmartGoogleLoginStart {
  transaction_id: string;
  authorization_url: string;
  expires_at: number;
}

export interface QmartGooglePollPayload {
  transaction_id: string;
}

export interface QmartGoogleLoginPoll {
  status: string;
  access_token?: string;
  user?: QmartDeveloperUser;
}

export interface QmartVapidKeyResult {
  public_key: string;
  subject: string;
}

export interface QmartPushStatus {
  configured: boolean;
  client_id: string;
  channel: string;
  enabled: boolean;
  endpoint_host: string;
  meow_nickname?: string;
  meow_verified?: boolean;
  watched_count: number;
  last_notified_at?: string;
}

interface QmartHeartbeatPayload {
  client_id: string;
  device_type: string;
  device_name: string;
  app_version: string;
  version_code: number;
  os_version: string;
  locale: string;
  client_ip?: string;
}

interface QmartTelemetryOptOutPayload {
  client_id: string;
}

interface QmartTelemetryOptInPayload {
  client_id: string;
}

export interface QmartTelemetryOptOutResponse {
  ok: boolean;
  scrubbed?: boolean;
  detail?: string;
}

export interface QmartTelemetryOptInResponse {
  ok: boolean;
  opted_in?: boolean;
  detail?: string;
}

export interface QmartTelemetryToggleResult {
  ok: boolean;
  synced: boolean;
  saved: boolean;
  enabled: boolean;
  remoteScrubbed: boolean;
  pendingRemoteScrub: boolean;
  pendingRetry: boolean;
  detail: string;
}

export interface QmartPushWatchPayload {
  client_id: string;
  slug_or_bundle: string;
  action: 'watch' | 'unwatch';
  version_code?: number;
  version_name?: string;
}

interface FastApiValidationErrorItem {
  loc?: Object[];
  msg?: string;
}

export interface QmartPushSubscribePayload {
  client_id: string;
  channel: string;
  endpoint?: string;
  p256dh?: string;
  auth?: string;
  meow_nickname?: string;
  device_name: string;
  enabled: boolean;
}

export interface QmartMeowChallengePayload {
  client_id: string;
  nickname: string;
  device_name: string;
}

export interface QmartMeowChallengeResponse {
  ok: boolean;
  client_id: string;
  nickname: string;
  expires_in_sec: number;
  message: string;
}

export interface QmartMeowConfirmPayload {
  client_id: string;
  code: string;
  device_name: string;
  enabled: boolean;
}

export interface QmartUpdateHintPayload {
  observed_tag: string;
  source: string;
  client_id?: string;
}

export interface QmartPushClientPayload {
  client_id: string;
}

export interface QmartAvailableUpdateItem {
  app_id: number;
  slug: string;
  name: string;
  bundle_name: string;
  icon_url?: string;
  installed_version_name: string;
  installed_version_code: number;
  latest_version_name: string;
  latest_version_code: number;
  tag_name: string;
  release_notes: string;
  asset_url: string;
  asset_size: number;
  published_at?: string;
}

export interface QmartCheckAppUpdateResponse {
  checked: boolean;
  updated: boolean;
  reason: string;
  latest_version: string;
  latest_version_code: number;
  new_releases_count: number;
  notified_count: number;
  app: QmartAppDetail;
}

export interface QmartLatestSelfRelease {
  repo: string;
  tag_name: string;
  version_name: string;
  version_code: number;
  release_notes: string;
  html_url: string;
  asset_name: string;
  asset_url: string;
  asset_size: number;
  sha256?: string;
  published_at?: string;
  source: string;
}

export interface QmartGitHubImportPayload {
  app_id?: number;
  github_repo: string;
  release_tag_prefix?: string;
  category: string;
  include_prerelease: boolean;
  appgallery_url?: string;
  apptest_url?: string;
  appgallery_regions?: string[];
  apptest_regions?: string[];
}

export interface QmartGitHubSyncRes {
  repo: string;
  synced_count: number;
  auto_published?: boolean;
  releases?: QmartReleaseItem[];
}

export interface QmartStoreLinksPayload {
  appgallery_url: string | null;
  apptest_url: string | null;
  appgallery_regions?: string[];
  apptest_regions?: string[];
}

export interface QmartReviewQueuesSummary {
  pending_apps_count: number;
  pending_claims_count: number;
  pending_moderation_count: number;
  pending_reviews_count: number;
  pending_takedowns_count?: number;
  total_pending_count: number;
}

export interface QmartAdminClaimItem {
  id: number;
  app_id: number;
  app_name: string;
  app_slug: string;
  github_repo?: string;
  bundle_name: string;
  claimant_user_id: number;
  claimant_name: string;
  claimant_email: string;
  method: string;
  challenge_token: string;
  proof_detail: string;
  proof_url?: string;
  status: string;
  expires_at: string;
  verified_at?: string;
  review_note?: string;
  official_confirm_status?: string;
  auto_verified?: boolean;
  requires_admin_only?: boolean;
  created_at: string;
  updated_at: string;
}

export interface QmartAdminTakedownItem {
  id: number;
  reference_id: string;
  app_id?: number;
  app_slug: string;
  report_type: string;
  reporter_name: string;
  reporter_email: string;
  reporter_org: string;
  copyrighted_work: string;
  infringing_url: string;
  description: string;
  statement_good_faith: boolean;
  statement_accuracy: boolean;
  signature: string;
  status: string;
  resolution_note?: string;
  created_at: string;
  resolved_at?: string;
}

export interface QmartTakedownResolvePayload {
  decision: 'under_review' | 'taken_down' | 'rejected' | 'counter_notice';
  resolution_note: string;
}

export interface QmartModerationEventItem {
  id: number;
  app_id?: number;
  app_slug: string;
  app_name: string;
  github_repo?: string;
  category: string;
  action: string;
  reason: string;
  evidence_json: string;
  score: number;
  trigger_source: string;
  resolved_at?: string;
  resolved_by_user_id?: number;
  resolution_note?: string;
  created_at: string;
}

export interface QmartAdminFlaggedReviewItem {
  id: number;
  app_id: number;
  app_name: string;
  app_slug: string;
  user_id: number;
  author_name: string;
  author_email: string;
  rating: number;
  title: string;
  content: string;
  device_type: string;
  app_version: string;
  trust_weight: number;
  is_verified_download: boolean;
  is_flagged_anomaly: boolean;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface QmartReviewHistoryItem {
  id: string;
  source: string;
  outcome: string;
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

export interface QmartReviewHistoryResponse {
  total: number;
  approved_count: number;
  rejected_count: number;
  unpublished_count: number;
  blocked_count: number;
  items: QmartReviewHistoryItem[];
}

export interface QmartReviewNotePayload {
  review_note: string;
}

export interface QmartModerateNotePayload {
  note: string;
}

// ==========================================================================
// Formatting, GitHub Repo & HTTPS Base URL Helpers
// ==========================================================================

export function formatQmartBytes(bytes: number): string {
  if (!bytes || bytes <= 0) {
    return '0 B';
  }
  const units: string[] = ['B', 'KB', 'MB', 'GB'];
  let v: number = bytes;
  let i: number = 0;
  while (v >= 1024 && i < units.length - 1) {
    v = v / 1024;
    i++;
  }
  return `${v.toFixed(i === 0 ? 0 : 1)} ${units[i]}`;
}

export function formatQmartMinApi(minApi?: number): string {
  if (!minApi || minApi <= 0) {
    return 'HarmonyOS NEXT';
  }
  if (minApi > 100000) {
    return `API ${minApi % 1000}`;
  }
  return `API ${minApi}`;
}

export function formatQmartDateTime(iso?: string): string {
  if (!iso || iso.length === 0) {
    return '-';
  }
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) {
    return iso.substring(0, 16);
  }
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  const hh = String(d.getHours()).padStart(2, '0');
  const mm = String(d.getMinutes()).padStart(2, '0');
  return `${y}-${m}-${day} ${hh}:${mm}`;
}

export function truncateQmartDescription(raw: string, maxChars: number = 1500): string {
  const lines = raw.replace(/\r\n/g, '\n').split('\n');
  const kept: string[] = [];
  for (let i = 0; i < lines.length; i++) {
    const trimmed = lines[i].trim();
    if (
      trimmed.startsWith('> 开源鸿蒙原生应用') ||
      trimmed.startsWith('开源鸿蒙原生应用 · 仓库') ||
      trimmed.startsWith('> 包名：') ||
      trimmed.startsWith('包名：')
    ) {
      continue;
    }
    kept.push(lines[i]);
  }
  const cleaned: string = kept
    .join('\n')
    .replace(/!\[[^\]]*\]\([^)]*\)/g, '')
    .replace(/\[([^\]]+)\]\((https?:\/\/[^)]+)\)/g, '$1')
    .replace(/^#{1,6}\s+/gm, '')
    .replace(/\*\*(.*?)\*\*/g, '$1')
    .replace(/\n{3,}/g, '\n\n')
    .trim();
  if (cleaned.length <= maxChars) {
    return cleaned;
  }
  return `${cleaned.substring(0, maxChars).trim()}…`;
}

/**
 * Strictly normalizes and validates a GitHub `owner/repo` slug.
 * Strips optional `https://github.com/` prefix, trailing `/`, and trailing `.git`,
 * rejects `..` path traversal, and requires `/^[A-Za-z0-9._-]+\/[A-Za-z0-9._-]+$/`.
 */
export function normalizeGitHubRepo(raw?: string): string {
  let clean = (raw ?? '').trim();
  if (clean.length === 0) {
    return '';
  }
  clean = clean.replace(/^https?:\/\/(?:www\.)?github\.com\//i, '');
  clean = clean.replace(/\/+$/, '');
  if (clean.toLowerCase().endsWith('.git')) {
    clean = clean.substring(0, clean.length - 4);
  }
  clean = clean.replace(/\/+$/, '');
  if (clean.indexOf('..') >= 0) {
    return '';
  }
  if (!/^[A-Za-z0-9._-]+\/[A-Za-z0-9._-]+$/.test(clean)) {
    return '';
  }
  return clean;
}

function normalizeHttpsBaseUrl(raw: string): string {
  const clean = (raw || '').trim().replace(/\/+$/, '');
  if (!clean.toLowerCase().startsWith('https://')) {
    return '';
  }
  if (/[\s\u0000-\u001f\u007f]/.test(clean)) {
    return '';
  }
  const rest = clean.substring(8);
  const slashIdx = rest.indexOf('/');
  const qIdx = rest.indexOf('?');
  const hIdx = rest.indexOf('#');
  if (qIdx >= 0 || hIdx >= 0) {
    return '';
  }
  const authority = slashIdx >= 0 ? rest.substring(0, slashIdx) : rest;
  if (authority.length === 0 || authority.indexOf('@') >= 0 || authority.indexOf('\\') >= 0) {
    return '';
  }
  const colonIdx = authority.indexOf(':');
  let portPart = '';
  if (colonIdx >= 0) {
    portPart = authority.substring(colonIdx + 1);
    if (!/^[1-9]\d{0,4}$/.test(portPart)) {
      return '';
    }
    const portNum = parseInt(portPart, 10);
    if (!Number.isFinite(portNum) || portNum < 1 || portNum > 65535) {
      return '';
    }
    // Strip the default HTTPS port `:443` per WHATWG URL canonicalization so saving
    // `https://host:443` never triggers a false cross-server state wipe or ArkWeb
    // `onLoadIntercept` mismatch (Chromium strips `:443` from request URLs).
    if (portNum === 443) {
      portPart = '';
    }
  }
  const host = (colonIdx >= 0 ? authority.substring(0, colonIdx) : authority).toLowerCase();
  if (host.length === 0 || host.indexOf('.') <= 0 || host.startsWith('.') || host.endsWith('.')) {
    return '';
  }
  if (!/^[a-z0-9.-]+$/.test(host) || host.indexOf('..') >= 0) {
    return '';
  }
  const labels = host.split('.');
  for (let i = 0; i < labels.length; i++) {
    const label = labels[i];
    if (label.length === 0 || label.length > 63 || label.startsWith('-') || label.endsWith('-')) {
      return '';
    }
  }
  const pathPart = slashIdx >= 0 ? rest.substring(slashIdx) : '';
  if (pathPart.indexOf('..') >= 0) {
    return '';
  }
  // Canonicalize scheme and hostname to lowercase so cross-server comparisons and
  // ArkWeb story-origin checks never diverge on case variants (e.g. `Https://Example.COM`).
  return `https://${host}${portPart.length > 0 ? ':' + portPart : ''}${pathPart}`;
}

export class QmartApi {
  // ==========================================================================
  // Server Base URL, Cross-Server State Cleanup & Developer Session State
  // ==========================================================================
  private static baseUrl: string = QMART_DEFAULT_BASE_URL;
  private static devToken: string = '';
  private static devUser: QmartDeveloperUser | undefined = undefined;
  private static sessionContext: common.Context | undefined = undefined;
  private static devSessionRev: number = 0;
  private static devSessionStorageChain: Promise<void> = Promise.resolve();

  private static enqueueSessionStorageOp(op: () => Promise<void>): Promise<void> {
    const next = QmartApi.devSessionStorageChain.then(op, op);
    QmartApi.devSessionStorageChain = next.catch(() => {});
    return next;
  }

  static setBaseUrl(url: string): boolean {
    const normalized = normalizeHttpsBaseUrl(url);
    if (normalized.length === 0) {
      return false;
    }
    QmartApi.baseUrl = normalized;
    AppStorage.setOrCreate<string>('qmartBaseUrl', normalized);
    return true;
  }

  static getBaseUrl(): string {
    return QmartApi.baseUrl;
  }

  static getBaseHost(): string {
    const rest = QmartApi.baseUrl.replace(/^https?:\/\//i, '');
    const slashIdx = rest.indexOf('/');
    return slashIdx >= 0 ? rest.substring(0, slashIdx) : rest;
  }

  static async loadBaseUrl(context: common.UIAbilityContext): Promise<void> {
    let resolved = QMART_DEFAULT_BASE_URL;
    try {
      const store = await preferences.getPreferences(context, DEV_SESSION_STORE);
      const saved = String(await store.get('qmart_base_url', '')).trim();
      const valid = normalizeHttpsBaseUrl(saved);
      if (valid.length > 0) {
        resolved = valid;
      }
    } catch (_) {
      // keep default base URL
    }
    QmartApi.baseUrl = resolved;
    AppStorage.setOrCreate<string>('qmartBaseUrl', resolved);
  }

  private static async clearCrossServerState(context: common.UIAbilityContext): Promise<void> {
    QmartApi.invalidateStoreCaches();
    QmartUpdateService.clearCache();
    // Never leak an authentication token issued by one catalog server to a different server.
    await QmartApi.clearDevSession(context);
    try {
      const devStore = await preferences.getPreferences(context, DEV_SESSION_STORE);
      await devStore.delete('qmart_watched_slugs');
      await devStore.delete('qmart_telemetry_optout_pending');
      await devStore.delete('qmart_telemetry_opt_in_pending');
      await devStore.delete('qmart_last_heartbeat_at');
      await devStore.delete('qmart_last_heartbeat_ver');
      await devStore.flush();
    } catch (_) {
      // ignore local state cleanup error
    }
    try {
      const pushStore = await preferences.getPreferences(context, PUSH_CLIENT_STORE);
      await pushStore.delete('webpush_endpoint');
      await pushStore.delete('webpush_p256dh');
      await pushStore.delete('webpush_auth');
      await pushStore.delete('lastLaunchProbeAt');
      await pushStore.delete('launchProbeCursor');
      await pushStore.flush();
    } catch (_) {
      // ignore push cache cleanup error
    }
  }

  static async saveBaseUrl(context: common.UIAbilityContext, rawUrl: string): Promise<boolean> {
    const normalized = normalizeHttpsBaseUrl(rawUrl);
    if (normalized.length === 0) {
      return false;
    }
    const changed = normalized !== QmartApi.baseUrl;
    const store = await preferences.getPreferences(context, DEV_SESSION_STORE);
    await store.put('qmart_base_url', normalized);
    await store.flush();
    QmartApi.baseUrl = normalized;
    AppStorage.setOrCreate<string>('qmartBaseUrl', normalized);
    if (changed) {
      await QmartApi.clearCrossServerState(context);
    }
    return true;
  }

  static async resetBaseUrl(context: common.UIAbilityContext): Promise<void> {
    const changed = QmartApi.baseUrl !== QMART_DEFAULT_BASE_URL;
    try {
      const store = await preferences.getPreferences(context, DEV_SESSION_STORE);
      await store.delete('qmart_base_url');
      await store.flush();
    } catch (_) {
      // ignore storage error
    }
    QmartApi.baseUrl = QMART_DEFAULT_BASE_URL;
    AppStorage.setOrCreate<string>('qmartBaseUrl', QMART_DEFAULT_BASE_URL);
    if (changed) {
      await QmartApi.clearCrossServerState(context);
    }
  }

  static setDevToken(token: string): void {
    QmartApi.devToken = token;
    QmartApi.devSessionRev += 1;
    if (token.length === 0) {
      QmartApi.devUser = undefined;
    }
  }

  static getDevUser(): QmartDeveloperUser | undefined {
    return QmartApi.devUser;
  }

  static isStaffUser(): boolean {
    const role = QmartApi.devUser?.role ?? '';
    return role === 'admin' || role === 'volunteer';
  }

  static isAdminUser(): boolean {
    return (QmartApi.devUser?.role ?? '') === 'admin';
  }

  static hasDevToken(): boolean {
    return QmartApi.devToken.length > 0;
  }

  static async restoreDevSession(context: common.UIAbilityContext): Promise<QmartDeveloperUser | undefined> {
    QmartApi.sessionContext = context;
    const rev = QmartApi.devSessionRev;
    try {
      const store = await preferences.getPreferences(context, DEV_SESSION_STORE);
      const token = String(await store.get('token', '')).trim();
      const rawUser = String(await store.get('user', '')).trim();
      if (rev !== QmartApi.devSessionRev) {
        return QmartApi.devUser;
      }
      if (token.length === 0 || rawUser.length === 0) {
        QmartApi.devToken = '';
        QmartApi.devUser = undefined;
        return undefined;
      }
      const parsed = JSON.parse(rawUser) as QmartDeveloperUser;
      if (!parsed || typeof parsed !== 'object' || typeof parsed.id !== 'number') {
        QmartApi.devToken = '';
        QmartApi.devUser = undefined;
        return undefined;
      }
      QmartApi.devToken = token;
      QmartApi.devUser = parsed;
      return QmartApi.devUser;
    } catch (_) {
      if (rev === QmartApi.devSessionRev) {
        QmartApi.devToken = '';
        QmartApi.devUser = undefined;
      }
      return QmartApi.devUser;
    }
  }

  static async saveDevSession(
    context: common.UIAbilityContext,
    token: string,
    user: QmartDeveloperUser
  ): Promise<void> {
    QmartApi.sessionContext = context;
    QmartApi.devToken = token;
    QmartApi.devUser = user;
    const rev = ++QmartApi.devSessionRev;
    await QmartApi.enqueueSessionStorageOp(async (): Promise<void> => {
      if (rev !== QmartApi.devSessionRev) {
        return;
      }
      try {
        const store = await preferences.getPreferences(context, DEV_SESSION_STORE);
        if (rev !== QmartApi.devSessionRev) {
          return;
        }
        await store.put('token', token);
        await store.put('user', JSON.stringify(user));
        await store.flush();
      } catch (_) {
        // ignore storage error
      }
    });
  }

  static async clearDevSession(context: common.UIAbilityContext): Promise<void> {
    QmartApi.sessionContext = context;
    QmartApi.devToken = '';
    QmartApi.devUser = undefined;
    const rev = ++QmartApi.devSessionRev;
    await QmartApi.enqueueSessionStorageOp(async (): Promise<void> => {
      if (rev !== QmartApi.devSessionRev || QmartApi.devToken.length > 0) {
        return;
      }
      try {
        const store = await preferences.getPreferences(context, DEV_SESSION_STORE);
        if (rev !== QmartApi.devSessionRev || QmartApi.devToken.length > 0) {
          return;
        }
        await store.delete('token');
        await store.delete('user');
        await store.flush();
      } catch (_) {
        // ignore
      }
    });
  }

  static async clearPersistedDevSessionIfSignedOut(context?: common.Context): Promise<void> {
    if (context !== undefined) {
      QmartApi.sessionContext = context;
    }
    const ctx = context ?? QmartApi.sessionContext;
    if (!ctx || QmartApi.devToken.length > 0) {
      return;
    }
    const expectedRev = QmartApi.devSessionRev;
    await QmartApi.enqueueSessionStorageOp(async (): Promise<void> => {
      if (QmartApi.devToken.length > 0 || QmartApi.devSessionRev !== expectedRev) {
        return;
      }
      try {
        const store = await preferences.getPreferences(ctx, DEV_SESSION_STORE);
        if (QmartApi.devToken.length > 0 || QmartApi.devSessionRev !== expectedRev) {
          return;
        }
        await store.delete('token');
        await store.delete('user');
        await store.flush();
      } catch (_) {
        // ignore storage cleanup error
      }
    });
  }

  static resolveUrl(path?: string): string {
    const clean = (path ?? '').trim();
    if (clean.length === 0) {
      return '';
    }
    const low = clean.toLowerCase();
    if (low.startsWith('http://') || low.startsWith('https://')) {
      return clean;
    }
    if (/^[a-zA-Z][a-zA-Z0-9+.-]*:/.test(clean)) {
      return '';
    }
    const normalized = clean.startsWith('/') ? clean : `/${clean}`;
    return `${QmartApi.baseUrl}${normalized}`;
  }

  // ==========================================================================
  // HTTP Transport, Cache & Multipart Upload
  // ==========================================================================
  private static exploreFeedCache: Map<string, QmartExploreFeed> = new Map<string, QmartExploreFeed>();
  private static exploreFeedCacheAt: Map<string, number> = new Map<string, number>();
  private static appsHomeCache: Map<string, QmartAppsHomeData> = new Map<string, QmartAppsHomeData>();
  private static appsHomeCacheAt: Map<string, number> = new Map<string, number>();

  static invalidateStoreCaches(): void {
    QmartApi.exploreFeedCache.clear();
    QmartApi.exploreFeedCacheAt.clear();
    QmartApi.appsHomeCache.clear();
    QmartApi.appsHomeCacheAt.clear();
  }

  private static formatValidationErrors(items: FastApiValidationErrorItem[]): string {
    const parts: string[] = [];
    for (let i = 0; i < items.length; i++) {
      const item = items[i];
      if (!item || typeof item !== 'object') {
        continue;
      }
      const msg = typeof item.msg === 'string' ? item.msg.trim() : '';
      let field = '';
      if (Array.isArray(item.loc) && item.loc.length > 0) {
        const segs: string[] = [];
        for (let j = 0; j < item.loc.length; j++) {
          const s = String(item.loc[j]);
          if (s !== 'body' && s !== 'query' && s !== 'path') {
            segs.push(s);
          }
        }
        field = segs.join('.');
      }
      if (field.length > 0 && msg.length > 0) {
        parts.push(`${field}: ${msg}`);
      } else if (msg.length > 0) {
        parts.push(msg);
      }
    }
    return parts.join('; ');
  }

  private static extractErrorMessage(rawResult: string, responseCode: number): string {
    const fallback = QmartI18n.tf('api_request_failed', { 'code': String(responseCode) });
    try {
      const parsed = JSON.parse(rawResult) as Record<string, Object>;
      if (parsed && parsed['detail'] !== undefined && parsed['detail'] !== null) {
        const detail = parsed['detail'];
        if (typeof detail === 'string') {
          return detail.trim().length > 0 ? detail.trim() : fallback;
        }
        if (Array.isArray(detail)) {
          const formatted = QmartApi.formatValidationErrors(detail as FastApiValidationErrorItem[]);
          if (formatted.length > 0) {
            return formatted;
          }
        }
        const serialized = JSON.stringify(detail);
        if (serialized && serialized.length > 0 && serialized !== '{}') {
          return serialized;
        }
      }
      return fallback;
    } catch (_e) {
      const trimmed = rawResult.trim();
      return trimmed.length > 0 ? `${fallback}: ${trimmed.substring(0, 240)}` : fallback;
    }
  }

  private static handleAuthExpiryIfNeeded(statusCode: number, sentToken: string): void {
    if (statusCode === 401 && sentToken.length > 0 && sentToken === QmartApi.devToken) {
      QmartApi.devToken = '';
      QmartApi.devUser = undefined;
      QmartApi.devSessionRev += 1;
      QmartApi.clearPersistedDevSessionIfSignedOut().catch(() => {});
      const prev = AppStorage.get<number>('qmartAuthExpiredTick') ?? 0;
      AppStorage.setOrCreate<number>('qmartAuthExpiredTick', prev + 1);
    }
  }

  private static async request<T>(
    path: string,
    method: http.RequestMethod,
    body?: Object,
    includeAuth: boolean = true
  ): Promise<T> {
    const client = http.createHttp();
    const headers: Record<string, string> = {
      'Accept': 'application/json',
      'Accept-Encoding': 'gzip',
      'Accept-Language': QmartI18n.currentLocale(),
      'X-Qmart-Edition': 'open_core'
    };
    if (body !== undefined) {
      headers['Content-Type'] = 'application/json';
    }
    const sentToken = includeAuth ? QmartApi.devToken : '';
    if (sentToken.length > 0) {
      headers['Authorization'] = `Bearer ${sentToken}`;
    }
    try {
      const response = await client.request(`${QmartApi.baseUrl}${path}`, {
        method: method,
        header: headers,
        extraData: body !== undefined ? JSON.stringify(body) : undefined,
        expectDataType: http.HttpDataType.STRING,
        connectTimeout: 15000,
        readTimeout: 30000
      });
      if (response.responseCode < 200 || response.responseCode >= 300) {
        QmartApi.handleAuthExpiryIfNeeded(response.responseCode, sentToken);
        throw new Error(QmartApi.extractErrorMessage(String(response.result ?? ''), response.responseCode));
      }
      return JSON.parse(String(response.result)) as T;
    } finally {
      client.destroy();
    }
  }

  private static async requestNoContent(
    path: string,
    method: http.RequestMethod,
    includeAuth: boolean = true
  ): Promise<void> {
    const client = http.createHttp();
    const headers: Record<string, string> = {
      'Accept': 'application/json',
      'Accept-Language': QmartI18n.currentLocale(),
      'X-Qmart-Edition': 'open_core'
    };
    const sentToken = includeAuth ? QmartApi.devToken : '';
    if (sentToken.length > 0) {
      headers['Authorization'] = `Bearer ${sentToken}`;
    }
    try {
      const response = await client.request(`${QmartApi.baseUrl}${path}`, {
        method: method,
        header: headers,
        expectDataType: http.HttpDataType.STRING,
        connectTimeout: 15000,
        readTimeout: 30000
      });
      if (response.responseCode < 200 || response.responseCode >= 300) {
        QmartApi.handleAuthExpiryIfNeeded(response.responseCode, sentToken);
        throw new Error(QmartApi.extractErrorMessage(String(response.result ?? ''), response.responseCode));
      }
    } finally {
      client.destroy();
    }
  }

  private static buildMultipartBody(
    boundary: string,
    fileField: string,
    filename: string,
    mimeType: string,
    fileBytes: Uint8Array,
    extraFields?: Map<string, string>
  ): ArrayBuffer {
    const encoder = util.TextEncoder.create('utf-8');
    const chunks: Uint8Array[] = [];
    if (extraFields !== undefined) {
      extraFields.forEach((value: string, key: string) => {
        const partHeader = `--${boundary}\r\nContent-Disposition: form-data; name="${key}"\r\n\r\n${value}\r\n`;
        chunks.push(encoder.encodeInto(partHeader));
      });
    }
    const safeFilename = filename.replace(/["\r\n]/g, '_');
    const fileHeader =
      `--${boundary}\r\n` +
      `Content-Disposition: form-data; name="${fileField}"; filename="${safeFilename}"\r\n` +
      `Content-Type: ${mimeType}\r\n\r\n`;
    chunks.push(encoder.encodeInto(fileHeader));
    chunks.push(fileBytes);
    chunks.push(encoder.encodeInto(`\r\n--${boundary}--\r\n`));

    let totalLen = 0;
    for (let i = 0; i < chunks.length; i++) {
      totalLen += chunks[i].byteLength;
    }
    const out = new Uint8Array(totalLen);
    let offset = 0;
    for (let i = 0; i < chunks.length; i++) {
      out.set(chunks[i], offset);
      offset += chunks[i].byteLength;
    }
    return out.buffer;
  }

  private static async uploadMultipart<T>(
    path: string,
    fileField: string,
    filename: string,
    mimeType: string,
    fileBytes: Uint8Array,
    extraFields?: Map<string, string>,
    readTimeoutMs: number = 90000
  ): Promise<T> {
    const boundary = `----QmartForm${Date.now().toString(36)}${Math.floor(Math.random() * 1e6).toString(36)}`;
    const bodyBuf = QmartApi.buildMultipartBody(boundary, fileField, filename, mimeType, fileBytes, extraFields);
    const client = http.createHttp();
    const headers: Record<string, string> = {
      'Accept': 'application/json',
      'Accept-Language': QmartI18n.currentLocale(),
      'X-Qmart-Edition': 'open_core',
      'Content-Type': `multipart/form-data; boundary=${boundary}`
    };
    const sentToken = QmartApi.devToken;
    if (sentToken.length > 0) {
      headers['Authorization'] = `Bearer ${sentToken}`;
    }
    try {
      const response = await client.request(`${QmartApi.baseUrl}${path}`, {
        method: http.RequestMethod.POST,
        header: headers,
        extraData: bodyBuf,
        expectDataType: http.HttpDataType.STRING,
        connectTimeout: 20000,
        readTimeout: readTimeoutMs
      });
      if (response.responseCode < 200 || response.responseCode >= 300) {
        QmartApi.handleAuthExpiryIfNeeded(response.responseCode, sentToken);
        throw new Error(QmartApi.extractErrorMessage(String(response.result ?? ''), response.responseCode));
      }
      return JSON.parse(String(response.result)) as T;
    } finally {
      client.destroy();
    }
  }

  // ==========================================================================
  // Public Anonymous Catalog & Discovery Reads (includeAuth = false)
  // ==========================================================================

  static async getRegionInfo(langOverride?: string): Promise<QmartRegionInfo> {
    const lang = langOverride && langOverride.length > 0 ? langOverride : QmartI18n.currentLocale();
    return QmartApi.request<QmartRegionInfo>(
      `/api/v1/region?edition=open_core&lang=${encodeURIComponent(lang)}`,
      http.RequestMethod.GET,
      undefined,
      false
    );
  }

  static async getExploreFeed(
    device: string = 'phone',
    langOverride?: string,
    forceRefresh: boolean = false
  ): Promise<QmartExploreFeed> {
    const lang = langOverride && langOverride.length > 0 ? langOverride : QmartI18n.currentLocale();
    const cacheKey = `${device}:${lang}`;
    const now = Date.now();
    const cached = QmartApi.exploreFeedCache.get(cacheKey);
    const cachedAt = QmartApi.exploreFeedCacheAt.get(cacheKey) ?? 0;
    if (!forceRefresh && cached !== undefined && (now - cachedAt) < 5 * 60 * 1000) {
      return cached;
    }
    const fresh = await QmartApi.request<QmartExploreFeed>(
      `/api/v1/explore/feed?edition=open_core&os_family=harmonyos&device=${encodeURIComponent(device)}&lang=${encodeURIComponent(lang)}`,
      http.RequestMethod.GET,
      undefined,
      false
    );
    QmartApi.exploreFeedCache.set(cacheKey, fresh);
    QmartApi.exploreFeedCacheAt.set(cacheKey, Date.now());
    return fresh;
  }

  static async getExploreCardStory(
    cardId: number,
    device: string = 'phone',
    darkMode: boolean = false,
    slugs: string = '',
    title: string = '',
    langOverride?: string
  ): Promise<QmartExploreCardStory> {
    const lang = langOverride && langOverride.length > 0 ? langOverride : QmartI18n.currentLocale();
    const parts: string[] = [
      'edition=open_core',
      'os_family=harmonyos',
      `device=${encodeURIComponent(device)}`,
      `theme=${darkMode ? 'dark' : 'light'}`,
      'mode=native',
      `lang=${encodeURIComponent(lang)}`
    ];
    if (slugs.length > 0) {
      parts.push(`slugs=${encodeURIComponent(slugs)}`);
    }
    if (title.length > 0) {
      parts.push(`title=${encodeURIComponent(title)}`);
    }
    return QmartApi.request<QmartExploreCardStory>(
      `/api/v1/explore/cards/${cardId}/story?${parts.join('&')}`,
      http.RequestMethod.GET,
      undefined,
      false
    );
  }

  static async getAppsHome(
    device: string = 'all',
    forceRefresh: boolean = false,
    langOverride?: string,
    recentBundles: string[] = [],
    recentSlugs: string[] = []
  ): Promise<QmartAppsHomeData> {
    const lang = langOverride && langOverride.length > 0 ? langOverride : QmartI18n.currentLocale();
    const bundlesParam = recentBundles.slice(0, 20).join(',');
    const slugsParam = recentSlugs.slice(0, 20).join(',');
    const cacheKey = `${device}:${lang}:${bundlesParam}:${slugsParam}`;
    const now = Date.now();
    const cached = QmartApi.appsHomeCache.get(cacheKey);
    const cachedAt = QmartApi.appsHomeCacheAt.get(cacheKey) ?? 0;
    if (!forceRefresh && cached !== undefined && (now - cachedAt) < 5 * 60 * 1000) {
      return cached;
    }
    const parts: string[] = [
      'edition=open_core',
      'os_family=harmonyos',
      `device=${encodeURIComponent(device)}`,
      `lang=${encodeURIComponent(lang)}`
    ];
    if (bundlesParam.length > 0) {
      parts.push(`recent_bundles=${encodeURIComponent(bundlesParam)}`);
    }
    if (slugsParam.length > 0) {
      parts.push(`recent_slugs=${encodeURIComponent(slugsParam)}`);
    }
    const fresh = await QmartApi.request<QmartAppsHomeData>(
      `/api/v1/store/apps-home?${parts.join('&')}`,
      http.RequestMethod.GET,
      undefined,
      false
    );
    QmartApi.appsHomeCache.set(cacheKey, fresh);
    QmartApi.appsHomeCacheAt.set(cacheKey, Date.now());
    return fresh;
  }

  static async getStoreSection(
    sectionKey: string,
    device: string = 'all',
    limit: number = 150,
    langOverride?: string,
    recentBundles: string[] = [],
    recentSlugs: string[] = []
  ): Promise<QmartStoreShelfSection> {
    const lang = langOverride && langOverride.length > 0 ? langOverride : QmartI18n.currentLocale();
    const parts: string[] = [
      'edition=open_core',
      'os_family=harmonyos',
      `device=${encodeURIComponent(device)}`,
      `limit=${limit}`,
      `lang=${encodeURIComponent(lang)}`
    ];
    const bundlesParam = recentBundles.slice(0, 20).join(',');
    const slugsParam = recentSlugs.slice(0, 20).join(',');
    if (bundlesParam.length > 0) {
      parts.push(`recent_bundles=${encodeURIComponent(bundlesParam)}`);
    }
    if (slugsParam.length > 0) {
      parts.push(`recent_slugs=${encodeURIComponent(slugsParam)}`);
    }
    return QmartApi.request<QmartStoreShelfSection>(
      `/api/v1/store/sections/${encodeURIComponent(sectionKey)}?${parts.join('&')}`,
      http.RequestMethod.GET,
      undefined,
      false
    );
  }

  static async getBundleManifest(): Promise<QmartBundleManifestItem[]> {
    return QmartApi.request<QmartBundleManifestItem[]>(
      '/api/v1/apps/bundle-manifest?edition=open_core&os_family=harmonyos',
      http.RequestMethod.GET,
      undefined,
      false
    );
  }

  static async getCategoryHub(category: string, device: string = 'all', langOverride?: string): Promise<QmartCategoryHubData> {
    const lang = langOverride && langOverride.length > 0 ? langOverride : QmartI18n.currentLocale();
    return QmartApi.request<QmartCategoryHubData>(
      `/api/v1/store/categories/${encodeURIComponent(category)}?edition=open_core&os_family=harmonyos&device=${encodeURIComponent(device)}&lang=${encodeURIComponent(lang)}`,
      http.RequestMethod.GET,
      undefined,
      false
    );
  }

  static async getCategoryRanking(
    category: string,
    by: string = 'downloads',
    device: string = 'all',
    limit: number = 100,
    langOverride?: string
  ): Promise<QmartAppSummary[]> {
    const lang = langOverride && langOverride.length > 0 ? langOverride : QmartI18n.currentLocale();
    return QmartApi.request<QmartAppSummary[]>(
      `/api/v1/store/categories/${encodeURIComponent(category)}/ranking?edition=open_core&os_family=harmonyos&by=${encodeURIComponent(by)}&device=${encodeURIComponent(device)}&limit=${limit}&lang=${encodeURIComponent(lang)}`,
      http.RequestMethod.GET,
      undefined,
      false
    );
  }

  static async getAppRelated(slug: string, device: string = 'all', langOverride?: string): Promise<QmartAppRelatedData> {
    const lang = langOverride && langOverride.length > 0 ? langOverride : QmartI18n.currentLocale();
    return QmartApi.request<QmartAppRelatedData>(
      `/api/v1/apps/${encodeURIComponent(slug)}/related?edition=open_core&os_family=harmonyos&device=${encodeURIComponent(device)}&lang=${encodeURIComponent(lang)}`,
      http.RequestMethod.GET,
      undefined,
      false
    );
  }

  static async getAppReviews(slug: string): Promise<QmartReviewsSummary> {
    return QmartApi.request<QmartReviewsSummary>(
      `/api/v1/apps/${encodeURIComponent(slug)}/reviews`,
      http.RequestMethod.GET,
      undefined,
      false
    );
  }

  static async submitAppReview(slug: string, payload: QmartReviewSubmitPayload): Promise<QmartReviewItem> {
    return QmartApi.request<QmartReviewItem>(
      `/api/v1/apps/${encodeURIComponent(slug)}/reviews`,
      http.RequestMethod.POST,
      payload
    );
  }

  static async getClaimStatus(slug: string): Promise<QmartClaimStatus> {
    return QmartApi.request<QmartClaimStatus>(
      `/api/v1/apps/${encodeURIComponent(slug)}/claim-status`,
      http.RequestMethod.GET,
      undefined,
      false
    );
  }

  static async createAppClaim(appId: number, method: string, proofDetail: string): Promise<QmartClaimItem> {
    const payload: QmartClaimCreatePayload = {
      method: method,
      proof_detail: proofDetail
    };
    return QmartApi.request<QmartClaimItem>(`/api/v1/apps/${appId}/claims`, http.RequestMethod.POST, payload);
  }

  static async verifyAppClaim(claimId: number, proofDetail?: string): Promise<QmartClaimItem> {
    const payload: QmartClaimVerifyPayload = {
      proof_detail: proofDetail
    };
    return QmartApi.request<QmartClaimItem>(`/api/v1/claims/${claimId}/verify`, http.RequestMethod.POST, payload);
  }

  static async listApps(query: string = '', category: string = '全部', device: string = '', langOverride?: string): Promise<QmartAppSummary[]> {
    const lang = langOverride && langOverride.length > 0 ? langOverride : QmartI18n.currentLocale();
    const parts: string[] = ['edition=open_core', 'os_family=harmonyos', `lang=${encodeURIComponent(lang)}`];
    if (query.trim().length > 0) {
      parts.push(`q=${encodeURIComponent(query.trim())}`);
    }
    if (category.length > 0 && category !== '全部') {
      parts.push(`category=${encodeURIComponent(category)}`);
    }
    if (device.length > 0) {
      parts.push(`device=${encodeURIComponent(device)}`);
    }
    return QmartApi.request<QmartAppSummary[]>(
      `/api/v1/apps?${parts.join('&')}`,
      http.RequestMethod.GET,
      undefined,
      false
    );
  }

  static async getAppDetail(slug: string, langOverride?: string): Promise<QmartAppDetail> {
    const lang = langOverride && langOverride.length > 0 ? langOverride : QmartI18n.currentLocale();
    return QmartApi.request<QmartAppDetail>(
      `/api/v1/apps/${encodeURIComponent(slug)}?edition=open_core&os_family=harmonyos&lang=${encodeURIComponent(lang)}`,
      http.RequestMethod.GET,
      undefined,
      false
    );
  }

  // ==========================================================================
  // Developer Authentication & Release Freshness Actions
  // ==========================================================================

  static async loginDeveloper(emailOrUsername: string, password: string): Promise<QmartAuthResult> {
    const payload: QmartLoginPayload = {
      email_or_username: emailOrUsername.trim(),
      password: password
    };
    return QmartApi.request<QmartAuthResult>('/api/v1/auth/login', http.RequestMethod.POST, payload, false);
  }

  static async registerDeveloper(
    email: string,
    username: string,
    displayName: string,
    password: string,
    githubUsername: string = ''
  ): Promise<QmartAuthResult> {
    const payload: QmartRegisterPayload = {
      email: email.trim(),
      username: username.trim(),
      display_name: displayName.trim() || username.trim(),
      password: password,
      github_username: githubUsername.trim().length > 0 ? githubUsername.trim() : undefined
    };
    return QmartApi.request<QmartAuthResult>('/api/v1/auth/register', http.RequestMethod.POST, payload, false);
  }

  static async startGoogleLogin(): Promise<QmartGoogleLoginStart> {
    return QmartApi.request<QmartGoogleLoginStart>('/api/v1/auth/google/start', http.RequestMethod.POST, undefined, false);
  }

  static async pollGoogleLogin(transactionId: string): Promise<QmartGoogleLoginPoll> {
    const payload: QmartGooglePollPayload = { transaction_id: transactionId };
    return QmartApi.request<QmartGoogleLoginPoll>('/api/v1/auth/google/poll', http.RequestMethod.POST, payload, false);
  }

  static async getMyDeveloperApps(): Promise<QmartAppSummary[]> {
    return QmartApi.request<QmartAppSummary[]>('/api/v1/developer/apps', http.RequestMethod.GET);
  }

  static async checkAppUpdateNow(slug: string, force: boolean = true): Promise<QmartCheckAppUpdateResponse> {
    // Strictly anonymous: never attach developer Bearer auth to public release freshness checks.
    return QmartApi.request<QmartCheckAppUpdateResponse>(
      `/api/v1/apps/${encodeURIComponent(slug)}/check-update?edition=open_core&os_family=harmonyos&force=${force ? 'true' : 'false'}`,
      http.RequestMethod.POST,
      undefined,
      false
    );
  }

  static async reportAppUpdateHint(
    slug: string,
    observedTag: string,
    source: string = 'native_detail',
    clientId: string = ''
  ): Promise<QmartCheckAppUpdateResponse> {
    const body: QmartUpdateHintPayload = {
      observed_tag: observedTag.trim(),
      source: source,
      client_id: clientId.length > 0 ? clientId : undefined
    };
    // Strictly anonymous: never attach developer Bearer auth to crowdsourced update hints.
    return QmartApi.request<QmartCheckAppUpdateResponse>(
      `/api/v1/apps/${encodeURIComponent(slug)}/update-hint?edition=open_core&os_family=harmonyos`,
      http.RequestMethod.POST,
      body,
      false
    );
  }

  private static isPrereleaseTag(tag: string, tagPrefix: string = ''): boolean {
    let remainder = (tag || '').trim();
    const prefix = (tagPrefix || '').trim();
    if (prefix.length > 0 && remainder.toLowerCase().startsWith(prefix.toLowerCase())) {
      remainder = remainder.substring(prefix.length);
    }
    // Strip SemVer build metadata (+...) and pure 5+ digit build-code suffixes (-1000036)
    // before testing prerelease markers so tags like `0.7.2-1000036` are not misclassified.
    remainder = remainder.split('+')[0].trim().replace(/-\d{5,}$/, '').trim();
    if (/(?:^|[-._])(?:alpha|beta|rc|pre|preview|canary|nightly|snapshot|dev|exp|experimental)(?:[-._]?\d+)?$/i.test(remainder)) {
      return true;
    }
    return /\d+\.\d+(?:\.\d+)*-[a-zA-Z]/.test(remainder);
  }

  /**
   * Zero-API-quota crowdsourced GitHub release probe running on the user's own device IP.
   * Fetches tiny `releases.atom` (~2-8 KB) and extracts the latest matching tag without touching api.github.com.
   */
  static async probeGitHubLatestTag(
    githubRepo: string,
    tagPrefix: string = '',
    includePrerelease: boolean = false
  ): Promise<string> {
    const cleanRepo = normalizeGitHubRepo(githubRepo);
    if (cleanRepo.length === 0) {
      return '';
    }
    const prefixLower = (tagPrefix || '').trim().toLowerCase();
    const req = http.createHttp();
    try {
      const resp = await req.request(`https://github.com/${cleanRepo}/releases.atom`, {
        method: http.RequestMethod.GET,
        connectTimeout: 4500,
        readTimeout: 4500,
        expectDataType: http.HttpDataType.STRING,
        header: {
          'Accept': 'application/atom+xml,application/xml,text/xml;q=0.9,*/*;q=0.8',
          'User-Agent': 'QmartClient/1.0'
        }
      });
      if (resp.responseCode !== 200) {
        return '';
      }
      const xml = typeof resp.result === 'string' ? resp.result : '';
      if (xml.length === 0) {
        return '';
      }
      const escapedRepo = cleanRepo.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      const pattern = new RegExp(
        `<link\\b[^>]*\\bhref=["']https:\\/\\/github\\.com\\/${escapedRepo}\\/releases\\/tag\\/([^"'<>?#\\s]+)["']`,
        'gi'
      );
      let match: RegExpExecArray | null = pattern.exec(xml);
      while (match !== null) {
        const rawTag = match[1] || '';
        let decoded = rawTag;
        try {
          decoded = decodeURIComponent(rawTag).trim();
        } catch (_) {
          decoded = rawTag.trim();
        }
        if (decoded.length > 0) {
          if (prefixLower.length === 0 || decoded.toLowerCase().startsWith(prefixLower)) {
            if (includePrerelease || !QmartApi.isPrereleaseTag(decoded, tagPrefix)) {
              return decoded;
            }
          }
        }
        match = pattern.exec(xml);
      }
      return '';
    } catch (_) {
      return '';
    } finally {
      req.destroy();
    }
  }

  // ==========================================================================
  // Anonymous Update Push & Local Watchlist Store (includeAuth = false)
  // ==========================================================================

  static async getPushVapidPublicKey(): Promise<QmartVapidKeyResult> {
    return QmartApi.request<QmartVapidKeyResult>(
      '/api/v1/push/vapid-public-key',
      http.RequestMethod.GET,
      undefined,
      false
    );
  }

  static async getPushStatus(clientId: string): Promise<QmartPushStatus> {
    return QmartApi.request<QmartPushStatus>(
      `/api/v1/push/status?client_id=${encodeURIComponent(clientId)}`,
      http.RequestMethod.GET,
      undefined,
      false
    );
  }

  static async subscribePush(payload: QmartPushSubscribePayload): Promise<QmartPushStatus> {
    return QmartApi.request<QmartPushStatus>('/api/v1/push/subscribe', http.RequestMethod.POST, payload, false);
  }

  static async requestMeowChallenge(
    clientId: string,
    nickname: string,
    deviceName: string
  ): Promise<QmartMeowChallengeResponse> {
    const body: QmartMeowChallengePayload = {
      client_id: clientId,
      nickname: nickname.trim(),
      device_name: deviceName
    };
    return QmartApi.request<QmartMeowChallengeResponse>(
      '/api/v1/push/meow/challenge',
      http.RequestMethod.POST,
      body,
      false
    );
  }

  static async confirmMeowChallenge(
    clientId: string,
    code: string,
    deviceName: string,
    enabled: boolean = true
  ): Promise<QmartPushStatus> {
    const body: QmartMeowConfirmPayload = {
      client_id: clientId,
      code: code.trim(),
      device_name: deviceName,
      enabled: enabled
    };
    return QmartApi.request<QmartPushStatus>('/api/v1/push/meow/confirm', http.RequestMethod.POST, body, false);
  }

  static async unsubscribePush(clientId: string): Promise<QmartPushStatus> {
    const body: QmartPushClientPayload = { client_id: clientId };
    return QmartApi.request<QmartPushStatus>('/api/v1/push/unsubscribe', http.RequestMethod.POST, body, false);
  }

  static async sendTestPush(clientId: string): Promise<Record<string, Object>> {
    const body: QmartPushClientPayload = { client_id: clientId };
    return QmartApi.request<Record<string, Object>>('/api/v1/push/test', http.RequestMethod.POST, body, false);
  }

  /**
   * Explicitly opt in or out of release notifications for a single app in Open Core
   * (no local installed-package scanning).
   */
  static async watchPushApp(
    clientId: string,
    slugOrBundle: string,
    watch: boolean = true,
    versionCode: number = 0,
    versionName: string = ''
  ): Promise<QmartPushStatus> {
    const body: QmartPushWatchPayload = {
      client_id: clientId,
      slug_or_bundle: slugOrBundle.trim(),
      action: watch ? 'watch' : 'unwatch',
      version_code: Math.max(0, Math.floor(versionCode)),
      version_name: versionName.trim()
    };
    return QmartApi.request<QmartPushStatus>('/api/v1/push/watch', http.RequestMethod.POST, body, false);
  }

  static async getLocallyWatchedSlugs(context: common.UIAbilityContext): Promise<string[]> {
    try {
      const store = await preferences.getPreferences(context, DEV_SESSION_STORE);
      const raw = String(await store.get('qmart_watched_slugs', '[]'));
      const parsed = JSON.parse(raw) as Object;
      if (!Array.isArray(parsed)) {
        return [];
      }
      const out: string[] = [];
      for (let i = 0; i < parsed.length; i++) {
        const s = String(parsed[i]).trim();
        if (s.length > 0 && !out.includes(s)) {
          out.push(s);
        }
      }
      return out;
    } catch (_) {
      return [];
    }
  }

  static async isAppWatchedLocally(context: common.UIAbilityContext, slug: string): Promise<boolean> {
    const clean = slug.trim();
    if (clean.length === 0) {
      return false;
    }
    const list = await QmartApi.getLocallyWatchedSlugs(context);
    return list.includes(clean);
  }

  static async setAppWatchedLocally(context: common.UIAbilityContext, slug: string, watched: boolean): Promise<void> {
    const clean = slug.trim();
    if (clean.length === 0) {
      return;
    }
    try {
      const list = await QmartApi.getLocallyWatchedSlugs(context);
      const next: string[] = [];
      for (let i = 0; i < list.length; i++) {
        if (list[i] !== clean) {
          next.push(list[i]);
        }
      }
      if (watched) {
        next.push(clean);
      }
      const store = await preferences.getPreferences(context, DEV_SESSION_STORE);
      await store.put('qmart_watched_slugs', JSON.stringify(next));
      await store.flush();
    } catch (_) {
      // ignore local watch persistence failure
    }
  }

  static async clearWatchedSlugsLocally(context: common.UIAbilityContext): Promise<void> {
    try {
      const store = await preferences.getPreferences(context, DEV_SESSION_STORE);
      await store.delete('qmart_watched_slugs');
      await store.flush();
    } catch (_) {
      // ignore local watch cleanup failure
    }
  }

  // ==========================================================================
  // Developer Submission, Store Links & Media Management (includeAuth = true)
  // ==========================================================================

  private static isDefaultGlobalRegions(regions?: string[]): boolean {
    if (!regions || regions.length === 0) {
      return true;
    }
    if (regions.length === 1) {
      const tag = (regions[0] ?? '').trim().toUpperCase();
      return tag === 'GLOBAL' || tag === 'ALL';
    }
    return false;
  }

  private static buildGitHubImportPayload(
    repo: string,
    category: string,
    prefix: string,
    includePrerelease: boolean,
    appgalleryUrl: string,
    apptestUrl: string,
    appgalleryRegions?: string[],
    apptestRegions?: string[],
    appId?: number
  ): QmartGitHubImportPayload {
    const hasExistingApp = appId !== undefined && appId > 0;
    const trimmedAgUrl = appgalleryUrl.trim();
    const trimmedAtUrl = apptestUrl.trim();
    const payload: QmartGitHubImportPayload = {
      github_repo: repo.trim(),
      release_tag_prefix: prefix.trim().length > 0 ? prefix.trim() : undefined,
      category: category,
      include_prerelease: includePrerelease
    };
    if (hasExistingApp) {
      payload.app_id = appId;
      payload.appgallery_url = trimmedAgUrl;
      payload.apptest_url = trimmedAtUrl;
      if (appgalleryRegions !== undefined) {
        payload.appgallery_regions = appgalleryRegions;
      }
      if (apptestRegions !== undefined) {
        payload.apptest_regions = apptestRegions;
      }
    } else {
      if (trimmedAgUrl.length > 0) {
        payload.appgallery_url = trimmedAgUrl;
      }
      if (trimmedAtUrl.length > 0) {
        payload.apptest_url = trimmedAtUrl;
      }
      if (
        appgalleryRegions !== undefined &&
        appgalleryRegions.length > 0 &&
        !QmartApi.isDefaultGlobalRegions(appgalleryRegions)
      ) {
        payload.appgallery_regions = appgalleryRegions;
      }
      if (
        apptestRegions !== undefined &&
        apptestRegions.length > 0 &&
        !QmartApi.isDefaultGlobalRegions(apptestRegions)
      ) {
        payload.apptest_regions = apptestRegions;
      }
    }
    return payload;
  }

  static async importFromGitHub(
    repo: string,
    category: string,
    prefix: string,
    includePrerelease: boolean,
    appgalleryUrl: string = '',
    apptestUrl: string = '',
    appgalleryRegions?: string[],
    apptestRegions?: string[],
    appId?: number
  ): Promise<QmartAppDetail> {
    const payload: QmartGitHubImportPayload = QmartApi.buildGitHubImportPayload(
      repo,
      category,
      prefix,
      includePrerelease,
      appgalleryUrl,
      apptestUrl,
      appgalleryRegions,
      apptestRegions,
      appId
    );
    return QmartApi.request<QmartAppDetail>('/api/v1/developer/apps/import-github', http.RequestMethod.POST, payload);
  }

  static async updateAppStoreLinks(
    appId: number,
    appgalleryUrl: string,
    apptestUrl: string,
    appgalleryRegions?: string[],
    apptestRegions?: string[]
  ): Promise<QmartAppDetail> {
    const payload: QmartStoreLinksPayload = {
      appgallery_url: appgalleryUrl.trim().length > 0 ? appgalleryUrl.trim() : null,
      apptest_url: apptestUrl.trim().length > 0 ? apptestUrl.trim() : null,
      appgallery_regions: appgalleryRegions,
      apptest_regions: apptestRegions
    };
    return QmartApi.request<QmartAppDetail>(
      `/api/v1/developer/apps/${appId}/store-links`,
      http.RequestMethod.POST,
      payload
    );
  }

  static async getDeveloperApp(appId: number): Promise<QmartAppDetail> {
    return QmartApi.request<QmartAppDetail>(`/api/v1/developer/apps/${appId}`, http.RequestMethod.GET);
  }

  static async syncDeveloperAppGitHub(appId: number): Promise<QmartGitHubSyncRes> {
    return QmartApi.request<QmartGitHubSyncRes>(`/api/v1/developer/apps/${appId}/sync-github`, http.RequestMethod.POST);
  }

  static async submitForReview(appId: number): Promise<QmartAppDetail> {
    return QmartApi.request<QmartAppDetail>(`/api/v1/developer/apps/${appId}/submit`, http.RequestMethod.POST);
  }

  static async importFromGitHubAsStaff(
    repo: string,
    category: string,
    prefix: string,
    includePrerelease: boolean,
    appgalleryUrl: string = '',
    apptestUrl: string = '',
    appgalleryRegions?: string[],
    apptestRegions?: string[],
    appId?: number
  ): Promise<QmartAppDetail> {
    const payload: QmartGitHubImportPayload = QmartApi.buildGitHubImportPayload(
      repo,
      category,
      prefix,
      includePrerelease,
      appgalleryUrl,
      apptestUrl,
      appgalleryRegions,
      apptestRegions,
      appId
    );
    return QmartApi.request<QmartAppDetail>('/api/v1/admin/apps/import-github', http.RequestMethod.POST, payload);
  }

  static async uploadAppScreenshot(
    appId: number,
    deviceType: string,
    filename: string,
    mimeType: string,
    bytes: Uint8Array
  ): Promise<QmartMediaItem> {
    const fields = new Map<string, string>();
    fields.set('device_type', deviceType);
    return QmartApi.uploadMultipart<QmartMediaItem>(
      `/api/v1/developer/apps/${appId}/media/image`,
      'file',
      filename,
      mimeType,
      bytes,
      fields
    );
  }

  static async deleteAppMedia(appId: number, mediaId: number): Promise<void> {
    return QmartApi.requestNoContent(`/api/v1/developer/apps/${appId}/media/${mediaId}`, http.RequestMethod.DELETE);
  }

  static async uploadAppIcon(
    appId: number,
    filename: string,
    mimeType: string,
    bytes: Uint8Array,
    asStaff: boolean = false
  ): Promise<QmartAppDetail> {
    const path = asStaff ? `/api/v1/admin/apps/${appId}/icon` : `/api/v1/developer/apps/${appId}/icon`;
    return QmartApi.uploadMultipart<QmartAppDetail>(path, 'file', filename, mimeType, bytes);
  }

  static async uploadAppHeroCover(
    appId: number,
    filename: string,
    mimeType: string,
    bytes: Uint8Array,
    asStaff: boolean = false
  ): Promise<QmartAppDetail> {
    const path = asStaff ? `/api/v1/admin/apps/${appId}/hero-cover` : `/api/v1/developer/apps/${appId}/hero-cover`;
    return QmartApi.uploadMultipart<QmartAppDetail>(path, 'file', filename, mimeType, bytes);
  }

  static async regenerateAppHeroCover(appId: number, asStaff: boolean = false): Promise<QmartAppDetail> {
    const path = asStaff
      ? `/api/v1/admin/apps/${appId}/hero-cover/regenerate`
      : `/api/v1/developer/apps/${appId}/hero-cover/regenerate`;
    return QmartApi.request<QmartAppDetail>(path, http.RequestMethod.POST);
  }

  // ==========================================================================
  // Staff & Admin Moderation Queues (includeAuth = true)
  // ==========================================================================

  static async getStaffQueuesSummary(): Promise<QmartReviewQueuesSummary> {
    return QmartApi.request<QmartReviewQueuesSummary>('/api/v1/admin/queues/summary', http.RequestMethod.GET);
  }

  static async listAdminApps(statusFilter: string = '', q: string = ''): Promise<QmartAppSummary[]> {
    const params: string[] = [];
    if (statusFilter.trim().length > 0) {
      params.push(`status=${encodeURIComponent(statusFilter.trim())}`);
    }
    if (q.trim().length > 0) {
      params.push(`q=${encodeURIComponent(q.trim())}`);
    }
    const qs = params.length > 0 ? `?${params.join('&')}` : '';
    return QmartApi.request<QmartAppSummary[]>(`/api/v1/admin/apps${qs}`, http.RequestMethod.GET);
  }

  static async getAdminAppDetail(appId: number): Promise<QmartAppDetail> {
    return QmartApi.request<QmartAppDetail>(`/api/v1/admin/apps/${appId}`, http.RequestMethod.GET);
  }

  static async syncAdminAppGitHub(appId: number): Promise<QmartGitHubSyncRes> {
    return QmartApi.request<QmartGitHubSyncRes>(`/api/v1/admin/apps/${appId}/sync-github`, http.RequestMethod.POST);
  }

  static async publishAppAsStaff(appId: number, reviewNote: string = ''): Promise<QmartAppDetail> {
    const payload: QmartReviewNotePayload = { review_note: reviewNote.trim() };
    return QmartApi.request<QmartAppDetail>(`/api/v1/admin/apps/${appId}/publish`, http.RequestMethod.POST, payload);
  }

  static async rejectAppAsStaff(appId: number, reviewNote: string): Promise<QmartAppDetail> {
    const payload: QmartReviewNotePayload = { review_note: reviewNote.trim() };
    return QmartApi.request<QmartAppDetail>(`/api/v1/admin/apps/${appId}/reject`, http.RequestMethod.POST, payload);
  }

  static async unpublishAppAsStaff(appId: number, reviewNote: string = ''): Promise<QmartAppDetail> {
    const trimmed = reviewNote.trim();
    if (trimmed.length > 0) {
      const payload: QmartReviewNotePayload = { review_note: trimmed };
      return QmartApi.request<QmartAppDetail>(`/api/v1/admin/apps/${appId}/unpublish`, http.RequestMethod.POST, payload);
    }
    return QmartApi.request<QmartAppDetail>(`/api/v1/admin/apps/${appId}/unpublish`, http.RequestMethod.POST);
  }

  static async listAdminClaims(statusFilter: string = ''): Promise<QmartAdminClaimItem[]> {
    const qs = statusFilter.trim().length > 0 ? `?status=${encodeURIComponent(statusFilter.trim())}` : '';
    return QmartApi.request<QmartAdminClaimItem[]>(`/api/v1/admin/claims${qs}`, http.RequestMethod.GET);
  }

  static async approveClaimAsStaff(claimId: number, reviewNote: string = ''): Promise<QmartAdminClaimItem> {
    const payload: QmartReviewNotePayload = { review_note: reviewNote.trim() };
    return QmartApi.request<QmartAdminClaimItem>(`/api/v1/admin/claims/${claimId}/approve`, http.RequestMethod.POST, payload);
  }

  static async rejectClaimAsStaff(claimId: number, reviewNote: string = ''): Promise<QmartAdminClaimItem> {
    const payload: QmartReviewNotePayload = { review_note: reviewNote.trim() };
    return QmartApi.request<QmartAdminClaimItem>(`/api/v1/admin/claims/${claimId}/reject`, http.RequestMethod.POST, payload);
  }

  static async listModerationEvents(unresolvedOnly: boolean = true): Promise<QmartModerationEventItem[]> {
    const qs = `?unresolved_only=${unresolvedOnly ? 'true' : 'false'}&limit=100`;
    return QmartApi.request<QmartModerationEventItem[]>(`/api/v1/admin/moderation/events${qs}`, http.RequestMethod.GET);
  }

  static async resolveModerationEvent(eventId: number, note: string = ''): Promise<QmartModerationEventItem> {
    const payload: QmartModerateNotePayload = { note: note.trim() };
    return QmartApi.request<QmartModerationEventItem>(
      `/api/v1/admin/moderation/events/${eventId}/resolve`,
      http.RequestMethod.POST,
      payload
    );
  }

  static async listFlaggedReviews(flaggedOnly: boolean = true): Promise<QmartAdminFlaggedReviewItem[]> {
    const qs = `?flagged_only=${flaggedOnly ? 'true' : 'false'}&limit=100`;
    return QmartApi.request<QmartAdminFlaggedReviewItem[]>(`/api/v1/admin/reviews${qs}`, http.RequestMethod.GET);
  }

  static async approveFlaggedReview(reviewId: number, note: string = ''): Promise<QmartAdminFlaggedReviewItem> {
    const payload: QmartModerateNotePayload = { note: note.trim() };
    return QmartApi.request<QmartAdminFlaggedReviewItem>(
      `/api/v1/admin/reviews/${reviewId}/approve`,
      http.RequestMethod.POST,
      payload
    );
  }

  static async hideFlaggedReview(reviewId: number, note: string = ''): Promise<QmartAdminFlaggedReviewItem> {
    const payload: QmartModerateNotePayload = { note: note.trim() };
    return QmartApi.request<QmartAdminFlaggedReviewItem>(
      `/api/v1/admin/reviews/${reviewId}/hide`,
      http.RequestMethod.POST,
      payload
    );
  }

  static async getReviewHistory(outcome: string = 'all'): Promise<QmartReviewHistoryResponse> {
    return QmartApi.request<QmartReviewHistoryResponse>(
      `/api/v1/admin/review-history?outcome=${encodeURIComponent(outcome)}&limit=80`,
      http.RequestMethod.GET
    );
  }

  static async listAdminTakedowns(statusFilter: string = ''): Promise<QmartAdminTakedownItem[]> {
    const qs = statusFilter.trim().length > 0 ? `?status=${encodeURIComponent(statusFilter.trim())}` : '';
    return QmartApi.request<QmartAdminTakedownItem[]>(`/api/v1/admin/takedowns${qs}`, http.RequestMethod.GET);
  }

  static async resolveTakedownAsStaff(
    takedownId: number,
    decision: 'under_review' | 'taken_down' | 'rejected' | 'counter_notice',
    resolutionNote: string = ''
  ): Promise<QmartAdminTakedownItem> {
    const payload: QmartTakedownResolvePayload = {
      decision: decision,
      resolution_note: resolutionNote.trim()
    };
    return QmartApi.request<QmartAdminTakedownItem>(
      `/api/v1/admin/takedowns/${takedownId}/resolve`,
      http.RequestMethod.POST,
      payload
    );
  }

  // ==========================================================================
  // Anonymous Client Identity & Telemetry Privacy (includeAuth = false)
  // ==========================================================================

  private static parseStoredClientIdList(raw: string): string[] {
    try {
      const parsed = JSON.parse(raw) as Object;
      if (!Array.isArray(parsed)) {
        return [];
      }
      const out: string[] = [];
      for (let i = 0; i < parsed.length; i++) {
        const s = String(parsed[i]).trim();
        if (s.length >= 8 && out.indexOf(s) < 0) {
          out.push(s);
        }
      }
      return out;
    } catch (_) {
      return [];
    }
  }

  private static async recordLegacyClientIds(
    devStore: preferences.Preferences,
    ids: string[]
  ): Promise<void> {
    if (ids.length === 0) {
      return;
    }
    try {
      const raw = String(await devStore.get('qmart_legacy_client_ids', '[]'));
      const existing = QmartApi.parseStoredClientIdList(raw);
      let changed = false;
      for (let i = 0; i < ids.length; i++) {
        const clean = (ids[i] ?? '').trim();
        if (clean.length >= 8 && existing.indexOf(clean) < 0) {
          existing.push(clean);
          changed = true;
        }
      }
      if (changed) {
        await devStore.put('qmart_legacy_client_ids', JSON.stringify(existing));
        await devStore.flush();
      }
    } catch (_) {
      // ignore legacy ID persistence error
    }
  }

  /**
   * Collects every distinct persisted client ID across current and legacy preference
   * stores (including any historical IDs preserved before unifying). NEVER mints a new ID.
   */
  static async getAllExistingClientIds(context: common.UIAbilityContext): Promise<string[]> {
    const out: string[] = [];
    const pushUnique = (raw: string): void => {
      const clean = (raw ?? '').trim();
      if (clean.length >= 8 && out.indexOf(clean) < 0) {
        out.push(clean);
      }
    };
    try {
      const devStore = await preferences.getPreferences(context, DEV_SESSION_STORE);
      pushUnique(String(await devStore.get('qmart_client_id', '')));
      const legacy = QmartApi.parseStoredClientIdList(String(await devStore.get('qmart_legacy_client_ids', '[]')));
      for (let i = 0; i < legacy.length; i++) {
        pushUnique(legacy[i]);
      }
    } catch (_) {
      // ignore
    }
    try {
      const pushStore = await preferences.getPreferences(context, PUSH_CLIENT_STORE);
      pushUnique(String(await pushStore.get('clientId', '')));
    } catch (_) {
      // ignore
    }
    try {
      const legacyPushStore = await preferences.getPreferences(context, LEGACY_PUSH_CLIENT_STORE);
      pushUnique(String(await legacyPushStore.get('clientId', '')));
    } catch (_) {
      // ignore
    }
    return out;
  }

  /**
   * Returns the previously persisted anonymous client ID if one already exists,
   * or `''` if none has ever been created. NEVER mints a new identifier.
   */
  static async getExistingClientId(context: common.UIAbilityContext): Promise<string> {
    const all = await QmartApi.getAllExistingClientIds(context);
    return all.length > 0 ? all[0] : '';
  }

  /**
   * Single unified client ID store shared across anonymous telemetry and explicit
   * update-watch push subscriptions. Preserves any distinct legacy client IDs before
   * unifying so opt-out can scrub all historical IDs cleanly.
   */
  static async getOrCreateClientId(context: common.UIAbilityContext): Promise<string> {
    try {
      const devStore = await preferences.getPreferences(context, DEV_SESSION_STORE);
      let pushStore: preferences.Preferences | undefined = undefined;
      try {
        pushStore = await preferences.getPreferences(context, PUSH_CLIENT_STORE);
      } catch (_) {
        pushStore = undefined;
      }
      let legacyPushCid = '';
      try {
        const legacyPushStore = await preferences.getPreferences(context, LEGACY_PUSH_CLIENT_STORE);
        legacyPushCid = String(await legacyPushStore.get('clientId', '')).trim();
      } catch (_) {
        legacyPushCid = '';
      }

      const devCid = String(await devStore.get('qmart_client_id', '')).trim();
      const pushCid = pushStore ? String(await pushStore.get('clientId', '')).trim() : '';

      let canonical = '';
      if (devCid.length >= 8) {
        canonical = devCid;
      } else if (pushCid.length >= 8) {
        canonical = pushCid;
      } else if (legacyPushCid.length >= 8) {
        canonical = legacyPushCid;
      } else {
        canonical = `qm-${Date.now().toString(36)}-${Math.floor(Math.random() * 1e9).toString(36)}`;
      }

      // Preserve any distinct legacy client IDs BEFORE unifying stores to `canonical`.
      const displaced: string[] = [];
      if (devCid.length >= 8 && devCid !== canonical) {
        displaced.push(devCid);
      }
      if (pushCid.length >= 8 && pushCid !== canonical && displaced.indexOf(pushCid) < 0) {
        displaced.push(pushCid);
      }
      if (legacyPushCid.length >= 8 && legacyPushCid !== canonical && displaced.indexOf(legacyPushCid) < 0) {
        displaced.push(legacyPushCid);
      }
      if (displaced.length > 0) {
        await QmartApi.recordLegacyClientIds(devStore, displaced);
      }

      if (devCid !== canonical) {
        await devStore.put('qmart_client_id', canonical);
        await devStore.flush();
      }
      if (pushStore && pushCid !== canonical) {
        try {
          await pushStore.put('clientId', canonical);
          await pushStore.flush();
        } catch (_) {
          // ignore secondary store sync failure
        }
      }
      return canonical;
    } catch (_) {
      return `qm-ephemeral-${Date.now().toString(36)}`;
    }
  }

  /**
   * Checks whether anonymous telemetry is enabled.
   * Defaults to `true` when unset, and fails closed (`false`) if preference storage cannot be read.
   */
  static async isTelemetryEnabled(context: common.UIAbilityContext): Promise<boolean> {
    try {
      const store = await preferences.getPreferences(context, DEV_SESSION_STORE);
      const val = await store.get('qmart_telemetry_enabled', true);
      return Boolean(val);
    } catch (_) {
      return false;
    }
  }

  static async flushPendingTelemetryOptOut(context: common.UIAbilityContext): Promise<boolean> {
    try {
      const store = await preferences.getPreferences(context, DEV_SESSION_STORE);
      const pending = Boolean(await store.get('qmart_telemetry_optout_pending', false));
      const enabled = Boolean(await store.get('qmart_telemetry_enabled', true));
      if (!pending || enabled) {
        return false;
      }
      const cids = await QmartApi.getAllExistingClientIds(context);
      if (cids.length === 0) {
        // No client ID was ever minted; clear stale pending flag without network call.
        await store.put('qmart_telemetry_optout_pending', false);
        await store.flush();
        return true;
      }
      let allOk = true;
      for (let i = 0; i < cids.length; i++) {
        try {
          const payload: QmartTelemetryOptOutPayload = { client_id: cids[i] };
          const res = await QmartApi.request<QmartTelemetryOptOutResponse>(
            '/api/v1/telemetry/opt-out',
            http.RequestMethod.POST,
            payload,
            false
          );
          if (res && res.ok === false) {
            allOk = false;
          }
        } catch (_) {
          allOk = false;
        }
      }
      if (allOk) {
        await store.put('qmart_telemetry_optout_pending', false);
        await store.flush();
        return true;
      }
      return false;
    } catch (_) {
      return false;
    }
  }

  static async flushPendingTelemetryOptIn(context: common.UIAbilityContext): Promise<boolean> {
    try {
      const store = await preferences.getPreferences(context, DEV_SESSION_STORE);
      const pending = Boolean(await store.get('qmart_telemetry_opt_in_pending', false));
      const enabled = Boolean(await store.get('qmart_telemetry_enabled', true));
      if (!pending || !enabled) {
        return true;
      }
      const cid = await QmartApi.getOrCreateClientId(context);
      const payload: QmartTelemetryOptInPayload = { client_id: cid };
      const res = await QmartApi.request<QmartTelemetryOptInResponse>(
        '/api/v1/telemetry/opt-in',
        http.RequestMethod.POST,
        payload,
        false
      );
      if (!res || res.ok !== false) {
        await store.put('qmart_telemetry_opt_in_pending', false);
        await store.put('qmart_last_heartbeat_at', 0);
        await store.flush();
        return true;
      }
      return false;
    } catch (_) {
      return false;
    }
  }

  static async setTelemetryEnabled(
    context: common.UIAbilityContext,
    enabled: boolean
  ): Promise<QmartTelemetryToggleResult> {
    let store: preferences.Preferences;
    try {
      store = await preferences.getPreferences(context, DEV_SESSION_STORE);
      await store.put('qmart_telemetry_enabled', enabled);
      if (enabled) {
        await store.put('qmart_telemetry_optout_pending', false);
        await store.put('qmart_telemetry_opt_in_pending', true);
        await store.put('qmart_last_heartbeat_at', 0);
      } else {
        await store.put('qmart_telemetry_opt_in_pending', false);
      }
      await store.flush();
    } catch (err) {
      return {
        ok: false,
        synced: false,
        saved: false,
        enabled: !enabled,
        remoteScrubbed: false,
        pendingRemoteScrub: false,
        pendingRetry: false,
        detail: errorText(err)
      };
    }

    if (enabled) {
      try {
        const cid = await QmartApi.getOrCreateClientId(context);
        const payload: QmartTelemetryOptInPayload = { client_id: cid };
        const res = await QmartApi.request<QmartTelemetryOptInResponse>(
          '/api/v1/telemetry/opt-in',
          http.RequestMethod.POST,
          payload,
          false
        );
        const ok = !res || res.ok !== false;
        if (ok) {
          await store.put('qmart_telemetry_opt_in_pending', false);
          await store.put('qmart_last_heartbeat_at', 0);
          await store.flush();
          return {
            ok: true,
            synced: true,
            saved: true,
            enabled: true,
            remoteScrubbed: false,
            pendingRemoteScrub: false,
            pendingRetry: false,
            detail: res?.detail ?? ''
          };
        }
        return {
          ok: true,
          synced: false,
          saved: true,
          enabled: true,
          remoteScrubbed: false,
          pendingRemoteScrub: false,
          pendingRetry: true,
          detail: res?.detail ?? ''
        };
      } catch (err) {
        return {
          ok: true,
          synced: false,
          saved: true,
          enabled: true,
          remoteScrubbed: false,
          pendingRemoteScrub: false,
          pendingRetry: true,
          detail: errorText(err)
        };
      }
    }

    // Opt-out path: NEVER mint a new client ID just to send an opt-out request.
    // Scrub EVERY distinct stored client ID (current + any legacy IDs).
    const cids = await QmartApi.getAllExistingClientIds(context);
    if (cids.length === 0) {
      try {
        await store.put('qmart_telemetry_optout_pending', false);
        await store.flush();
      } catch (_) {
        // ignore
      }
      return {
        ok: true,
        synced: true,
        saved: true,
        enabled: false,
        remoteScrubbed: true,
        pendingRemoteScrub: false,
        pendingRetry: false,
        detail: ''
      };
    }

    try {
      await store.put('qmart_telemetry_optout_pending', true);
      await store.flush();
    } catch (_) {
      // continue to attempt immediate scrub
    }

    let allOk = true;
    let lastDetail = '';
    for (let i = 0; i < cids.length; i++) {
      try {
        const payload: QmartTelemetryOptOutPayload = { client_id: cids[i] };
        const res = await QmartApi.request<QmartTelemetryOptOutResponse>(
          '/api/v1/telemetry/opt-out',
          http.RequestMethod.POST,
          payload,
          false
        );
        const ok = !res || res.ok !== false;
        if (!ok) {
          allOk = false;
        }
        if (res && res.detail) {
          lastDetail = res.detail;
        }
      } catch (err) {
        allOk = false;
        lastDetail = errorText(err);
      }
    }

    if (allOk) {
      try {
        await store.put('qmart_telemetry_optout_pending', false);
        await store.flush();
      } catch (_) {
        // ignore
      }
      return {
        ok: true,
        synced: true,
        saved: true,
        enabled: false,
        // HTTP 200 { ok: true } means server opt-out + scrub succeeded (even if no historical IP existed).
        remoteScrubbed: true,
        pendingRemoteScrub: false,
        pendingRetry: false,
        detail: lastDetail
      };
    }
    return {
      ok: true,
      synced: false,
      saved: true,
      enabled: false,
      remoteScrubbed: false,
      pendingRemoteScrub: true,
      pendingRetry: true,
      detail: lastDetail
    };
  }

  static async sendClientHeartbeat(
    context: common.UIAbilityContext,
    deviceType: string,
    deviceName: string,
    appVersion: string,
    versionCode: number,
    osVersion: string,
    locale: string
  ): Promise<void> {
    try {
      await QmartApi.flushPendingTelemetryOptOut(context);
      if (!(await QmartApi.isTelemetryEnabled(context))) {
        return;
      }
      const optInFlushed = await QmartApi.flushPendingTelemetryOptIn(context);
      if (!optInFlushed) {
        return;
      }
      const store = await preferences.getPreferences(context, DEV_SESSION_STORE);
      const lastAt = Number(await store.get('qmart_last_heartbeat_at', 0));
      const lastVer = Number(await store.get('qmart_last_heartbeat_ver', 0));
      const now = Date.now();
      const sameVersion = Number.isFinite(lastVer) && lastVer > 0 && lastVer === versionCode;
      if (sameVersion && Number.isFinite(lastAt) && lastAt > 0 && (now - lastAt) < 6 * 60 * 60 * 1000) {
        return;
      }
      const cid = await QmartApi.getOrCreateClientId(context);
      const taggedVersion = appVersion.startsWith('open-core-') ? appVersion : `open-core-${appVersion}`;
      const payload: QmartHeartbeatPayload = {
        client_id: cid,
        device_type: deviceType,
        device_name: deviceName,
        app_version: taggedVersion,
        version_code: versionCode,
        os_version: osVersion,
        locale: locale
      };
      // Strictly anonymous: never attach developer Bearer auth to telemetry heartbeats.
      await QmartApi.request<Record<string, Object>>(
        '/api/v1/telemetry/heartbeat',
        http.RequestMethod.POST,
        payload,
        false
      );
      await store.put('qmart_last_heartbeat_at', Date.now());
      await store.put('qmart_last_heartbeat_ver', versionCode);
      await store.flush();
    } catch (_) {
      // Non-fatal silent telemetry
    }
  }
}

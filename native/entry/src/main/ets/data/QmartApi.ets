import { common } from '@kit.AbilityKit';
import { preferences } from '@kit.ArkData';
import { util } from '@kit.ArkTS';
import { http } from '@kit.NetworkKit';
import { QmartI18n } from './QmartI18n';

export const QMART_DEFAULT_BASE_URL: string = 'https://mart.qabc.net';
const DEV_SESSION_STORE: string = 'qmart-dev-session';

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
  developer_name: string;
  latest_version?: string;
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

export interface QmartAppsHomeData {
  device: string;
  hero_banners: QmartStoreBanner[];
  worth_trying: QmartAppSummary[];
  fresh_apps: QmartAppSummary[];
  popular_apps: QmartAppSummary[];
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

export interface QmartInstalledBundleInput {
  bundle_name: string;
  version_code: number;
  version_name: string;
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

export interface QmartPushSubscribePayload {
  client_id: string;
  channel: string;
  endpoint?: string;
  p256dh?: string;
  auth?: string;
  meow_nickname?: string;
  device_name: string;
  enabled: boolean;
  installed?: QmartInstalledBundleInput[];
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
  installed?: QmartInstalledBundleInput[];
}

export interface QmartUpdateHintPayload {
  observed_tag: string;
  source: string;
  client_id?: string;
}

export interface QmartPushClientPayload {
  client_id: string;
}

export interface QmartSyncInstalledPayload {
  client_id: string;
  device_name: string;
  installed: QmartInstalledBundleInput[];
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

export interface QmartSyncInstalledResponse {
  checked_count: number;
  update_count: number;
  updates: QmartAvailableUpdateItem[];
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
  github_repo: string;
  release_tag_prefix?: string;
  category: string;
  include_prerelease: boolean;
  appgallery_url?: string;
  apptest_url?: string;
}

export interface QmartStoreLinksPayload {
  appgallery_url: string | null;
  apptest_url: string | null;
}

export interface QmartReviewQueuesSummary {
  pending_apps_count: number;
  pending_claims_count: number;
  pending_moderation_count: number;
  pending_reviews_count: number;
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
  status: string;
  expires_at: string;
  verified_at?: string;
  review_note?: string;
  created_at: string;
  updated_at: string;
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
  event_id: string;
  outcome: string;
  source: string;
  app_id?: number;
  app_name: string;
  app_slug: string;
  bundle_name: string;
  app_status: string;
  actor_name: string;
  actor_role: string;
  reason: string;
  category: string;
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

export class QmartApi {
  private static baseUrl: string = QMART_DEFAULT_BASE_URL;
  private static devToken: string = '';
  private static devUser: QmartDeveloperUser | undefined = undefined;

  static setBaseUrl(url: string): void {
    const clean = url.trim().replace(/\/$/, '');
    if (clean.length > 0) {
      QmartApi.baseUrl = clean;
    }
  }

  static getBaseUrl(): string {
    return QmartApi.baseUrl;
  }

  static setDevToken(token: string): void {
    QmartApi.devToken = token;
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
    try {
      const store = await preferences.getPreferences(context, DEV_SESSION_STORE);
      const token = String(await store.get('token', '')).trim();
      const rawUser = String(await store.get('user', '')).trim();
      if (token.length > 0) {
        QmartApi.devToken = token;
        if (rawUser.length > 0) {
          QmartApi.devUser = JSON.parse(rawUser) as QmartDeveloperUser;
        }
        return QmartApi.devUser;
      }
    } catch (_) {
      // ignore corrupted session
    }
    return undefined;
  }

  static async saveDevSession(
    context: common.UIAbilityContext,
    token: string,
    user: QmartDeveloperUser
  ): Promise<void> {
    QmartApi.devToken = token;
    QmartApi.devUser = user;
    try {
      const store = await preferences.getPreferences(context, DEV_SESSION_STORE);
      await store.put('token', token);
      await store.put('user', JSON.stringify(user));
      await store.flush();
    } catch (_) {
      // ignore storage error
    }
  }

  static async clearDevSession(context: common.UIAbilityContext): Promise<void> {
    QmartApi.devToken = '';
    QmartApi.devUser = undefined;
    try {
      const store = await preferences.getPreferences(context, DEV_SESSION_STORE);
      await store.delete('token');
      await store.delete('user');
      await store.flush();
    } catch (_) {
      // ignore
    }
  }

  static resolveUrl(path?: string): string {
    if (!path || path.length === 0) {
      return '';
    }
    if (path.startsWith('http://') || path.startsWith('https://')) {
      return path;
    }
    return `${QmartApi.baseUrl}${path}`;
  }

  private static exploreFeedCache: Map<string, QmartExploreFeed> = new Map<string, QmartExploreFeed>();
  private static exploreFeedCacheAt: Map<string, number> = new Map<string, number>();
  private static appsHomeCache: Map<string, QmartAppsHomeData> = new Map<string, QmartAppsHomeData>();
  private static appsHomeCacheAt: Map<string, number> = new Map<string, number>();

  private static async request<T>(
    path: string,
    method: http.RequestMethod,
    body?: Object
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
    if (QmartApi.devToken.length > 0) {
      headers['Authorization'] = `Bearer ${QmartApi.devToken}`;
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
        let msg = QmartI18n.tf('api_request_failed', { 'code': String(response.responseCode) });
        try {
          const parsed = JSON.parse(String(response.result)) as Record<string, Object>;
          if (parsed && parsed['detail']) {
            msg = String(parsed['detail']);
          }
        } catch (_e) {
          msg = `${QmartI18n.tf('api_request_failed', { 'code': String(response.responseCode) })}: ${String(response.result)}`;
        }
        throw new Error(msg);
      }
      return JSON.parse(String(response.result)) as T;
    } finally {
      client.destroy();
    }
  }

  private static async requestNoContent(
    path: string,
    method: http.RequestMethod
  ): Promise<void> {
    const client = http.createHttp();
    const headers: Record<string, string> = {
      'Accept': 'application/json',
      'Accept-Language': QmartI18n.currentLocale(),
      'X-Qmart-Edition': 'open_core'
    };
    if (QmartApi.devToken.length > 0) {
      headers['Authorization'] = `Bearer ${QmartApi.devToken}`;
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
        let msg = QmartI18n.tf('api_request_failed', { 'code': String(response.responseCode) });
        try {
          const parsed = JSON.parse(String(response.result)) as Record<string, Object>;
          if (parsed && parsed['detail']) {
            msg = String(parsed['detail']);
          }
        } catch (_e) {
          msg = `${msg}: ${String(response.result)}`;
        }
        throw new Error(msg);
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
    if (QmartApi.devToken.length > 0) {
      headers['Authorization'] = `Bearer ${QmartApi.devToken}`;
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
        let msg = QmartI18n.tf('api_request_failed', { 'code': String(response.responseCode) });
        try {
          const parsed = JSON.parse(String(response.result)) as Record<string, Object>;
          if (parsed && parsed['detail']) {
            msg = String(parsed['detail']);
          }
        } catch (_e) {
          msg = `${msg}: ${String(response.result)}`;
        }
        throw new Error(msg);
      }
      return JSON.parse(String(response.result)) as T;
    } finally {
      client.destroy();
    }
  }

  static async getRegionInfo(): Promise<QmartRegionInfo> {
    return QmartApi.request<QmartRegionInfo>(
      '/api/v1/region?edition=open_core',
      http.RequestMethod.GET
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
      http.RequestMethod.GET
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
      http.RequestMethod.GET
    );
  }

  static async getAppsHome(device: string = 'all', forceRefresh: boolean = false): Promise<QmartAppsHomeData> {
    const now = Date.now();
    const cached = QmartApi.appsHomeCache.get(device);
    const cachedAt = QmartApi.appsHomeCacheAt.get(device) ?? 0;
    if (!forceRefresh && cached !== undefined && (now - cachedAt) < 5 * 60 * 1000) {
      return cached;
    }
    const fresh = await QmartApi.request<QmartAppsHomeData>(
      `/api/v1/store/apps-home?edition=open_core&os_family=harmonyos&device=${encodeURIComponent(device)}`,
      http.RequestMethod.GET
    );
    QmartApi.appsHomeCache.set(device, fresh);
    QmartApi.appsHomeCacheAt.set(device, Date.now());
    return fresh;
  }

  static async getBundleManifest(): Promise<QmartBundleManifestItem[]> {
    return QmartApi.request<QmartBundleManifestItem[]>(
      '/api/v1/apps/bundle-manifest?edition=open_core&os_family=harmonyos',
      http.RequestMethod.GET
    );
  }

  static async getCategoryHub(category: string, device: string = 'all'): Promise<QmartCategoryHubData> {
    return QmartApi.request<QmartCategoryHubData>(
      `/api/v1/store/categories/${encodeURIComponent(category)}?edition=open_core&os_family=harmonyos&device=${encodeURIComponent(device)}`,
      http.RequestMethod.GET
    );
  }

  static async getCategoryRanking(
    category: string,
    by: string = 'downloads',
    device: string = 'all',
    limit: number = 100
  ): Promise<QmartAppSummary[]> {
    return QmartApi.request<QmartAppSummary[]>(
      `/api/v1/store/categories/${encodeURIComponent(category)}/ranking?edition=open_core&os_family=harmonyos&by=${encodeURIComponent(by)}&device=${encodeURIComponent(device)}&limit=${limit}`,
      http.RequestMethod.GET
    );
  }

  static async getAppRelated(slug: string, device: string = 'all'): Promise<QmartAppRelatedData> {
    return QmartApi.request<QmartAppRelatedData>(
      `/api/v1/apps/${encodeURIComponent(slug)}/related?edition=open_core&os_family=harmonyos&device=${encodeURIComponent(device)}`,
      http.RequestMethod.GET
    );
  }

  static async getAppReviews(slug: string): Promise<QmartReviewsSummary> {
    return QmartApi.request<QmartReviewsSummary>(
      `/api/v1/apps/${encodeURIComponent(slug)}/reviews`,
      http.RequestMethod.GET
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
      http.RequestMethod.GET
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

  static async listApps(query: string = '', category: string = '全部', device: string = ''): Promise<QmartAppSummary[]> {
    const parts: string[] = ['edition=open_core', 'os_family=harmonyos'];
    if (query.trim().length > 0) {
      parts.push(`q=${encodeURIComponent(query.trim())}`);
    }
    if (category.length > 0 && category !== '全部') {
      parts.push(`category=${encodeURIComponent(category)}`);
    }
    if (device.length > 0) {
      parts.push(`device=${encodeURIComponent(device)}`);
    }
    return QmartApi.request<QmartAppSummary[]>(`/api/v1/apps?${parts.join('&')}`, http.RequestMethod.GET);
  }

  static async getAppDetail(slug: string): Promise<QmartAppDetail> {
    return QmartApi.request<QmartAppDetail>(
      `/api/v1/apps/${encodeURIComponent(slug)}?edition=open_core&os_family=harmonyos`,
      http.RequestMethod.GET
    );
  }

  static async recordDownload(slug: string): Promise<QmartReleaseItem> {
    return QmartApi.request<QmartReleaseItem>(`/api/v1/apps/${encodeURIComponent(slug)}/download`, http.RequestMethod.POST);
  }

  static async loginDeveloper(emailOrUsername: string, password: string): Promise<QmartAuthResult> {
    const payload: QmartLoginPayload = {
      email_or_username: emailOrUsername.trim(),
      password: password
    };
    const res = await QmartApi.request<QmartAuthResult>('/api/v1/auth/login', http.RequestMethod.POST, payload);
    QmartApi.setDevToken(res.access_token);
    QmartApi.devUser = res.user;
    return res;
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
    const res = await QmartApi.request<QmartAuthResult>('/api/v1/auth/register', http.RequestMethod.POST, payload);
    QmartApi.setDevToken(res.access_token);
    QmartApi.devUser = res.user;
    return res;
  }

  static async startGoogleLogin(): Promise<QmartGoogleLoginStart> {
    return QmartApi.request<QmartGoogleLoginStart>('/api/v1/auth/google/start', http.RequestMethod.POST);
  }

  static async pollGoogleLogin(transactionId: string): Promise<QmartGoogleLoginPoll> {
    const payload: QmartGooglePollPayload = { transaction_id: transactionId };
    const res = await QmartApi.request<QmartGoogleLoginPoll>('/api/v1/auth/google/poll', http.RequestMethod.POST, payload);
    if (res.status === 'complete' && res.access_token && res.user) {
      QmartApi.setDevToken(res.access_token);
      QmartApi.devUser = res.user;
    }
    return res;
  }

  static async getMyDeveloperApps(): Promise<QmartAppSummary[]> {
    return QmartApi.request<QmartAppSummary[]>('/api/v1/developer/apps', http.RequestMethod.GET);
  }

  static async checkAppUpdateNow(slug: string, force: boolean = true): Promise<QmartCheckAppUpdateResponse> {
    return QmartApi.request<QmartCheckAppUpdateResponse>(
      `/api/v1/apps/${encodeURIComponent(slug)}/check-update?force=${force ? 'true' : 'false'}`,
      http.RequestMethod.POST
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
    return QmartApi.request<QmartCheckAppUpdateResponse>(
      `/api/v1/apps/${encodeURIComponent(slug)}/update-hint`,
      http.RequestMethod.POST,
      body
    );
  }

  /**
   * Zero-API-quota crowdsourced GitHub release probe running on the user's own device IP.
   * Fetches tiny `releases.atom` (~2-8 KB) and extracts the latest matching tag without touching api.github.com.
   */
  static async probeGitHubLatestTag(githubRepo: string, tagPrefix: string = ''): Promise<string> {
    const cleanRepo = (githubRepo || '').trim().replace(/^https?:\/\/github\.com\//i, '').replace(/\/+$/, '');
    if (cleanRepo.length === 0 || cleanRepo.indexOf('/') <= 0) {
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
      const pattern = /\/releases\/tag\/([^"'<>?#\s]+)/g;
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
            return decoded;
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

  static async getPushVapidPublicKey(): Promise<QmartVapidKeyResult> {
    return QmartApi.request<QmartVapidKeyResult>('/api/v1/push/vapid-public-key', http.RequestMethod.GET);
  }

  static async getPushStatus(clientId: string): Promise<QmartPushStatus> {
    return QmartApi.request<QmartPushStatus>(
      `/api/v1/push/status?client_id=${encodeURIComponent(clientId)}`,
      http.RequestMethod.GET
    );
  }

  static async subscribePush(payload: QmartPushSubscribePayload): Promise<QmartPushStatus> {
    return QmartApi.request<QmartPushStatus>('/api/v1/push/subscribe', http.RequestMethod.POST, payload);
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
    return QmartApi.request<QmartMeowChallengeResponse>('/api/v1/push/meow/challenge', http.RequestMethod.POST, body);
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
    return QmartApi.request<QmartPushStatus>('/api/v1/push/meow/confirm', http.RequestMethod.POST, body);
  }

  static async unsubscribePush(clientId: string): Promise<QmartPushStatus> {
    const body: QmartPushClientPayload = { client_id: clientId };
    return QmartApi.request<QmartPushStatus>('/api/v1/push/unsubscribe', http.RequestMethod.POST, body);
  }

  static async sendTestPush(clientId: string): Promise<Record<string, Object>> {
    const body: QmartPushClientPayload = { client_id: clientId };
    return QmartApi.request<Record<string, Object>>('/api/v1/push/test', http.RequestMethod.POST, body);
  }

  static async syncInstalledApps(
    clientId: string,
    deviceName: string,
    installed: QmartInstalledBundleInput[]
  ): Promise<QmartSyncInstalledResponse> {
    const body: QmartSyncInstalledPayload = {
      client_id: clientId,
      device_name: deviceName,
      installed: installed
    };
    return QmartApi.request<QmartSyncInstalledResponse>('/api/v1/push/sync-installed', http.RequestMethod.POST, body);
  }

  static async getQmartLatestRelease(refresh: boolean = false): Promise<QmartLatestSelfRelease> {
    return QmartApi.request<QmartLatestSelfRelease>(
      `/api/v1/qmart/latest?refresh=${refresh ? 'true' : 'false'}`,
      http.RequestMethod.GET
    );
  }

  static async importFromGitHub(
    repo: string,
    category: string,
    prefix: string,
    includePrerelease: boolean,
    appgalleryUrl: string = '',
    apptestUrl: string = ''
  ): Promise<QmartAppDetail> {
    const payload: QmartGitHubImportPayload = {
      github_repo: repo.trim(),
      release_tag_prefix: prefix.trim().length > 0 ? prefix.trim() : undefined,
      category: category,
      include_prerelease: includePrerelease,
      appgallery_url: appgalleryUrl.trim().length > 0 ? appgalleryUrl.trim() : undefined,
      apptest_url: apptestUrl.trim().length > 0 ? apptestUrl.trim() : undefined
    };
    return QmartApi.request<QmartAppDetail>('/api/v1/developer/apps/import-github', http.RequestMethod.POST, payload);
  }

  static async updateAppStoreLinks(
    appId: number,
    appgalleryUrl: string,
    apptestUrl: string
  ): Promise<QmartAppDetail> {
    const payload: QmartStoreLinksPayload = {
      appgallery_url: appgalleryUrl.trim().length > 0 ? appgalleryUrl.trim() : null,
      apptest_url: apptestUrl.trim().length > 0 ? apptestUrl.trim() : null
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

  static async syncDeveloperAppGitHub(appId: number): Promise<Record<string, Object>> {
    return QmartApi.request<Record<string, Object>>(`/api/v1/developer/apps/${appId}/sync-github`, http.RequestMethod.POST);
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
    apptestUrl: string = ''
  ): Promise<QmartAppDetail> {
    const payload: QmartGitHubImportPayload = {
      github_repo: repo.trim(),
      release_tag_prefix: prefix.trim().length > 0 ? prefix.trim() : undefined,
      category: category,
      include_prerelease: includePrerelease,
      appgallery_url: appgalleryUrl.trim().length > 0 ? appgalleryUrl.trim() : undefined,
      apptest_url: apptestUrl.trim().length > 0 ? apptestUrl.trim() : undefined
    };
    return QmartApi.request<QmartAppDetail>('/api/v1/admin/apps/import-github', http.RequestMethod.POST, payload);
  }

  static async uploadAppPackage(
    filename: string,
    bytes: Uint8Array,
    category: string,
    name: string = '',
    subtitle: string = '',
    appgalleryUrl: string = '',
    apptestUrl: string = ''
  ): Promise<QmartAppDetail> {
    const fields = new Map<string, string>();
    fields.set('category', category);
    if (name.trim().length > 0) {
      fields.set('name', name.trim());
    }
    if (subtitle.trim().length > 0) {
      fields.set('subtitle', subtitle.trim());
    }
    if (appgalleryUrl.trim().length > 0) {
      fields.set('appgallery_url', appgalleryUrl.trim());
    }
    if (apptestUrl.trim().length > 0) {
      fields.set('apptest_url', apptestUrl.trim());
    }
    return QmartApi.uploadMultipart<QmartAppDetail>(
      '/api/v1/developer/apps/upload-package',
      'file',
      filename,
      'application/octet-stream',
      bytes,
      fields,
      180000
    );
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

  static async publishAppAsStaff(appId: number, reviewNote: string = ''): Promise<QmartAppDetail> {
    const payload: QmartReviewNotePayload = { review_note: reviewNote.trim() };
    return QmartApi.request<QmartAppDetail>(`/api/v1/admin/apps/${appId}/publish`, http.RequestMethod.POST, payload);
  }

  static async rejectAppAsStaff(appId: number, reviewNote: string): Promise<QmartAppDetail> {
    const payload: QmartReviewNotePayload = { review_note: reviewNote.trim() };
    return QmartApi.request<QmartAppDetail>(`/api/v1/admin/apps/${appId}/reject`, http.RequestMethod.POST, payload);
  }

  static async unpublishAppAsStaff(appId: number, reviewNote: string = ''): Promise<QmartAppDetail> {
    const payload: QmartReviewNotePayload = { review_note: reviewNote.trim() };
    return QmartApi.request<QmartAppDetail>(`/api/v1/admin/apps/${appId}/unpublish`, http.RequestMethod.POST, payload);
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

  static async getOrCreateClientId(context: common.UIAbilityContext): Promise<string> {
    try {
      const store = await preferences.getPreferences(context, DEV_SESSION_STORE);
      const existing = String(await store.get('qmart_client_id', ''));
      if (existing.length >= 8) {
        return existing;
      }
      const generated = `qm-${Date.now().toString(36)}-${Math.floor(Math.random() * 1e9).toString(36)}`;
      await store.put('qmart_client_id', generated);
      await store.flush();
      return generated;
    } catch (_) {
      return `qm-ephemeral-${Date.now().toString(36)}`;
    }
  }

  static async isTelemetryEnabled(context: common.UIAbilityContext): Promise<boolean> {
    try {
      const store = await preferences.getPreferences(context, DEV_SESSION_STORE);
      const val = await store.get('qmart_telemetry_enabled', true);
      return Boolean(val);
    } catch (_) {
      return true;
    }
  }

  static async setTelemetryEnabled(context: common.UIAbilityContext, enabled: boolean): Promise<void> {
    try {
      const store = await preferences.getPreferences(context, DEV_SESSION_STORE);
      await store.put('qmart_telemetry_enabled', enabled);
      await store.flush();
      if (!enabled) {
        const cid = await QmartApi.getOrCreateClientId(context);
        const payload: QmartTelemetryOptOutPayload = { client_id: cid };
        await QmartApi.request<Record<string, Object>>(
          '/api/v1/telemetry/opt-out',
          http.RequestMethod.POST,
          payload
        ).catch(() => {});
      }
    } catch (_) {
      // Non-fatal preference/opt-out failure
    }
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
      if (!(await QmartApi.isTelemetryEnabled(context))) {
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
      await QmartApi.request<Record<string, Object>>('/api/v1/telemetry/heartbeat', http.RequestMethod.POST, payload);
      await store.put('qmart_last_heartbeat_at', Date.now());
      await store.put('qmart_last_heartbeat_ver', versionCode);
      await store.flush();
    } catch (_) {
      // Non-fatal silent telemetry
    }
  }
}

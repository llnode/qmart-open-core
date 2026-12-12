import { common } from '@kit.AbilityKit';
import { promptAction } from '@kit.ArkUI';
import { errorText } from '../jobs/ErrorText';
import { QmartAppSummary, QmartExploreCard, QmartStoreBanner } from './QmartApi';

/**
 * Qmart Open Core — Official Huawei Store Channel Compliance Guard.
 *
 * Open Core invariant:
 *   1. On commercial HarmonyOS, Qmart Open Core NEVER downloads, signs, or sideloads
 *      application binaries. Every actionable listing MUST resolve to a verified HTTPS
 *      Huawei AppGallery or Huawei AppTest official channel URL.
 *   2. Every outbound store URL is strictly validated for `https://`, absence of
 *      embedded credentials (`@`) / control characters / whitespace, and exact hostname
 *      membership in Huawei's official store domains. Plaintext `http://`, `file://`,
 *      `javascript:`, custom URI schemes, and third-party redirect domains are rejected
 *      before invoking `context.startAbility(...)`.
 *   3. Multi-app Explore cards degrade gracefully when individual apps are filtered out
 *      for the user's region, rather than dropping the entire card.
 */

const ALLOWED_HUAWEI_STORE_HOSTS: string[] = [
  'appgallery.huawei.com',
  'a.vmall.com',
  'appmarket.huawei.com',
  'developer.huawei.com',
  'appgallery.cloud.huawei.com',
  'consumer.huawei.com'
];

const PLACEHOLDER_URL_MARKERS: string[] = [
  'id=com.example.',
  'id=org.example.',
  'id=your.',
  'id=your_',
  'example.app',
  '...',
  '<',
  '>'
];

interface ParsedStrictHttpsUrl {
  host: string;
  port: number; // 0 when omitted; otherwise explicit 1..65535
  pathname: string; // path segment strictly before '?' and '#'
}

function parseStrictHttpsUrl(url: string): ParsedStrictHttpsUrl | undefined {
  if (!url.toLowerCase().startsWith('https://')) {
    return undefined;
  }
  if (/[\s\u0000-\u001f\u007f]/.test(url)) {
    return undefined;
  }
  const rest = url.substring(8);
  const slashIdx = rest.indexOf('/');
  const qIdx = rest.indexOf('?');
  const hIdx = rest.indexOf('#');
  let authorityEnd = rest.length;
  if (slashIdx >= 0 && slashIdx < authorityEnd) {
    authorityEnd = slashIdx;
  }
  if (qIdx >= 0 && qIdx < authorityEnd) {
    authorityEnd = qIdx;
  }
  if (hIdx >= 0 && hIdx < authorityEnd) {
    authorityEnd = hIdx;
  }
  const authority = rest.substring(0, authorityEnd);
  // Reject empty host, embedded userinfo (`https://appgallery.huawei.com@evil.com`), or malformed authority
  if (authority.length === 0 || authority.indexOf('@') >= 0 || authority.indexOf('\\') >= 0) {
    return undefined;
  }
  let explicitPort = 0;
  const colonIdx = authority.indexOf(':');
  if (colonIdx >= 0) {
    const portPart = authority.substring(colonIdx + 1);
    if (!/^[1-9]\d{0,4}$/.test(portPart)) {
      return undefined;
    }
    const parsedPort = parseInt(portPart, 10);
    if (!Number.isFinite(parsedPort) || parsedPort < 1 || parsedPort > 65535) {
      return undefined;
    }
    explicitPort = parsedPort;
  }
  const host = (colonIdx >= 0 ? authority.substring(0, colonIdx) : authority).toLowerCase();
  if (host.length === 0 || host.indexOf('.') <= 0 || host.startsWith('.') || host.endsWith('.')) {
    return undefined;
  }
  if (!/^[a-z0-9.-]+$/.test(host) || host.indexOf('..') >= 0) {
    return undefined;
  }
  const labels = host.split('.');
  for (let i = 0; i < labels.length; i++) {
    const label = labels[i];
    if (label.length === 0 || label.length > 63 || label.startsWith('-') || label.endsWith('-')) {
      return undefined;
    }
  }
  let pathname = '';
  if (slashIdx >= 0 && slashIdx === authorityEnd) {
    let pathEnd = rest.length;
    if (qIdx >= 0 && qIdx < pathEnd) {
      pathEnd = qIdx;
    }
    if (hIdx >= 0 && hIdx < pathEnd) {
      pathEnd = hIdx;
    }
    pathname = rest.substring(slashIdx, pathEnd);
  }
  return {
    host: host,
    port: explicitPort,
    pathname: pathname
  };
}

function hasOfficialHuaweiStorePath(pathLower: string): boolean {
  if (pathLower.length <= 1 || pathLower === '/') {
    return false;
  }
  return /(?:^|\/)(?:appgallery|apptest|appmarket|store|app|apps|link\/invite-test)(?:\/|-|$)/.test(pathLower);
}

function isPlaceholderStoreUrl(url: string): boolean {
  const low = url.toLowerCase();
  for (let i = 0; i < PLACEHOLDER_URL_MARKERS.length; i++) {
    if (low.indexOf(PLACEHOLDER_URL_MARKERS[i]) >= 0) {
      return true;
    }
  }
  return false;
}

export class OpenCoreStoreActions {
  /**
   * Strict HTTPS-only validator for general outbound links (e.g., GitHub Releases, legal pages).
   * Rejects plaintext `http://`, `file://`, `javascript:`, custom schemes, invalid ports,
   * malformed hostname labels, credentials (`@`), and control/whitespace characters.
   */
  static isAllowedExternalUrl(raw?: string): boolean {
    const url = (raw ?? '').trim();
    if (url.length === 0) {
      return false;
    }
    return parseStrictHttpsUrl(url) !== undefined;
  }

  /**
   * Strict validator for official Huawei AppGallery / AppTest HTTPS links.
   * Only the 6 official Huawei store hostnames on default HTTPS port (443) are permitted.
   */
  static isOfficialHuaweiStoreUrl(raw?: string, kind?: 'appgallery' | 'apptest'): boolean {
    const url = (raw ?? '').trim();
    if (url.length === 0 || isPlaceholderStoreUrl(url)) {
      return false;
    }
    const parsed = parseStrictHttpsUrl(url);
    if (!parsed || !ALLOWED_HUAWEI_STORE_HOSTS.includes(parsed.host)) {
      return false;
    }
    // Reject any explicit non-443 port on official Huawei store links.
    if (parsed.port !== 0 && parsed.port !== 443) {
      return false;
    }
    const pathLower = parsed.pathname.toLowerCase();
    // Require explicit store/app/apptest paths on broad portal hosts (reject bare host root or unrelated pages).
    if (parsed.host === 'developer.huawei.com' || parsed.host === 'consumer.huawei.com') {
      if (!hasOfficialHuaweiStorePath(pathLower)) {
        return false;
      }
    }
    // Match AppTest markers strictly against pathname (before '?' and '#'), never query or fragment params.
    const isAppTestPath = pathLower.indexOf('/apptest/') >= 0 || pathLower.indexOf('/link/invite-test') >= 0;
    if (kind === 'appgallery') {
      return !isAppTestPath;
    }
    if (kind === 'apptest') {
      if (parsed.host === 'appgallery.huawei.com' || parsed.host === 'appgallery.cloud.huawei.com') {
        return isAppTestPath;
      }
      return true;
    }
    return true;
  }

  static isOfficialAppGalleryUrl(raw?: string): boolean {
    return OpenCoreStoreActions.isOfficialHuaweiStoreUrl(raw, 'appgallery');
  }

  static isOfficialAppTestUrl(raw?: string): boolean {
    return OpenCoreStoreActions.isOfficialHuaweiStoreUrl(raw, 'apptest');
  }

  static hasAppGallery(app?: QmartAppSummary): boolean {
    return OpenCoreStoreActions.isOfficialAppGalleryUrl(app?.appgallery_url);
  }

  static hasAppTest(app?: QmartAppSummary): boolean {
    return OpenCoreStoreActions.isOfficialAppTestUrl(app?.apptest_url);
  }

  static preferredOfficialStoreUrl(app?: QmartAppSummary): string {
    if (!app) {
      return '';
    }
    const ag = (app.appgallery_url ?? '').trim();
    if (OpenCoreStoreActions.isOfficialAppGalleryUrl(ag)) {
      return ag;
    }
    const at = (app.apptest_url ?? '').trim();
    if (OpenCoreStoreActions.isOfficialAppTestUrl(at)) {
      return at;
    }
    return '';
  }

  static hasOfficialStoreChannel(app?: QmartAppSummary): boolean {
    return OpenCoreStoreActions.preferredOfficialStoreUrl(app).length > 0;
  }

  static filterEligibleApps(apps?: QmartAppSummary[]): QmartAppSummary[] {
    const out: QmartAppSummary[] = [];
    if (!apps) {
      return out;
    }
    for (let i = 0; i < apps.length; i++) {
      if (OpenCoreStoreActions.hasOfficialStoreChannel(apps[i])) {
        out.push(apps[i]);
      }
    }
    return out;
  }

  static filterEligibleBanners(banners?: QmartStoreBanner[]): QmartStoreBanner[] {
    const out: QmartStoreBanner[] = [];
    if (!banners) {
      return out;
    }
    for (let i = 0; i < banners.length; i++) {
      const b = banners[i];
      if (b && b.app && OpenCoreStoreActions.hasOfficialStoreChannel(b.app)) {
        out.push(b);
      }
    }
    return out;
  }

  /**
   * Checks whether an Explore card has enough regionally eligible official-channel apps
   * to render cleanly (`>= 1` for normal cards, `>= 2` for `two_column_pair`).
   * Does NOT discard a multi-app card merely because one sibling app was regionally hidden.
   */
  static isExploreCardEligible(card?: QmartExploreCard): boolean {
    if (!card || !card.apps || card.apps.length === 0) {
      return false;
    }
    const eligible = OpenCoreStoreActions.filterEligibleApps(card.apps);
    if (eligible.length === 0) {
      return false;
    }
    if (card.card_type === 'two_column_pair' && eligible.length < 2) {
      return false;
    }
    return true;
  }

  static filterEligibleExploreCards(cards?: QmartExploreCard[]): QmartExploreCard[] {
    const out: QmartExploreCard[] = [];
    if (!cards) {
      return out;
    }
    for (let i = 0; i < cards.length; i++) {
      const card = cards[i];
      if (!OpenCoreStoreActions.isExploreCardEligible(card)) {
        continue;
      }
      const eligibleApps = OpenCoreStoreActions.filterEligibleApps(card.apps);
      if (eligibleApps.length === card.apps.length) {
        out.push(card);
      } else {
        out.push({
          id: card.id,
          card_type: card.card_type,
          eyebrow: card.eyebrow,
          title: card.title,
          subtitle: card.subtitle,
          cover_url: card.cover_url,
          video_url: card.video_url,
          accent_color: card.accent_color,
          target_devices: card.target_devices,
          app_ids: card.app_ids,
          apps: eligibleApps,
          action_label: card.action_label,
          action_target: card.action_target,
          sort_order: card.sort_order,
          is_published: card.is_published,
          published_at: card.published_at,
          age_days: card.age_days,
          feed_bucket: card.feed_bucket
        });
      }
    }
    return out;
  }

  static distributionChannelLabel(app?: QmartAppSummary, locale: string = 'zh-Hans'): string {
    const isZh = (locale || 'zh-Hans').toLowerCase().startsWith('zh');
    const hasAg = OpenCoreStoreActions.hasAppGallery(app);
    const hasAt = OpenCoreStoreActions.hasAppTest(app);
    if (hasAg && hasAt) {
      return 'AppGallery · AppTest';
    }
    if (hasAg) {
      return 'AppGallery';
    }
    if (hasAt) {
      return isZh ? '华为邀测 (AppTest)' : 'Huawei AppTest';
    }
    return isZh ? '官方渠道' : 'Official Channel';
  }

  static pillLabel(app?: QmartAppSummary, locale: string = 'zh-Hans'): string {
    const isZh = (locale || 'zh-Hans').toLowerCase().startsWith('zh');
    if (OpenCoreStoreActions.hasAppGallery(app)) {
      return 'AppGallery';
    }
    if (OpenCoreStoreActions.hasAppTest(app)) {
      return isZh ? '邀测' : 'AppTest';
    }
    return isZh ? '查看' : 'View';
  }

  static async openOfficialStoreUrl(
    context: common.UIAbilityContext,
    rawUrl: string,
    locale: string = 'zh-Hans',
    expectedChannel?: 'appgallery' | 'apptest'
  ): Promise<boolean> {
    const url = (rawUrl || '').trim();
    const isZh = (locale || 'zh-Hans').toLowerCase().startsWith('zh');
    const valid = expectedChannel === 'appgallery'
      ? OpenCoreStoreActions.isOfficialAppGalleryUrl(url)
      : (expectedChannel === 'apptest'
        ? OpenCoreStoreActions.isOfficialAppTestUrl(url)
        : OpenCoreStoreActions.isOfficialHuaweiStoreUrl(url));
    if (!valid) {
      promptAction.showToast({
        message: isZh ? '当前区域暂无官方 AppGallery / AppTest 链接' : 'No official AppGallery / AppTest link for your region'
      });
      return false;
    }
    try {
      await context.startAbility({
        action: 'ohos.want.action.viewData',
        uri: url
      });
      return true;
    } catch (err) {
      promptAction.showToast({
        message: isZh
          ? `无法打开官方渠道：${errorText(err)}`
          : `Unable to open official store: ${errorText(err)}`
      });
      return false;
    }
  }

  /**
   * Opens the app's preferred official Huawei store channel (AppGallery first, then AppTest).
   * Always delegates to `openOfficialStoreUrl` so unavailable-in-region feedback is shown cleanly.
   */
  static async openAppOfficialChannel(
    context: common.UIAbilityContext,
    app: QmartAppSummary | undefined,
    locale: string = 'zh-Hans'
  ): Promise<boolean> {
    const url = OpenCoreStoreActions.preferredOfficialStoreUrl(app);
    return OpenCoreStoreActions.openOfficialStoreUrl(context, url, locale);
  }
}

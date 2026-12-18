/**
 * Qmart Open Core — Read-Only Release Freshness & Self-Update Check Service.
 *
 * Provides strict SemVer comparison, optional foreground-only crowdsourced GitHub
 * Release Atom probing (gated behind anonymous telemetry opt-in), and browser-only
 * self-update checks against `llnode/qmart-open-core`. Never scans locally installed
 * HarmonyOS packages or downloads unsigned binaries.
 */
import { bundleManager, common } from '@kit.AbilityKit';
import { preferences } from '@kit.ArkData';
import {
  normalizeGitHubRepo,
  QmartApi,
  QmartAppSummary,
  QmartAvailableUpdateItem,
  QmartBundleManifestItem,
  QmartLatestSelfRelease
} from './QmartApi';

const PUSH_STORE = 'qmart-opencore-update-push';
const CATALOG_CACHE_TTL_MS = 30 * 60 * 1000;
const LAUNCH_PROBE_COOLDOWN_MS = 10 * 60 * 1000;

export interface QmartSelfUpdateCheckResult {
  hasUpdate: boolean;
  currentVersionName: string;
  currentVersionCode: number;
  latest: QmartLatestSelfRelease;
}

interface ParsedSemver {
  valid: boolean;
  nums: number[];
  prerelease: string[];
}

function stripTagPrefix(raw: string, tagPrefix: string = ''): string {
  let trimmed = (raw || '').trim();
  const prefix = (tagPrefix || '').trim();
  if (prefix.length > 0 && trimmed.toLowerCase().startsWith(prefix.toLowerCase())) {
    trimmed = trimmed.substring(prefix.length).trim().replace(/^[-_./]+/, '');
  }
  return trimmed.replace(/^[vV]+[-_./\s]*(?=[0-9])/, '').trim();
}

function parseSafeVersionInt(token: string): number | undefined {
  if (!/^\d{1,15}$/.test(token)) {
    return undefined;
  }
  const n = parseInt(token, 10);
  return Number.isSafeInteger(n) && n >= 0 ? n : undefined;
}

function splitPrerelease(rawPre: string): string[] {
  const clean = rawPre.trim().toLowerCase();
  return clean.length > 0 ? clean.split('.') : [];
}

function buildParsedSemver(coreTokens: string[], preRaw: string): ParsedSemver {
  const nums: number[] = [];
  const limit = Math.min(coreTokens.length, 4);
  for (let i = 0; i < limit; i++) {
    const n = parseSafeVersionInt(coreTokens[i]);
    if (n === undefined) {
      return { valid: false, nums: [], prerelease: [] };
    }
    nums.push(n);
  }
  if (nums.length === 0) {
    return { valid: false, nums: [], prerelease: [] };
  }
  return {
    valid: true,
    nums: nums,
    prerelease: splitPrerelease(preRaw)
  };
}

function parseSemver(raw: string): ParsedSemver {
  const trimmed = (raw || '').trim();
  if (trimmed.length === 0 || trimmed.length > 256) {
    return { valid: false, nums: [], prerelease: [] };
  }
  // Strip SemVer build metadata (+...) and HarmonyOS numeric build-code suffixes directly
  // following a dotted or YYYY-MM-DD CalVer core (e.g. 0.7.2-1000036, 2026-04-01-1000036),
  // without stripping text-prefixed builds (build-10000) or dated prereleases (1.0.0-nightly-20260402).
  const withoutBuild = trimmed.split('+')[0].trim();
  if (withoutBuild.length === 0) {
    return { valid: false, nums: [], prerelease: [] };
  }
  const cleaned = withoutBuild.replace(/^([vV]?\s*(?:\d+(?:\.\d+){1,3}|\d{4}-\d{1,2}-\d{1,2}))-\d{5,}$/, '$1').trim();
  if (cleaned.length === 0) {
    return { valid: false, nums: [], prerelease: [] };
  }

  // Branch 1: Anchored hyphenated CalVer (2026-04-01, v2026-04-01-beta.1)
  const anchoredCalver = /^[vV]?\s*(\d{4})-(\d{1,2})-(\d{1,2})(?:-([0-9A-Za-z.-]+))?$/.exec(cleaned);
  if (anchoredCalver) {
    return buildParsedSemver([anchoredCalver[1], anchoredCalver[2], anchoredCalver[3]], anchoredCalver[4] ?? '');
  }

  // Branch 2: Anchored SemVer 1-4 parts (1.2.3, v1.2.3-beta.1, 2, 2-rc.1.2)
  const anchoredSemver = /^[vV]?\s*(\d+(?:\.\d+){0,3})(?:-([0-9A-Za-z.-]+))?$/.exec(cleaned);
  if (anchoredSemver) {
    return buildParsedSemver(anchoredSemver[1].split('.'), anchoredSemver[2] ?? '');
  }

  // Branch 3: Anchored non-digit-prefix CalVer & dotted SemVer
  const prefixedCalver = /^[A-Za-z][A-Za-z_.-]*([0-9]{4})-([0-9]{1,2})-([0-9]{1,2})(?:-([0-9A-Za-z.-]+))?$/.exec(cleaned);
  if (prefixedCalver) {
    return buildParsedSemver([prefixedCalver[1], prefixedCalver[2], prefixedCalver[3]], prefixedCalver[4] ?? '');
  }
  const prefixedDotted = /^[A-Za-z][A-Za-z_.-]*([0-9]+(?:\.[0-9]+){1,3})(?:-([0-9A-Za-z.-]+))?$/.exec(cleaned);
  if (prefixedDotted) {
    return buildParsedSemver(prefixedDotted[1].split('.'), prefixedDotted[2] ?? '');
  }

  // Branch 4: Leftmost separator-delimited CalVer or dotted SemVer (skipped if earlier ASCII dotted exists)
  const sepMatch = /(?:^|[\s/_-])[vV]?(?:([0-9]{4})-([0-9]{1,2})-([0-9]{1,2})|([0-9]+(?:\.[0-9]+){1,3}))(?:-([0-9A-Za-z.-]+))?$/.exec(cleaned);
  if (sepMatch && !/([0-9]+(?:\.[0-9]+){1,3})(?:-([0-9A-Za-z.-]+))?/.test(cleaned.substring(0, sepMatch.index))) {
    if (sepMatch[1] !== undefined) {
      return buildParsedSemver([sepMatch[1], sepMatch[2], sepMatch[3]], sepMatch[5] ?? '');
    }
    return buildParsedSemver(sepMatch[4].split('.'), sepMatch[5] ?? '');
  }

  // Branch 5: Prefixed single-integer version, non-digit prefix (r10, r10-beta.1.2, build-10000, vv2-beta.1)
  const prefixedSingle = /^[A-Za-z][A-Za-z_.-]*([0-9]+)(?:-([0-9A-Za-z.-]+))?$/.exec(cleaned);
  if (prefixedSingle) {
    return buildParsedSemver([prefixedSingle[1]], prefixedSingle[2] ?? '');
  }

  // Branch 6: Fallback loose dotted / raw ASCII digits
  const looseDotted = /([0-9]+(?:\.[0-9]+){1,3})(?:-([0-9A-Za-z.-]+))?/.exec(cleaned);
  if (looseDotted) {
    return buildParsedSemver(looseDotted[1].split('.'), looseDotted[2] ?? '');
  }
  const digitTokens: RegExpMatchArray | null = cleaned.match(/[0-9]+/g);
  if (!digitTokens || digitTokens.length === 0) {
    return { valid: false, nums: [], prerelease: [] };
  }
  const fallbackTokens: string[] = [];
  for (let i = 0; i < digitTokens.length && i < 4; i++) {
    fallbackTokens.push(digitTokens[i]);
  }
  return buildParsedSemver(fallbackTokens, '');
}

function comparePrerelease(pa: string[], pb: string[]): number {
  if (pa.length === 0 && pb.length === 0) {
    return 0;
  }
  if (pa.length === 0) {
    return 1; // SemVer 2.0: stable release > prerelease (e.g. 1.0.0 > 1.0.0-beta.1)
  }
  if (pb.length === 0) {
    return -1; // prerelease < stable
  }
  const len = Math.max(pa.length, pb.length);
  for (let i = 0; i < len; i++) {
    if (i >= pa.length) {
      return -1;
    }
    if (i >= pb.length) {
      return 1;
    }
    const sa = pa[i];
    const sb = pb[i];
    if (sa === sb) {
      continue;
    }
    const na = parseSafeVersionInt(sa);
    const nb = parseSafeVersionInt(sb);
    if (na !== undefined && nb !== undefined) {
      if (na !== nb) {
        return na > nb ? 1 : -1;
      }
    } else if (na !== undefined) {
      return -1; // SemVer 2.0: numeric identifiers always have lower precedence than non-numeric
    } else if (nb !== undefined) {
      return 1;
    } else {
      return sa > sb ? 1 : -1;
    }
  }
  return 0;
}

export function compareSemverStrict(a: string, b: string): number | undefined {
  const pa = parseSemver(a);
  const pb = parseSemver(b);
  if (!pa.valid || !pb.valid) {
    return undefined;
  }
  const len = Math.max(pa.nums.length, pb.nums.length);
  for (let i = 0; i < len; i++) {
    const va = pa.nums[i] ?? 0;
    const vb = pb.nums[i] ?? 0;
    if (va !== vb) {
      return va > vb ? 1 : -1;
    }
  }
  return comparePrerelease(pa.prerelease, pb.prerelease);
}

export function semverCompare(a: string, b: string): number {
  const strict = compareSemverStrict(a, b);
  return strict !== undefined ? strict : 0;
}

/**
 * Qmart Open Core — Read-Only Release Freshness & Self-Update Check Service.
 *
 * Open Core compliance & privacy invariants:
 *   1. Never scans installed HarmonyOS packages (`syncAndCheckInstalledUpdates` is a safe no-op).
 *   2. Shares the single unified client ID (`QmartApi.getOrCreateClientId`) instead of minting a
 *      second divergent identifier.
 *   3. Background crowdsourced GitHub Release Atom probes are strictly gated behind
 *      `QmartApi.isTelemetryEnabled(context)` and a persisted 10-minute cooldown so opting out
 *      of telemetry silences passive probes completely.
 *   4. Self-update checks read only the public GitHub Releases Atom feed of
 *      `llnode/qmart-open-core` and open GitHub in the browser (no binary downloading).
 */
export class QmartUpdateService {
  private static cachedUpdates: QmartAvailableUpdateItem[] = [];
  private static cachedSelfRelease: QmartLatestSelfRelease | undefined = undefined;
  private static cachedManifest: QmartBundleManifestItem[] = [];
  private static cachedManifestAt: number = 0;
  private static hintProbeRunning: boolean = false;

  private static async getManifestCached(force: boolean = false): Promise<QmartBundleManifestItem[]> {
    const now = Date.now();
    if (!force && QmartUpdateService.cachedManifest.length > 0 &&
      (now - QmartUpdateService.cachedManifestAt) < CATALOG_CACHE_TTL_MS) {
      return QmartUpdateService.cachedManifest;
    }
    try {
      const list = await QmartApi.getBundleManifest();
      QmartUpdateService.cachedManifest = list;
      QmartUpdateService.cachedManifestAt = Date.now();
      return list;
    } catch (_) {
      const full: QmartAppSummary[] = await QmartApi.listApps('', '全部', '');
      const fallback: QmartBundleManifestItem[] = [];
      for (let i = 0; i < full.length; i++) {
        const a = full[i];
        fallback.push({
          slug: a.slug,
          bundle_name: a.bundle_name,
          github_repo: a.github_repo,
          release_tag_prefix: a.release_tag_prefix,
          latest_version: a.latest_version || a.latest_release_version,
          latest_release_tag: a.latest_release_tag
        });
      }
      QmartUpdateService.cachedManifest = fallback;
      QmartUpdateService.cachedManifestAt = Date.now();
      return fallback;
    }
  }

  static clearCache(): void {
    QmartUpdateService.cachedUpdates = [];
    QmartUpdateService.cachedManifest = [];
    QmartUpdateService.cachedManifestAt = 0;
    AppStorage.setOrCreate<number>('qmartUpdatesCount', 0);
  }

  static getAvailableUpdates(): QmartAvailableUpdateItem[] {
    return QmartUpdateService.cachedUpdates;
  }

  static getLatestSelfRelease(): QmartLatestSelfRelease | undefined {
    return QmartUpdateService.cachedSelfRelease;
  }

  /**
   * Delegates to `QmartApi.getOrCreateClientId` so all telemetry, push subscriptions,
   * and crowdsourced update hints share one canonical anonymous client identifier.
   */
  static async getOrCreateClientId(context: common.UIAbilityContext): Promise<string> {
    return QmartApi.getOrCreateClientId(context);
  }

  /**
   * Open Core commercial HarmonyOS build does not scan installed bundles; returns empty list safely.
   */
  static async syncAndCheckInstalledUpdates(
    _context: common.UIAbilityContext,
    _notifyIfNew: boolean = false,
    _force: boolean = false
  ): Promise<QmartAvailableUpdateItem[]> {
    QmartUpdateService.cachedUpdates = [];
    AppStorage.setOrCreate<number>('qmartUpdatesCount', 0);
    return [];
  }

  /**
   * Performs at most 1 lightweight crowdsourced GitHub Release Atom check per 10 minutes
   * while foregrounded AND anonymous telemetry is enabled.
   */
  static async probeOneReleaseOnLaunch(context: common.UIAbilityContext): Promise<void> {
    if (QmartUpdateService.hintProbeRunning || AppStorage.get<boolean>('qmartForeground') === false) {
      return;
    }
    QmartUpdateService.hintProbeRunning = true;
    try {
      if (!(await QmartApi.isTelemetryEnabled(context))) {
        return;
      }
      const store = await preferences.getPreferences(context, PUSH_STORE);
      const lastProbeAt = Number(await store.get('lastLaunchProbeAt', 0));
      const now = Date.now();
      if (Number.isFinite(lastProbeAt) && lastProbeAt > 0 && (now - lastProbeAt) < LAUNCH_PROBE_COOLDOWN_MS) {
        return;
      }

      const manifest = await QmartUpdateService.getManifestCached(false);
      const candidates: QmartBundleManifestItem[] = [];
      for (let i = 0; i < manifest.length; i++) {
        const repo = normalizeGitHubRepo(manifest[i].github_repo);
        if (repo.length > 0) {
          candidates.push(manifest[i]);
        }
      }
      if (candidates.length === 0) {
        return;
      }

      const rawCursor = Number(await store.get('launchProbeCursor', 0));
      const idx = Number.isFinite(rawCursor) && rawCursor >= 0
        ? (Math.floor(rawCursor) % candidates.length)
        : 0;
      const target = candidates[idx];
      await store.put('launchProbeCursor', (idx + 1) % candidates.length);
      await store.put('lastLaunchProbeAt', Date.now());
      await store.flush();

      if (AppStorage.get<boolean>('qmartForeground') === false || !(await QmartApi.isTelemetryEnabled(context))) {
        return;
      }
      const repo = normalizeGitHubRepo(target.github_repo);
      const tagPrefix = (target.release_tag_prefix || '').trim();
      const observedTag = await QmartApi.probeGitHubLatestTag(
        repo,
        tagPrefix,
        target.include_prerelease === true
      );
      if (observedTag.length === 0) {
        return;
      }
      const knownTag = (target.latest_release_tag || '').trim().toLowerCase();
      if (knownTag.length > 0 && knownTag === observedTag.trim().toLowerCase()) {
        return;
      }
      const curVer = stripTagPrefix(target.latest_version || target.latest_release_tag || '', tagPrefix);
      const obsVer = stripTagPrefix(observedTag, tagPrefix);
      if (curVer.length > 0) {
        const cmp = compareSemverStrict(obsVer, curVer);
        if (obsVer.toLowerCase() === curVer.toLowerCase() || (cmp !== undefined && cmp <= 0)) {
          return;
        }
      }
      if (!(await QmartApi.isTelemetryEnabled(context))) {
        return;
      }
      const clientId = await QmartApi.getOrCreateClientId(context);
      await QmartApi.reportAppUpdateHint(target.slug, observedTag, 'open_core_launch', clientId).catch(() => {});
    } catch (_) {
      // Best-effort single-request launch probe
    } finally {
      QmartUpdateService.hintProbeRunning = false;
    }
  }

  static isNewerVersion(
    latestName: string,
    latestCode: number,
    curName: string,
    curCode: number,
    authoritativeCode: boolean = false
  ): boolean {
    const cleanLatest = (latestName || '').trim();
    const cleanCur = (curName || '').trim();
    const cmp = compareSemverStrict(cleanLatest, cleanCur);
    if (cmp !== undefined) {
      if (cmp > 0) {
        return true;
      }
      if (cmp < 0) {
        return false;
      }
      if (authoritativeCode && latestCode > 0 && curCode > 0 && latestCode > curCode) {
        return true;
      }
      return false;
    }
    if ((authoritativeCode || (cleanLatest.length === 0 && cleanCur.length === 0)) &&
      latestCode > 0 && curCode > 0) {
      return latestCode > curCode;
    }
    return false;
  }

  static async getIgnoredSelfVersion(context: common.Context): Promise<string> {
    try {
      const store = await preferences.getPreferences(context, PUSH_STORE);
      const raw = await store.get('ignored_self_version', '');
      return typeof raw === 'string' ? raw.trim() : '';
    } catch (_) {
      return '';
    }
  }

  static async ignoreSelfUpdateVersion(context: common.Context, version: string): Promise<void> {
    const clean = (version || '').trim();
    if (clean.length === 0) {
      return;
    }
    try {
      const store = await preferences.getPreferences(context, PUSH_STORE);
      await store.put('ignored_self_version', clean);
      await store.flush();
    } catch (_) {}
    AppStorage.setOrCreate<boolean>('qmartSelfUpdateAvailable', false);
    AppStorage.setOrCreate<string>('qmartSelfUpdateVersion', '');
  }

  /**
   * Checks latest public tag of `llnode/qmart-open-core` on GitHub (opens GitHub Releases link in browser only).
   */
  static async checkSelfUpdate(context: common.UIAbilityContext, forceRefresh: boolean = false): Promise<QmartSelfUpdateCheckResult> {
    let curName = '1.0.22';
    let curCode = 1002200;
    try {
      const info = bundleManager.getBundleInfoForSelfSync(bundleManager.BundleFlag.GET_BUNDLE_INFO_DEFAULT);
      curName = info.versionName || curName;
      curCode = info.versionCode || curCode;
    } catch (_) {
      // keep defaults matching AppScope/app.json5
    }

    const latestTag = await QmartApi.probeGitHubLatestTag('llnode/qmart-open-core', '', false).catch(() => '');
    const latestVer = stripTagPrefix(latestTag, '') || curName;
    const ignoredVer = forceRefresh ? '' : await QmartUpdateService.getIgnoredSelfVersion(context);
    const ignoredSame = ignoredVer.length > 0 && ignoredVer.toLowerCase() === latestVer.toLowerCase();
    const hasUpdate = !ignoredSame && latestTag.length > 0 && QmartUpdateService.isNewerVersion(latestVer, 0, curName, curCode);
    const releaseUrl = latestTag.length > 0
      ? `https://github.com/llnode/qmart-open-core/releases/tag/${encodeURIComponent(latestTag)}`
      : 'https://github.com/llnode/qmart-open-core/releases';
    const latest: QmartLatestSelfRelease = {
      repo: 'llnode/qmart-open-core',
      tag_name: latestTag || `v${curName}`,
      version_name: latestVer,
      version_code: curCode,
      release_notes: '',
      html_url: releaseUrl,
      asset_name: '',
      asset_url: releaseUrl,
      asset_size: 0,
      sha256: '',
      published_at: '',
      source: 'github_atom'
    };
    QmartUpdateService.cachedSelfRelease = latest;
    AppStorage.setOrCreate<boolean>('qmartSelfUpdateAvailable', hasUpdate);
    AppStorage.setOrCreate<string>('qmartSelfUpdateVersion', hasUpdate ? latestVer : '');
    return {
      hasUpdate: hasUpdate,
      currentVersionName: curName,
      currentVersionCode: curCode,
      latest: latest
    };
  }
}

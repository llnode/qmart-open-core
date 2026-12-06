import { bundleManager, common } from '@kit.AbilityKit';
import { preferences } from '@kit.ArkData';
import {
  QmartApi,
  QmartAppSummary,
  QmartAvailableUpdateItem,
  QmartBundleManifestItem,
  QmartLatestSelfRelease
} from './QmartApi';

const PUSH_STORE = 'qmart-opencore-update-push';
const CATALOG_CACHE_TTL_MS = 30 * 60 * 1000;

export interface QmartSelfUpdateCheckResult {
  hasUpdate: boolean;
  currentVersionName: string;
  currentVersionCode: number;
  latest: QmartLatestSelfRelease;
}

function semverCompare(a: string, b: string): number {
  const pa = a.replace(/^[vV]/, '').split('.').map((x: string) => parseInt(x, 10) || 0);
  const pb = b.replace(/^[vV]/, '').split('.').map((x: string) => parseInt(x, 10) || 0);
  const len = Math.max(pa.length, pb.length);
  for (let i = 0; i < len; i++) {
    const va = pa[i] ?? 0;
    const vb = pb[i] ?? 0;
    if (va !== vb) {
      return va > vb ? 1 : -1;
    }
  }
  return 0;
}

/**
 * Qmart Open Core lightweight update & crowdsourced release check service.
 * Strictly zero local bundle scanning, zero signing, zero sideloading.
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
          latest_version: a.latest_version
        });
      }
      QmartUpdateService.cachedManifest = fallback;
      QmartUpdateService.cachedManifestAt = Date.now();
      return fallback;
    }
  }

  static getAvailableUpdates(): QmartAvailableUpdateItem[] {
    return QmartUpdateService.cachedUpdates;
  }

  static getLatestSelfRelease(): QmartLatestSelfRelease | undefined {
    return QmartUpdateService.cachedSelfRelease;
  }

  static async getOrCreateClientId(context: common.UIAbilityContext): Promise<string> {
    try {
      const store = await preferences.getPreferences(context, PUSH_STORE);
      let cid = String(await store.get('clientId', '')).trim();
      if (cid.length < 10) {
        const rand = Math.floor(Math.random() * 0xFFFFFFFF).toString(16).padStart(8, '0');
        cid = `hmos-oc-${Date.now().toString(36)}-${rand}`;
        await store.put('clientId', cid);
        await store.flush();
      }
      return cid;
    } catch (_) {
      return `hmos-oc-${Date.now().toString(36)}`;
    }
  }

  /**
   * Open Core does not scan installed bundles or sideload packages; returns empty list safely
   * while preserving MeoW / WebPush subscription UI compatibility.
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
   * Perform 1 lightweight crowdsourced GitHub Release Atom check on each app launch
   * so catalog metadata stays fresh without server-side background crawling.
   */
  static async probeOneReleaseOnLaunch(context: common.UIAbilityContext): Promise<void> {
    if (QmartUpdateService.hintProbeRunning || AppStorage.get<boolean>('qmartForeground') === false) {
      return;
    }
    QmartUpdateService.hintProbeRunning = true;
    try {
      const manifest = await QmartUpdateService.getManifestCached(false);
      const candidates: QmartBundleManifestItem[] = [];
      for (let i = 0; i < manifest.length; i++) {
        const repo = (manifest[i].github_repo || '').trim();
        if (repo.length > 0 && repo.includes('/')) {
          candidates.push(manifest[i]);
        }
      }
      if (candidates.length === 0) {
        return;
      }
      const store = await preferences.getPreferences(context, PUSH_STORE);
      const rawCursor = Number(await store.get('launchProbeCursor', 0));
      const idx = Number.isFinite(rawCursor) && rawCursor >= 0
        ? (Math.floor(rawCursor) % candidates.length)
        : 0;
      const target = candidates[idx];
      await store.put('launchProbeCursor', (idx + 1) % candidates.length);
      await store.flush();

      if (AppStorage.get<boolean>('qmartForeground') === false) {
        return;
      }
      const repo = (target.github_repo || '').trim();
      const observedTag = await QmartApi.probeGitHubLatestTag(repo, target.release_tag_prefix || '');
      if (observedTag.length === 0) {
        return;
      }
      const curVer = (target.latest_version || '').trim().replace(/^[vV]/, '');
      const obsVer = observedTag.trim().replace(/^[vV]/, '');
      if (curVer.length > 0 && obsVer === curVer) {
        return;
      }
      const clientId = await QmartUpdateService.getOrCreateClientId(context);
      await QmartApi.reportAppUpdateHint(target.slug, observedTag, 'open_core_launch', clientId).catch(() => {});
    } catch (_) {
      // Best-effort single-request launch probe
    } finally {
      QmartUpdateService.hintProbeRunning = false;
    }
  }

  static isNewerVersion(latestName: string, latestCode: number, curName: string, curCode: number): boolean {
    if (semverCompare(latestName, curName) > 0) {
      return true;
    }
    if (semverCompare(latestName, curName) < 0) {
      return false;
    }
    return latestCode > curCode;
  }

  /**
   * Checks latest public tag of llnode/qmart-open-core on GitHub (read-only link; zero sideloading).
   */
  static async checkSelfUpdate(_context: common.UIAbilityContext, _forceRefresh: boolean = false): Promise<QmartSelfUpdateCheckResult> {
    let curName = '0.2.0';
    let curCode = 100002;
    try {
      const info = bundleManager.getBundleInfoForSelfSync(bundleManager.BundleFlag.GET_BUNDLE_INFO_DEFAULT);
      curName = info.versionName || curName;
      curCode = info.versionCode || curCode;
    } catch (_) {
      // keep defaults
    }

    const latestTag = await QmartApi.probeGitHubLatestTag('llnode/qmart-open-core', '').catch(() => '');
    const latestVer = latestTag.replace(/^[vV]/, '') || curName;
    const hasUpdate = latestTag.length > 0 && semverCompare(latestVer, curName) > 0;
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

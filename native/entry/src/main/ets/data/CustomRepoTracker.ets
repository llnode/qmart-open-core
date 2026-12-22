/**
 * Qmart Open Core — Read-Only Custom GitHub Repository Release Tracker.
 *
 * Strictly adheres to Open Core compliance: checks public GitHub Atom release feeds,
 * opens GitHub Release pages in the system browser, and automatically reconciles/merges
 * tracked repositories once they are published in the official Qmart catalog.
 * Never downloads or inspects binary packages.
 */
import { common } from '@kit.AbilityKit';
import { preferences } from '@kit.ArkData';
import {
  normalizeGitHubRepo,
  QmartApi,
  QmartBundleManifestItem
} from './QmartApi';
import { QmartI18n } from './QmartI18n';

const CUSTOM_REPO_STORE = 'qmart-opencore-custom-repos';
const CUSTOM_REPO_KEY = 'entries_v1';
const MAX_CUSTOM_REPOS = 40;

function stripCustomTagPrefix(raw: string, tagPrefix: string): string {
  let trimmed = (raw || '').trim();
  const prefix = (tagPrefix || '').trim();
  if (prefix.length > 0 && trimmed.toLowerCase().startsWith(prefix.toLowerCase())) {
    trimmed = trimmed.substring(prefix.length).trim().replace(/^[-_./]+/, '');
  }
  return trimmed.replace(/^[vV]+[-_./\s]*(?=[0-9])/, '').trim();
}

export class TrackedCustomRepo {
  id: string = '';
  repo: string = '';
  appName: string = '';
  bundleName: string = '';
  tagPrefix: string = '';
  includePrerelease: boolean = false;
  latestTag: string = '';
  latestVersion: string = '';
  htmlUrl: string = '';
  mergedSlug: string = '';
  mergedAppName: string = '';
  mergedAt: number = 0;
  lastCheckedAt: number = 0;
}

export class CustomRepoRefreshResult {
  items: TrackedCustomRepo[] = [];
  newlyMerged: TrackedCustomRepo[] = [];
}

export class CustomRepoTracker {
  private static cached: TrackedCustomRepo[] = [];
  private static loaded: boolean = false;

  static makeId(repo: string, tagPrefix: string = ''): string {
    return `${normalizeGitHubRepo(repo).toLowerCase()}::${(tagPrefix || '').trim().toLowerCase()}`;
  }

  static snapshot(): TrackedCustomRepo[] {
    return CustomRepoTracker.cached.map((item: TrackedCustomRepo) => CustomRepoTracker.cloneEntry(item));
  }

  private static cloneEntry(item: TrackedCustomRepo): TrackedCustomRepo {
    const copy = new TrackedCustomRepo();
    copy.id = item.id;
    copy.repo = item.repo;
    copy.appName = item.appName;
    copy.bundleName = item.bundleName;
    copy.tagPrefix = item.tagPrefix;
    copy.includePrerelease = item.includePrerelease;
    copy.latestTag = item.latestTag;
    copy.latestVersion = item.latestVersion;
    copy.htmlUrl = item.htmlUrl;
    copy.mergedSlug = item.mergedSlug;
    copy.mergedAppName = item.mergedAppName;
    copy.mergedAt = item.mergedAt;
    copy.lastCheckedAt = item.lastCheckedAt;
    return copy;
  }

  private static parseList(raw: Object | null | undefined): TrackedCustomRepo[] {
    if (!Array.isArray(raw)) {
      return [];
    }
    const list: TrackedCustomRepo[] = [];
    const seen = new Set<string>();
    for (let i = 0; i < raw.length; i++) {
      const row = raw[i] as Record<string, Object> | undefined;
      if (!row || typeof row !== 'object') {
        continue;
      }
      const repo = normalizeGitHubRepo(String(row['repo'] ?? ''));
      if (repo.length === 0) {
        continue;
      }
      const tagPrefix = String(row['tagPrefix'] ?? '').trim();
      const id = CustomRepoTracker.makeId(repo, tagPrefix);
      if (seen.has(id)) {
        continue;
      }
      seen.add(id);
      const entry = new TrackedCustomRepo();
      entry.id = id;
      entry.repo = repo;
      entry.appName = String(row['appName'] ?? '').trim();
      entry.bundleName = String(row['bundleName'] ?? '').trim();
      entry.tagPrefix = tagPrefix;
      entry.includePrerelease = row['includePrerelease'] === true;
      entry.latestTag = String(row['latestTag'] ?? '').trim();
      entry.latestVersion = String(row['latestVersion'] ?? '').trim();
      entry.htmlUrl = String(row['htmlUrl'] ?? '').trim();
      entry.mergedSlug = String(row['mergedSlug'] ?? '').trim();
      entry.mergedAppName = String(row['mergedAppName'] ?? '').trim();
      entry.mergedAt = Number(row['mergedAt'] ?? 0) || 0;
      entry.lastCheckedAt = Number(row['lastCheckedAt'] ?? 0) || 0;
      list.push(entry);
      if (list.length >= MAX_CUSTOM_REPOS) {
        break;
      }
    }
    return list;
  }

  private static async persist(context: common.Context | undefined): Promise<void> {
    if (!context) {
      return;
    }
    try {
      const store = await preferences.getPreferences(context, CUSTOM_REPO_STORE);
      await store.put(CUSTOM_REPO_KEY, JSON.stringify(CustomRepoTracker.cached));
      await store.flush();
    } catch (_) {
      // ignore persistence failure
    }
  }

  static async load(context?: common.Context): Promise<TrackedCustomRepo[]> {
    if (!context) {
      return CustomRepoTracker.snapshot();
    }
    try {
      const store = await preferences.getPreferences(context, CUSTOM_REPO_STORE);
      const raw = await store.get(CUSTOM_REPO_KEY, '[]');
      if (typeof raw === 'string' && raw.trim().length > 0) {
        const parsed: Object = JSON.parse(raw) as Object;
        CustomRepoTracker.cached = CustomRepoTracker.parseList(parsed);
      } else {
        CustomRepoTracker.cached = [];
      }
      CustomRepoTracker.loaded = true;
    } catch (_) {
      if (!CustomRepoTracker.loaded) {
        CustomRepoTracker.cached = [];
      }
    }
    return CustomRepoTracker.snapshot();
  }

  private static matchManifest(entry: TrackedCustomRepo, manifest: QmartBundleManifestItem[]): QmartBundleManifestItem | undefined {
    const repoLower = entry.repo.toLowerCase();
    const entryPrefix = entry.tagPrefix.trim().toLowerCase();
    const bundleLower = entry.bundleName.trim().toLowerCase();
    for (let i = 0; i < manifest.length; i++) {
      const item = manifest[i];
      const itemRepo = normalizeGitHubRepo(item.github_repo ?? '').toLowerCase();
      // Only treat a custom GitHub repo as already listed when the catalog app tracks
      // the SAME GitHub repository (never hijack forks/custom builds purely by bundleName).
      if (itemRepo.length === 0 || itemRepo !== repoLower) {
        continue;
      }
      const itemPrefix = (item.release_tag_prefix ?? '').trim().toLowerCase();
      if (entryPrefix.length > 0 && itemPrefix.length > 0 && entryPrefix !== itemPrefix) {
        continue;
      }
      const itemBundle = (item.bundle_name ?? '').trim().toLowerCase();
      if (bundleLower.length > 0 && itemBundle.length > 0 && itemBundle !== bundleLower) {
        continue;
      }
      return item;
    }
    return undefined;
  }

  static async addRepo(
    context: common.UIAbilityContext,
    repoInput: string,
    appName: string = '',
    bundleName: string = '',
    tagPrefix: string = '',
    includePrerelease: boolean = false
  ): Promise<TrackedCustomRepo> {
    await CustomRepoTracker.load(context);
    const repo = normalizeGitHubRepo(repoInput);
    if (repo.length === 0) {
      throw new Error(QmartI18n.t('custom_repo_invalid'));
    }
    const cleanPrefix = tagPrefix.trim();
    const id = CustomRepoTracker.makeId(repo, cleanPrefix);
    const existingIdx = CustomRepoTracker.cached.findIndex((item: TrackedCustomRepo) => item.id === id);
    const entry = existingIdx >= 0 ? CustomRepoTracker.cloneEntry(CustomRepoTracker.cached[existingIdx]) : new TrackedCustomRepo();
    entry.id = id;
    entry.repo = repo;
    entry.tagPrefix = cleanPrefix;
    entry.includePrerelease = includePrerelease;
    entry.appName = appName.trim() || entry.appName || repo.split('/')[1] || repo;
    entry.bundleName = bundleName.trim() || entry.bundleName;

    try {
      const manifest = await QmartApi.getBundleManifest();
      const hit = CustomRepoTracker.matchManifest(entry, manifest);
      if (hit && hit.slug.length > 0) {
        entry.mergedSlug = hit.slug;
        entry.bundleName = entry.bundleName || hit.bundle_name || '';
        entry.mergedAt = entry.mergedAt || Date.now();
        try {
          const detail = await QmartApi.getAppDetail(hit.slug);
          if (detail && detail.name.length > 0) {
            entry.mergedAppName = detail.name;
            entry.bundleName = entry.bundleName || detail.bundle_name;
          }
        } catch (_) {}
      }
    } catch (_) {}

    if (entry.mergedSlug.length === 0) {
      const tag = await QmartApi.probeGitHubLatestTag(entry.repo, entry.tagPrefix, entry.includePrerelease).catch(() => '');
      entry.lastCheckedAt = Date.now();
      if (tag.length > 0) {
        entry.latestTag = tag;
        entry.latestVersion = stripCustomTagPrefix(tag, entry.tagPrefix) || tag;
        entry.htmlUrl = `https://github.com/${entry.repo}/releases/tag/${encodeURIComponent(tag)}`;
      } else {
        entry.htmlUrl = `https://github.com/${entry.repo}/releases`;
      }
    }

    if (existingIdx >= 0) {
      CustomRepoTracker.cached[existingIdx] = entry;
    } else {
      CustomRepoTracker.cached = [entry, ...CustomRepoTracker.cached].slice(0, MAX_CUSTOM_REPOS);
    }
    await CustomRepoTracker.persist(context);
    return CustomRepoTracker.cloneEntry(entry);
  }

  static async updateRepo(
    context: common.UIAbilityContext,
    originalId: string,
    repoInput: string,
    appName: string = '',
    bundleName: string = '',
    tagPrefix: string = '',
    includePrerelease: boolean = false
  ): Promise<TrackedCustomRepo> {
    await CustomRepoTracker.load(context);
    const repo = normalizeGitHubRepo(repoInput);
    if (repo.length === 0) {
      throw new Error(QmartI18n.t('custom_repo_invalid'));
    }
    const cleanPrefix = tagPrefix.trim();
    const newId = CustomRepoTracker.makeId(repo, cleanPrefix);
    const origIdx = CustomRepoTracker.cached.findIndex((item: TrackedCustomRepo) => item.id === originalId);
    if (origIdx < 0) {
      return await CustomRepoTracker.addRepo(context, repoInput, appName, bundleName, tagPrefix, includePrerelease);
    }
    const collisionIdx = CustomRepoTracker.cached.findIndex((item: TrackedCustomRepo) => item.id === newId);
    if (collisionIdx >= 0 && collisionIdx !== origIdx) {
      throw new Error(QmartI18n.t('custom_repo_duplicate'));
    }
    const prev = CustomRepoTracker.cached[origIdx];
    const entry = CustomRepoTracker.cloneEntry(prev);
    const cleanBundle = bundleName.trim();
    const targetChanged =
      prev.repo.toLowerCase() !== repo.toLowerCase() ||
      prev.tagPrefix.toLowerCase() !== cleanPrefix.toLowerCase() ||
      prev.bundleName.toLowerCase() !== cleanBundle.toLowerCase() ||
      prev.includePrerelease !== includePrerelease;

    entry.id = newId;
    entry.repo = repo;
    entry.tagPrefix = cleanPrefix;
    entry.includePrerelease = includePrerelease;
    entry.appName = appName.trim() || repo.split('/')[1] || repo;
    entry.bundleName = cleanBundle;

    if (targetChanged) {
      entry.mergedSlug = '';
      entry.mergedAppName = '';
      entry.mergedAt = 0;
      entry.latestTag = '';
      entry.latestVersion = '';
      entry.htmlUrl = '';
    }

    try {
      const manifest = await QmartApi.getBundleManifest();
      const hit = CustomRepoTracker.matchManifest(entry, manifest);
      if (hit && hit.slug.length > 0) {
        entry.mergedSlug = hit.slug;
        entry.bundleName = entry.bundleName || hit.bundle_name || '';
        entry.mergedAt = entry.mergedAt || Date.now();
        try {
          const detail = await QmartApi.getAppDetail(hit.slug);
          if (detail && detail.name.length > 0) {
            entry.mergedAppName = detail.name;
            entry.bundleName = entry.bundleName || detail.bundle_name;
          }
        } catch (_) {}
      } else {
        entry.mergedSlug = '';
        entry.mergedAppName = '';
        entry.mergedAt = 0;
      }
    } catch (_) {}

    if (entry.mergedSlug.length === 0) {
      const tag = await QmartApi.probeGitHubLatestTag(entry.repo, entry.tagPrefix, entry.includePrerelease).catch(() => '');
      entry.lastCheckedAt = Date.now();
      if (tag.length > 0) {
        entry.latestTag = tag;
        entry.latestVersion = stripCustomTagPrefix(tag, entry.tagPrefix) || tag;
        entry.htmlUrl = `https://github.com/${entry.repo}/releases/tag/${encodeURIComponent(tag)}`;
      } else {
        entry.htmlUrl = `https://github.com/${entry.repo}/releases`;
      }
    }

    CustomRepoTracker.cached[origIdx] = entry;
    await CustomRepoTracker.persist(context);
    return CustomRepoTracker.cloneEntry(entry);
  }

  static async removeRepo(context: common.UIAbilityContext, id: string): Promise<TrackedCustomRepo[]> {
    await CustomRepoTracker.load(context);
    CustomRepoTracker.cached = CustomRepoTracker.cached.filter((item: TrackedCustomRepo) => item.id !== id);
    await CustomRepoTracker.persist(context);
    return CustomRepoTracker.snapshot();
  }

  static async refreshAll(context: common.UIAbilityContext): Promise<CustomRepoRefreshResult> {
    await CustomRepoTracker.load(context);
    const result = new CustomRepoRefreshResult();
    if (CustomRepoTracker.cached.length === 0) {
      return result;
    }
    let manifest: QmartBundleManifestItem[] = [];
    try {
      manifest = await QmartApi.getBundleManifest();
    } catch (_) {
      manifest = [];
    }
    for (let i = 0; i < CustomRepoTracker.cached.length; i++) {
      const entry = CustomRepoTracker.cloneEntry(CustomRepoTracker.cached[i]);
      if (manifest.length > 0) {
        const hit = CustomRepoTracker.matchManifest(entry, manifest);
        if (hit && hit.slug.length > 0) {
          const wasMerged = entry.mergedSlug.length > 0;
          entry.mergedSlug = hit.slug;
          entry.bundleName = entry.bundleName || hit.bundle_name || '';
          entry.mergedAt = entry.mergedAt || Date.now();
          entry.lastCheckedAt = Date.now();
          if (hit.latest_version && hit.latest_version.length > 0) {
            entry.latestVersion = hit.latest_version;
          }
          if (hit.latest_release_tag && hit.latest_release_tag.length > 0) {
            entry.latestTag = hit.latest_release_tag;
          }
          try {
            const detail = await QmartApi.getAppDetail(hit.slug);
            if (detail && detail.name.length > 0) {
              entry.mergedAppName = detail.name;
              entry.bundleName = entry.bundleName || detail.bundle_name;
            }
          } catch (_) {}
          CustomRepoTracker.cached[i] = entry;
          if (!wasMerged) {
            result.newlyMerged.push(CustomRepoTracker.cloneEntry(entry));
          }
          continue;
        } else if (entry.mergedSlug.length > 0) {
          // Auto-heal previously mis-merged forks/variants when manifest no longer matches repo+bundle
          entry.mergedSlug = '';
          entry.mergedAppName = '';
          entry.mergedAt = 0;
        }
      }
      if (entry.mergedSlug.length === 0) {
        const tag = await QmartApi.probeGitHubLatestTag(entry.repo, entry.tagPrefix, entry.includePrerelease).catch(() => '');
        entry.lastCheckedAt = Date.now();
        if (tag.length > 0) {
          entry.latestTag = tag;
          entry.latestVersion = stripCustomTagPrefix(tag, entry.tagPrefix) || tag;
          entry.htmlUrl = `https://github.com/${entry.repo}/releases/tag/${encodeURIComponent(tag)}`;
        } else if (entry.htmlUrl.length === 0) {
          entry.htmlUrl = `https://github.com/${entry.repo}/releases`;
        }
      }
      CustomRepoTracker.cached[i] = entry;
    }
    await CustomRepoTracker.persist(context);
    result.items = CustomRepoTracker.snapshot();
    return result;
  }
}

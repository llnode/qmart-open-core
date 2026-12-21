import { common } from '@kit.AbilityKit';
import { preferences } from '@kit.ArkData';

const STORE_NAME: string = 'qmart-recent-downloads';
const KEY_BUNDLES: string = 'recent_bundles';
const KEY_SLUGS: string = 'recent_slugs';
const MAX_ITEMS: number = 20;

export interface RecentDownloadSignals {
  bundles: string[];
  slugs: string[];
}

function parseList(raw: string): string[] {
  if (!raw || raw.trim().length === 0) {
    return [];
  }
  try {
    const parsed = JSON.parse(raw) as Array<Object>;
    if (!Array.isArray(parsed)) {
      return [];
    }
    const out: string[] = [];
    const seen: Set<string> = new Set<string>();
    for (let i = 0; i < parsed.length; i++) {
      const val = String(parsed[i] ?? '').trim();
      if (val.length === 0) {
        continue;
      }
      const low = val.toLowerCase();
      if (!seen.has(low)) {
        seen.add(low);
        out.push(val);
        if (out.length >= MAX_ITEMS) {
          break;
        }
      }
    }
    return out;
  } catch (_) {
    return [];
  }
}

function prependUnique(list: string[], value: string): string[] {
  const clean = (value || '').trim();
  if (clean.length === 0) {
    return list;
  }
  const low = clean.toLowerCase();
  const out: string[] = [clean];
  for (let i = 0; i < list.length; i++) {
    if (list[i].toLowerCase() !== low) {
      out.push(list[i]);
      if (out.length >= MAX_ITEMS) {
        break;
      }
    }
  }
  return out;
}

export class RecentDownloadsStore {
  static async load(context: common.Context): Promise<RecentDownloadSignals> {
    try {
      const store = await preferences.getPreferences(context, STORE_NAME);
      const rawBundles = String(await store.get(KEY_BUNDLES, '[]'));
      const rawSlugs = String(await store.get(KEY_SLUGS, '[]'));
      return {
        bundles: parseList(rawBundles),
        slugs: parseList(rawSlugs)
      };
    } catch (_) {
      return { bundles: [], slugs: [] };
    }
  }

  static async record(context: common.Context, bundleName?: string, slug?: string): Promise<void> {
    const cleanBundle = (bundleName ?? '').trim();
    const cleanSlug = (slug ?? '').trim();
    if (cleanBundle.length === 0 && cleanSlug.length === 0) {
      return;
    }
    try {
      const store = await preferences.getPreferences(context, STORE_NAME);
      const prevBundles = parseList(String(await store.get(KEY_BUNDLES, '[]')));
      const prevSlugs = parseList(String(await store.get(KEY_SLUGS, '[]')));
      const nextBundles = cleanBundle.length > 0 ? prependUnique(prevBundles, cleanBundle) : prevBundles;
      const nextSlugs = cleanSlug.length > 0 ? prependUnique(prevSlugs, cleanSlug) : prevSlugs;
      await store.put(KEY_BUNDLES, JSON.stringify(nextBundles));
      await store.put(KEY_SLUGS, JSON.stringify(nextSlugs));
      await store.flush();
    } catch (_) {
      // non-fatal
    }
  }
}

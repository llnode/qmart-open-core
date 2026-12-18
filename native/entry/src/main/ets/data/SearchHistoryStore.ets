import { common } from '@kit.AbilityKit';
import { preferences } from '@kit.ArkData';

const SEARCH_HISTORY_STORE = 'qmart-search-history';
const SEARCH_HISTORY_KEY = 'queries_v1';
const MAX_SEARCH_HISTORY = 20;

export class SearchHistoryStore {
  private static cached: string[] = [];
  private static loaded: boolean = false;

  static snapshot(): string[] {
    return SearchHistoryStore.cached.slice();
  }

  private static normalizeList(raw: Object | null | undefined): string[] {
    if (!Array.isArray(raw)) {
      return [];
    }
    const next: string[] = [];
    const seen = new Set<string>();
    for (let i = 0; i < raw.length; i++) {
      const item = typeof raw[i] === 'string' ? (raw[i] as string).trim() : '';
      if (item.length === 0) {
        continue;
      }
      const key = item.toLowerCase();
      if (seen.has(key)) {
        continue;
      }
      seen.add(key);
      next.push(item);
      if (next.length >= MAX_SEARCH_HISTORY) {
        break;
      }
    }
    return next;
  }

  private static async persist(context: common.Context | undefined, items: string[]): Promise<void> {
    if (!context) {
      return;
    }
    try {
      const store = await preferences.getPreferences(context, SEARCH_HISTORY_STORE);
      await store.put(SEARCH_HISTORY_KEY, JSON.stringify(items));
      await store.flush();
    } catch (_) {
      // ignore persistence failures
    }
  }

  static async load(context?: common.Context): Promise<string[]> {
    if (!context) {
      return SearchHistoryStore.snapshot();
    }
    try {
      const store = await preferences.getPreferences(context, SEARCH_HISTORY_STORE);
      const raw = await store.get(SEARCH_HISTORY_KEY, '[]');
      if (typeof raw === 'string' && raw.trim().length > 0) {
        const parsed: Object = JSON.parse(raw) as Object;
        SearchHistoryStore.cached = SearchHistoryStore.normalizeList(parsed);
      } else {
        SearchHistoryStore.cached = [];
      }
      SearchHistoryStore.loaded = true;
    } catch (_) {
      if (!SearchHistoryStore.loaded) {
        SearchHistoryStore.cached = [];
      }
    }
    return SearchHistoryStore.snapshot();
  }

  static async add(query: string, context?: common.Context): Promise<string[]> {
    const trimmed = query.trim();
    if (trimmed.length === 0) {
      return SearchHistoryStore.snapshot();
    }
    if (context && !SearchHistoryStore.loaded) {
      await SearchHistoryStore.load(context);
    }
    const lower = trimmed.toLowerCase();
    const filtered = SearchHistoryStore.cached.filter((item: string) => item.trim().toLowerCase() !== lower);
    const next = [trimmed, ...filtered].slice(0, MAX_SEARCH_HISTORY);
    SearchHistoryStore.cached = next;
    SearchHistoryStore.loaded = true;
    await SearchHistoryStore.persist(context, next);
    return SearchHistoryStore.snapshot();
  }

  static async remove(query: string, context?: common.Context): Promise<string[]> {
    const lower = query.trim().toLowerCase();
    if (context && !SearchHistoryStore.loaded) {
      await SearchHistoryStore.load(context);
    }
    const next = SearchHistoryStore.cached.filter((item: string) => item.trim().toLowerCase() !== lower);
    SearchHistoryStore.cached = next;
    SearchHistoryStore.loaded = true;
    await SearchHistoryStore.persist(context, next);
    return SearchHistoryStore.snapshot();
  }

  static async clear(context?: common.Context): Promise<string[]> {
    SearchHistoryStore.cached = [];
    SearchHistoryStore.loaded = true;
    await SearchHistoryStore.persist(context, []);
    return [];
  }
}

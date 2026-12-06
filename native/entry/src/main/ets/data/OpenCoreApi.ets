/*
 * Copyright 2026 Qmart Open Core Contributors
 * Licensed under the Apache License, Version 2.0 (the "License").
 *
 * Qmart Open Core API client:
 * - Strictly enforces `edition=open_core` & IP-based regional filtering
 * - Zero signing / zero AGC / zero HDC / zero sideloading code
 * - Supports crowdsourced GitHub Release Atom tag probing (1 request per launch + detail open)
 * - Supports Anonymous Telemetry switch with 7-day server IP purge & instant opt-out
 */
import { common } from '@kit.AbilityKit';
import { preferences } from '@kit.ArkData';
import { http } from '@kit.NetworkKit';

export const OPEN_CORE_BASE_URL: string = 'https://mart.qabc.net';
const PREF_STORE: string = 'qmart_open_core_prefs';

export interface OpenCoreRegionInfo {
  edition: string;
  country_code: string;
  service_available: boolean;
  mainland_china_restricted: boolean;
  notice: string;
}

export interface OpenCoreMediaItem {
  id: number;
  media_kind: string;
  device_type: string;
  url: string;
  width: number;
  height: number;
}

export interface OpenCorePermissionItem {
  name: string;
  label: string;
}

export interface OpenCoreAppSummary {
  id: number;
  slug: string;
  bundle_name: string;
  name: string;
  subtitle: string;
  category: string;
  icon_url?: string;
  hero_cover_url?: string;
  theme_color?: string;
  appgallery_url?: string;
  apptest_url?: string;
  appgallery_regions?: string[];
  apptest_regions?: string[];
  github_repo?: string;
  release_tag_prefix?: string;
  supported_devices: string[];
  github_stars?: number;
  composite_rating?: number;
  download_count?: number;
  developer_name?: string;
  is_claimed?: boolean;
  latest_version?: string;
}

export interface OpenCoreAppDetail extends OpenCoreAppSummary {
  description: string;
  permissions: OpenCorePermissionItem[];
  screenshots: Record<string, OpenCoreMediaItem[]>;
}

export interface OpenCoreManifestItem {
  slug: string;
  bundle_name: string;
  github_repo?: string;
  release_tag_prefix?: string;
  latest_version?: string;
}

interface HeartbeatPayload {
  client_id: string;
  device_type: string;
  device_name: string;
  app_version: string;
  version_code: number;
  os_version: string;
  locale: string;
}

interface OptOutPayload {
  client_id: string;
}

interface UpdateHintPayload {
  observed_tag: string;
  source: string;
  client_id: string;
}

export function resolveMediaUrl(raw?: string): string {
  const s = (raw ?? '').trim();
  if (s.length === 0) {
    return '';
  }
  if (s.startsWith('http://') || s.startsWith('https://')) {
    return s;
  }
  if (s.startsWith('/')) {
    return `${OPEN_CORE_BASE_URL}${s}`;
  }
  return `${OPEN_CORE_BASE_URL}/${s}`;
}

export class OpenCoreApi {
  private static launchProbeBusy: boolean = false;

  private static async request<T>(
    path: string,
    method: http.RequestMethod = http.RequestMethod.GET,
    body?: Object
  ): Promise<T> {
    const client = http.createHttp();
    try {
      const url = path.startsWith('http') ? path : `${OPEN_CORE_BASE_URL}${path}`;
      const headers: Record<string, string> = {
        'Accept': 'application/json',
        'X-Qmart-Edition': 'open_core'
      };
      const options: http.HttpRequestOptions = {
        method: method,
        header: headers,
        connectTimeout: 12000,
        readTimeout: 15000,
        expectDataType: http.HttpDataType.STRING
      };
      if (body !== undefined) {
        headers['Content-Type'] = 'application/json';
        options.extraData = JSON.stringify(body);
      }
      const resp = await client.request(url, options);
      const raw = String(resp.result ?? '');
      if (resp.responseCode < 200 || resp.responseCode >= 300) {
        throw new Error(`HTTP ${resp.responseCode}`);
      }
      return JSON.parse(raw) as T;
    } finally {
      client.destroy();
    }
  }

  static async getRegionInfo(): Promise<OpenCoreRegionInfo> {
    return OpenCoreApi.request<OpenCoreRegionInfo>('/api/v1/region?edition=open_core');
  }

  static async listRegionalApps(query: string = '', category: string = ''): Promise<OpenCoreAppSummary[]> {
    const params: string[] = ['edition=open_core', 'os_family=harmonyos', 'limit=300'];
    if (query.trim().length > 0) {
      params.push(`q=${encodeURIComponent(query.trim())}`);
    }
    if (category.trim().length > 0 && category !== '全部') {
      params.push(`category=${encodeURIComponent(category.trim())}`);
    }
    return OpenCoreApi.request<OpenCoreAppSummary[]>(`/api/v1/apps?${params.join('&')}`);
  }

  static async getRegionalAppDetail(slug: string): Promise<OpenCoreAppDetail> {
    return OpenCoreApi.request<OpenCoreAppDetail>(
      `/api/v1/apps/${encodeURIComponent(slug)}?edition=open_core&os_family=harmonyos`
    );
  }

  static async getRegionalManifest(): Promise<OpenCoreManifestItem[]> {
    return OpenCoreApi.request<OpenCoreManifestItem[]>(
      '/api/v1/apps/bundle-manifest?edition=open_core&os_family=harmonyos'
    );
  }

  static async getOrCreateClientId(context: common.UIAbilityContext): Promise<string> {
    try {
      const store = await preferences.getPreferences(context, PREF_STORE);
      const existing = String(await store.get('client_id', '')).trim();
      if (existing.length >= 8) {
        return existing;
      }
      const created = `oc-${Date.now().toString(36)}-${Math.floor(Math.random() * 1e9).toString(36)}`;
      await store.put('client_id', created);
      await store.flush();
      return created;
    } catch (_) {
      return `oc-ephemeral-${Date.now().toString(36)}`;
    }
  }

  static async isTelemetryEnabled(context: common.UIAbilityContext): Promise<boolean> {
    try {
      const store = await preferences.getPreferences(context, PREF_STORE);
      return Boolean(await store.get('telemetry_enabled', true));
    } catch (_) {
      return true;
    }
  }

  static async setTelemetryEnabled(context: common.UIAbilityContext, enabled: boolean): Promise<void> {
    try {
      const store = await preferences.getPreferences(context, PREF_STORE);
      await store.put('telemetry_enabled', enabled);
      await store.flush();
      if (!enabled) {
        const cid = await OpenCoreApi.getOrCreateClientId(context);
        const payload: OptOutPayload = { client_id: cid };
        await OpenCoreApi.request<Record<string, Object>>(
          '/api/v1/telemetry/opt-out',
          http.RequestMethod.POST,
          payload
        ).catch(() => {});
      }
    } catch (_) {
      // non-fatal
    }
  }

  static async sendHeartbeatIfEnabled(
    context: common.UIAbilityContext,
    deviceType: string,
    deviceName: string,
    appVersion: string,
    versionCode: number,
    osVersion: string
  ): Promise<void> {
    try {
      if (!(await OpenCoreApi.isTelemetryEnabled(context))) {
        return;
      }
      const store = await preferences.getPreferences(context, PREF_STORE);
      const lastAt = Number(await store.get('last_heartbeat_at', 0));
      if (Number.isFinite(lastAt) && lastAt > 0 && (Date.now() - lastAt) < 6 * 60 * 60 * 1000) {
        return;
      }
      const cid = await OpenCoreApi.getOrCreateClientId(context);
      const payload: HeartbeatPayload = {
        client_id: cid,
        device_type: deviceType,
        device_name: deviceName,
        app_version: `open-core-${appVersion}`,
        version_code: versionCode,
        os_version: osVersion,
        locale: 'zh-Hans'
      };
      await OpenCoreApi.request<Record<string, Object>>(
        '/api/v1/telemetry/heartbeat',
        http.RequestMethod.POST,
        payload
      );
      await store.put('last_heartbeat_at', Date.now());
      await store.flush();
    } catch (_) {
      // non-fatal silent telemetry
    }
  }

  static async probeGitHubLatestTag(repo: string, tagPrefix: string = ''): Promise<string> {
    const clean = repo.trim().replace(/^https?:\/\/github\.com\//i, '').replace(/\/+$/, '');
    if (!clean.includes('/')) {
      return '';
    }
    const client = http.createHttp();
    try {
      const resp = await client.request(`https://github.com/${clean}/releases.atom`, {
        method: http.RequestMethod.GET,
        header: {
          'Accept': 'application/atom+xml, application/xml, text/xml',
          'User-Agent': 'QmartOpenCore/0.1'
        },
        connectTimeout: 8000,
        readTimeout: 8000,
        expectDataType: http.HttpDataType.STRING
      });
      if (resp.responseCode !== 200) {
        return '';
      }
      const xml = String(resp.result ?? '');
      const re = /\/releases\/tag\/([^"'<\s]+)/g;
      const prefixLow = tagPrefix.trim().toLowerCase();
      let match: RegExpExecArray | null = re.exec(xml);
      while (match !== null) {
        const tag = decodeURIComponent(match[1]).trim();
        if (tag.length > 0 && (prefixLow.length === 0 || tag.toLowerCase().startsWith(prefixLow))) {
          return tag;
        }
        match = re.exec(xml);
      }
      return '';
    } catch (_) {
      return '';
    } finally {
      client.destroy();
    }
  }

  static async reportUpdateHint(
    context: common.UIAbilityContext,
    slug: string,
    observedTag: string,
    source: string
  ): Promise<void> {
    try {
      const cid = await OpenCoreApi.getOrCreateClientId(context);
      const payload: UpdateHintPayload = {
        observed_tag: observedTag,
        source: source,
        client_id: cid
      };
      await OpenCoreApi.request<Record<string, Object>>(
        `/api/v1/apps/${encodeURIComponent(slug)}/update-hint?edition=open_core&os_family=harmonyos`,
        http.RequestMethod.POST,
        payload
      );
    } catch (_) {
      // non-fatal
    }
  }

  /**
   * Perform 1 lightweight crowdsourced GitHub Release probe per app open using the user's IP.
   */
  static async probeOneReleaseOnLaunch(context: common.UIAbilityContext): Promise<void> {
    if (OpenCoreApi.launchProbeBusy || AppStorage.get<boolean>('ocForeground') === false) {
      return;
    }
    OpenCoreApi.launchProbeBusy = true;
    try {
      const manifest = await OpenCoreApi.getRegionalManifest();
      const candidates: OpenCoreManifestItem[] = [];
      for (let i = 0; i < manifest.length; i++) {
        const repo = (manifest[i].github_repo ?? '').trim();
        if (repo.length > 0 && repo.includes('/')) {
          candidates.push(manifest[i]);
        }
      }
      if (candidates.length === 0) {
        return;
      }
      const store = await preferences.getPreferences(context, PREF_STORE);
      const rawCursor = Number(await store.get('launch_probe_cursor', 0));
      const idx = Number.isFinite(rawCursor) && rawCursor >= 0
        ? (Math.floor(rawCursor) % candidates.length)
        : 0;
      const target = candidates[idx];
      await store.put('launch_probe_cursor', (idx + 1) % candidates.length);
      await store.flush();

      const tag = await OpenCoreApi.probeGitHubLatestTag(
        target.github_repo ?? '',
        target.release_tag_prefix ?? ''
      );
      if (tag.length === 0) {
        return;
      }
      const known = (target.latest_version ?? '').trim().replace(/^[vV]/, '');
      const obs = tag.trim().replace(/^[vV]/, '');
      if (known.length > 0 && obs === known) {
        return;
      }
      await OpenCoreApi.reportUpdateHint(context, target.slug, tag, 'open_core_launch');
    } catch (_) {
      // non-fatal
    } finally {
      OpenCoreApi.launchProbeBusy = false;
    }
  }
}

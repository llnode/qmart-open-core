"use client";

/**
 * Qmart Open Core — WebPush (RFC 8291 VAPID) & MeoW opt-in notification helpers.
 *
 * Privacy-by-design invariants:
 * - Passive page loads NEVER mint or persist a `qmart_webpush_client_id` in localStorage.
 *   `getExistingPushClientId()` only reads an already-established ID; `getOrCreatePushClientId()`
 *   is invoked strictly when the user explicitly opts into push alerts or watches an app.
 * - Qmart Open Core never scans locally installed packages. Users opt into per-app alerts via
 *   `watchAppUpdates()` -> `POST /api/v1/push/watch`.
 */
import { apiFetch, safeGetItem, safeRemoveItem, safeSetItem, watchPushApp } from "./api";

const CLIENT_ID_KEY = "qmart_webpush_client_id";
const WATCHED_SLUGS_KEY = "qmart_watched_app_slugs";
export const WATCHLIST_CHANGED_EVENT = "qmart:watchlist-changed";

export interface PushStatusData {
  configured: boolean;
  client_id: string;
  channel: string;
  enabled: boolean;
  endpoint_host: string;
  meow_nickname: string;
  meow_verified: boolean;
  watched_count: number;
  last_notified_at?: string | null;
}

export interface MeowChallengeResponse {
  ok: boolean;
  client_id: string;
  nickname: string;
  expires_in_sec: number;
  message: string;
}

const EMPTY_PUSH_STATUS: PushStatusData = {
  configured: false,
  client_id: "",
  channel: "",
  enabled: false,
  endpoint_host: "",
  meow_nickname: "",
  meow_verified: false,
  watched_count: 0,
};

/**
 * Return the persisted WebPush client ID if one already exists, without creating one.
 * Used during passive storefront mounts so visitors are not assigned tracking IDs.
 */
export function getExistingPushClientId(): string | null {
  const cid = safeGetItem(CLIENT_ID_KEY);
  if (cid && cid.length >= 8) return cid;
  return null;
}

/**
 * Lazily mint and persist a random browser client ID only when the user explicitly
 * enables push notifications or watches an app for updates.
 */
export function getOrCreatePushClientId(): string {
  if (typeof window === "undefined") return "web-ssr";
  const existing = getExistingPushClientId();
  if (existing) return existing;
  const cid = `web-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 12)}`;
  safeSetItem(CLIENT_ID_KEY, cid);
  return cid;
}

/** @deprecated Prefer getExistingPushClientId() or getOrCreatePushClientId(). */
export function getPushClientId(): string {
  return getOrCreatePushClientId();
}

export function getLocalWatchedSlugs(): Set<string> {
  const raw = safeGetItem(WATCHED_SLUGS_KEY);
  if (!raw) return new Set();
  try {
    const parsed = JSON.parse(raw);
    if (Array.isArray(parsed)) {
      return new Set(parsed.filter((s): s is string => typeof s === "string" && s.trim().length > 0));
    }
  } catch {
    // ignore corrupted local cache
  }
  return new Set();
}

function notifyWatchlistChanged(): void {
  if (typeof window === "undefined") return;
  try {
    window.dispatchEvent(new CustomEvent(WATCHLIST_CHANGED_EVENT));
  } catch {
    // ignore event dispatch errors
  }
}

function saveLocalWatchedSlugs(slugs: Set<string>): void {
  try {
    safeSetItem(WATCHED_SLUGS_KEY, JSON.stringify(Array.from(slugs)));
  } catch {
    // ignore storage errors
  }
  notifyWatchlistChanged();
}

export function clearLocalWatchedSlugs(): void {
  safeRemoveItem(WATCHED_SLUGS_KEY);
  notifyWatchlistChanged();
}

export function isAppWatchedLocally(slug: string): boolean {
  if (!slug) return false;
  return getLocalWatchedSlugs().has(slug);
}

function urlBase64ToUint8Array(base64String: string): Uint8Array {
  const padding = "=".repeat((4 - (base64String.length % 4)) % 4);
  const base64 = (base64String + padding).replace(/-/g, "+").replace(/_/g, "/");
  const rawData = window.atob(base64);
  const outputArray = new Uint8Array(rawData.length);
  for (let i = 0; i < rawData.length; ++i) {
    outputArray[i] = rawData.charCodeAt(i);
  }
  return outputArray;
}

export function isWebPushSupported(): boolean {
  return (
    typeof window !== "undefined" &&
    "serviceWorker" in navigator &&
    "PushManager" in window &&
    "Notification" in window
  );
}

export async function getWebPushActive(): Promise<boolean> {
  if (!isWebPushSupported()) return false;
  try {
    const reg = await navigator.serviceWorker.getRegistration("/sw.js");
    if (!reg) return false;
    const sub = await reg.pushManager.getSubscription();
    return Boolean(sub);
  } catch {
    return false;
  }
}

/**
 * Query server push status ONLY if this browser already has a persisted push client ID
 * (or when `createIfMissing` is explicitly true, e.g. inside an explicit user action).
 */
export async function fetchPushStatus(createIfMissing = false): Promise<PushStatusData> {
  const clientId = createIfMissing ? getOrCreatePushClientId() : getExistingPushClientId();
  if (!clientId) {
    return { ...EMPTY_PUSH_STATUS };
  }
  return apiFetch<PushStatusData>(`/api/v1/push/status?client_id=${encodeURIComponent(clientId)}`);
}

/**
 * Explicitly watch or unwatch a catalog app for release notifications via `POST /api/v1/push/watch`.
 */
export async function toggleAppUpdateWatch(
  slug: string,
  action: "watch" | "unwatch",
  versionName = "",
  versionCode = 0,
  osFamily?: "harmonyos" | "openharmony"
): Promise<PushStatusData> {
  const clientId = getOrCreatePushClientId();
  const status = await watchPushApp(
    {
      client_id: clientId,
      slug_or_bundle: slug,
      action,
      version_name: versionName,
      version_code: versionCode,
    },
    osFamily
  );
  const local = getLocalWatchedSlugs();
  if (action === "watch") local.add(slug);
  else local.delete(slug);
  saveLocalWatchedSlugs(local);
  return status;
}

export async function requestMeowChallenge(nickname: string): Promise<MeowChallengeResponse> {
  const clientId = getOrCreatePushClientId();
  return apiFetch<MeowChallengeResponse>("/api/v1/push/meow/challenge", {
    method: "POST",
    body: JSON.stringify({
      client_id: clientId,
      nickname: nickname.trim(),
      device_name: typeof navigator !== "undefined" ? navigator.userAgent.slice(0, 80) : "Web",
    }),
  });
}

export async function confirmMeowChallenge(code: string, enabled = true): Promise<PushStatusData> {
  const clientId = getOrCreatePushClientId();
  return apiFetch<PushStatusData>("/api/v1/push/meow/confirm", {
    method: "POST",
    body: JSON.stringify({
      client_id: clientId,
      code: code.trim(),
      enabled,
      device_name: typeof navigator !== "undefined" ? navigator.userAgent.slice(0, 80) : "Web",
    }),
  });
}

export async function setMeowEnabled(enabled: boolean): Promise<PushStatusData> {
  const clientId = getOrCreatePushClientId();
  return apiFetch<PushStatusData>("/api/v1/push/subscribe", {
    method: "POST",
    body: JSON.stringify({
      client_id: clientId,
      channel: "meow",
      device_name: typeof navigator !== "undefined" ? navigator.userAgent.slice(0, 80) : "Web",
      enabled,
    }),
  });
}

export async function sendTestPush(): Promise<{ ok: boolean; channel?: string; meow_nickname?: string }> {
  const clientId = getExistingPushClientId();
  if (!clientId) {
    throw new Error("未找到有效的推送订阅，请先绑定推送通道");
  }
  return apiFetch<{ ok: boolean; channel?: string; meow_nickname?: string }>("/api/v1/push/test", {
    method: "POST",
    body: JSON.stringify({ client_id: clientId }),
  });
}

export async function subscribeWebPush(): Promise<{ ok: boolean; message: string; status?: PushStatusData }> {
  if (!isWebPushSupported()) {
    return { ok: false, message: "当前浏览器不支持 WebPush（需使用 HTTPS）" };
  }
  const permission = await Notification.requestPermission();
  if (permission !== "granted") {
    return { ok: false, message: "通知权限未授权" };
  }
  const reg = await navigator.serviceWorker.register("/sw.js");
  await navigator.serviceWorker.ready;
  const vapid = await apiFetch<{ public_key?: string }>("/api/v1/push/vapid-public-key");
  const publicKey = typeof vapid?.public_key === "string" ? vapid.public_key.trim() : "";
  if (!publicKey) {
    return { ok: false, message: "服务端未配置有效的 WebPush VAPID 公钥，请稍后重试或改用 MeoW 推送" };
  }
  let sub = await reg.pushManager.getSubscription();
  if (!sub) {
    sub = await reg.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: urlBase64ToUint8Array(publicKey) as BufferSource,
    });
  }
  const json = sub.toJSON();
  const keys = json.keys || {};
  const clientId = getOrCreatePushClientId();
  const status = await apiFetch<PushStatusData>("/api/v1/push/subscribe", {
    method: "POST",
    body: JSON.stringify({
      client_id: clientId,
      channel: "webpush",
      endpoint: sub.endpoint,
      p256dh: keys.p256dh || "",
      auth: keys.auth || "",
      device_name: navigator.userAgent.slice(0, 80),
      enabled: true,
    }),
  });
  return { ok: true, message: "已开启 WebPush 更新推送提醒", status };
}

export async function unsubscribeWebPush(): Promise<PushStatusData> {
  if (isWebPushSupported()) {
    try {
      const reg = await navigator.serviceWorker.getRegistration("/sw.js");
      if (reg) {
        const sub = await reg.pushManager.getSubscription();
        if (sub) await sub.unsubscribe();
      }
    } catch {
      // ignore SW error
    }
  }
  // Immediately clear the local watched-app cache so detail pages reflect the unsubscribed state
  clearLocalWatchedSlugs();
  const clientId = getExistingPushClientId();
  if (!clientId) {
    return { ...EMPTY_PUSH_STATUS };
  }
  return apiFetch<PushStatusData>("/api/v1/push/unsubscribe", {
    method: "POST",
    body: JSON.stringify({ client_id: clientId }),
  }).catch(() => ({
    ...EMPTY_PUSH_STATUS,
    client_id: clientId,
  }));
}

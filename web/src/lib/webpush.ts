"use client";

import { apiFetch } from "./api";

const CLIENT_ID_KEY = "qmart_webpush_client_id";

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

export function getPushClientId(): string {
  if (typeof window === "undefined") return "web-ssr";
  let cid = window.localStorage.getItem(CLIENT_ID_KEY);
  if (!cid || cid.length < 8) {
    cid = `web-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 12)}`;
    window.localStorage.setItem(CLIENT_ID_KEY, cid);
  }
  return cid;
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

export async function fetchPushStatus(): Promise<PushStatusData> {
  const clientId = getPushClientId();
  return apiFetch<PushStatusData>(`/api/v1/push/status?client_id=${encodeURIComponent(clientId)}`);
}

export async function requestMeowChallenge(nickname: string): Promise<MeowChallengeResponse> {
  const clientId = getPushClientId();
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
  const clientId = getPushClientId();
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
  const clientId = getPushClientId();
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
  const clientId = getPushClientId();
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
  const vapid = await apiFetch<{ public_key: string }>("/api/v1/push/vapid-public-key");
  let sub = await reg.pushManager.getSubscription();
  if (!sub) {
    sub = await reg.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: urlBase64ToUint8Array(vapid.public_key) as BufferSource,
    });
  }
  const json = sub.toJSON();
  const keys = json.keys || {};
  const clientId = getPushClientId();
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
  const clientId = getPushClientId();
  return apiFetch<PushStatusData>("/api/v1/push/unsubscribe", {
    method: "POST",
    body: JSON.stringify({ client_id: clientId }),
  }).catch(() => ({
    configured: false,
    client_id: clientId,
    channel: "",
    enabled: false,
    endpoint_host: "",
    meow_nickname: "",
    meow_verified: false,
    watched_count: 0,
  }));
}

/**
 * Qmart Open Core — WebPush Service Worker (RFC 8291 VAPID).
 *
 * Security & Compliance Model:
 * - Strictly validates incoming push JSON payloads (plain non-null objects, string fields only).
 * - Resolves notification click URLs against `self.location.origin` and rejects cross-origin
 *   or non-HTTP(S) schemes (e.g. `javascript:`, `data:`, external phishing hosts) by falling back to `/`.
 * - Matches open browser tabs by exact `origin + pathname + search` instead of substring matching.
 * - Uses the verified `/qmart-logo.png` brand asset for notification icon and badge.
 */

const DEFAULT_ICON = "/qmart-logo.png";

/**
 * Resolve a notification target path into a safe same-origin URL string.
 * Any malformed, cross-origin, or non-HTTP(S) URL falls back to `"/"`.
 */
function resolveSafeSameOriginUrl(rawUrl) {
  if (typeof rawUrl !== "string") return "/";
  const trimmed = rawUrl.trim();
  if (!trimmed || /[\u0000-\u001f\u007f\\]/.test(trimmed)) return "/";
  try {
    const resolved = new URL(trimmed, self.location.origin);
    if (resolved.protocol !== "http:" && resolved.protocol !== "https:") {
      return "/";
    }
    if (resolved.origin !== self.location.origin || resolved.pathname.startsWith("//")) {
      return "/";
    }
    return `${resolved.pathname}${resolved.search}${resolved.hash}` || "/";
  } catch {
    return "/";
  }
}

/**
 * Resolve an icon/badge URL, allowing only safe HTTP(S) or same-origin relative paths.
 * Rejects control characters, backslashes (`/\evil.com`), and WHATWG origin-escape paths.
 */
function resolveSafeIconUrl(rawIcon) {
  if (typeof rawIcon !== "string") return DEFAULT_ICON;
  const trimmed = rawIcon.trim();
  if (!trimmed || /[\u0000-\u001f\u007f\\]/.test(trimmed)) return DEFAULT_ICON;
  if (trimmed.startsWith("/") && !trimmed.startsWith("//")) {
    try {
      const resolved = new URL(trimmed, "https://local.invalid");
      if (resolved.origin !== "https://local.invalid" || resolved.pathname.startsWith("//")) {
        return DEFAULT_ICON;
      }
      return `${resolved.pathname}${resolved.search}${resolved.hash}`;
    } catch {
      return DEFAULT_ICON;
    }
  }
  try {
    const parsed = new URL(trimmed);
    if (parsed.protocol === "https:" || parsed.protocol === "http:") {
      return parsed.toString();
    }
  } catch {
    return DEFAULT_ICON;
  }
  return DEFAULT_ICON;
}

self.addEventListener("install", () => {
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(self.clients.claim());
});

self.addEventListener("push", (event) => {
  const payload = {
    title: "Qmart Open Core 应用更新提醒",
    body: "您关注的开源应用已发布新版本",
    url: "/",
    icon: DEFAULT_ICON,
    bundle_name: "",
  };

  if (event.data) {
    try {
      const parsed = event.data.json();
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
        if (typeof parsed.title === "string" && parsed.title.trim()) {
          payload.title = parsed.title.trim();
        }
        if (typeof parsed.body === "string" && parsed.body.trim()) {
          payload.body = parsed.body.trim();
        }
        if (typeof parsed.url === "string") {
          payload.url = resolveSafeSameOriginUrl(parsed.url);
        }
        if (typeof parsed.icon === "string") {
          payload.icon = resolveSafeIconUrl(parsed.icon);
        }
        if (typeof parsed.bundle_name === "string" && parsed.bundle_name.trim()) {
          payload.bundle_name = parsed.bundle_name.trim().slice(0, 128);
        }
      }
    } catch {
      try {
        const text = event.data.text();
        if (typeof text === "string" && text.trim()) {
          payload.body = text.trim();
        }
      } catch {
        // Keep default notification body on unreadable push payload
      }
    }
  }

  const safeUrl = resolveSafeSameOriginUrl(payload.url);
  const safeIcon = resolveSafeIconUrl(payload.icon);

  event.waitUntil(
    self.registration.showNotification(payload.title, {
      body: payload.body,
      icon: safeIcon,
      badge: safeIcon,
      data: { url: safeUrl },
      tag: payload.bundle_name ? `qmart-upd-${payload.bundle_name}` : "qmart-push",
      renotify: true,
    })
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const rawUrl = event.notification.data && typeof event.notification.data.url === "string"
    ? event.notification.data.url
    : "/";
  const targetPath = resolveSafeSameOriginUrl(rawUrl);
  const targetUrl = new URL(targetPath, self.location.origin);

  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((windowClients) => {
      for (const client of windowClients) {
        try {
          const clientUrl = new URL(client.url);
          if (
            clientUrl.origin === targetUrl.origin &&
            `${clientUrl.pathname}${clientUrl.search}` === `${targetUrl.pathname}${targetUrl.search}` &&
            "focus" in client
          ) {
            return client.focus();
          }
        } catch {
          // Ignore malformed client URLs
        }
      }
      if (self.clients.openWindow) {
        return self.clients.openWindow(targetUrl.toString());
      }
      return undefined;
    })
  );
});

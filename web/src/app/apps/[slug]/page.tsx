"use client";

/**
 * Qmart Open Core — Application Detail Page (`/apps/[slug]`).
 *
 * Open Core Compliance & Architecture:
 * - Commercial HarmonyOS channel (`os_family=harmonyos`, default): displays regionally
 *   matched official Huawei AppGallery / Huawei AppTest CTAs as primary actions and never
 *   calls `POST /api/v1/apps/{slug}/download` or exposes unsigned binary URLs. Version
 *   history rows link strictly to public GitHub Release tag pages.
 * - OpenHarmony / Eclipse Oniro channel (`os_family=openharmony`): reloads detail with
 *   `os_family=openharmony` and allows downloading ONLY verified natively signed releases
 *   (`release.is_signed === true`).
 * - Crowdsourced release freshness probe checks `latest_release_tag`, `latest_release_version`,
 *   `latest_version`, and `releases` so Open Core detail pages with stripped unsigned binaries
 *   never spam `POST /update-hint`.
 * - Provides an explicit opt-in "Watch Updates / 关注更新" toggle wired to `POST /api/v1/push/watch`
 *   instead of scanning locally installed packages.
 */
import React, { Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import {
  apiFetch,
  AppDetail,
  AppRelatedData,
  AppReleaseItem,
  AppsHomeData,
  DeviceType,
  formatBytes,
  mediaUrl,
  safeGitHubRepoUrl,
  safeOfficialStoreUrl,
} from "@/lib/api";
import {
  isAppWatchedLocally,
  toggleAppUpdateWatch,
  WATCHLIST_CHANGED_EVENT,
} from "@/lib/webpush";
import { AxIcon, formatMinApi } from "@/components/UiControls";
import StoreShell from "@/components/StoreShell";
import AppClaimPanel from "@/components/AppClaimPanel";
import AppReviewsPanel from "@/components/AppReviewsPanel";
import PagedAppShelf from "@/components/PagedAppShelf";
import { useI18n } from "@/lib/i18n";

type OsChannel = "harmonyos" | "openharmony";

const MAX_DESC_CHARS = 1800;

const DEVICE_LABELS: Record<DeviceType, string> = {
  phone: "手机",
  tablet: "平板",
  pc_2in1: "PC / 2in1",
};

function cleanAndTruncateDescription(raw: string, maxChars = MAX_DESC_CHARS): { text: string; truncated: boolean } {
  const lines = raw.replace(/\r\n/g, "\n").split("\n");
  const filtered: string[] = [];
  for (const ln of lines) {
    const t = ln.trim();
    if (
      t.startsWith("> 开源鸿蒙原生应用") ||
      t.startsWith("开源鸿蒙原生应用 · 仓库") ||
      t.startsWith("> 包名：") ||
      t.startsWith("包名：")
    ) {
      continue;
    }
    filtered.push(ln);
  }
  const cleaned = filtered
    .join("\n")
    .replace(/!\[[^\]]*\]\([^)]*\)/g, "")
    .replace(/\[([^\]]+)\]\((https?:\/\/[^)]+)\)/g, "$1")
    .replace(/^#{1,6}\s+/gm, "")
    .replace(/\*\*(.*?)\*\*/g, "$1")
    .replace(/\n{3,}/g, "\n\n")
    .trim();

  if (cleaned.length <= maxChars) {
    return { text: cleaned, truncated: false };
  }
  return {
    text: `${cleaned.slice(0, maxChars).trimEnd()}…`,
    truncated: true,
  };
}

function safeHex6(color?: string | null, fallback = "#0A59F7"): string {
  const raw = (color || "").trim();
  if (/^#[0-9a-fA-F]{6}$/.test(raw)) return raw;
  if (/^#[0-9a-fA-F]{3}$/.test(raw)) {
    return `#${raw[1]}${raw[1]}${raw[2]}${raw[2]}${raw[3]}${raw[3]}`;
  }
  return fallback;
}

async function probeGitHubLatestTagFromBrowser(githubRepo: string): Promise<string> {
  const clean = (githubRepo || "")
    .trim()
    .replace(/^https?:\/\/github\.com\//i, "")
    .replace(/\.git$/i, "")
    .replace(/^\/+|\/+$/g, "");
  if (!/^[A-Za-z0-9._-]+\/[A-Za-z0-9._-]+$/.test(clean) || clean.includes("..")) return "";
  try {
    const ctrl = new AbortController();
    const timer = window.setTimeout(() => ctrl.abort(), 5000);
    try {
      const resp = await fetch(`https://api.github.com/repos/${clean}/releases/latest`, {
        headers: { Accept: "application/vnd.github+json" },
        signal: ctrl.signal,
      });
      if (!resp.ok) return "";
      const data = (await resp.json()) as { tag_name?: string };
      return typeof data?.tag_name === "string" ? data.tag_name.trim() : "";
    } finally {
      window.clearTimeout(timer);
    }
  } catch {
    return "";
  }
}

function formatDateTime(iso?: string | null): string {
  if (!iso) return "-";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

function parseOsChannel(raw?: string | null): OsChannel {
  const norm = (raw || "").trim().toLowerCase();
  return norm === "openharmony" || norm === "oniro" ? "openharmony" : "harmonyos";
}

function AppDetailInner() {
  const params = useParams<{ slug: string }>();
  const searchParams = useSearchParams();
  const slug = params?.slug || "";
  const urlOsFamily = searchParams.get("os_family");
  const { locale, t, tCategory } = useI18n();
  const isZh = locale.startsWith("zh");

  const [app, setApp] = useState<AppDetail | null>(null);
  const [related, setRelated] = useState<AppRelatedData | null>(null);
  const [categories, setCategories] = useState<AppsHomeData["categories"]>([]);
  const [osChannel, setOsChannel] = useState<OsChannel>(() => parseOsChannel(urlOsFamily));
  const [loading, setLoading] = useState(true);
  const [errorText, setErrorText] = useState<string | null>(null);
  const [deviceTab, setDeviceTab] = useState<DeviceType>("phone");
  const [lightboxIndex, setLightboxIndex] = useState<number | null>(null);
  const [swipeDragX, setSwipeDragX] = useState(0);
  const [isSwiping, setIsSwiping] = useState(false);
  const swipeStartRef = useRef<{ x: number; y: number; pointerId: number } | null>(null);
  const claimScrollTimerRef = useRef<number | null>(null);
  const loadAbortRef = useRef<AbortController | null>(null);
  const [claimOpen, setClaimOpen] = useState(false);
  const [showAllReleases, setShowAllReleases] = useState(false);
  const [checkingUpdate, setCheckingUpdate] = useState(false);
  const [updateMsg, setUpdateMsg] = useState<string | null>(null);
  const [watching, setWatching] = useState(false);
  const [watchBusy, setWatchBusy] = useState(false);
  const [downloadingSigned, setDownloadingSigned] = useState(false);

  useEffect(() => {
    setOsChannel(parseOsChannel(urlOsFamily));
  }, [urlOsFamily]);

  const handleSelectOsChannel = useCallback(
    (next: OsChannel) => {
      if (next === osChannel) return;
      setOsChannel(next);
      setUpdateMsg(null);
      if (typeof window !== "undefined") {
        const url = new URL(window.location.href);
        if (next === "openharmony") {
          url.searchParams.set("os_family", "openharmony");
        } else {
          url.searchParams.delete("os_family");
        }
        window.history.replaceState({}, "", `${url.pathname}${url.search}${url.hash}`);
      }
    },
    [osChannel]
  );

  const loadDetail = useCallback(async (targetChannel: OsChannel = osChannel) => {
    if (!slug) return;
    loadAbortRef.current?.abort();
    const controller = new AbortController();
    loadAbortRef.current = controller;
    setLoading(true);
    setErrorText(null);
    const detailParams = new URLSearchParams();
    if (targetChannel === "openharmony") detailParams.set("os_family", "openharmony");
    detailParams.set("lang", locale);
    const detailQs = `?${detailParams.toString()}`;
    try {
      const [detail, relRes, homeRes] = await Promise.all([
        apiFetch<AppDetail>(`/api/v1/apps/${encodeURIComponent(slug)}${detailQs}`, { signal: controller.signal }),
        apiFetch<AppRelatedData>(`/api/v1/apps/${encodeURIComponent(slug)}/related${detailQs}`, { signal: controller.signal }).catch(() => null),
        apiFetch<AppsHomeData>(`/api/v1/store/apps-home?device=all&lang=${encodeURIComponent(locale)}`, { signal: controller.signal }).catch(() => null),
      ]);
      if (controller.signal.aborted) return;
      setApp(detail);
      setRelated(relRes);
      if (homeRes) setCategories(homeRes.categories);
      const preferred =
        (["phone", "tablet", "pc_2in1"] as DeviceType[]).find(
          (d) => (detail.screenshots[d] || []).length > 0
        ) || "phone";
      setDeviceTab(preferred);
    } catch (err) {
      if (controller.signal.aborted) return;
      setApp(null);
      setRelated(null);
      setErrorText(err instanceof Error ? err.message : "未找到该应用");
    } finally {
      if (!controller.signal.aborted) {
        setLoading(false);
      }
    }
  }, [slug, osChannel, locale]);

  useEffect(() => {
    loadDetail(osChannel);
    return () => {
      loadAbortRef.current?.abort();
    };
  }, [loadDetail, osChannel]);

  useEffect(() => {
    const syncWatchState = () => setWatching(isAppWatchedLocally(slug));
    syncWatchState();
    window.addEventListener(WATCHLIST_CHANGED_EVENT, syncWatchState);
    window.addEventListener("storage", syncWatchState);
    return () => {
      window.removeEventListener(WATCHLIST_CHANGED_EVENT, syncWatchState);
      window.removeEventListener("storage", syncWatchState);
    };
  }, [slug]);

  useEffect(() => {
    return () => {
      if (claimScrollTimerRef.current !== null) {
        window.clearTimeout(claimScrollTimerRef.current);
      }
    };
  }, []);

  const currentShots = useMemo(() => (app ? app.screenshots[deviceTab] || [] : []), [app, deviceTab]);
  const currentVideos = useMemo(
    () => (app ? [...(app.videos[deviceTab] || []), ...(app.videos.universal || [])] : []),
    [app, deviceTab]
  );

  useEffect(() => {
    if (lightboxIndex === null || currentShots.length === 0) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setLightboxIndex(null);
      if (e.key === "ArrowRight") {
        setLightboxIndex((i) => (i === null ? null : (i + 1) % currentShots.length));
      }
      if (e.key === "ArrowLeft") {
        setLightboxIndex((i) => (i === null ? null : (i - 1 + currentShots.length) % currentShots.length));
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [lightboxIndex, currentShots.length]);

  const descResult = useMemo(
    () => cleanAndTruncateDescription(app?.description || "", MAX_DESC_CHARS),
    [app?.description]
  );

  const openClaimWorkflow = () => {
    setClaimOpen(true);
    if (claimScrollTimerRef.current !== null) {
      window.clearTimeout(claimScrollTimerRef.current);
    }
    claimScrollTimerRef.current = window.setTimeout(() => {
      document.getElementById("claim-section")?.scrollIntoView({ behavior: "smooth", block: "start" });
      claimScrollTimerRef.current = null;
    }, 60);
  };

  const signedReleases = useMemo(
    () => (app ? app.releases.filter((r) => Boolean(r.is_signed)) : []),
    [app]
  );
  const latestSignedRelease = signedReleases[0] || null;
  const latestRelease = app?.releases[0] || null;
  const latestSha = app?.releases.find((r) => r.sha256)?.sha256 || null;
  const visibleReleases = app ? (showAllReleases ? app.releases : app.releases.slice(0, 5)) : [];
  const heroCoverUrl = mediaUrl(app?.hero_cover_url || app?.featured_cover_url || null);
  const hasFeaturedHero = Boolean(heroCoverUrl);
  const heroTint = safeHex6(app?.theme_color, "#0A59F7");
  const safeAppGalleryUrl = safeOfficialStoreUrl(app?.appgallery_url, "appgallery");
  const safeAppTestUrl = safeOfficialStoreUrl(app?.apptest_url, "apptest");
  const safeRepoUrl = safeGitHubRepoUrl(app?.github_repo);
  const safeReadmeUrl = safeGitHubRepoUrl(app?.github_repo, "readme");
  const safeIconUrl = mediaUrl(app?.icon_url);
  const displayLatestVersion =
    latestRelease?.version_name ||
    app?.latest_release_version ||
    app?.latest_version ||
    (app?.latest_release_tag ? app.latest_release_tag.replace(/^[vV]/, "") : "");
  const officialChannelsLabel =
    osChannel === "openharmony" && latestSignedRelease
      ? isZh
        ? "OpenHarmony / Oniro 原生签名包"
        : "OpenHarmony / Oniro Signed Build"
      : safeAppGalleryUrl && safeAppTestUrl
        ? "AppGallery · AppTest"
        : safeAppGalleryUrl
          ? "Huawei AppGallery"
          : safeAppTestUrl
            ? "Huawei AppTest"
            : safeRepoUrl
              ? isZh
                ? "GitHub 开源项目"
                : "GitHub Open Source"
              : "-";

  const hasKnownReleaseTag = (target: AppDetail, observedTag: string): boolean => {
    const clean = observedTag.trim().toLowerCase();
    const cleanNoV = clean.replace(/^v/, "");
    if (!clean) return false;
    for (const r of target.releases) {
      const tTag = (r.tag_name || "").trim().toLowerCase();
      const tVer = (r.version_name || "").trim().toLowerCase();
      if (tTag === clean || tTag.replace(/^v/, "") === cleanNoV || tVer === cleanNoV) {
        return true;
      }
    }
    const candidates = [
      target.latest_release_tag,
      target.latest_release_version,
      target.latest_version,
    ];
    for (const raw of candidates) {
      const norm = (raw || "").trim().toLowerCase();
      if (!norm) continue;
      if (norm === clean || norm.replace(/^v/, "") === cleanNoV) {
        return true;
      }
    }
    return false;
  };

  const handleToggleWatch = async () => {
    if (!app || watchBusy) return;
    const nextAction = watching ? "unwatch" : "watch";
    setWatchBusy(true);
    setUpdateMsg(null);
    try {
      const status = await toggleAppUpdateWatch(
        app.slug,
        nextAction,
        displayLatestVersion || "",
        latestRelease?.version_code || 0,
        osChannel
      );
      setWatching(nextAction === "watch");
      if (nextAction === "unwatch") {
        setUpdateMsg(
          isZh ? "已取消关注此应用的更新提醒" : "Stopped watching updates for this app"
        );
      } else if (status.channel !== "webpush" && status.channel !== "meow") {
        setUpdateMsg(
          isZh
            ? "已加入更新关注列表，但尚未绑定推送通道：请点击顶部「更新推送」绑定 WebPush 或 MeoW 以接收新版本提醒"
            : "Added to your watchlist, but no push channel is bound yet — open Push Settings in the top bar to link WebPush or MeoW for release notifications."
        );
      } else if (!status.enabled) {
        setUpdateMsg(
          isZh
            ? "已加入更新关注列表（当前推送通道已暂停，可在顶部「更新推送」中恢复接收）"
            : "Added to your watchlist (push alerts are currently paused — resume in Push Settings)."
        );
      } else {
        const channelLabel = status.channel === "meow" ? "MeoW" : "WebPush";
        setUpdateMsg(
          isZh
            ? `已关注此应用的版本更新提醒（将通过 ${channelLabel} 推送新版本）`
            : `Watching release updates via ${channelLabel}.`
        );
      }
    } catch (err) {
      setUpdateMsg(err instanceof Error ? err.message : isZh ? "更新关注状态失败" : "Failed to update watch state");
    } finally {
      setWatchBusy(false);
    }
  };

  const handleDownloadOpenHarmonySigned = async (rel?: AppReleaseItem) => {
    if (!app || osChannel !== "openharmony" || downloadingSigned) return;
    if (rel && !rel.is_signed) return;
    setDownloadingSigned(true);
    setUpdateMsg(null);
    // Pre-open blank tab synchronously inside the click gesture so Safari/iOS does not block
    // the download after awaiting the server POST; sever `opener` immediately for safety.
    let popup: Window | null = null;
    try {
      popup = window.open("", "_blank");
      if (popup) popup.opener = null;
    } catch {
      popup = null;
    }
    const closePopup = () => {
      try {
        if (popup && !popup.closed) popup.close();
      } catch {
        // ignore close errors
      }
    };
    try {
      const chosen = await apiFetch<AppReleaseItem>(
        `/api/v1/apps/${encodeURIComponent(app.slug)}/download?os_family=openharmony`,
        { method: "POST" }
      );
      if (!chosen.is_signed) {
        closePopup();
        setUpdateMsg(isZh ? "仅允许下载已验证原生签名的 OpenHarmony / Oniro 软件包。" : "Only verified signed OpenHarmony / Oniro builds may be downloaded.");
        return;
      }
      const targetUrl = mediaUrl(rel?.is_signed ? rel.asset_url : chosen.asset_url);
      if (!targetUrl) {
        closePopup();
        setUpdateMsg(isZh ? "未找到有效的签名包下载地址。" : "No valid signed package URL found.");
        return;
      }
      if (popup && !popup.closed) {
        popup.location.replace(targetUrl);
      } else {
        window.location.assign(targetUrl);
      }
    } catch (err) {
      closePopup();
      setUpdateMsg(err instanceof Error ? err.message : isZh ? "获取原生签名包失败" : "Signed package download failed");
    } finally {
      setDownloadingSigned(false);
    }
  };

  const handleCheckUpdateNow = async () => {
    if (!app || checkingUpdate) return;
    setCheckingUpdate(true);
    setUpdateMsg(null);
    const osQs = osChannel === "openharmony" ? "?os_family=openharmony" : "";
    const osAmp = osChannel === "openharmony" ? "&os_family=openharmony" : "";
    type UpdateCheckResult = {
      checked?: boolean;
      updated: boolean;
      reason?: string;
      latest_version: string;
      notified_count?: number;
      app: AppDetail;
    };
    const COOLDOWN_REASONS = new Set([
      "recently_checked",
      "hint_recently_checked",
      "hint_rate_limited",
    ]);
    const isCooldownOrUnchecked = (r: UpdateCheckResult) =>
      r.checked === false || Boolean(r.reason && COOLDOWN_REASONS.has(r.reason));
    const formatCooldownNotice = (r: UpdateCheckResult) => {
      if (r.reason && COOLDOWN_REASONS.has(r.reason)) {
        return isZh
          ? "检查过于频繁，冷却中，请稍后再试"
          : "Update check is in cooldown (rate-limited). Please try again shortly.";
      }
      return isZh
        ? "暂时无法完成上游版本检查，请稍后再试"
        : "Unable to complete upstream update check right now. Please try again later.";
    };
    try {
      const canBrowserProbe = Boolean(app.github_repo && !app.include_prerelease && !app.release_tag_prefix);

      if (canBrowserProbe && app.github_repo) {
        const observedTag = await probeGitHubLatestTagFromBrowser(app.github_repo);
        if (observedTag) {
          if (hasKnownReleaseTag(app, observedTag)) {
            const curVer = displayLatestVersion || observedTag.replace(/^[vV]/, "");
            setUpdateMsg(isZh ? `已是最新版本 (v${curVer})` : `Up to date (v${curVer})`);
            return;
          }
          const hintRes = await apiFetch<UpdateCheckResult>(
            `/api/v1/apps/${encodeURIComponent(app.slug)}/update-hint${osQs}`,
            {
              method: "POST",
              body: JSON.stringify({ observed_tag: observedTag, source: "web_detail" }),
            }
          );
          setApp(hintRes.app);
          if (hintRes.updated) {
            setUpdateMsg(
              isZh
                ? `检测到上游新版本 v${hintRes.latest_version}，已刷新目录信息`
                : `Upstream version v${hintRes.latest_version} synced`
            );
          } else if (isCooldownOrUnchecked(hintRes)) {
            setUpdateMsg(formatCooldownNotice(hintRes));
          } else {
            setUpdateMsg(
              isZh
                ? `已是最新版本${hintRes.latest_version ? ` (v${hintRes.latest_version})` : ""}`
                : `Up to date${hintRes.latest_version ? ` (v${hintRes.latest_version})` : ""}`
            );
          }
          return;
        }
      }

      const res = await apiFetch<UpdateCheckResult>(
        `/api/v1/apps/${encodeURIComponent(app.slug)}/check-update?force=true${osAmp}`,
        { method: "POST" }
      );
      setApp(res.app);
      if (res.updated) {
        setUpdateMsg(
          isZh
            ? `检测到上游新版本 v${res.latest_version}，已刷新目录信息`
            : `Upstream version v${res.latest_version} synced`
        );
      } else if (isCooldownOrUnchecked(res)) {
        setUpdateMsg(formatCooldownNotice(res));
      } else {
        setUpdateMsg(
          isZh
            ? `已是最新版本${res.latest_version ? ` (v${res.latest_version})` : ""}`
            : `Up to date${res.latest_version ? ` (v${res.latest_version})` : ""}`
        );
      }
    } catch (err) {
      setUpdateMsg(err instanceof Error ? err.message : isZh ? "检查更新失败" : "Update check failed");
    } finally {
      setCheckingUpdate(false);
    }
  };

  // Passive crowdsourced browser probe only when catalog tracks releases/version (5-min session throttle)
  useEffect(() => {
    if (!app || !app.github_repo || app.include_prerelease || app.release_tag_prefix) return;
    if (
      app.releases.length === 0 &&
      !app.latest_release_tag &&
      !app.latest_release_version &&
      !app.latest_version
    ) {
      return;
    }
    const throttleKey = `qmart_oc_hint_probe_${app.slug}`;
    try {
      const prev = Number(window.sessionStorage.getItem(throttleKey) || "0");
      if (Date.now() - prev < 5 * 60 * 1000) return;
      window.sessionStorage.setItem(throttleKey, String(Date.now()));
    } catch {
      // ignore storage errors
    }
    let active = true;
    const osQs = osChannel === "openharmony" ? "?os_family=openharmony" : "";
    probeGitHubLatestTagFromBrowser(app.github_repo).then(async (observedTag) => {
      if (!active || !observedTag || hasKnownReleaseTag(app, observedTag)) return;
      try {
        const hintRes = await apiFetch<{ updated: boolean; latest_version: string; app: AppDetail }>(
          `/api/v1/apps/${encodeURIComponent(app.slug)}/update-hint${osQs}`,
          {
            method: "POST",
            body: JSON.stringify({ observed_tag: observedTag, source: "web_passive" }),
          }
        );
        if (active && hintRes.updated) {
          setApp(hintRes.app);
          setUpdateMsg(
            isZh
              ? `检测到上游新版本 v${hintRes.latest_version}，已刷新目录信息`
              : `Upstream version v${hintRes.latest_version} synced`
          );
        }
      } catch {
        // silent passive probe
      }
    });
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [app?.id, osChannel]);

  const renderOsChannelToggle = (onDarkHero = false) => (
    <div
      className="segmented"
      role="group"
      aria-label={isZh ? "目标系统渠道" : "Target OS Channel"}
      style={
        onDarkHero
          ? {
              background: "rgba(10, 15, 28, 0.42)",
              borderColor: "rgba(255, 255, 255, 0.24)",
              backdropFilter: "blur(12px)",
            }
          : undefined
      }
    >
      <button
        type="button"
        className={osChannel === "harmonyos" ? "active" : ""}
        style={
          onDarkHero && osChannel !== "harmonyos"
            ? { color: "rgba(255,255,255,0.82)" }
            : undefined
        }
        onClick={() => handleSelectOsChannel("harmonyos")}
      >
        {isZh ? "HarmonyOS 官方渠道" : "HarmonyOS Official"}
      </button>
      <button
        type="button"
        className={osChannel === "openharmony" ? "active" : ""}
        style={
          onDarkHero && osChannel !== "openharmony"
            ? { color: "rgba(255,255,255,0.82)" }
            : undefined
        }
        onClick={() => handleSelectOsChannel("openharmony")}
      >
        OpenHarmony / Oniro
      </button>
    </div>
  );

  return (
    <StoreShell activeNav="detail" categories={categories}>
      {(loading || !app) && (
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 10,
            flexWrap: "wrap",
            marginBottom: 12,
          }}
        >
          <Link href="/" className="icon-button">
            <AxIcon name="arrowLeft" size={14} />
            {t("backToStore")}
          </Link>
          {renderOsChannelToggle(false)}
        </div>
      )}

      {errorText && <div className="alert alert-error">{errorText}</div>}

      {loading ? (
        <div className="panel">
          <div className="panel-body" style={{ textAlign: "center", padding: 64, color: "var(--muted)" }}>
            {isZh ? "正在加载应用详情..." : "Loading application details..."}
          </div>
        </div>
      ) : !app ? (
        <div className="panel">
          <div
            className="panel-body"
            style={{
              textAlign: "center",
              padding: "48px 24px",
              color: "var(--muted)",
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              gap: 14,
            }}
          >
            <p style={{ margin: 0 }}>
              {osChannel === "harmonyos"
                ? isZh
                  ? "未在当前区域的 HarmonyOS 官方渠道目录找到该应用。若该应用仅提供 OpenHarmony / Oniro 原生签名包，可切换到下方 OpenHarmony / Oniro 渠道查看。"
                  : "This app is not listed in your region's HarmonyOS Official catalog. If it is an OpenHarmony / Oniro-only release, switch channels below."
                : isZh
                  ? "未找到该应用或应用尚未上架。"
                  : "Application not found or not yet published."}
            </p>
            <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap", justifyContent: "center" }}>
              {osChannel === "harmonyos" && (
                <button
                  type="button"
                  className="button button-primary"
                  onClick={() => handleSelectOsChannel("openharmony")}
                >
                  {isZh ? "切换到 OpenHarmony / Oniro 渠道重试" : "Switch to OpenHarmony / Oniro"}
                </button>
              )}
              <Link href="/" className={osChannel === "harmonyos" ? "button" : "button button-primary"}>
                {t("backToStore")}
              </Link>
            </div>
          </div>
        </div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
          {/* 1. Unified App Hero Container (Back/Category bar + Hero Background Artwork + App Identity & CTAs) */}
          <section
            className={`panel detail-hero-card ${hasFeaturedHero ? "detail-featured-hero" : "detail-plain-hero"}`}
            style={
              !hasFeaturedHero
                ? {
                    background: `linear-gradient(180deg, color-mix(in srgb, ${heroTint} 12%, var(--surface)) 0%, var(--surface) 100%)`,
                  }
                : undefined
            }
          >
            {hasFeaturedHero && heroCoverUrl && (
              <>
                <img src={heroCoverUrl} alt="" className="detail-featured-bg" />
                <div
                  className="detail-featured-mask"
                  style={{
                    background: `linear-gradient(180deg, rgba(6, 10, 22, 0.34) 0%, rgba(6, 10, 22, 0.06) 36%, rgba(6, 10, 22, 0.44) 70%, rgba(6, 10, 22, 0.80) 100%), linear-gradient(180deg, ${heroTint}24 0%, ${heroTint}3A 44%, ${heroTint}A6 78%, ${heroTint}DE 100%)`,
                  }}
                />
              </>
            )}
            <div className="panel-body detail-featured-body" style={{ color: hasFeaturedHero ? "#ffffff" : undefined }}>
              {/* Top navigation row inside the unified Hero container */}
              <div className="detail-hero-topbar" style={{ justifyContent: "space-between" }}>
                <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                  <Link href="/" className={hasFeaturedHero ? "hero-glass-pill" : "icon-button"}>
                    <AxIcon name="arrowLeft" size={14} />
                    <span>{t("backToStore")}</span>
                  </Link>
                  <Link
                    href={`/categories/${encodeURIComponent(app.category)}`}
                    className={hasFeaturedHero ? "hero-glass-pill" : "icon-button"}
                  >
                    <span>{tCategory(app.category)}</span>
                  </Link>
                </div>

                {/* Explicit OS Channel Selector: Commercial HarmonyOS (AppGallery/AppTest only) vs OpenHarmony/Oniro (signed releases only) */}
                {renderOsChannelToggle(hasFeaturedHero)}
              </div>

              {/* Bottom-anchored App Identity + Action Column matching native Qmart Detail Hero */}
              <div className="detail-hero-main">
                <div className="detail-hero-identity">
                  <div
                    className={`squircle detail-hero-icon ${safeIconUrl ? "has-img" : ""}`}
                    style={
                      hasFeaturedHero
                        ? {
                            boxShadow: "0 10px 28px rgba(0, 0, 0, 0.32), 0 0 0 1px rgba(255, 255, 255, 0.22)",
                          }
                        : undefined
                    }
                  >
                    {safeIconUrl ? (
                      <img src={safeIconUrl} alt={app.name} />
                    ) : (
                      app.name.slice(0, 1).toUpperCase()
                    )}
                  </div>
                  <div style={{ minWidth: 0, flex: 1 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                      <h1
                        className="detail-hero-title"
                        style={{
                          color: hasFeaturedHero ? "#ffffff" : undefined,
                          textShadow: hasFeaturedHero ? "0 2px 12px rgba(0, 0, 0, 0.28)" : undefined,
                        }}
                      >
                        {app.name}
                      </h1>
                      {/* Official regional Huawei AppGallery / AppTest badges */}
                      {safeAppGalleryUrl && (
                        <a
                          href={safeAppGalleryUrl}
                          target="_blank"
                          rel="noopener noreferrer"
                          title={isZh ? "在华为应用市场 AppGallery 查看" : "View on Huawei AppGallery"}
                          style={{
                            display: "inline-flex",
                            alignItems: "center",
                            gap: 5,
                            height: 24,
                            padding: "0 9px 0 5px",
                            borderRadius: 12,
                            fontSize: 11.5,
                            fontWeight: 600,
                            background: hasFeaturedHero ? "rgba(255,255,255,0.22)" : "rgba(230,0,35,0.1)",
                            color: hasFeaturedHero ? "#ffffff" : "#c8102e",
                            border: hasFeaturedHero ? "1px solid rgba(255,255,255,0.34)" : "1px solid rgba(230,0,35,0.22)",
                            backdropFilter: hasFeaturedHero ? "blur(8px)" : undefined,
                          }}
                        >
                          <img src="/icons/appgallery.png" alt="AppGallery" width={15} height={15} style={{ borderRadius: 3.5, display: "block" }} />
                          {isZh ? "已上架" : "AppGallery"}
                        </a>
                      )}
                      {safeAppTestUrl && (
                        <a
                          href={safeAppTestUrl}
                          target="_blank"
                          rel="noopener noreferrer"
                          title={isZh ? "在华为 AppTest 参与邀测" : "Join Huawei AppTest Beta"}
                          style={{
                            display: "inline-flex",
                            alignItems: "center",
                            gap: 5,
                            height: 24,
                            padding: "0 9px 0 5px",
                            borderRadius: 12,
                            fontSize: 11.5,
                            fontWeight: 600,
                            background: hasFeaturedHero ? "rgba(255,255,255,0.22)" : "rgba(10,89,247,0.1)",
                            color: hasFeaturedHero ? "#ffffff" : "#0A59F7",
                            border: hasFeaturedHero ? "1px solid rgba(255,255,255,0.34)" : "1px solid rgba(10,89,247,0.22)",
                            backdropFilter: hasFeaturedHero ? "blur(8px)" : undefined,
                          }}
                        >
                          <img src="/icons/apptest.png" alt="AppTest" width={15} height={15} style={{ borderRadius: 3.5, display: "block" }} />
                          AppTest
                        </a>
                      )}
                      {app.is_claimed && (
                        <span className="badge-platinum">
                          <AxIcon name="shield" size={13} />
                          {t("verifiedBadge")}
                        </span>
                      )}
                      {app.is_featured && (
                        <span
                          className="ax-badge ax-badge-info"
                          style={
                            hasFeaturedHero
                              ? {
                                  background: "rgba(255, 255, 255, 0.2)",
                                  color: "#ffffff",
                                  border: "1px solid rgba(255, 255, 255, 0.32)",
                                  backdropFilter: "blur(8px)",
                                }
                              : undefined
                          }
                        >
                          精选
                        </span>
                      )}
                    </div>
                    <p style={{ margin: "7px 0 11px", color: hasFeaturedHero ? "rgba(255,255,255,0.9)" : "var(--muted)", fontSize: 13.5, lineHeight: 1.5 }}>
                      {app.subtitle || app.bundle_name}
                    </p>
                    <div style={{ display: "flex", gap: 14, flexWrap: "wrap", fontSize: 12.5, color: hasFeaturedHero ? "rgba(255,255,255,0.84)" : "var(--faint)", alignItems: "center" }}>
                      <span style={{ color: hasFeaturedHero ? "#fde68a" : "#d97706", fontWeight: 700 }}>
                        ★ {(app.composite_rating || 4.0).toFixed(1)}
                      </span>
                      <span>开发者：<strong style={{ color: hasFeaturedHero ? "#ffffff" : "var(--text)" }}>{app.developer_name}</strong></span>
                      <span>最低兼容：{formatMinApi(app.min_api_version)}</span>
                      <span>
                        {app.download_count} {t("downloads")}
                      </span>
                      {safeRepoUrl && (
                        <a
                          href={safeRepoUrl}
                          target="_blank"
                          rel="noopener noreferrer"
                          style={{ color: hasFeaturedHero ? "#ffffff" : "var(--blue)", display: "inline-flex", alignItems: "center", gap: 4, textDecoration: hasFeaturedHero ? "underline" : undefined }}
                        >
                          <AxIcon name="github" size={13} />
                          {app.github_repo}
                        </a>
                      )}
                    </div>
                  </div>
                </div>

                {/* Right Action Column: Official AppGallery / AppTest CTAs (HarmonyOS) or Verified Signed Releases (OpenHarmony/Oniro) */}
                <div className="detail-hero-actions">
                  {osChannel === "openharmony" && latestSignedRelease && (
                    <button
                      type="button"
                      className={`button button-primary ${hasFeaturedHero ? "detail-hero-cta-primary" : ""}`}
                      style={{ width: "100%", height: 42, padding: "0 18px", borderRadius: 11, justifyContent: "center" }}
                      disabled={downloadingSigned}
                      onClick={() => handleDownloadOpenHarmonySigned(latestSignedRelease)}
                    >
                      <AxIcon name="download" size={16} />
                      <span>
                        {downloadingSigned
                          ? isZh
                            ? "正在获取签名包..."
                            : "Preparing signed build..."
                          : isZh
                            ? `下载 OpenHarmony 签名包 (v${latestSignedRelease.version_name})`
                            : `Download Signed Build (v${latestSignedRelease.version_name})`}
                      </span>
                    </button>
                  )}

                  {safeAppGalleryUrl && (
                    <a
                      href={safeAppGalleryUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      className={
                        osChannel === "harmonyos" || !latestSignedRelease
                          ? `button button-primary ${hasFeaturedHero ? "detail-hero-cta-primary" : ""}`
                          : "button"
                      }
                      style={
                        osChannel === "harmonyos" || !latestSignedRelease
                          ? { width: "100%", height: 42, padding: "0 18px", borderRadius: 11, justifyContent: "center" }
                          : {
                              width: "100%",
                              height: 36,
                              borderRadius: 11,
                              justifyContent: "center",
                              background: hasFeaturedHero ? "rgba(255,255,255,0.18)" : undefined,
                              color: hasFeaturedHero ? "#ffffff" : undefined,
                              borderColor: hasFeaturedHero ? "rgba(255,255,255,0.34)" : undefined,
                              backdropFilter: hasFeaturedHero ? "blur(10px)" : undefined,
                            }
                      }
                    >
                      <img src="/icons/appgallery.png" alt="AppGallery" width={18} height={18} style={{ borderRadius: 4, display: "block" }} />
                      <span>{isZh ? "前往华为 AppGallery 获取" : "Get on Huawei AppGallery"}</span>
                    </a>
                  )}

                  {safeAppTestUrl && (
                    <a
                      href={safeAppTestUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      className={
                        !safeAppGalleryUrl && !(osChannel === "openharmony" && latestSignedRelease)
                          ? `button button-primary ${hasFeaturedHero ? "detail-hero-cta-primary" : ""}`
                          : "button"
                      }
                      style={
                        !safeAppGalleryUrl && !(osChannel === "openharmony" && latestSignedRelease)
                          ? { width: "100%", height: 42, padding: "0 18px", borderRadius: 11, justifyContent: "center" }
                          : {
                              width: "100%",
                              height: 36,
                              borderRadius: 11,
                              justifyContent: "center",
                              background: hasFeaturedHero ? "rgba(255,255,255,0.18)" : undefined,
                              color: hasFeaturedHero ? "#ffffff" : undefined,
                              borderColor: hasFeaturedHero ? "rgba(255,255,255,0.34)" : undefined,
                              backdropFilter: hasFeaturedHero ? "blur(10px)" : undefined,
                            }
                      }
                    >
                      <img src="/icons/apptest.png" alt="AppTest" width={18} height={18} style={{ borderRadius: 4, display: "block" }} />
                      <span>{isZh ? "前往华为 AppTest 参与邀测" : "Join Huawei AppTest"}</span>
                    </a>
                  )}

                  {safeRepoUrl && (
                    <a
                      href={`${safeRepoUrl}/releases`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className={
                        !safeAppGalleryUrl && !safeAppTestUrl && !(osChannel === "openharmony" && latestSignedRelease)
                          ? `button button-primary ${hasFeaturedHero ? "detail-hero-cta-primary" : ""}`
                          : "button"
                      }
                      style={
                        !safeAppGalleryUrl && !safeAppTestUrl && !(osChannel === "openharmony" && latestSignedRelease)
                          ? { width: "100%", height: 42, padding: "0 18px", borderRadius: 11, justifyContent: "center" }
                          : {
                              width: "100%",
                              height: 35,
                              borderRadius: 11,
                              justifyContent: "center",
                              background: hasFeaturedHero ? "rgba(255,255,255,0.16)" : undefined,
                              color: hasFeaturedHero ? "#ffffff" : undefined,
                              borderColor: hasFeaturedHero ? "rgba(255,255,255,0.32)" : undefined,
                              backdropFilter: hasFeaturedHero ? "blur(10px)" : undefined,
                            }
                      }
                    >
                      <AxIcon name="github" size={14} />
                      <span>{isZh ? "查看 GitHub 源码与发布" : "View GitHub Releases"}</span>
                    </a>
                  )}

                  {/* Explicit Opt-In Update Watch (POST /api/v1/push/watch — replaces local package scanning) */}
                  <button
                    type="button"
                    className="button"
                    style={{
                      width: "100%",
                      height: 35,
                      borderRadius: 11,
                      justifyContent: "center",
                      background: watching
                        ? hasFeaturedHero
                          ? "rgba(76, 219, 145, 0.24)"
                          : "color-mix(in srgb, var(--success) 12%, var(--surface))"
                        : hasFeaturedHero
                          ? "rgba(255,255,255,0.16)"
                          : undefined,
                      color: watching
                        ? hasFeaturedHero
                          ? "#ffffff"
                          : "var(--success)"
                        : hasFeaturedHero
                          ? "#ffffff"
                          : undefined,
                      borderColor: watching
                        ? hasFeaturedHero
                          ? "rgba(76, 219, 145, 0.55)"
                          : "color-mix(in srgb, var(--success) 40%, var(--border))"
                        : hasFeaturedHero
                          ? "rgba(255,255,255,0.32)"
                          : undefined,
                      backdropFilter: hasFeaturedHero ? "blur(10px)" : undefined,
                    }}
                    disabled={watchBusy}
                    onClick={handleToggleWatch}
                  >
                    <AxIcon name={watching ? "check" : "bell"} size={14} />
                    <span>
                      {watchBusy
                        ? isZh
                          ? "更新中..."
                          : "Saving..."
                        : watching
                          ? isZh
                            ? "已关注更新（点击取消）"
                            : "Watching Updates"
                          : isZh
                            ? "关注版本更新"
                            : "Watch Updates"}
                    </span>
                  </button>

                  {app.github_repo && (
                    <button
                      type="button"
                      className="button"
                      style={{
                        width: "100%",
                        height: 35,
                        borderRadius: 11,
                        background: hasFeaturedHero ? "rgba(255,255,255,0.16)" : undefined,
                        color: hasFeaturedHero ? "#ffffff" : undefined,
                        borderColor: hasFeaturedHero ? "rgba(255,255,255,0.32)" : undefined,
                        backdropFilter: hasFeaturedHero ? "blur(10px)" : undefined,
                      }}
                      disabled={checkingUpdate}
                      onClick={handleCheckUpdateNow}
                    >
                      {checkingUpdate ? (isZh ? "正在检查更新..." : "Checking...") : isZh ? "检查上游新版本" : "Check Upstream"}
                    </button>
                  )}

                  {!app.is_claimed && (
                    <button
                      type="button"
                      className="button"
                      style={{
                        width: "100%",
                        height: 36,
                        borderRadius: 11,
                        borderColor: hasFeaturedHero ? "rgba(255,255,255,0.42)" : "var(--blue)",
                        color: hasFeaturedHero ? "#ffffff" : "var(--blue)",
                        background: hasFeaturedHero ? "rgba(255,255,255,0.14)" : undefined,
                        backdropFilter: hasFeaturedHero ? "blur(10px)" : undefined,
                      }}
                      onClick={openClaimWorkflow}
                    >
                      <AxIcon name="shield" size={14} />
                      {t("claimApp")}
                    </button>
                  )}

                  {updateMsg && (
                    <span style={{ fontSize: 11.5, color: hasFeaturedHero ? "#fef08a" : "var(--blue)", textAlign: "center" }}>
                      {updateMsg}
                    </span>
                  )}

                  <span style={{ fontSize: 11, color: hasFeaturedHero ? "rgba(255,255,255,0.82)" : "var(--faint)", textAlign: "center" }}>
                    {osChannel === "openharmony"
                      ? latestSignedRelease
                        ? isZh
                          ? "OpenHarmony / Oniro · 仅提供已验证原生签名包"
                          : "OpenHarmony / Oniro · Verified signed builds only"
                        : isZh
                          ? "该应用暂无原生签名 OpenHarmony 包，可查看源码自行构建"
                          : "No signed OpenHarmony build yet; see GitHub source"
                      : safeAppGalleryUrl || safeAppTestUrl
                        ? isZh
                          ? `官方渠道直达 · ${officialChannelsLabel}`
                          : `Official channel · ${officialChannelsLabel}`
                        : isZh
                          ? "开源项目目录 · 查看 GitHub 源码仓库"
                          : "Open-source catalog · View GitHub repository"}
                  </span>
                </div>
              </div>
            </div>
          </section>

          {/* 2. Screenshots & Videos */}
          <section className="panel">
            <div className="panel-header">
              <div>
                <h2>{t("screenshots")}</h2>
              </div>
              <div className="segmented">
                {(["phone", "tablet", "pc_2in1"] as DeviceType[]).map((dev) => (
                  <button
                    type="button"
                    key={dev}
                    className={deviceTab === dev ? "active" : ""}
                    onClick={() => {
                      setDeviceTab(dev);
                      setLightboxIndex(null);
                    }}
                  >
                    {DEVICE_LABELS[dev]} ({app.screenshots[dev]?.length || 0})
                  </button>
                ))}
              </div>
            </div>

            <div className="panel-body">
              {currentVideos.length > 0 && (
                <div style={{ marginBottom: 16, display: "flex", gap: 12, flexWrap: "wrap" }}>
                  {currentVideos.map((vid) => (
                    <video
                      key={vid.id}
                      src={mediaUrl(vid.url)}
                      controls
                      style={{ maxWidth: 480, maxHeight: 280, borderRadius: 10, background: "#000" }}
                    />
                  ))}
                </div>
              )}

              {currentShots.length === 0 ? (
                <div style={{ padding: 28, textAlign: "center", color: "var(--muted)", background: "var(--surface-2)", borderRadius: 8, fontSize: 13 }}>
                  当前设备形态暂无截图
                </div>
              ) : (
                <div className="media-strip">
                  {currentShots.map((img, idx) => (
                    <button
                      key={img.id}
                      type="button"
                      className="media-thumb"
                      style={{ padding: 0, cursor: "zoom-in" }}
                      onClick={() => setLightboxIndex(idx)}
                    >
                      <img
                        src={mediaUrl(img.url)}
                        alt={`${app.name} ${DEVICE_LABELS[deviceTab]} 截图 ${idx + 1}`}
                        style={{
                          height: deviceTab === "phone" ? 310 : 230,
                          width: "auto",
                          display: "block",
                        }}
                      />
                    </button>
                  ))}
                </div>
              )}
            </div>
          </section>

          {/* 3. Description & Permissions */}
          <section className="panel">
            <div className="panel-header">
              <div>
                <h2>{t("introduction")}</h2>
              </div>
              {descResult.truncated && safeReadmeUrl && (
                <a
                  href={safeReadmeUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="button"
                  style={{ height: 32, fontSize: 12 }}
                >
                  查看完整文档
                  <AxIcon name="external" size={13} />
                </a>
              )}
            </div>

            <div className="panel-body">
              <div
                style={{
                  whiteSpace: "pre-wrap",
                  lineHeight: 1.75,
                  fontSize: 13.5,
                  color: "var(--text)",
                  wordBreak: "break-word",
                }}
              >
                {descResult.text || "开发者暂未填写应用介绍。"}
              </div>

              {app.permissions.length > 0 && (
                <div style={{ marginTop: 20, paddingTop: 16, borderTop: "1px solid var(--border)" }}>
                  <div style={{ fontSize: 12, fontWeight: 600, color: "var(--muted)", marginBottom: 10 }}>
                    {t("permissions")}（{isZh ? "来自应用元数据" : "Declared in app metadata"}）
                  </div>
                  <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                    {app.permissions.map((perm) => (
                      <span key={perm.name} className="ax-badge" title={perm.name}>
                        {perm.label}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </section>

          {/* 4. Ratings & Reviews (directly below Permissions) */}
          <AppReviewsPanel
            appSlug={app.slug}
            latestVersion={displayLatestVersion || undefined}
            osFamily={osChannel}
            onReviewed={loadDetail}
          />

          {/* 5. Version History (with release publication timestamps) */}
          <section className="panel">
            <div className="panel-header">
              <div>
                <h2>{t("versionInfo")}</h2>
              </div>
            </div>

            <div className="panel-body">
              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))",
                  gap: 10,
                  marginBottom: 20,
                }}
              >
                <div className="detail-meta-box">
                  <span>{isZh ? "官方分发渠道" : "Distribution Channel"}</span>
                  <strong>{officialChannelsLabel}</strong>
                </div>
                <div className="detail-meta-box">
                  <span>{isZh ? "当前记录版本" : "Catalog Version"}</span>
                  <strong>{displayLatestVersion ? `v${displayLatestVersion}` : "-"}</strong>
                </div>
                <div className="detail-meta-box">
                  <span>应用包名 (bundleName)</span>
                  <strong style={{ fontFamily: "monospace", fontSize: 12 }}>{app.bundle_name}</strong>
                </div>
                <div className="detail-meta-box">
                  <span>最低系统兼容</span>
                  <strong>{formatMinApi(app.min_api_version)}</strong>
                </div>
                <div className="detail-meta-box">
                  <span>支持设备形态</span>
                  <strong>{app.supported_devices.map((d) => DEVICE_LABELS[d as DeviceType] || d).join(" / ")}</strong>
                </div>
                {latestSha && (
                  <div className="detail-meta-box">
                    <span>最新签名校验 SHA-256</span>
                    <strong style={{ fontFamily: "monospace", fontSize: 12 }} title={latestSha}>
                      {latestSha.slice(0, 16)}…
                    </strong>
                  </div>
                )}
              </div>

              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {visibleReleases.length === 0 ? (
                  <div
                    style={{
                      padding: "16px 18px",
                      borderRadius: 8,
                      background: "var(--surface-2)",
                      border: "1px solid var(--border)",
                      fontSize: 13,
                      color: "var(--muted)",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "space-between",
                      gap: 12,
                      flexWrap: "wrap",
                    }}
                  >
                    <span>
                      {isZh
                        ? "Qmart Open Core 商用鸿蒙目录仅提供华为官方 AppGallery / AppTest 渠道跳转，可前往 GitHub 查看开源源码与发布记录。"
                        : "Qmart Open Core routes commercial HarmonyOS users to official Huawei AppGallery / AppTest listings; view source releases on GitHub."}
                    </span>
                    {safeRepoUrl && (
                      <a
                        href={`${safeRepoUrl}/releases`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="button"
                        style={{ height: 30, fontSize: 12 }}
                      >
                        <AxIcon name="github" size={13} />
                        {isZh ? "GitHub Releases" : "GitHub Releases"}
                      </a>
                    )}
                  </div>
                ) : (
                  visibleReleases.map((rel, idx) => (
                    <div
                      key={rel.id}
                      style={{
                        padding: "13px 15px",
                        borderRadius: 8,
                        background: idx === 0 ? "var(--surface-2)" : "var(--surface)",
                        border: idx === 0 ? "1px solid var(--border-strong)" : "1px solid var(--border)",
                      }}
                    >
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, flexWrap: "wrap" }}>
                        <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                          <strong style={{ fontSize: 13.5 }}>{rel.tag_name}</strong>
                          {idx === 0 && <span className="ax-badge ax-badge-success"><i />最新</span>}
                          {rel.is_prerelease && <span className="ax-badge ax-badge-warning">Pre-release</span>}
                          {rel.asset_size > 0 && (
                            <span style={{ fontSize: 12, color: "var(--muted)" }}>{formatBytes(rel.asset_size)}</span>
                          )}
                        </div>
                        <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
                          <span style={{ fontSize: 12, color: "var(--faint)" }}>
                            {isZh ? "发布于 " : "Released "}
                            {formatDateTime(rel.published_at || rel.created_at)}
                          </span>
                          {osChannel === "openharmony" && rel.is_signed && mediaUrl(rel.asset_url) && (
                            <button
                              type="button"
                              className="button button-primary"
                              style={{ height: 28, padding: "0 11px", fontSize: 12 }}
                              disabled={downloadingSigned}
                              onClick={() => handleDownloadOpenHarmonySigned(rel)}
                            >
                              {isZh ? "下载原生签名包" : "Download Signed"}
                            </button>
                          )}
                          {safeRepoUrl && rel.tag_name && (
                            <a
                              href={`${safeRepoUrl}/releases/tag/${encodeURIComponent(rel.tag_name)}`}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="button"
                              style={{ height: 28, padding: "0 11px", fontSize: 12 }}
                            >
                              {isZh ? "查看 Release" : "View Release"}
                            </a>
                          )}
                        </div>
                      </div>
                      {rel.release_notes && (
                        <p style={{ margin: "8px 0 0", fontSize: 12.5, color: "var(--muted)", whiteSpace: "pre-wrap", lineHeight: 1.6 }}>
                          {rel.release_notes}
                        </p>
                      )}
                    </div>
                  ))
                )}
                {app.releases.length > 5 && (
                  <button
                    type="button"
                    className="button"
                    style={{ alignSelf: "center", marginTop: 6, height: 34, padding: "0 18px", borderRadius: 17 }}
                    onClick={() => setShowAllReleases((v) => !v)}
                  >
                    {showAllReleases ? "收起历史版本" : `查看更多历史版本（共 ${app.releases.length} 个）`}
                  </button>
                )}
              </div>
            </div>
          </section>

          {/* 6. Ownership Claim Workflow */}
          <AppClaimPanel
            appId={app.id}
            appSlug={app.slug}
            osFamily={osChannel}
            externalOpen={claimOpen}
            onOpenChange={setClaimOpen}
            onClaimed={loadDetail}
          />

          {/* 7. Related Collections (if any) */}
          {related && related.related_collections.length > 0 && (
            <section className="panel">
              <div className="panel-header">
                <div>
                  <h2>{t("relatedCollections")}</h2>
                </div>
              </div>
              <div className="panel-body">
                <div className="explore-grid">
                  {related.related_collections.map((c) => (
                    <Link
                      key={c.id}
                      href={`/explore/${encodeURIComponent(String(c.id))}?slugs=${encodeURIComponent((c.apps || []).map((a) => a.slug).join(","))}&title=${encodeURIComponent(c.title)}`}
                      style={{
                        borderRadius: 12,
                        overflow: "hidden",
                        padding: 16,
                        color: "#fff",
                        minHeight: 120,
                        position: "relative",
                        display: "flex",
                        flexDirection: "column",
                        justifyContent: "flex-end",
                        background: `linear-gradient(135deg, ${c.accent_color || "#0A59F7"}, #0f172a)`,
                      }}
                    >
                      {c.cover_url && (
                        <img
                          src={mediaUrl(c.cover_url)}
                          alt={c.title}
                          style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover", opacity: 0.35 }}
                        />
                      )}
                      <div style={{ position: "relative", zIndex: 2 }}>
                        <strong style={{ display: "block", fontSize: 16 }}>{c.title}</strong>
                      </div>
                    </Link>
                  ))}
                </div>
              </div>
            </section>
          )}

          {/* 8. More by This Developer — aligned with Apps tab PagedAppShelf */}
          {related && related.more_by_developer.length > 0 && (
            <PagedAppShelf
              title={`${t("moreByDeveloper")} (${app.developer_name})`}
              apps={related.more_by_developer}
              osFamily={osChannel}
            />
          )}

          {/* 9. Try More Similar Apps — aligned with Apps tab PagedAppShelf */}
          {related && related.similar_apps.length > 0 && (
            <PagedAppShelf
              title={t("tryMoreApps")}
              apps={related.similar_apps}
              moreHref={`/categories/${encodeURIComponent(app.category)}`}
              moreLabel={`${tCategory(app.category)}`}
              osFamily={osChannel}
            />
          )}
        </div>
      )}

      {lightboxIndex !== null && currentShots[lightboxIndex] && (
        <div
          className="lightbox-backdrop"
          onClick={() => {
            setSwipeDragX(0);
            setIsSwiping(false);
            setLightboxIndex(null);
          }}
        >
          <div
            className="lightbox-content"
            style={{
              userSelect: "none",
              touchAction: "pan-y",
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              width: "100%",
              maxWidth: "94vw",
            }}
            onClick={(e) => e.stopPropagation()}
            onPointerDown={(e) => {
              if (currentShots.length <= 1) return;
              if ((e.target as HTMLElement).closest("button")) return;
              swipeStartRef.current = { x: e.clientX, y: e.clientY, pointerId: e.pointerId };
              setIsSwiping(true);
              setSwipeDragX(0);
              try {
                e.currentTarget.setPointerCapture(e.pointerId);
              } catch {
                // Ignore if pointer capture is unavailable
              }
            }}
            onPointerMove={(e) => {
              const start = swipeStartRef.current;
              if (!start || start.pointerId !== e.pointerId) return;
              const dx = e.clientX - start.x;
              const dy = e.clientY - start.y;
              if (Math.abs(dx) > Math.abs(dy) * 0.7 || Math.abs(swipeDragX) > 0) {
                setSwipeDragX(Math.max(-220, Math.min(220, dx)));
              }
            }}
            onPointerUp={(e) => {
              const start = swipeStartRef.current;
              if (!start || start.pointerId !== e.pointerId) return;
              const dx = e.clientX - start.x;
              swipeStartRef.current = null;
              setIsSwiping(false);
              setSwipeDragX(0);
              if (currentShots.length > 1 && Math.abs(dx) >= 48) {
                if (dx < 0) {
                  setLightboxIndex((i) => (i === null ? null : (i + 1) % currentShots.length));
                } else {
                  setLightboxIndex((i) =>
                    i === null ? null : (i - 1 + currentShots.length) % currentShots.length
                  );
                }
              }
            }}
            onPointerCancel={() => {
              swipeStartRef.current = null;
              setIsSwiping(false);
              setSwipeDragX(0);
            }}
          >
            <div
              style={{
                position: "relative",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                cursor: currentShots.length > 1 ? (isSwiping ? "grabbing" : "grab") : "default",
                overflow: "hidden",
              }}
            >
              <img
                src={mediaUrl(currentShots[lightboxIndex].url)}
                alt="preview"
                draggable={false}
                style={{
                  maxWidth: "88vw",
                  maxHeight: "78vh",
                  borderRadius: 12,
                  display: "block",
                  transform: `translateX(${swipeDragX}px)`,
                  transition: isSwiping ? "none" : "transform 0.22s ease",
                  pointerEvents: "none",
                }}
              />
            </div>

            {currentShots.length > 1 && (
              <div style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 6, marginTop: 12 }}>
                {currentShots.map((shot, dotIdx) => (
                  <button
                    key={shot.id}
                    type="button"
                    aria-label={`Screenshot ${dotIdx + 1}`}
                    onClick={() => setLightboxIndex(dotIdx)}
                    style={{
                      width: dotIdx === lightboxIndex ? 22 : 7,
                      height: 7,
                      borderRadius: 999,
                      border: "none",
                      padding: 0,
                      cursor: "pointer",
                      background: dotIdx === lightboxIndex ? "#ffffff" : "rgba(255,255,255,0.38)",
                      transition: "all 0.2s ease",
                    }}
                  />
                ))}
              </div>
            )}

            <div style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 10, marginTop: 12 }}>
              {currentShots.length > 1 && (
                <button
                  type="button"
                  className="button"
                  style={{ background: "#18181b", color: "#fff", borderColor: "#3f3f46" }}
                  onClick={() => setLightboxIndex((lightboxIndex - 1 + currentShots.length) % currentShots.length)}
                >
                  ← 上一张
                </button>
              )}
              <span style={{ color: "#e4e4e7", fontSize: 12 }}>
                {lightboxIndex + 1} / {currentShots.length}
              </span>
              {currentShots.length > 1 && (
                <button
                  type="button"
                  className="button"
                  style={{ background: "#18181b", color: "#fff", borderColor: "#3f3f46" }}
                  onClick={() => setLightboxIndex((lightboxIndex + 1) % currentShots.length)}
                >
                  下一张 →
                </button>
              )}
              <button
                type="button"
                className="button"
                style={{ background: "#fff", color: "#111", borderColor: "#fff" }}
                onClick={() => {
                  setSwipeDragX(0);
                  setIsSwiping(false);
                  setLightboxIndex(null);
                }}
              >
                关闭
              </button>
            </div>
          </div>
        </div>
      )}
    </StoreShell>
  );
}

export default function AppDetailPage() {
  return (
    <Suspense fallback={<div style={{ padding: 64, textAlign: "center", color: "var(--muted)" }}>Loading...</div>}>
      <AppDetailInner />
    </Suspense>
  );
}

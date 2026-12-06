"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  apiFetch,
  AppDetail,
  AppRelatedData,
  AppsHomeData,
  DeviceType,
  formatBytes,
  mediaUrl,
} from "@/lib/api";
import { AxIcon, formatMinApi } from "@/components/UiControls";
import StoreShell from "@/components/StoreShell";
import AppClaimPanel from "@/components/AppClaimPanel";
import AppReviewsPanel from "@/components/AppReviewsPanel";
import PagedAppShelf from "@/components/PagedAppShelf";
import { useI18n } from "@/lib/i18n";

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
  const clean = (githubRepo || "").trim().replace(/^https?:\/\/github\.com\//i, "").replace(/\/+$/, "");
  if (!clean || !clean.includes("/")) return "";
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

export default function AppDetailPage() {
  const params = useParams<{ slug: string }>();
  const slug = params?.slug || "";
  const { t, tCategory } = useI18n();

  const [app, setApp] = useState<AppDetail | null>(null);
  const [related, setRelated] = useState<AppRelatedData | null>(null);
  const [categories, setCategories] = useState<AppsHomeData["categories"]>([]);
  const [loading, setLoading] = useState(true);
  const [errorText, setErrorText] = useState<string | null>(null);
  const [deviceTab, setDeviceTab] = useState<DeviceType>("phone");
  const [lightboxIndex, setLightboxIndex] = useState<number | null>(null);
  const [swipeDragX, setSwipeDragX] = useState(0);
  const [isSwiping, setIsSwiping] = useState(false);
  const swipeStartRef = useRef<{ x: number; y: number; pointerId: number } | null>(null);
  const [downloading, setDownloading] = useState(false);
  const [claimOpen, setClaimOpen] = useState(false);
  const [showAllReleases, setShowAllReleases] = useState(false);
  const [checkingUpdate, setCheckingUpdate] = useState(false);
  const [updateMsg, setUpdateMsg] = useState<string | null>(null);

  const loadDetail = async () => {
    if (!slug) return;
    setLoading(true);
    setErrorText(null);
    try {
      const [detail, relRes, homeRes] = await Promise.all([
        apiFetch<AppDetail>(`/api/v1/apps/${encodeURIComponent(slug)}`),
        apiFetch<AppRelatedData>(`/api/v1/apps/${encodeURIComponent(slug)}/related`).catch(() => null),
        apiFetch<AppsHomeData>("/api/v1/store/apps-home?device=all").catch(() => null),
      ]);
      setApp(detail);
      setRelated(relRes);
      if (homeRes) setCategories(homeRes.categories);
      const preferred =
        (["phone", "tablet", "pc_2in1"] as DeviceType[]).find(
          (d) => (detail.screenshots[d] || []).length > 0
        ) || "phone";
      setDeviceTab(preferred);
    } catch (err) {
      setErrorText(err instanceof Error ? err.message : "未找到该应用");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDetail();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [slug]);

  const currentShots = useMemo(() => (app ? app.screenshots[deviceTab] || [] : []), [app, deviceTab]);
  const currentVideos = useMemo(
    () => (app ? [...(app.videos[deviceTab] || []), ...(app.videos.universal || [])] : []),
    [app, deviceTab]
  );

  useEffect(() => {
    if (lightboxIndex === null) return;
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

  const handleDownloadLatest = async () => {
    if (!app) return;
    setDownloading(true);
    setErrorText(null);
    try {
      const release = await apiFetch<{ asset_url: string }>(
        `/api/v1/apps/${encodeURIComponent(app.slug)}/download`,
        { method: "POST" }
      );
      window.open(release.asset_url, "_blank", "noopener,noreferrer");
      const refreshed = await apiFetch<AppDetail>(`/api/v1/apps/${encodeURIComponent(app.slug)}`);
      setApp(refreshed);
    } catch (err) {
      setErrorText(err instanceof Error ? err.message : "获取下载链接失败");
    } finally {
      setDownloading(false);
    }
  };

  const openClaimWorkflow = () => {
    setClaimOpen(true);
    setTimeout(() => {
      document.getElementById("claim-section")?.scrollIntoView({ behavior: "smooth", block: "start" });
    }, 60);
  };

  const latestRelease = app?.releases[0] || null;
  const latestSha = app?.releases.find((r) => r.sha256)?.sha256 || null;
  const visibleReleases = app ? (showAllReleases ? app.releases : app.releases.slice(0, 5)) : [];
  const heroCoverUrl = app?.hero_cover_url || app?.featured_cover_url || null;
  const hasFeaturedHero = Boolean(heroCoverUrl);
  const heroTint = safeHex6(app?.theme_color, "#0A59F7");

  const handleCheckUpdateNow = async () => {
    if (!app || checkingUpdate) return;
    setCheckingUpdate(true);
    setUpdateMsg(null);
    try {
      const knownTags = new Set(app.releases.map((r) => (r.tag_name || "").trim()).filter(Boolean));
      const canBrowserProbe = Boolean(app.github_repo && !app.include_prerelease && !app.release_tag_prefix);

      if (canBrowserProbe && app.github_repo) {
        const observedTag = await probeGitHubLatestTagFromBrowser(app.github_repo);
        if (observedTag) {
          if (knownTags.has(observedTag)) {
            const curVer = latestRelease?.version_name || observedTag.replace(/^[vV]/, "");
            setUpdateMsg(`已是最新版本 (v${curVer})`);
            return;
          }
          // Novel tag detected from visitor's browser IP -> report hint for authoritative server verify & MeoW/WebPush broadcast!
          const hintRes = await apiFetch<{
            updated: boolean;
            latest_version: string;
            notified_count?: number;
            app: AppDetail;
          }>(`/api/v1/apps/${encodeURIComponent(app.slug)}/update-hint`, {
            method: "POST",
            body: JSON.stringify({ observed_tag: observedTag, source: "web_detail" }),
          });
          setApp(hintRes.app);
          setUpdateMsg(
            hintRes.updated
              ? `检测到新版本 v${hintRes.latest_version}，已同步并通知订阅用户！`
              : `已是最新版本${hintRes.latest_version ? ` (v${hintRes.latest_version})` : ""}`
          );
          return;
        }
      }

      // Fallback when browser cannot reach GitHub API directly or repo uses prerelease/prefix rules
      const res = await apiFetch<{ updated: boolean; latest_version: string; app: AppDetail }>(
        `/api/v1/apps/${encodeURIComponent(app.slug)}/check-update?force=true`,
        { method: "POST" }
      );
      setApp(res.app);
      setUpdateMsg(
        res.updated
          ? `检测到新版本 v${res.latest_version}，已同步至最新版本列表！`
          : `已是最新版本${res.latest_version ? ` (v${res.latest_version})` : ""}`
      );
    } catch (err) {
      setUpdateMsg(err instanceof Error ? err.message : "检查更新失败");
    } finally {
      setCheckingUpdate(false);
    }
  };

  // Passive crowdsourced browser probe when opening a GitHub-backed app detail page (5-min session throttle)
  useEffect(() => {
    if (!app || !app.github_repo || app.include_prerelease || app.release_tag_prefix) return;
    const throttleKey = `qmart_hint_probe_${app.slug}`;
    try {
      const prev = Number(window.sessionStorage.getItem(throttleKey) || "0");
      if (Date.now() - prev < 5 * 60 * 1000) return;
      window.sessionStorage.setItem(throttleKey, String(Date.now()));
    } catch {
      // ignore storage errors
    }
    let active = true;
    const knownTags = new Set(app.releases.map((r) => (r.tag_name || "").trim()).filter(Boolean));
    probeGitHubLatestTagFromBrowser(app.github_repo).then(async (observedTag) => {
      if (!active || !observedTag || knownTags.has(observedTag)) return;
      try {
        const hintRes = await apiFetch<{ updated: boolean; latest_version: string; app: AppDetail }>(
          `/api/v1/apps/${encodeURIComponent(app.slug)}/update-hint`,
          {
            method: "POST",
            body: JSON.stringify({ observed_tag: observedTag, source: "web_passive" }),
          }
        );
        if (active && hintRes.updated) {
          setApp(hintRes.app);
          setUpdateMsg(`检测到新版本 v${hintRes.latest_version}，已同步并通知订阅用户！`);
        }
      } catch {
        // silent passive probe
      }
    });
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [app?.id]);

  return (
    <StoreShell activeNav="detail" categories={categories}>
      {(loading || !app) && (
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <Link href="/" className="icon-button">
            <AxIcon name="arrowLeft" size={14} />
            {t("backToStore")}
          </Link>
        </div>
      )}

      {errorText && <div className="alert alert-error">{errorText}</div>}

      {loading ? (
        <div className="panel">
          <div className="panel-body" style={{ textAlign: "center", padding: 64, color: "var(--muted)" }}>
            正在加载应用详情...
          </div>
        </div>
      ) : !app ? (
        <div className="panel">
          <div className="panel-body" style={{ textAlign: "center", padding: 64, color: "var(--muted)" }}>
            <p style={{ marginBottom: 16 }}>未找到该应用或应用尚未上架。</p>
            <Link href="/" className="button button-primary">
              {t("backToStore")}
            </Link>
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
                <img src={mediaUrl(heroCoverUrl)} alt="" className="detail-featured-bg" />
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
              <div className="detail-hero-topbar">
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

              {/* Bottom-anchored App Identity + Action Column matching native Qmart Detail Hero */}
              <div className="detail-hero-main">
                <div className="detail-hero-identity">
                  <div
                    className={`squircle detail-hero-icon ${app.icon_url ? "has-img" : ""}`}
                    style={
                      hasFeaturedHero
                        ? {
                            boxShadow: "0 10px 28px rgba(0, 0, 0, 0.32), 0 0 0 1px rgba(255, 255, 255, 0.22)",
                          }
                        : undefined
                    }
                  >
                    {app.icon_url ? (
                      <img src={mediaUrl(app.icon_url)} alt={app.name} />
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
                      {/* Directly to the LEFT of 「已认证」: AppGallery icon + 已上架 / AppTest icon + AppTest */}
                      {app.appgallery_url && (
                        <a
                          href={app.appgallery_url}
                          target="_blank"
                          rel="noreferrer"
                          title="在华为应用市场 AppGallery 查看"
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
                          已上架
                        </a>
                      )}
                      {app.apptest_url && (
                        <a
                          href={app.apptest_url}
                          target="_blank"
                          rel="noreferrer"
                          title="在华为 AppTest 参与邀测"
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
                      {app.github_repo && (
                        <a
                          href={`https://github.com/${app.github_repo}`}
                          target="_blank"
                          rel="noreferrer"
                          style={{ color: hasFeaturedHero ? "#ffffff" : "var(--blue)", display: "inline-flex", alignItems: "center", gap: 4, textDecoration: hasFeaturedHero ? "underline" : undefined }}
                        >
                          <AxIcon name="github" size={13} />
                          {app.github_repo}
                        </a>
                      )}
                    </div>
                  </div>
                </div>

                {/* Right Action Column: Get Package + AppGallery/AppTest companion icon button on right */}
                <div className="detail-hero-actions">
                  <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    {latestRelease && (
                      <button
                        type="button"
                        className={`button button-primary ${hasFeaturedHero ? "detail-hero-cta-primary" : ""}`}
                        style={{ flex: 1, height: 42, padding: "0 18px", borderRadius: 11 }}
                        disabled={downloading}
                        onClick={handleDownloadLatest}
                      >
                        {downloading ? "准备下载..." : `${t("getPackage")} · v${latestRelease.version_name}`}
                      </button>
                    )}
                    {app.appgallery_url && (
                      <a
                        href={app.appgallery_url}
                        target="_blank"
                        rel="noreferrer"
                        title="前往华为应用市场 AppGallery 下载"
                        className="button"
                        style={{
                          width: 42,
                          height: 42,
                          padding: 0,
                          borderRadius: 11,
                          justifyContent: "center",
                          flexShrink: 0,
                          background: hasFeaturedHero ? "rgba(255,255,255,0.2)" : "var(--surface)",
                          borderColor: hasFeaturedHero ? "rgba(255,255,255,0.36)" : "var(--border-strong)",
                          backdropFilter: hasFeaturedHero ? "blur(10px)" : undefined,
                        }}
                      >
                        <img src="/icons/appgallery.png" alt="AppGallery" width={22} height={22} style={{ borderRadius: 5, display: "block" }} />
                      </a>
                    )}
                    {app.apptest_url && (
                      <a
                        href={app.apptest_url}
                        target="_blank"
                        rel="noreferrer"
                        title="前往华为 AppTest 参与邀测下载"
                        className="button"
                        style={{
                          width: 42,
                          height: 42,
                          padding: 0,
                          borderRadius: 11,
                          justifyContent: "center",
                          flexShrink: 0,
                          background: hasFeaturedHero ? "rgba(255,255,255,0.2)" : "var(--surface)",
                          borderColor: hasFeaturedHero ? "rgba(255,255,255,0.36)" : "var(--border-strong)",
                          backdropFilter: hasFeaturedHero ? "blur(10px)" : undefined,
                        }}
                      >
                        <img src="/icons/apptest.png" alt="AppTest" width={22} height={22} style={{ borderRadius: 5, display: "block" }} />
                      </a>
                    )}
                  </div>

                  {app.github_repo && (
                    <button
                      type="button"
                      className="button"
                      style={{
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
                      {checkingUpdate ? "正在检查更新..." : "检查上游新版本"}
                    </button>
                  )}

                  {!app.is_claimed && (
                    <button
                      type="button"
                      className="button"
                      style={{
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

                  {latestRelease && (
                    <span style={{ fontSize: 11, color: hasFeaturedHero ? "rgba(255,255,255,0.82)" : "var(--faint)", textAlign: "center" }}>
                      {formatBytes(latestRelease.asset_size)} ·{" "}
                      {latestRelease.is_signed ? "已签名" : "未签名（支持端侧签装）"}
                    </span>
                  )}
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
              {descResult.truncated && app.github_repo && (
                <a
                  href={`https://github.com/${app.github_repo}#readme`}
                  target="_blank"
                  rel="noreferrer"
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
                    {t("permissions")}（自动解析自安装包）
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
            latestVersion={latestRelease?.version_name}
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
                  <span>当前版本</span>
                  <strong>{latestRelease ? `v${latestRelease.version_name}` : "-"}</strong>
                </div>
                <div className="detail-meta-box">
                  <span>应用包名 (bundleName)</span>
                  <strong style={{ fontFamily: "monospace", fontSize: 12 }}>{app.bundle_name}</strong>
                </div>
                <div className="detail-meta-box">
                  <span>安装包体积</span>
                  <strong>{latestRelease ? formatBytes(latestRelease.asset_size) : "-"}</strong>
                </div>
                <div className="detail-meta-box">
                  <span>最低系统兼容</span>
                  <strong>{formatMinApi(app.min_api_version)}</strong>
                </div>
                <div className="detail-meta-box">
                  <span>支持设备形态</span>
                  <strong>{app.supported_devices.map((d) => DEVICE_LABELS[d as DeviceType] || d).join(" / ")}</strong>
                </div>
                <div className="detail-meta-box">
                  <span>最新包 SHA-256</span>
                  <strong style={{ fontFamily: "monospace", fontSize: 12 }} title={latestSha || ""}>
                    {latestSha ? `${latestSha.slice(0, 16)}…` : "-"}
                  </strong>
                </div>
              </div>

              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {visibleReleases.map((rel, idx) => (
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
                        <span style={{ fontSize: 12, color: "var(--muted)" }}>{rel.asset_name}</span>
                      </div>
                      <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                        <span style={{ fontSize: 12, color: "var(--faint)" }}>
                          {formatBytes(rel.asset_size)} · 发布于 {formatDateTime(rel.published_at || rel.created_at)}
                        </span>
                        <a
                          href={mediaUrl(rel.asset_url)}
                          target="_blank"
                          rel="noreferrer"
                          className="button"
                          style={{ height: 28, padding: "0 11px", fontSize: 12 }}
                        >
                          下载
                        </a>
                      </div>
                    </div>
                    {rel.release_notes && (
                      <p style={{ margin: "8px 0 0", fontSize: 12.5, color: "var(--muted)", whiteSpace: "pre-wrap", lineHeight: 1.6 }}>
                        {rel.release_notes}
                      </p>
                    )}
                  </div>
                ))}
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
            />
          )}

          {/* 9. Try More Similar Apps — aligned with Apps tab PagedAppShelf */}
          {related && related.similar_apps.length > 0 && (
            <PagedAppShelf
              title={t("tryMoreApps")}
              apps={related.similar_apps}
              moreHref={`/categories/${encodeURIComponent(app.category)}`}
              moreLabel={`${tCategory(app.category)}`}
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

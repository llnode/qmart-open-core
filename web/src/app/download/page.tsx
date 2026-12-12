"use client";

/**
 * Qmart Open Core — Client Distribution & Build-From-Source Guide (`/download`).
 *
 * Open Core Compliance Boundary:
 * - Points strictly to the Apache-2.0 repository `https://github.com/llnode/qmart-open-core`.
 * - Contains ZERO unsigned HAP download links, personal debug-certificate signing copy,
 *   or `hdc` wireless sideloading instructions.
 * - Explains official Huawei AppGallery / AppTest routing on commercial HarmonyOS and
 *   natively signed releases / build-from-source workflows on OpenHarmony & Eclipse Oniro.
 */
import React, { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import {
  apiFetch,
  AppsHomeData,
  fetchQmartLatest,
  QmartLatestRelease,
  safeExternalUrl,
} from "@/lib/api";
import StoreShell from "@/components/StoreShell";
import { AxIcon } from "@/components/UiControls";
import { useI18n } from "@/lib/i18n";

const OPEN_CORE_REPO_URL = "https://github.com/llnode/qmart-open-core";
const FALLBACK_RELEASES_URL = "https://github.com/llnode/qmart-open-core/releases/latest";

function formatPublishDate(iso?: string | null): string {
  if (!iso) return "";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

function cleanReleaseNotes(raw: string): string[] {
  if (!raw) return [];
  const lines: string[] = [];
  let inShaSection = false;
  for (const rawLine of raw.replace(/\r\n/g, "\n").split("\n")) {
    const trimmed = rawLine.trim();
    if (/^#{1,4}\s*SHA-256/i.test(trimmed)) {
      inShaSection = true;
      continue;
    }
    if (inShaSection) {
      if (trimmed.startsWith("#")) inShaSection = false;
      else continue;
    }
    if (!trimmed || trimmed.startsWith("```")) continue;
    const cleaned = trimmed
      .replace(/^#{1,6}\s+/, "")
      .replace(/^[-*]\s+/, "• ")
      .replace(/\*\*(.*?)\*\*/g, "$1")
      .replace(/`([^`]+)`/g, "$1");
    lines.push(cleaned);
  }
  return lines;
}

export default function QmartOpenCoreReleasePage() {
  const { locale, t } = useI18n();
  const isZh = locale.startsWith("zh");

  const [latest, setLatest] = useState<QmartLatestRelease | null>(null);
  const [categories, setCategories] = useState<AppsHomeData["categories"]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [errorText, setErrorText] = useState<string | null>(null);
  const [copiedSha, setCopiedSha] = useState(false);
  const copyTimerRef = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (copyTimerRef.current !== null) {
        window.clearTimeout(copyTimerRef.current);
      }
    };
  }, []);

  useEffect(() => {
    let active = true;
    Promise.all([
      fetchQmartLatest().catch((err) => {
        if (active) {
          setErrorText(
            err instanceof Error
              ? err.message
              : isZh
                ? "获取最新版本信息失败，可前往 GitHub Releases 查看发布记录。"
                : "Unable to load latest release metadata; view releases on GitHub below."
          );
        }
        return null;
      }),
      apiFetch<AppsHomeData>("/api/v1/store/apps-home?device=all").catch(() => null),
    ]).then(([rel, home]) => {
      if (!active) return;
      if (rel) setLatest(rel);
      if (home) setCategories(home.categories);
      setLoading(false);
    });
    return () => {
      active = false;
    };
  }, [isZh]);

  const handleRefresh = async () => {
    if (refreshing) return;
    setRefreshing(true);
    setErrorText(null);
    try {
      const rel = await fetchQmartLatest(true);
      setLatest(rel);
    } catch (err) {
      setErrorText(err instanceof Error ? err.message : isZh ? "刷新最新版本失败" : "Failed to refresh release");
    } finally {
      setRefreshing(false);
    }
  };

  const handleCopySha = async () => {
    if (!latest?.sha256) return;
    try {
      await navigator.clipboard.writeText(latest.sha256);
      setCopiedSha(true);
      if (copyTimerRef.current !== null) window.clearTimeout(copyTimerRef.current);
      copyTimerRef.current = window.setTimeout(() => {
        setCopiedSha(false);
        copyTimerRef.current = null;
      }, 2000);
    } catch {
      // ignore clipboard errors
    }
  };

  const noteLines = useMemo(() => cleanReleaseNotes(latest?.release_notes || ""), [latest?.release_notes]);
  const releasesPageUrl = safeExternalUrl(latest?.html_url) || FALLBACK_RELEASES_URL;

  return (
    <StoreShell activeNav="download" categories={categories}>
      {errorText && <div className="alert alert-error">{errorText}</div>}

      <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
        {/* Unified Qmart Open Core Hero Container */}
        <section className="panel detail-hero-card detail-featured-hero qmart-dl-hero">
          <div className="qmart-dl-hero-glow" aria-hidden="true" />
          <div className="panel-body detail-featured-body" style={{ color: "#ffffff" }}>
            <div className="detail-hero-topbar">
              <Link href="/" className="hero-glass-pill">
                <AxIcon name="arrowLeft" size={14} />
                <span>{t("backToStore")}</span>
              </Link>
              <span className="hero-glass-pill" style={{ cursor: "default" }}>
                HarmonyOS · OpenHarmony / Oniro · Apache-2.0
              </span>
            </div>

            <div className="detail-hero-main">
              <div className="detail-hero-identity">
                <div
                  className="squircle detail-hero-icon has-img"
                  style={{
                    boxShadow: "0 12px 32px rgba(0, 0, 0, 0.36), 0 0 0 1px rgba(255, 255, 255, 0.22)",
                  }}
                >
                  <img src="/qmart-logo.png" alt="Qmart Open Core" />
                </div>

                <div style={{ minWidth: 0, flex: 1 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                    <h1
                      className="detail-hero-title"
                      style={{ color: "#ffffff", textShadow: "0 2px 12px rgba(0, 0, 0, 0.3)" }}
                    >
                      Qmart Open Core
                    </h1>
                    <span className="badge-platinum">
                      <AxIcon name="shield" size={13} />
                      {isZh ? "全球开源目录版" : "Open-Source Catalog"}
                    </span>
                    {latest?.version_name && (
                      <span
                        className="ax-badge"
                        style={{
                          background: "rgba(255, 255, 255, 0.2)",
                          color: "#ffffff",
                          border: "1px solid rgba(255, 255, 255, 0.32)",
                          backdropFilter: "blur(8px)",
                        }}
                      >
                        v{latest.version_name}
                      </span>
                    )}
                  </div>

                  <p style={{ margin: "8px 0 12px", color: "rgba(255, 255, 255, 0.9)", fontSize: 14, lineHeight: 1.55 }}>
                    {isZh
                      ? "独立开源的鸿蒙生态应用目录（Apache-2.0）— 商用 HarmonyOS 按当前区域匹配华为官方 AppGallery 与 AppTest 渠道，OpenHarmony / Oniro 支持官方原生发行版与源码构建。"
                      : "Independent Apache-2.0 open-source catalog client — connects commercial HarmonyOS users to regionally available Huawei AppGallery and AppTest listings, and supports OpenHarmony / Oniro native builds."}
                  </p>

                  <div style={{ display: "flex", gap: 14, flexWrap: "wrap", fontSize: 12.5, color: "rgba(255, 255, 255, 0.84)", alignItems: "center" }}>
                    <span>
                      {isZh ? "包名：" : "Bundle ID: "}
                      <strong style={{ color: "#ffffff", fontFamily: "monospace" }}>org.qmart.opencore</strong>
                    </span>
                    <span>
                      {isZh ? "开源协议：" : "License: "}
                      <strong style={{ color: "#ffffff" }}>Apache-2.0</strong>
                    </span>
                    {latest?.published_at && (
                      <span>
                        {isZh ? "发布时间：" : "Released: "}
                        {formatPublishDate(latest.published_at)}
                      </span>
                    )}
                    <a
                      href={OPEN_CORE_REPO_URL}
                      target="_blank"
                      rel="noopener noreferrer"
                      style={{ color: "#ffffff", display: "inline-flex", alignItems: "center", gap: 4, textDecoration: "underline" }}
                    >
                      <AxIcon name="github" size={13} />
                      llnode/qmart-open-core
                    </a>
                  </div>
                </div>
              </div>

              <div className="detail-hero-actions">
                <a
                  href={releasesPageUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="button button-primary detail-hero-cta-primary"
                  style={{ height: 44, padding: "0 20px", borderRadius: 11, justifyContent: "center" }}
                >
                  <AxIcon name="github" size={16} />
                  <span>
                    {loading
                      ? isZh
                        ? "正在同步最新 Release..."
                        : "Fetching latest..."
                      : latest?.version_name
                        ? `${isZh ? "查看 Open Core 发布版" : "Open Core Releases"} · v${latest.version_name}`
                        : isZh
                          ? "前往 GitHub Releases"
                          : "View GitHub Releases"}
                  </span>
                </a>

                <a
                  href={OPEN_CORE_REPO_URL}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="button"
                  style={{
                    height: 36,
                    borderRadius: 11,
                    justifyContent: "center",
                    background: "rgba(255, 255, 255, 0.16)",
                    color: "#ffffff",
                    borderColor: "rgba(255, 255, 255, 0.32)",
                    backdropFilter: "blur(10px)",
                  }}
                >
                  <AxIcon name="external" size={14} />
                  <span>{isZh ? "浏览开源仓库与文档" : "Browse Source & Docs"}</span>
                </a>

                <span style={{ fontSize: 11, color: "rgba(255, 255, 255, 0.8)", textAlign: "center" }}>
                  {isZh
                    ? "同步自 GitHub llnode/qmart-open-core 官方仓库"
                    : "Synced from GitHub llnode/qmart-open-core"}
                </span>
              </div>
            </div>
          </div>
        </section>

        {/* Two-column Guide + Release Notes */}
        <div className="qmart-dl-grid">
          <section className="panel">
            <div className="panel-header">
              <div>
                <h2>{isZh ? "获取与分发指引" : "Official Distribution & Build Guide"}</h2>
                <p>{isZh ? "面向商用 HarmonyOS 官方渠道与 OpenHarmony / Oniro 开源系统" : "Official AppGallery / AppTest routing and OpenHarmony / Oniro builds"}</p>
              </div>
            </div>
            <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
              <div className="qmart-dl-step">
                <span className="qmart-dl-step-num">1</span>
                <div>
                  <strong>{isZh ? "商用 HarmonyOS：官方 AppGallery / AppTest 渠道" : "Commercial HarmonyOS: AppGallery & AppTest"}</strong>
                  <p>
                    {isZh
                      ? "在网页目录或 Qmart Open Core 客户端中浏览精选开源应用，系统将根据当前所在国家/地区自动展示可用的华为官方 AppGallery 或 AppTest 链接，点击直达官方渠道获取。"
                      : "Browse open-source apps via the web catalog or Qmart Open Core client. Listings are matched to your IP region and redirect directly to official Huawei AppGallery or AppTest pages."}
                  </p>
                </div>
              </div>

              <div className="qmart-dl-step">
                <span className="qmart-dl-step-num">2</span>
                <div>
                  <strong>{isZh ? "OpenHarmony / Oniro：官方开源发布与源码构建" : "OpenHarmony / Oniro: Releases & Source Builds"}</strong>
                  <p>
                    {isZh
                      ? "OpenHarmony 与 Oniro 用户可前往 GitHub llnode/qmart-open-core Releases 查看官方发布说明，或参考仓库 README 与构建文档从源码自行编译运行。"
                      : "OpenHarmony and Oniro users can obtain official releases from GitHub llnode/qmart-open-core Releases or build directly from source following the repository README."}
                  </p>
                </div>
              </div>

              <div className="qmart-dl-step">
                <span className="qmart-dl-step-num">3</span>
                <div>
                  <strong>{isZh ? "开放治理与开发者收录" : "Open Governance & Developer Submissions"}</strong>
                  <p>
                    {isZh
                      ? "Qmart Open Core 采用独立 Apache-2.0 开源许可。开发者可通过开发者控制台或 GitHub Actions OIDC 工作流维护应用资料与官方商店区域分发链接。"
                      : "Qmart Open Core is independently maintained under the Apache-2.0 license. Maintainers can manage catalog entries and regional AppGallery / AppTest URLs via the Developer Console or GitHub Actions OIDC."}
                  </p>
                </div>
              </div>
            </div>
          </section>

          <section className="panel">
            <div className="panel-header">
              <div>
                <h2>{isZh ? "版本信息与更新日志" : "Release Notes & Verification"}</h2>
                <p>
                  {latest
                    ? `v${latest.version_name}${latest.version_code ? ` (code ${latest.version_code})` : ""}`
                    : isZh
                      ? "正在同步 GitHub 最新发布..."
                      : "Syncing latest GitHub release..."}
                </p>
              </div>
              <button
                type="button"
                className="icon-button"
                disabled={refreshing}
                onClick={handleRefresh}
              >
                <AxIcon name="refresh" size={13} />
                <span>{refreshing ? (isZh ? "同步中..." : "Syncing...") : isZh ? "检查最新版本" : "Check Latest"}</span>
              </button>
            </div>
            <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
              {latest?.sha256 && (
                <div className="qmart-sha-box">
                  <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }}>
                    <span style={{ fontSize: 11.5, fontWeight: 600, color: "var(--muted)" }}>SHA-256</span>
                    <button type="button" className="icon-button" style={{ height: 26, fontSize: 11 }} onClick={handleCopySha}>
                      {copiedSha ? (isZh ? "已复制" : "Copied") : isZh ? "复制校验值" : "Copy"}
                    </button>
                  </div>
                  <code>{latest.sha256}</code>
                </div>
              )}

              {noteLines.length > 0 ? (
                <div style={{ display: "flex", flexDirection: "column", gap: 7, fontSize: 13, lineHeight: 1.6, color: "var(--muted)" }}>
                  {noteLines.map((line, i) => (
                    <p
                      key={i}
                      style={{
                        margin: 0,
                        color: i === 0 ? "var(--text)" : "var(--muted)",
                        fontWeight: i === 0 ? 600 : 400,
                      }}
                    >
                      {line}
                    </p>
                  ))}
                </div>
              ) : (
                <p style={{ margin: 0, fontSize: 13, color: "var(--muted)" }}>
                  {loading
                    ? isZh
                      ? "正在加载最新更新说明..."
                      : "Loading release notes..."
                    : isZh
                      ? "暂无更新说明，可前往 GitHub llnode/qmart-open-core Releases 查看完整历史版本。"
                      : "No release notes available. Visit GitHub llnode/qmart-open-core Releases for full version history."}
                </p>
              )}
            </div>
          </section>
        </div>
      </div>
    </StoreShell>
  );
}

"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  apiFetch,
  AppsHomeData,
  fetchQmartLatest,
  formatBytes,
  QmartLatestRelease,
} from "@/lib/api";
import StoreShell from "@/components/StoreShell";
import { AxIcon } from "@/components/UiControls";
import { useI18n } from "@/lib/i18n";

const FALLBACK_RELEASES_URL = "https://github.com/llnode/qmart/releases/latest";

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

export default function QmartDownloadPage() {
  const { locale, t } = useI18n();
  const isZh = locale.startsWith("zh");

  const [latest, setLatest] = useState<QmartLatestRelease | null>(null);
  const [categories, setCategories] = useState<AppsHomeData["categories"]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [errorText, setErrorText] = useState<string | null>(null);
  const [copiedSha, setCopiedSha] = useState(false);

  useEffect(() => {
    let active = true;
    Promise.all([
      fetchQmartLatest().catch((err) => {
        if (active) {
          setErrorText(err instanceof Error ? err.message : isZh ? "获取最新版本信息失败，可前往 GitHub Releases 下载。" : "Unable to load latest release metadata; use GitHub Releases below.");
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
      setTimeout(() => setCopiedSha(false), 2000);
    } catch {
      // ignore clipboard errors
    }
  };

  const noteLines = useMemo(() => cleanReleaseNotes(latest?.release_notes || ""), [latest?.release_notes]);
  const directDownloadUrl = latest?.asset_url || FALLBACK_RELEASES_URL;
  const releasesPageUrl = latest?.html_url || FALLBACK_RELEASES_URL;

  return (
    <StoreShell activeNav="download" categories={categories}>
      {errorText && <div className="alert alert-error">{errorText}</div>}

      <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
        {/* Unified Official Qmart Download Hero Container */}
        <section className="panel detail-hero-card detail-featured-hero qmart-dl-hero">
          <div className="qmart-dl-hero-glow" aria-hidden="true" />
          <div className="panel-body detail-featured-body" style={{ color: "#ffffff" }}>
            <div className="detail-hero-topbar">
              <Link href="/" className="hero-glass-pill">
                <AxIcon name="arrowLeft" size={14} />
                <span>{t("backToStore")}</span>
              </Link>
              <span className="hero-glass-pill" style={{ cursor: "default" }}>
                HarmonyOS NEXT · Phone / Tablet / PC 2in1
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
                  <img src="/qmart-logo.png" alt="Qmart" />
                </div>

                <div style={{ minWidth: 0, flex: 1 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                    <h1
                      className="detail-hero-title"
                      style={{ color: "#ffffff", textShadow: "0 2px 12px rgba(0, 0, 0, 0.3)" }}
                    >
                      Qmart
                    </h1>
                    <span className="badge-platinum">
                      <AxIcon name="shield" size={13} />
                      {isZh ? "官方鸿蒙客户端" : "Official Client"}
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
                      ? "原生鸿蒙应用商店客户端 — 发现优质开源与独立鸿蒙应用、一键获取更新与端侧签装体验。"
                      : "Native HarmonyOS NEXT app store client — discover indie & open-source HarmonyOS apps, track updates, and sideload seamlessly."}
                  </p>

                  <div style={{ display: "flex", gap: 14, flexWrap: "wrap", fontSize: 12.5, color: "rgba(255, 255, 255, 0.84)", alignItems: "center" }}>
                    <span>
                      {isZh ? "包格式：" : "Package: "}
                      <strong style={{ color: "#ffffff" }}>HAP ({isZh ? "未签名" : "Unsigned"})</strong>
                    </span>
                    {latest && latest.asset_size > 0 && (
                      <span>
                        {isZh ? "大小：" : "Size: "}
                        <strong style={{ color: "#ffffff" }}>{formatBytes(latest.asset_size)}</strong>
                      </span>
                    )}
                    {latest?.published_at && (
                      <span>
                        {isZh ? "发布时间：" : "Released: "}
                        {formatPublishDate(latest.published_at)}
                      </span>
                    )}
                    <a
                      href="https://github.com/llnode/qmart"
                      target="_blank"
                      rel="noreferrer"
                      style={{ color: "#ffffff", display: "inline-flex", alignItems: "center", gap: 4, textDecoration: "underline" }}
                    >
                      <AxIcon name="github" size={13} />
                      llnode/qmart
                    </a>
                  </div>
                </div>
              </div>

              <div className="detail-hero-actions">
                <a
                  href={directDownloadUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="button button-primary detail-hero-cta-primary"
                  style={{ height: 44, padding: "0 20px", borderRadius: 11, justifyContent: "center" }}
                >
                  <AxIcon name="download" size={16} />
                  <span>
                    {loading
                      ? isZh
                        ? "正在获取最新版本..."
                        : "Fetching latest..."
                      : latest?.version_name
                        ? `${isZh ? "下载 Qmart" : "Download Qmart"} · v${latest.version_name}`
                        : isZh
                          ? "前往下载 Qmart"
                          : "Download Qmart"}
                  </span>
                </a>

                <a
                  href={releasesPageUrl}
                  target="_blank"
                  rel="noreferrer"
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
                  <AxIcon name="github" size={14} />
                  <span>{isZh ? "查看 GitHub Releases" : "View GitHub Releases"}</span>
                </a>

                <span style={{ fontSize: 11, color: "rgba(255, 255, 255, 0.8)", textAlign: "center" }}>
                  {latest?.asset_name
                    ? `${latest.asset_name}${latest.asset_size ? ` · ${formatBytes(latest.asset_size)}` : ""}`
                    : isZh
                      ? "同步自 GitHub llnode/qmart 官方发布"
                      : "Synced from GitHub llnode/qmart releases"}
                </span>
              </div>
            </div>
          </div>
        </section>

        {/* Two-column Guide + Checksum / Changelog */}
        <div className="qmart-dl-grid">
          <section className="panel">
            <div className="panel-header">
              <div>
                <h2>{isZh ? "如何安装 Qmart（HarmonyOS NEXT）" : "How to Install Qmart"}</h2>
                <p>{isZh ? "支持手机、平板与 PC / 2in1 原生自适应界面" : "Native adaptive UI for Phone, Tablet, and PC / 2in1"}</p>
              </div>
            </div>
            <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
              <div className="qmart-dl-step">
                <span className="qmart-dl-step-num">1</span>
                <div>
                  <strong>{isZh ? "下载最新 HAP 安装包" : "Download the latest .hap package"}</strong>
                  <p>
                    {isZh
                      ? "点击上方主按钮直接下载最新未签名 HAP 安装包（同步自 GitHub llnode/qmart 官方 Release）。"
                      : "Click the download button above to get the latest unsigned .hap package synced from llnode/qmart releases."}
                  </p>
                </div>
              </div>

              <div className="qmart-dl-step">
                <span className="qmart-dl-step-num">2</span>
                <div>
                  <strong>{isZh ? "端侧签装或 HDC 签名安装" : "Sign & sideload on your HarmonyOS device"}</strong>
                  <p>
                    {isZh
                      ? "在鸿蒙设备上使用端侧自签安装工具，或在电脑端通过 DevEco Studio / 签名工具签名后使用 hdc 安装。"
                      : "Sign and install on-device with a HarmonyOS sideloading tool, or sign via DevEco Studio and install via hdc."}
                  </p>
                </div>
              </div>

              <div className="qmart-dl-step">
                <span className="qmart-dl-step-num">3</span>
                <div>
                  <strong>{isZh ? "应用内自动检测后续更新" : "Stay updated right inside Qmart"}</strong>
                  <p>
                    {isZh
                      ? "安装完成后，可在 Qmart 客户端「设置」中随时检查新版本、同步已装应用更新提醒并浏览精选专题。"
                      : "Once installed, Qmart automatically checks for client & app updates and lets you browse curated HarmonyOS picks."}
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
                    ? `v${latest.version_name} (code ${latest.version_code})`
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
                      ? "暂无更新说明，可前往 GitHub Releases 查看完整历史版本。"
                      : "No release notes available. Visit GitHub Releases for full version history."}
                </p>
              )}
            </div>
          </section>
        </div>
      </div>
    </StoreShell>
  );
}

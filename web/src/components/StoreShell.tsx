"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { CategoryCountItem, DeviceType, fetchQmartLatest, QmartLatestRelease } from "@/lib/api";
import { AxIcon } from "./UiControls";
import { useTheme } from "@/lib/theme";
import { QMART_LANGUAGES, useI18n } from "@/lib/i18n";
import { fetchPushStatus, getWebPushActive, isWebPushSupported, PushStatusData } from "@/lib/webpush";
import UpdatePushModal from "./UpdatePushModal";

export const OFFICIAL_CATEGORIES = [
  "效率工具",
  "影音娱乐",
  "社交通讯",
  "阅读资讯",
  "开发调试",
  "系统增强",
  "生活服务",
  "游戏",
];

interface StoreShellProps {
  activeNav: "apps" | "explore" | "category" | "detail" | "download" | "privacy" | "terms";
  activeCategory?: string;
  categories?: CategoryCountItem[];
  deviceFilter?: "" | DeviceType;
  onDeviceChange?: (dev: "" | DeviceType) => void;
  searchValue?: string;
  onSearchSubmit?: (q: string) => void;
  children: React.ReactNode;
}

export default function StoreShell({
  activeNav,
  activeCategory,
  categories,
  deviceFilter = "",
  onDeviceChange,
  searchValue = "",
  onSearchSubmit,
  children,
}: StoreShellProps) {
  const router = useRouter();
  const { dark, toggleTheme } = useTheme();
  const { choice, locale, setChoice, t, tCategory } = useI18n();
  const privacyLabel = locale.startsWith("zh") ? "隐私政策" : "Privacy Policy";
  const termsLabel = locale.startsWith("zh") ? "使用条款" : "Terms of Service";
  const dmcaLabel = locale.startsWith("zh") ? "DMCA / 下架通道" : "DMCA / Takedown";
  const [localSearch, setLocalSearch] = useState(searchValue);
  const [pushStatus, setPushStatus] = useState<PushStatusData | null>(null);
  const [pushModalOpen, setPushModalOpen] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [qmartLatest, setQmartLatest] = useState<QmartLatestRelease | null>(null);
  const mobileMenuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setLocalSearch(searchValue);
  }, [searchValue]);

  useEffect(() => {
    fetchPushStatus()
      .then((st) => {
        setPushStatus(st);
      })
      .catch(async () => {
        if (isWebPushSupported()) {
          const active = await getWebPushActive().catch(() => false);
          if (active) {
            setPushStatus({
              configured: true,
              client_id: "",
              channel: "webpush",
              enabled: true,
              endpoint_host: "",
              meow_nickname: "",
              meow_verified: false,
              watched_count: 0,
            });
          }
        }
      });
    fetchQmartLatest().then(setQmartLatest).catch(() => {});
  }, []);

  useEffect(() => {
    if (!mobileMenuOpen) return;
    const onPointerDown = (e: PointerEvent) => {
      if (!mobileMenuRef.current?.contains(e.target as Node)) {
        setMobileMenuOpen(false);
      }
    };
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") setMobileMenuOpen(false);
    };
    document.addEventListener("pointerdown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("pointerdown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [mobileMenuOpen]);

  const pushOn = Boolean(
    pushStatus?.configured &&
      pushStatus.enabled &&
      (pushStatus.channel === "meow" || pushStatus.channel === "webpush")
  );
  const pushBadgeLabel =
    pushOn && pushStatus?.channel === "meow"
      ? "MeoW 已开启"
      : pushOn
        ? "已订阅推送"
        : "更新推送";

  const countMap = new Map<string, number>();
  (categories || []).forEach((c) => countMap.set(c.name, c.count));

  const submitSearch = (e?: React.FormEvent) => {
    e?.preventDefault();
    const trimmed = localSearch.trim();
    if (onSearchSubmit) {
      onSearchSubmit(trimmed);
    } else if (trimmed) {
      router.push(`/?q=${encodeURIComponent(trimmed)}`);
    } else {
      router.push("/");
    }
  };

  return (
    <div className="store-desktop-shell">
      {/* PC / 2in1 AppGallery Left Navigation Rail */}
      <aside className="store-rail">
        <div className="store-rail-brand">
          <Link href="/" className="brand-mark">
            <img src="/qmart-logo.png" alt="Qmart" className="logo-img" />
            <span className="brand-name">Qmart</span>
            <span className="admin-tag">NEXT</span>
          </Link>
        </div>

        <nav className="store-rail-nav">
          <div className="store-rail-section">
            <Link
              href="/"
              className={`store-rail-item ${activeNav === "apps" ? "active" : ""}`}
            >
              <span style={{ display: "inline-flex", alignItems: "center", gap: 9 }}>
                <AxIcon name="apps" size={16} />
                {t("appsHome")}
              </span>
            </Link>
            <Link
              href="/?view=explore"
              className={`store-rail-item ${activeNav === "explore" ? "active" : ""}`}
            >
              <span style={{ display: "inline-flex", alignItems: "center", gap: 9 }}>
                <AxIcon name="star" size={16} />
                {t("explore")}
              </span>
            </Link>
          </div>

          <div className="store-rail-section">
            <span className="store-rail-label">{t("categories")}</span>
            {OFFICIAL_CATEGORIES.map((cat) => {
              const isAct = activeNav === "category" && activeCategory === cat;
              const cnt = countMap.get(cat);
              return (
                <Link
                  key={cat}
                  href={`/categories/${encodeURIComponent(cat)}`}
                  className={`store-rail-item ${isAct ? "active" : ""}`}
                >
                  <span>{tCategory(cat)}</span>
                  {cnt !== undefined && <span className="store-rail-count">{cnt}</span>}
                </Link>
              );
            })}
          </div>
        </nav>

        <div className="store-rail-footer">
          <Link
            href="/download"
            className={`store-rail-download-card ${activeNav === "download" ? "active" : ""}`}
          >
            <img src="/qmart-logo.png" alt="Qmart" className="store-rail-download-logo" />
            <div style={{ flex: 1, minWidth: 0 }}>
              <div className="store-rail-download-title">{t("downloadQmart")}</div>
              <div className="store-rail-download-meta">
                HarmonyOS · {qmartLatest ? `v${qmartLatest.version_name}` : "HAP"}
              </div>
            </div>
            <AxIcon name="download" size={15} />
          </Link>

          <Link href="/developer" className="store-rail-item">
            <span style={{ display: "inline-flex", alignItems: "center", gap: 9 }}>
              <AxIcon name="upload" size={15} />
              {t("developerConsole")}
            </span>
          </Link>
          <Link href="/admin" className="store-rail-item">
            <span style={{ display: "inline-flex", alignItems: "center", gap: 9 }}>
              <AxIcon name="shield" size={15} />
              {t("adminConsole")}
            </span>
          </Link>
          <Link
            href="/open-core/terms"
            className={`store-rail-item ${activeNav === "terms" ? "active" : ""}`}
            style={{ fontSize: 12.5, color: activeNav === "terms" ? undefined : "var(--muted)" }}
          >
            <span style={{ display: "inline-flex", alignItems: "center", gap: 9 }}>
              <AxIcon name="shield" size={14} />
              {termsLabel}
            </span>
          </Link>
          <Link
            href="/open-core/privacy"
            className={`store-rail-item ${activeNav === "privacy" ? "active" : ""}`}
            style={{ fontSize: 12.5, color: activeNav === "privacy" ? undefined : "var(--muted)" }}
          >
            <span style={{ display: "inline-flex", alignItems: "center", gap: 9 }}>
              <AxIcon name="lock" size={14} />
              {privacyLabel}
            </span>
          </Link>
          <Link
            href="/dmca"
            className="store-rail-item"
            style={{ fontSize: 12.5, color: "var(--muted)" }}
          >
            <span style={{ display: "inline-flex", alignItems: "center", gap: 9 }}>
              <AxIcon name="book" size={14} />
              {dmcaLabel}
            </span>
          </Link>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="store-desktop-main">
        <header className="store-desktop-topbar">
          <Link href="/" className="topbar-mobile-brand" aria-label="Qmart">
            <img src="/qmart-logo.png" alt="Qmart" />
          </Link>

          <form onSubmit={submitSearch} className="topbar-search-form">
            <div className="search-box topbar-search-box">
              <button
                type="submit"
                className="topbar-search-icon-btn"
                aria-label={t("search")}
              >
                <AxIcon name="search" size={14} />
              </button>
              <input
                placeholder={t("searchPlaceholder")}
                value={localSearch}
                onChange={(e) => setLocalSearch(e.target.value)}
              />
              {localSearch && (
                <button
                  type="button"
                  onClick={() => {
                    setLocalSearch("");
                    onSearchSubmit?.("");
                  }}
                  style={{ border: 0, background: "transparent", color: "var(--faint)", cursor: "pointer", padding: "0 4px" }}
                  aria-label="Clear search"
                >
                  ×
                </button>
              )}
            </div>
            <button type="submit" className="button topbar-search-submit">
              {t("search")}
            </button>
          </form>

          {/* Desktop full toolbar */}
          <div className="topbar-actions topbar-actions-desktop">
            {onDeviceChange && (
              <div className="segmented">
                {(
                  [
                    ["", t("allDevices")],
                    ["phone", t("phone")],
                    ["tablet", t("tablet")],
                    ["pc_2in1", t("pc2in1")],
                  ] as ["" | DeviceType, string][]
                ).map(([val, lbl]) => (
                  <button
                    key={val || "all"}
                    type="button"
                    className={deviceFilter === val ? "active" : ""}
                    onClick={() => onDeviceChange(val)}
                  >
                    {lbl}
                  </button>
                ))}
              </div>
            )}

            <select
              aria-label={t("language")}
              className="lang-select"
              value={choice}
              onChange={(e) => setChoice(e.target.value)}
            >
              {QMART_LANGUAGES.map((opt) => (
                <option key={opt.tag} value={opt.tag}>
                  {opt.name}
                </option>
              ))}
            </select>

            <button
              type="button"
              className="icon-button"
              onClick={() => setPushModalOpen(true)}
              title="配置 MeoW / WebPush 应用更新推送提醒"
              style={pushOn ? { borderColor: "var(--blue)", color: "var(--blue)" } : undefined}
            >
              <AxIcon name="bell" size={14} />
              <span>{pushBadgeLabel}</span>
            </button>

            <button type="button" className="icon-button" onClick={toggleTheme}>
              <AxIcon name={dark ? "sun" : "moon"} size={14} />
              <span>{dark ? t("lightMode") : t("darkMode")}</span>
            </button>

            {!onDeviceChange && (
              <Link
                href="/download"
                className={`icon-button topbar-download-btn ${activeNav === "download" ? "active" : ""}`}
              >
                <AxIcon name="download" size={14} />
                <span>{t("downloadQmart")}</span>
              </Link>
            )}

            <Link href="/developer" className="button button-primary" style={{ height: 32 }}>
              <AxIcon name="plus" size={14} />
              {t("uploadApp")}
            </Link>
          </div>

          {/* Mobile compact single-row action icons + collapsible settings/filter popover */}
          <div className="topbar-actions-mobile" ref={mobileMenuRef}>
            <button
              type="button"
              className="icon-button topbar-mobile-icon-btn"
              onClick={toggleTheme}
              title={dark ? t("lightMode") : t("darkMode")}
              aria-label={dark ? t("lightMode") : t("darkMode")}
            >
              <AxIcon name={dark ? "sun" : "moon"} size={15} />
            </button>

            <Link
              href="/developer"
              className="button button-primary topbar-mobile-icon-btn"
              title={t("uploadApp")}
              aria-label={t("uploadApp")}
            >
              <AxIcon name="plus" size={15} />
            </Link>

            <button
              type="button"
              className={`icon-button topbar-mobile-icon-btn ${mobileMenuOpen ? "active" : ""}`}
              onClick={() => setMobileMenuOpen((v) => !v)}
              aria-label="Filters and preferences"
              aria-expanded={mobileMenuOpen}
              title={t("language")}
            >
              <AxIcon name="sliders" size={15} />
              {(Boolean(deviceFilter) || pushOn) && <span className="topbar-mobile-dot" />}
            </button>

            {mobileMenuOpen && (
              <div className="topbar-mobile-popover" role="dialog" aria-label="Store options">
                {onDeviceChange && (
                  <div className="topbar-mobile-popover-group">
                    <span className="topbar-mobile-popover-label">{t("allDevices")}</span>
                    <div className="topbar-mobile-device-grid">
                      {(
                        [
                          ["", t("allDevices")],
                          ["phone", t("phone")],
                          ["tablet", t("tablet")],
                          ["pc_2in1", t("pc2in1")],
                        ] as ["" | DeviceType, string][]
                      ).map(([val, lbl]) => (
                        <button
                          key={val || "all"}
                          type="button"
                          className={`topbar-mobile-chip ${deviceFilter === val ? "active" : ""}`}
                          onClick={() => {
                            onDeviceChange(val);
                            setMobileMenuOpen(false);
                          }}
                        >
                          {lbl}
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                <div className="topbar-mobile-popover-group">
                  <span className="topbar-mobile-popover-label">{t("language")}</span>
                  <select
                    aria-label={t("language")}
                    className="lang-select"
                    style={{ width: "100%", maxWidth: "none" }}
                    value={choice}
                    onChange={(e) => {
                      setChoice(e.target.value);
                      setMobileMenuOpen(false);
                    }}
                  >
                    {QMART_LANGUAGES.map((opt) => (
                      <option key={opt.tag} value={opt.tag}>
                        {opt.name}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="topbar-mobile-popover-group">
                  <button
                    type="button"
                    className="icon-button"
                    onClick={() => {
                      setMobileMenuOpen(false);
                      setPushModalOpen(true);
                    }}
                    style={{
                      width: "100%",
                      justifyContent: "space-between",
                      height: 36,
                      borderColor: pushOn ? "var(--blue)" : undefined,
                      color: pushOn ? "var(--blue)" : "var(--text)",
                    }}
                  >
                    <span style={{ display: "inline-flex", alignItems: "center", gap: 7 }}>
                      <AxIcon name="bell" size={14} />
                      <span>{pushOn ? pushBadgeLabel : "更新推送（MeoW / WebPush）"}</span>
                    </span>
                    <span style={{ fontSize: 11, color: pushOn ? "var(--blue)" : "var(--faint)" }}>
                      {pushOn ? (pushStatus?.channel === "meow" ? "MeoW" : "ON") : "设置"}
                    </span>
                  </button>
                </div>

                <div className="topbar-mobile-popover-group">
                  <Link
                    href="/download"
                    className="button button-primary"
                    style={{ width: "100%", height: 36, justifyContent: "center" }}
                    onClick={() => setMobileMenuOpen(false)}
                  >
                    <AxIcon name="download" size={14} />
                    <span>
                      {t("downloadQmart")}
                      {qmartLatest ? ` · v${qmartLatest.version_name}` : ""}
                    </span>
                  </Link>
                </div>

                <div className="topbar-mobile-popover-links">
                  <Link href="/developer" className="icon-button" onClick={() => setMobileMenuOpen(false)}>
                    <AxIcon name="upload" size={13} />
                    <span>{t("developerConsole")}</span>
                  </Link>
                  <Link href="/admin" className="icon-button" onClick={() => setMobileMenuOpen(false)}>
                    <AxIcon name="shield" size={13} />
                    <span>{t("adminConsole")}</span>
                  </Link>
                  <Link href="/terms" className="icon-button" onClick={() => setMobileMenuOpen(false)}>
                    <AxIcon name="shield" size={13} />
                    <span>{termsLabel}</span>
                  </Link>
                  <Link href="/privacy" className="icon-button" onClick={() => setMobileMenuOpen(false)}>
                    <AxIcon name="lock" size={13} />
                    <span>{privacyLabel}</span>
                  </Link>
                  <Link href="/dmca" className="icon-button" onClick={() => setMobileMenuOpen(false)}>
                    <AxIcon name="book" size={13} />
                    <span>{dmcaLabel}</span>
                  </Link>
                </div>
              </div>
            )}
          </div>
        </header>

        {/* Mobile Category Quick Strip */}
        <div className="mobile-rail-strip">
          <Link href="/" className={`mobile-rail-pill ${activeNav === "apps" ? "active" : ""}`}>
            {t("appsHome")}
          </Link>
          <Link href="/?view=explore" className={`mobile-rail-pill ${activeNav === "explore" ? "active" : ""}`}>
            {t("explore")}
          </Link>
          <Link
            href="/download"
            className={`mobile-rail-pill mobile-rail-download ${activeNav === "download" ? "active" : ""}`}
          >
            <AxIcon name="download" size={12} />
            <span>{t("downloadQmart")}</span>
          </Link>
          {OFFICIAL_CATEGORIES.map((cat) => (
            <Link
              key={cat}
              href={`/categories/${encodeURIComponent(cat)}`}
              className={`mobile-rail-pill ${activeNav === "category" && activeCategory === cat ? "active" : ""}`}
            >
              {tCategory(cat)}
            </Link>
          ))}
        </div>

        <main className="store-desktop-content">{children}</main>
      </div>

      <UpdatePushModal
        open={pushModalOpen}
        onClose={() => setPushModalOpen(false)}
        onStatusChange={setPushStatus}
      />
    </div>
  );
}

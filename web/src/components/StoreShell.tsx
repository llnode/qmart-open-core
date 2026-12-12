"use client";

/**
 * Qmart Open Core — Primary Public Storefront Shell.
 *
 * Architecture & Privacy Boundaries:
 * - Renders the desktop AppGallery-style navigation rail, sticky search/filter topbar,
 *   and responsive mobile quick strip + popover menu.
 * - Surfaces real-time regional filtering status from `GET /api/v1/region` (ephemeral
 *   country lookup; raw IPs are never stored during browsing).
 * - Privacy-by-design: NEVER eagerly creates `qmart_webpush_client_id` in `localStorage`
 *   on passive page load; `/api/v1/push/status` is queried only if a push ID already exists.
 * - All legal links (desktop rail & mobile popover) consistently route to `/open-core/terms`,
 *   `/open-core/privacy`, and `/dmca`.
 */
import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  CategoryCountItem,
  DeviceType,
  fetchClientRegion,
  fetchQmartLatest,
  QmartLatestRelease,
  RegionInfo,
} from "@/lib/api";
import { AxIcon, LanguageDropdown } from "./UiControls";
import { useTheme } from "@/lib/theme";
import { QMART_LANGUAGES, useI18n } from "@/lib/i18n";
import {
  fetchPushStatus,
  getExistingPushClientId,
  PushStatusData,
} from "@/lib/webpush";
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
  activeNav: "apps" | "explore" | "category" | "detail" | "download" | "privacy" | "terms" | "dmca";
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
  const isZh = locale.startsWith("zh");
  const privacyLabel = isZh ? "隐私政策" : "Privacy Policy";
  const termsLabel = isZh ? "使用条款" : "Terms of Service";
  const dmcaLabel = isZh ? "DMCA / 下架通道" : "DMCA / Takedown";
  const openCoreClientLabel = isZh ? "获取 Open Core" : "Get Open Core";
  const [localSearch, setLocalSearch] = useState(searchValue);
  const [pushStatus, setPushStatus] = useState<PushStatusData | null>(null);
  const [pushModalOpen, setPushModalOpen] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [qmartLatest, setQmartLatest] = useState<QmartLatestRelease | null>(null);
  const [regionInfo, setRegionInfo] = useState<RegionInfo | null>(null);
  const mobileMenuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setLocalSearch(searchValue);
  }, [searchValue]);

  useEffect(() => {
    let active = true;
    const existingPushId = getExistingPushClientId();
    // Keep topbar badge strictly aligned with UpdatePushModal's server-authoritative `configured`
    // state: never fabricate `configured: true` from an orphaned Service Worker subscription alone.
    if (existingPushId) {
      fetchPushStatus(false)
        .then((st) => {
          if (active) setPushStatus(st);
        })
        .catch(() => {
          if (active) setPushStatus(null);
        });
    }
    fetchQmartLatest()
      .then((rel) => {
        if (active) setQmartLatest(rel);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    let active = true;
    fetchClientRegion(locale)
      .then((reg) => {
        if (active) setRegionInfo(reg);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [locale]);

  useEffect(() => {
    if (!mobileMenuOpen) return;
    const onPointerDown = (e: PointerEvent) => {
      const target = e.target as HTMLElement | null;
      if (
        mobileMenuRef.current?.contains(target as Node) ||
        target?.closest?.('[data-lg-dropdown-portal="true"], .lg-lang-menu')
      ) {
        return;
      }
      setMobileMenuOpen(false);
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
      ((pushStatus.channel === "meow" && pushStatus.meow_verified) ||
        pushStatus.channel === "webpush")
  );
  const pushBadgeLabel =
    pushOn && pushStatus?.channel === "meow"
      ? t("meowPushOn")
      : pushOn
        ? t("pushSubscribed")
        : t("pushUpdates");

  const rawCountry = (regionInfo?.country_code || "").trim().toUpperCase();
  const regionDisplayLabel =
    !rawCountry || rawCountry === "UNKNOWN" || rawCountry === "GLOBAL"
      ? t("regionGlobalDefault")
      : rawCountry;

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
            <img src="/qmart-logo.png" alt="Qmart Open Core" className="logo-img" />
            <span className="brand-name">Qmart</span>
            <span className="admin-tag">OPEN CORE</span>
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
            <img src="/qmart-logo.png" alt="Qmart Open Core" className="store-rail-download-logo" />
            <div style={{ flex: 1, minWidth: 0 }}>
              <div className="store-rail-download-title">{openCoreClientLabel}</div>
              <div className="store-rail-download-meta">
                Open Core · {qmartLatest ? `v${qmartLatest.version_name}` : "GitHub"}
              </div>
            </div>
            <AxIcon name="github" size={15} />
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
            className={`store-rail-item ${activeNav === "dmca" ? "active" : ""}`}
            style={{ fontSize: 12.5, color: activeNav === "dmca" ? undefined : "var(--muted)" }}
          >
            <span style={{ display: "inline-flex", alignItems: "center", gap: 9 }}>
              <AxIcon name="book" size={14} />
              {dmcaLabel}
            </span>
          </Link>

          {regionInfo && (
            <div
              title={regionInfo.notice}
              style={{
                marginTop: 4,
                padding: "7px 10px",
                borderRadius: 8,
                background: "var(--surface-2)",
                border: "1px solid var(--border)",
                fontSize: 11,
                lineHeight: 1.45,
                color: "var(--muted)",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }}>
                <strong style={{ color: "var(--text)", fontSize: 11.5 }}>
                  {isZh ? "当前区域" : "Region"}: {regionDisplayLabel}
                </strong>
                <span style={{ color: "var(--success)", fontWeight: 600 }}>Open Core</span>
              </div>
              <div style={{ marginTop: 2 }}>
                {isZh
                  ? "按区域匹配官方 AppGallery / AppTest 渠道"
                  : "Region-matched official store channels"}
              </div>
            </div>
          )}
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

            <LanguageDropdown
              ariaLabel={t("language")}
              value={choice}
              onChange={setChoice}
              options={QMART_LANGUAGES}
            />

            <button
              type="button"
              className="icon-button"
              onClick={() => setPushModalOpen(true)}
              title={t("pushConfigureTitle")}
              style={pushOn ? { borderColor: "var(--blue)", color: "var(--blue)" } : undefined}
            >
              <AxIcon name="bell" size={14} />
              <span>{pushBadgeLabel}</span>
            </button>

            <button type="button" className="icon-button lg-theme-toggle" onClick={(e) => toggleTheme(e)}>
              <span className="lg-theme-icon">
                <AxIcon name={dark ? "sun" : "moon"} size={14} />
              </span>
              <span>{dark ? t("lightMode") : t("darkMode")}</span>
            </button>

            {!onDeviceChange && (
              <Link
                href="/download"
                className={`icon-button topbar-download-btn ${activeNav === "download" ? "active" : ""}`}
              >
                <AxIcon name="github" size={14} />
                <span>{openCoreClientLabel}</span>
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
              className="icon-button topbar-mobile-icon-btn lg-theme-toggle"
              onClick={(e) => toggleTheme(e)}
              title={dark ? t("lightMode") : t("darkMode")}
              aria-label={dark ? t("lightMode") : t("darkMode")}
            >
              <span className="lg-theme-icon">
                <AxIcon name={dark ? "sun" : "moon"} size={15} />
              </span>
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
                  <LanguageDropdown
                    ariaLabel={t("language")}
                    fullWidth
                    value={choice}
                    onChange={(next) => {
                      setChoice(next);
                      setMobileMenuOpen(false);
                    }}
                    options={QMART_LANGUAGES}
                  />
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
                      <span>{pushOn ? pushBadgeLabel : `${t("pushUpdates")} (MeoW / WebPush)`}</span>
                    </span>
                    <span style={{ fontSize: 11, color: pushOn ? "var(--blue)" : "var(--faint)" }}>
                      {pushOn ? (pushStatus?.channel === "meow" ? "MeoW" : "ON") : t("pushSetup")}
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
                    <AxIcon name="github" size={14} />
                    <span>
                      {openCoreClientLabel}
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
                  <Link href="/open-core/terms" className="icon-button" onClick={() => setMobileMenuOpen(false)}>
                    <AxIcon name="shield" size={13} />
                    <span>{termsLabel}</span>
                  </Link>
                  <Link href="/open-core/privacy" className="icon-button" onClick={() => setMobileMenuOpen(false)}>
                    <AxIcon name="lock" size={13} />
                    <span>{privacyLabel}</span>
                  </Link>
                  <Link href="/dmca" className="icon-button" onClick={() => setMobileMenuOpen(false)}>
                    <AxIcon name="book" size={13} />
                    <span>{dmcaLabel}</span>
                  </Link>
                </div>

                {regionInfo && (
                  <div
                    style={{
                      padding: "7px 9px",
                      borderRadius: 8,
                      background: "var(--surface-2)",
                      border: "1px solid var(--border)",
                      fontSize: 11,
                      color: "var(--muted)",
                      lineHeight: 1.45,
                    }}
                  >
                    <strong style={{ color: "var(--text)" }}>
                      {isZh ? "区域" : "Region"}: {regionDisplayLabel}
                    </strong>{" "}
                    ·{" "}
                    {isZh
                      ? "按当前区域匹配官方 AppGallery / AppTest"
                      : "Official regional channels active"}
                  </div>
                )}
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
            <AxIcon name="github" size={12} />
            <span>{openCoreClientLabel}</span>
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

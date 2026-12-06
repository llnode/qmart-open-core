"use client";

import React, { useState } from "react";
import Link from "next/link";
import { AxIcon, IconName } from "./UiControls";
import { useTheme } from "@/lib/theme";
import { QMART_LANGUAGES } from "@/lib/i18n";
import { useConsoleI18n } from "@/lib/consoleI18n";

export function ConsoleAuthBar() {
  const { dark, toggleTheme } = useTheme();
  const { choice, setChoice, t } = useConsoleI18n();

  return (
    <div style={{ display: "flex", alignItems: "center", justifyContent: "flex-end", gap: 8, marginBottom: 14, flexWrap: "wrap" }}>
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
      <button type="button" className="icon-button" onClick={toggleTheme}>
        <AxIcon name={dark ? "sun" : "moon"} size={14} />
        <span>{dark ? t("lightMode") : t("darkMode")}</span>
      </button>
    </div>
  );
}

export interface ConsoleNavItem {
  key: string;
  label: string;
  icon: IconName;
  badge?: number | string;
}

export interface ConsoleNavGroup {
  label: string;
  items: ConsoleNavItem[];
}

interface ConsoleShellProps {
  admin?: boolean;
  portalBadge?: string;
  portalTitle: string;
  workspaceName: string;
  workspaceSubtitle: string;
  workspaceAvatarUrl?: string | null;
  groups: ConsoleNavGroup[];
  activeKey: string;
  onSelect: (key: string) => void;
  onLogout: () => void;
  breadcrumb: string;
  children: React.ReactNode;
}

export default function ConsoleShell({
  admin = false,
  portalBadge,
  portalTitle,
  workspaceName,
  workspaceSubtitle,
  workspaceAvatarUrl,
  groups,
  activeKey,
  onSelect,
  onLogout,
  breadcrumb,
  children,
}: ConsoleShellProps) {
  const [collapsed, setCollapsed] = useState(false);
  const { dark, toggleTheme } = useTheme();
  const { choice, setChoice, t, ct } = useConsoleI18n();

  const initial = (workspaceName || "Q").trim().slice(0, 1).toUpperCase();

  return (
    <div className={`app-shell ${collapsed ? "sidebar-collapsed" : ""}`}>
      <aside className="sidebar">
        <div className="sidebar-top">
          <div className="brand-mark">
            <img src="/qmart-logo.png" alt="Qmart" className="logo-img" />
            <span className="brand-name">Qmart</span>
            {(portalBadge || admin) && (
              <span
                className="admin-tag"
                style={
                  portalBadge && portalBadge !== "Admin"
                    ? { background: "rgba(16, 185, 129, 0.14)", color: "#059669", borderColor: "rgba(16, 185, 129, 0.35)" }
                    : undefined
                }
              >
                {portalBadge || "Admin"}
              </span>
            )}
          </div>
        </div>

        <div className="workspace-card">
          <span className="workspace-avatar">
            {workspaceAvatarUrl ? (
              <img
                src={workspaceAvatarUrl}
                alt={workspaceName}
                style={{ width: "100%", height: "100%", objectFit: "cover" }}
              />
            ) : (
              initial
            )}
          </span>
          <span className="workspace-copy">
            <b title={workspaceName}>{workspaceName}</b>
            <small title={workspaceSubtitle}>{workspaceSubtitle}</small>
          </span>
        </div>

        <nav className="sidebar-nav">
          {groups.map((group) => (
            <div className="nav-group" key={group.label}>
              <span className="nav-label">{group.label}</span>
              {group.items.map((item) => (
                <button
                  key={item.key}
                  type="button"
                  className={`nav-item ${activeKey === item.key ? "active" : ""}`}
                  onClick={() => onSelect(item.key)}
                  title={collapsed ? item.label : undefined}
                >
                  <AxIcon name={item.icon} size={16} />
                  <span className="nav-text">{item.label}</span>
                  {item.badge !== undefined && Number(item.badge) > 0 && (
                    <span className="nav-badge">{item.badge}</span>
                  )}
                </button>
              ))}
            </div>
          ))}
        </nav>

        <div className="sidebar-footer">
          <Link href="/" className="collapse-button">
            <AxIcon name="external" size={15} />
            <span>{t("backToStore")}</span>
          </Link>
          <button type="button" className="collapse-button" onClick={() => setCollapsed((v) => !v)}>
            <AxIcon name={collapsed ? "expand" : "collapse"} size={15} />
            <span>{collapsed ? ct("展开侧栏") : ct("收起侧栏")}</span>
          </button>
        </div>
      </aside>

      <div className="app-main">
        <header className="console-topbar">
          <div className="topbar-left">
            <span className="crumb-root">{portalTitle}</span>
            <span className="crumb-sep">/</span>
            <strong>{breadcrumb}</strong>
          </div>
          <div className="topbar-actions">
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
            <button type="button" className="icon-button" onClick={toggleTheme}>
              <AxIcon name={dark ? "sun" : "moon"} size={14} />
              <span>{dark ? t("lightMode") : t("darkMode")}</span>
            </button>
            <button type="button" className="icon-button" onClick={onLogout}>
              <AxIcon name="logout" size={14} />
              <span>{ct("退出登录")}</span>
            </button>
          </div>
        </header>

        <main className="page-content">{children}</main>
      </div>
    </div>
  );
}

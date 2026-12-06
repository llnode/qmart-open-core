"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import { AppSummary, mediaUrl } from "@/lib/api";
import { useConsoleI18n } from "@/lib/consoleI18n";
import { AxIcon } from "./UiControls";

interface SearchableAppPickerProps {
  apps: AppSummary[];
  selectedIds: number[];
  onChange: (nextIds: number[]) => void;
  multiple?: boolean;
  disabled?: boolean;
  placeholder?: string;
  emptySelectedHint?: string;
  compact?: boolean;
}

export default function SearchableAppPicker({
  apps,
  selectedIds,
  onChange,
  multiple = true,
  disabled = false,
  placeholder,
  emptySelectedHint,
  compact = false,
}: SearchableAppPickerProps) {
  const { ct, tCategory } = useConsoleI18n();
  const resolvedPlaceholder = placeholder ?? ct("输入应用名、包名、分类或开发者搜索添加...");
  const resolvedEmptyHint = emptySelectedHint ?? ct("暂未关联应用");
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const onDocClick = (e: MouseEvent) => {
      if (rootRef.current && !rootRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, []);

  const appById = useMemo(() => {
    const m = new Map<number, AppSummary>();
    for (const a of apps) m.set(a.id, a);
    return m;
  }, [apps]);

  const selectedApps = useMemo(
    () => selectedIds.map((id) => appById.get(id)).filter((a): a is AppSummary => Boolean(a)),
    [selectedIds, appById]
  );

  const candidates = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) {
      // Show top 12 popular / unselected apps when focused without typing yet
      return apps.slice(0, 12);
    }
    const matched: AppSummary[] = [];
    for (const a of apps) {
      if (
        a.name.toLowerCase().includes(q) ||
        a.bundle_name.toLowerCase().includes(q) ||
        a.slug.toLowerCase().includes(q) ||
        a.category.toLowerCase().includes(q) ||
        (a.developer_name || "").toLowerCase().includes(q) ||
        (a.github_repo || "").toLowerCase().includes(q)
      ) {
        matched.push(a);
        if (matched.length >= 20) break;
      }
    }
    return matched;
  }, [apps, query]);

  const toggleSelect = (appId: number) => {
    if (disabled) return;
    if (multiple) {
      const exists = selectedIds.includes(appId);
      const next = exists ? selectedIds.filter((x) => x !== appId) : [...selectedIds, appId];
      onChange(next);
      if (!exists) setQuery("");
    } else {
      onChange([appId]);
      setQuery("");
      setOpen(false);
    }
  };

  const removeId = (appId: number) => {
    if (disabled) return;
    onChange(selectedIds.filter((x) => x !== appId));
  };

  return (
    <div
      ref={rootRef}
      style={{
        display: "flex",
        flexDirection: "column",
        gap: compact ? 8 : 10,
        position: "relative",
        width: "100%",
      }}
    >
      {/* Selected chips bar (only shows chosen apps, never dumps 600 buttons!) */}
      <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap", minHeight: 28 }}>
        {selectedApps.length === 0 ? (
          <span style={{ fontSize: 12, color: "var(--faint)" }}>{resolvedEmptyHint}</span>
        ) : (
          selectedApps.map((app) => (
            <span
              key={app.id}
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: 6,
                height: compact ? 28 : 30,
                padding: "0 8px 0 6px",
                borderRadius: 8,
                background: "var(--surface)",
                border: "1px solid var(--border-strong)",
                fontSize: 12,
                fontWeight: 600,
                color: "var(--text)",
              }}
            >
              {app.icon_url ? (
                <img
                  src={mediaUrl(app.icon_url)}
                  alt=""
                  width={18}
                  height={18}
                  style={{ borderRadius: 4.5, objectFit: "cover", display: "block", flexShrink: 0 }}
                />
              ) : (
                <span
                  style={{
                    width: 18,
                    height: 18,
                    borderRadius: 4.5,
                    background: "var(--blue)",
                    color: "#fff",
                    fontSize: 10,
                    display: "inline-flex",
                    alignItems: "center",
                    justifyContent: "center",
                  }}
                >
                  {app.name.slice(0, 1).toUpperCase()}
                </span>
              )}
              <span>{app.name}</span>
              <button
                type="button"
                disabled={disabled}
                aria-label={ct("移除 {name}", { name: app.name })}
                onClick={() => removeId(app.id)}
                style={{
                  border: 0,
                  background: "transparent",
                  color: "var(--muted)",
                  cursor: disabled ? "not-allowed" : "pointer",
                  padding: "0 2px",
                  fontSize: 14,
                  lineHeight: 1,
                }}
              >
                ×
              </button>
            </span>
          ))
        )}
      </div>

      {/* Search filter box */}
      <div style={{ position: "relative", maxWidth: compact ? 440 : 560, width: "100%" }}>
        <div
          className="search-box"
          style={{
            width: "100%",
            height: compact ? 34 : 38,
            padding: "0 10px",
          }}
        >
          <AxIcon name="search" size={14} />
          <input
            type="text"
            disabled={disabled}
            value={query}
            placeholder={resolvedPlaceholder}
            style={{ width: "100%", fontSize: compact ? 12.5 : 13 }}
            onFocus={() => setOpen(true)}
            onChange={(e) => {
              setQuery(e.target.value);
              setOpen(true);
            }}
            onKeyDown={(e) => {
              if (e.key === "Escape") {
                setOpen(false);
              }
            }}
          />
          {query && (
            <button
              type="button"
              onClick={() => setQuery("")}
              style={{
                border: 0,
                background: "transparent",
                color: "var(--muted)",
                cursor: "pointer",
                fontSize: 14,
                lineHeight: 1,
                padding: "0 2px",
              }}
              aria-label={ct("清空搜索")}
            >
              ×
            </button>
          )}
        </div>

        {/* Floating search result menu */}
        {open && (
          <div
            style={{
              position: "absolute",
              top: "calc(100% + 6px)",
              left: 0,
              right: 0,
              zIndex: 50,
              background: "var(--surface)",
              border: "1px solid var(--border-strong)",
              borderRadius: 10,
              boxShadow: "0 12px 32px rgba(0, 0, 0, 0.24)",
              maxHeight: 280,
              overflowY: "auto",
              padding: 6,
              display: "flex",
              flexDirection: "column",
              gap: 2,
            }}
          >
            <div
              style={{
                padding: "4px 8px 6px",
                fontSize: 11,
                color: "var(--faint)",
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                borderBottom: "1px solid var(--border)",
                marginBottom: 4,
              }}
            >
              <span>
                {query.trim()
                  ? ct("匹配结果 ({count}{plus})", { count: candidates.length, plus: candidates.length >= 20 ? "+" : "" })
                  : ct("输入关键字筛选全库 {count} 款应用（当前预览前 12 款）", { count: apps.length })}
              </span>
              <button
                type="button"
                onClick={() => setOpen(false)}
                style={{
                  border: 0,
                  background: "transparent",
                  color: "var(--muted)",
                  cursor: "pointer",
                  fontSize: 11,
                }}
              >
                {ct("收起")}
              </button>
            </div>

            {candidates.length === 0 ? (
              <div style={{ padding: "18px 10px", textAlign: "center", fontSize: 12.5, color: "var(--muted)" }}>
                {ct("未找到匹配 “{query}” 的已上架应用", { query })}
              </div>
            ) : (
              candidates.map((app) => {
                const isSelected = selectedIds.includes(app.id);
                return (
                  <button
                    key={app.id}
                    type="button"
                    onClick={() => toggleSelect(app.id)}
                    style={{
                      width: "100%",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "space-between",
                      gap: 10,
                      padding: "7px 8px",
                      borderRadius: 7,
                      border: 0,
                      background: isSelected ? "color-mix(in srgb, var(--blue) 14%, transparent)" : "transparent",
                      color: "var(--text)",
                      cursor: "pointer",
                      textAlign: "left",
                    }}
                  >
                    <div style={{ display: "flex", alignItems: "center", gap: 9, minWidth: 0, flex: 1 }}>
                      {app.icon_url ? (
                        <img
                          src={mediaUrl(app.icon_url)}
                          alt=""
                          width={24}
                          height={24}
                          style={{ borderRadius: 6, objectFit: "cover", flexShrink: 0 }}
                        />
                      ) : (
                        <span
                          style={{
                            width: 24,
                            height: 24,
                            borderRadius: 6,
                            background: "var(--blue)",
                            color: "#fff",
                            fontSize: 11,
                            fontWeight: 700,
                            display: "inline-flex",
                            alignItems: "center",
                            justifyContent: "center",
                            flexShrink: 0,
                          }}
                        >
                          {app.name.slice(0, 1).toUpperCase()}
                        </span>
                      )}
                      <div style={{ minWidth: 0, flex: 1 }}>
                        <div style={{ fontSize: 13, fontWeight: 600, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                          {app.name}
                        </div>
                        <div style={{ fontSize: 11, color: "var(--faint)", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                          {tCategory(app.category)} · {app.bundle_name}
                        </div>
                      </div>
                    </div>
                    <span
                      style={{
                        fontSize: 11.5,
                        fontWeight: 600,
                        color: isSelected ? "var(--blue)" : "var(--muted)",
                        flexShrink: 0,
                        display: "inline-flex",
                        alignItems: "center",
                        gap: 3,
                      }}
                    >
                      {isSelected ? (
                        <>
                          <AxIcon name="check" size={12} />
                          {ct("已选")}
                        </>
                      ) : (
                        ct("+ 添加")
                      )}
                    </span>
                  </button>
                );
              })
            )}
          </div>
        )}
      </div>
    </div>
  );
}

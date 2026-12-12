"use client";

/**
 * Horizontal 3-row paged app shelf used across Home, Category, and Detail pages.
 * Displays regionally valid official store channel pills (`AppGallery` / `AppTest`)
 * or neutral Open Core `查看 / View` labels, and flips horizontal scroll direction for RTL locales.
 */
import React, { useMemo, useRef } from "react";
import Link from "next/link";
import { AppSummary, mediaUrl, safeOfficialStoreUrl } from "@/lib/api";
import { useI18n } from "@/lib/i18n";

interface PagedAppShelfProps {
  title: string;
  subtitle?: string;
  apps: AppSummary[];
  showRank?: boolean;
  moreHref?: string;
  moreLabel?: string;
  osFamily?: "harmonyos" | "openharmony";
}

export default function PagedAppShelf({
  title,
  subtitle,
  apps,
  showRank = false,
  moreHref,
  moreLabel,
  osFamily,
}: PagedAppShelfProps) {
  const trackRef = useRef<HTMLDivElement | null>(null);
  const { locale, rtl, t, tCategory } = useI18n();
  const isZh = locale.startsWith("zh");
  const osQs = osFamily === "openharmony" ? "?os_family=openharmony" : "";

  const blocks = useMemo(() => {
    const out: AppSummary[][] = [];
    for (let i = 0; i < apps.length; i += 3) {
      out.push(apps.slice(i, i + 3));
    }
    return out;
  }, [apps]);

  if (blocks.length === 0) return null;

  const scrollBlocks = (dir: -1 | 1) => {
    const el = trackRef.current;
    if (!el) return;
    const step = Math.max(320, el.clientWidth * 0.72);
    const directionFactor = rtl ? -1 : 1;
    el.scrollBy({ left: dir * directionFactor * step, behavior: "smooth" });
  };

  return (
    <section className="shelf-section">
      <div className="shelf-header">
        <div>
          <h2>{title}</h2>
          {subtitle && <p>{subtitle}</p>}
        </div>

        <div className="shelf-controls">
          {moreHref && (
            <Link href={moreHref} className="button" style={{ height: 32, padding: "0 12px", fontSize: 12 }}>
              {moreLabel || t("viewAll")} →
            </Link>
          )}
          {blocks.length > 1 && (
            <>
              <button type="button" className="shelf-arrow" onClick={() => scrollBlocks(-1)} aria-label="Previous">
                ‹
              </button>
              <button type="button" className="shelf-arrow" onClick={() => scrollBlocks(1)} aria-label="Next">
                ›
              </button>
            </>
          )}
        </div>
      </div>

      <div ref={trackRef} className="shelf-track">
        {blocks.map((group, blockIdx) => (
          <div key={blockIdx} className="shelf-block">
            {group.map((app, itemIdx) => {
              const rank = blockIdx * 3 + itemIdx + 1;
              const rankCls =
                rank === 1 ? "top-1" : rank === 2 ? "top-2" : rank === 3 ? "top-3" : "";
              return (
                <Link
                  key={app.id}
                  href={`/apps/${encodeURIComponent(app.slug)}${osQs}`}
                  className="shelf-row"
                >
                  {showRank && <span className={`rank-num ${rankCls}`}>{rank}</span>}
                  <div className={`squircle ${app.icon_url ? "has-img" : ""}`} style={{ width: 48, height: 48, borderRadius: 12, fontSize: 18 }}>
                    {app.icon_url ? (
                      <img src={mediaUrl(app.icon_url)} alt={app.name} />
                    ) : (
                      app.name.slice(0, 1).toUpperCase()
                    )}
                  </div>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 0 }}>
                      <strong
                        style={{
                          fontSize: 13.5,
                          fontWeight: 600,
                          color: "var(--text)",
                          overflow: "hidden",
                          textOverflow: "ellipsis",
                          whiteSpace: "nowrap",
                        }}
                      >
                        {app.name}
                      </strong>
                      {app.is_claimed && (
                        <span
                          className="verified-shield-only"
                          title={t("verifiedBadge")}
                          aria-label={t("verifiedBadge")}
                        >
                          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.1" strokeLinecap="round" strokeLinejoin="round">
                            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
                            <path d="m9 12 2 2 4-4" />
                          </svg>
                        </span>
                      )}
                    </div>
                    <div
                      style={{
                        fontSize: 12,
                        color: "var(--muted)",
                        marginTop: 2,
                        overflow: "hidden",
                        textOverflow: "ellipsis",
                        whiteSpace: "nowrap",
                      }}
                    >
                      {app.subtitle || app.developer_name}
                    </div>
                    <div
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: 8,
                        marginTop: 3,
                        fontSize: 11,
                        color: "var(--faint)",
                      }}
                    >
                      <span style={{ color: "#d97706", fontWeight: 600 }}>
                        ★ {(app.composite_rating || 4.0).toFixed(1)}
                      </span>
                      <span>{tCategory(app.category)}</span>
                      {app.download_count > 0 && (
                        <span>
                          {app.download_count} {t("downloads")}
                        </span>
                      )}
                    </div>
                  </div>
                  <span className="ag-pill-btn">
                    {safeOfficialStoreUrl(app.appgallery_url, "appgallery")
                      ? "AppGallery"
                      : safeOfficialStoreUrl(app.apptest_url, "apptest")
                        ? "AppTest"
                        : isZh
                          ? "查看"
                          : "View"}
                  </span>
                </Link>
              );
            })}
          </div>
        ))}
      </div>
    </section>
  );
}

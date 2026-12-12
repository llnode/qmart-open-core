"use client";

/**
 * Multi-card horizontal featured hero banner carousel for Home & Category Hubs.
 * Renders optional section `title`, supports RTL horizontal scroll direction, and displays
 * Open Core official channel CTA pills (`AppGallery` / `AppTest` / `查看详情`).
 */
import React, { useRef } from "react";
import Link from "next/link";
import { mediaUrl, safeOfficialStoreUrl, StoreBannerItem } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { useTheme } from "@/lib/theme";

function isSquareIconUrl(url?: string | null): boolean {
  if (!url) return true;
  return url.includes("/icon/");
}

function resolveTonalRgb(raw: string | undefined | null, dark: boolean, fallback = "#1E3A5F"): string {
  const clean = ((raw || "").trim().match(/^#[0-9a-fA-F]{6}$/) ? (raw || "").trim() : fallback).slice(1);
  const r = parseInt(clean.slice(0, 2), 16);
  const g = parseInt(clean.slice(2, 4), 16);
  const b = parseInt(clean.slice(4, 6), 16);
  const luma = 0.299 * r + 0.587 * g + 0.114 * b;
  const maxLuma = dark ? 44 : 60;
  const minLuma = dark ? 20 : 34;
  let nr = r, ng = g, nb = b;
  if (luma > maxLuma && luma > 0) {
    const scale = maxLuma / luma;
    nr = Math.round(r * scale);
    ng = Math.round(g * scale);
    nb = Math.round(b * scale);
  } else if (luma < minLuma) {
    const lift = minLuma - luma;
    nr = Math.round(r + lift * 0.72);
    ng = Math.round(g + lift * 0.88);
    nb = Math.round(b + lift * 1.15);
  }
  const clamp = (v: number) => Math.max(0, Math.min(255, v));
  return `${clamp(nr)}, ${clamp(ng)}, ${clamp(nb)}`;
}

export default function HeroBannerCarousel({
  title,
  banners,
}: {
  title?: string;
  banners: StoreBannerItem[];
}) {
  const trackRef = useRef<HTMLDivElement | null>(null);
  const { locale, rtl } = useI18n();
  const { dark } = useTheme();
  const isZh = locale.startsWith("zh");

  if (!banners || banners.length === 0) return null;

  const scrollByCards = (dir: -1 | 1) => {
    const el = trackRef.current;
    if (!el) return;
    const step = Math.max(380, el.clientWidth * 0.52);
    const directionFactor = rtl ? -1 : 1;
    el.scrollBy({ left: dir * directionFactor * step, behavior: "smooth" });
  };

  return (
    <section className="hero-carousel-wrap">
      {title && (
        <div className="shelf-header" style={{ marginBottom: 10 }}>
          <h2>{title}</h2>
        </div>
      )}
      {banners.length > 2 && (
        <>
          <button
            type="button"
            className="hero-float-arrow left"
            onClick={() => scrollByCards(-1)}
            aria-label="Previous"
          >
            ‹
          </button>
          <button
            type="button"
            className="hero-float-arrow right"
            onClick={() => scrollByCards(1)}
            aria-label="Next"
          >
            ›
          </button>
        </>
      )}

      <div ref={trackRef} className="hero-carousel-track">
        {banners.map((b) => {
          const href = b.app ? `/apps/${encodeURIComponent(b.app.slug)}` : "/";
          const accent = b.accent_color || "#0A59F7";
          const tonalRgb = resolveTonalRgb(accent, dark, "#1E3A5F");
          const iconOnly = isSquareIconUrl(b.cover_url);
          const resolvedCover = b.cover_url ? mediaUrl(b.cover_url) : "";
          const appIcon = b.app?.icon_url ? mediaUrl(b.app.icon_url) : "";

          return (
            <Link
              key={b.id}
              href={href}
              className="hero-banner-card"
              style={{
                position: "relative",
                display: "flex",
                flexDirection: "column",
                justifyContent: "flex-end",
                overflow: "hidden",
                background: `linear-gradient(155deg, ${accent} 0%, rgb(${tonalRgb}) 100%)`,
                borderColor: dark ? "rgba(255,255,255,0.10)" : "rgba(0,0,0,0.09)",
              }}
            >
              {/* Full-bleed continuous artwork spanning 100% height behind headline & frosted brand glass dock */}
              {resolvedCover && !iconOnly ? (
                <img
                  src={resolvedCover}
                  alt={b.title}
                  className="hero-banner-bg"
                  style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover" }}
                />
              ) : (
                <>
                  {(resolvedCover || appIcon) && (
                    <img
                      src={resolvedCover || appIcon}
                      alt=""
                      aria-hidden="true"
                      className="hero-banner-bg-blur"
                      style={{ position: "absolute", inset: -24, width: "calc(100% + 48px)", height: "calc(100% + 48px)", objectFit: "cover", filter: "blur(36px)", opacity: 0.48 }}
                    />
                  )}
                  {(appIcon || resolvedCover) && (
                    <div className="hero-banner-showcase-icon" style={{ position: "absolute", top: 38, left: "50%", transform: "translateX(-50%)", zIndex: 1 }}>
                      <img src={appIcon || resolvedCover} alt={b.title} />
                    </div>
                  )}
                </>
              )}

              {/* Single seamless bottom overlay wrapping headline & app dock (zero divider, zero seam) */}
              <div style={{ position: "relative", zIndex: 2, display: "flex", flexDirection: "column" }}>
                <div
                  aria-hidden="true"
                  style={{
                    position: "absolute",
                    inset: 0,
                    pointerEvents: "none",
                    backdropFilter: "blur(18px) saturate(1.3)",
                    WebkitBackdropFilter: "blur(18px) saturate(1.3)",
                    maskImage: "linear-gradient(180deg, transparent 0%, transparent 18%, rgba(0,0,0,0.85) 52%, black 100%)",
                    WebkitMaskImage: "linear-gradient(180deg, transparent 0%, transparent 18%, rgba(0,0,0,0.85) 52%, black 100%)",
                  }}
                />
                <div
                  aria-hidden="true"
                  style={{
                    position: "absolute",
                    inset: 0,
                    pointerEvents: "none",
                    background: `linear-gradient(180deg, rgba(${tonalRgb},0) 0%, rgba(${tonalRgb},${dark ? 0.28 : 0.22}) 20%, rgba(${tonalRgb},${dark ? 0.68 : 0.60}) 48%, rgba(${tonalRgb},${dark ? 0.82 : 0.74}) 70%, rgba(${tonalRgb},${dark ? 0.90 : 0.84}) 100%)`,
                  }}
                />

                <div
                  className="hero-banner-content"
                  style={{
                    position: "relative",
                    zIndex: 1,
                    padding: "52px 20px 10px",
                  }}
                >
                  {b.eyebrow && <span className="hero-banner-eyebrow">{b.eyebrow}</span>}
                  <h3 className="hero-banner-title" style={{ textShadow: "0 2px 12px rgba(0,0,0,0.32)" }}>{b.title}</h3>
                </div>

                {b.app && (
                  <div
                    className="hero-banner-footer"
                    style={{
                      position: "relative",
                      zIndex: 1,
                      background: "transparent",
                      backdropFilter: "none",
                      WebkitBackdropFilter: "none",
                      borderTop: "none",
                    }}
                  >
                    <div
                      className={`squircle ${b.app.icon_url ? "has-img" : ""}`}
                      style={{
                        width: 46,
                        height: 46,
                        borderRadius: 11,
                        fontSize: 17,
                        borderColor: "rgba(255,255,255,0.16)",
                      }}
                    >
                      {b.app.icon_url ? (
                        <img src={mediaUrl(b.app.icon_url)} alt={b.app.name} />
                      ) : (
                        b.app.name.slice(0, 1).toUpperCase()
                      )}
                    </div>
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <div
                        style={{
                          fontSize: 14,
                          fontWeight: 600,
                          color: "#ffffff",
                          overflow: "hidden",
                          textOverflow: "ellipsis",
                          whiteSpace: "nowrap",
                        }}
                      >
                        {b.app.name}
                      </div>
                      <div
                        style={{
                          fontSize: 12,
                          color: "rgba(255,255,255,0.88)",
                          marginTop: 2,
                          overflow: "hidden",
                          textOverflow: "ellipsis",
                          whiteSpace: "nowrap",
                        }}
                      >
                        {b.app.subtitle || `${b.app.developer_name} · ★ ${(b.app.composite_rating || 4.0).toFixed(1)}`}
                      </div>
                    </div>
                    <span
                      className="hero-banner-cta"
                      style={{
                        background: "rgba(255,255,255,0.22)",
                        border: "1px solid rgba(255,255,255,0.34)",
                        color: "#ffffff",
                      }}
                    >
                      {safeOfficialStoreUrl(b.app.appgallery_url, "appgallery")
                        ? "AppGallery"
                        : safeOfficialStoreUrl(b.app.apptest_url, "apptest")
                          ? "AppTest"
                          : isZh
                            ? "查看详情"
                            : "View"}
                    </span>
                  </div>
                )}
              </div>
            </Link>
          );
        })}
      </div>
    </section>
  );
}

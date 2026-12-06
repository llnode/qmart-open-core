"use client";

import React, { useRef } from "react";
import Link from "next/link";
import { mediaUrl, StoreBannerItem } from "@/lib/api";
import { useI18n } from "@/lib/i18n";

function isSquareIconUrl(url?: string | null): boolean {
  if (!url) return true;
  return url.includes("/icon/");
}

export default function HeroBannerCarousel({
  banners,
}: {
  title?: string;
  banners: StoreBannerItem[];
}) {
  const trackRef = useRef<HTMLDivElement | null>(null);
  const { t } = useI18n();

  if (!banners || banners.length === 0) return null;

  const scrollByCards = (dir: -1 | 1) => {
    const el = trackRef.current;
    if (!el) return;
    const step = Math.max(380, el.clientWidth * 0.52);
    el.scrollBy({ left: dir * step, behavior: "smooth" });
  };

  return (
    <section className="hero-carousel-wrap">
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
                background: `linear-gradient(155deg, ${accent} 0%, #0b1324 100%)`,
              }}
            >
              {/* Full-bleed continuous artwork spanning 100% height behind both headline & frosted bottom app dock */}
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

              <div
                style={{
                  position: "absolute",
                  inset: 0,
                  background: "linear-gradient(180deg, rgba(6,10,20,0.02) 0%, rgba(6,10,20,0.16) 38%, rgba(6,10,20,0.72) 72%, rgba(6,10,20,0.92) 100%)",
                  pointerEvents: "none",
                }}
              />

              <div className="hero-banner-content" style={{ position: "relative", zIndex: 2, padding: "18px 20px 14px" }}>
                {b.eyebrow && <span className="hero-banner-eyebrow">{b.eyebrow}</span>}
                <h3 className="hero-banner-title">{b.title}</h3>
              </div>

              {/* Translucent frosted glass bottom app dock floating over extended artwork */}
              {b.app && (
                <div
                  className="hero-banner-footer"
                  style={{
                    position: "relative",
                    zIndex: 2,
                    background: "rgba(10, 16, 30, 0.44)",
                    backdropFilter: "blur(22px)",
                    WebkitBackdropFilter: "blur(22px)",
                    borderTop: "1px solid rgba(255,255,255,0.14)",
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
                        color: "rgba(255,255,255,0.72)",
                        marginTop: 2,
                        overflow: "hidden",
                        textOverflow: "ellipsis",
                        whiteSpace: "nowrap",
                      }}
                    >
                      {b.app.subtitle || `${b.app.developer_name} · ★ ${(b.app.composite_rating || 4.0).toFixed(1)}`}
                    </div>
                  </div>
                  <span className="hero-banner-cta">{t("getPackage")}</span>
                </div>
              )}
            </Link>
          );
        })}
      </div>
    </section>
  );
}

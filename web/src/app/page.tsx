"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import {
  apiFetch,
  AppsHomeData,
  AppSummary,
  DeviceType,
  ExploreCardFeedItem,
  mediaUrl,
} from "@/lib/api";
import { formatMinApi } from "@/components/UiControls";
import StoreShell from "@/components/StoreShell";
import HeroBannerCarousel from "@/components/HeroBannerCarousel";
import PagedAppShelf from "@/components/PagedAppShelf";
import { useI18n } from "@/lib/i18n";

interface ExploreFeedResp {
  device: string;
  cards: ExploreCardFeedItem[];
  today_cards: ExploreCardFeedItem[];
  history_cards: ExploreCardFeedItem[];
}

function StoreHomeInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const viewMode = searchParams.get("view") === "explore" ? "explore" : "apps";
  const urlQuery = searchParams.get("q") || "";

  const { locale, t, tCategory } = useI18n();
  const [deviceFilter, setDeviceFilter] = useState<"" | DeviceType>("");
  const [query, setQuery] = useState(urlQuery);

  const [homeData, setHomeData] = useState<AppsHomeData | null>(null);
  const [exploreData, setExploreData] = useState<ExploreFeedResp | null>(null);
  const [searchResults, setSearchResults] = useState<AppSummary[] | null>(null);
  const [loading, setLoading] = useState(true);
  const [errorText, setErrorText] = useState<string | null>(null);

  useEffect(() => {
    setQuery(urlQuery);
  }, [urlQuery]);

  useEffect(() => {
    let active = true;
    const load = async () => {
      setLoading(true);
      setErrorText(null);
      try {
        const dev = deviceFilter || "all";
        const homePromise = apiFetch<AppsHomeData>(
          `/api/v1/store/apps-home?device=${encodeURIComponent(dev)}`
        );

        if (query.trim()) {
          const params = new URLSearchParams();
          params.set("q", query.trim());
          params.set("limit", "120");
          if (deviceFilter) params.set("device", deviceFilter);
          const [homeRes, appsRes] = await Promise.all([
            homePromise,
            apiFetch<AppSummary[]>(`/api/v1/apps?${params.toString()}`),
          ]);
          if (!active) return;
          setHomeData(homeRes);
          setSearchResults(appsRes);
        } else if (viewMode === "explore") {
          const [homeRes, expRes] = await Promise.all([
            homePromise,
            apiFetch<ExploreFeedResp>(
              `/api/v1/explore/feed?device=${encodeURIComponent(deviceFilter || "pc_2in1")}&lang=${encodeURIComponent(locale)}`
            ),
          ]);
          if (!active) return;
          setHomeData(homeRes);
          setExploreData(expRes);
          setSearchResults(null);
        } else {
          const homeRes = await homePromise;
          if (!active) return;
          setHomeData(homeRes);
          setSearchResults(null);
        }
      } catch (err) {
        if (!active) return;
        setErrorText(err instanceof Error ? err.message : t("loadFailed"));
      } finally {
        if (active) setLoading(false);
      }
    };
    load();
    return () => {
      active = false;
    };
  }, [deviceFilter, viewMode, query, locale]);

  const handleSearch = (q: string) => {
    setQuery(q);
    if (q) {
      router.push(`/?q=${encodeURIComponent(q)}`);
    } else if (viewMode === "explore") {
      router.push("/?view=explore");
    } else {
      router.push("/");
    }
  };

  return (
    <StoreShell
      activeNav={viewMode === "explore" ? "explore" : "apps"}
      categories={homeData?.categories}
      deviceFilter={deviceFilter}
      onDeviceChange={setDeviceFilter}
      searchValue={query}
      onSearchSubmit={handleSearch}
    >
      {errorText && <div className="alert alert-error">{errorText}</div>}

      {searchResults !== null ? (
        <section className="panel">
          <div className="panel-header">
            <div>
              <h2>
                {t("searchResults")}: “{query}” ({searchResults.length})
              </h2>
            </div>
            <button type="button" className="button" onClick={() => handleSearch("")}>
              {t("clearSearch")}
            </button>
          </div>
          <div className="panel-body">
            {loading ? (
              <div style={{ padding: 48, textAlign: "center", color: "var(--muted)" }}>{t("search")}…</div>
            ) : searchResults.length === 0 ? (
              <div style={{ padding: 48, textAlign: "center", color: "var(--muted)" }}>
                {t("noSearchResults")}
              </div>
            ) : (
              <div className="grid-apps">
                {searchResults.map((app) => (
                  <Link key={app.id} href={`/apps/${encodeURIComponent(app.slug)}`} className="app-card">
                    <div className={`squircle ${app.icon_url ? "has-img" : ""}`}>
                      {app.icon_url ? (
                        <img src={mediaUrl(app.icon_url)} alt={app.name} />
                      ) : (
                        app.name.slice(0, 1).toUpperCase()
                      )}
                    </div>
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <div style={{ display: "flex", alignItems: "center", gap: 0 }}>
                        <strong style={{ fontSize: 14, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                          {app.name}
                        </strong>
                        {app.is_claimed && (
                          <span className="verified-shield-only" title={t("verifiedBadge")} aria-label={t("verifiedBadge")}>
                            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.1" strokeLinecap="round" strokeLinejoin="round">
                              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
                              <path d="m9 12 2 2 4-4" />
                            </svg>
                          </span>
                        )}
                      </div>
                      <div style={{ fontSize: 12, color: "var(--muted)", margin: "4px 0 7px", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                        {app.subtitle || app.developer_name}
                      </div>
                      <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center", fontSize: 11 }}>
                        <span style={{ color: "#d97706", fontWeight: 600 }}>★ {(app.composite_rating || 4.0).toFixed(1)}</span>
                        <span className="ax-badge">{tCategory(app.category)}</span>
                        {app.min_api_version && <span style={{ color: "var(--faint)" }}>{formatMinApi(app.min_api_version)}</span>}
                      </div>
                    </div>
                  </Link>
                ))}
              </div>
            )}
          </div>
        </section>
      ) : viewMode === "explore" ? (
        <div style={{ display: "flex", flexDirection: "column", gap: 26 }}>
          <div className="page-heading" style={{ marginBottom: 0 }}>
            <div>
              <div className="eyebrow">QMART EDITORIAL</div>
              <h1>{t("explore")}</h1>
            </div>
          </div>

          {loading ? (
            <div style={{ padding: 48, textAlign: "center", color: "var(--muted)" }}>{t("loadingExplore")}</div>
          ) : (
            <>
              {(exploreData?.today_cards?.length || 0) > 0 && (
                <section className="shelf-section">
                  <div className="shelf-header">
                    <h2>{t("todayPicks")}</h2>
                  </div>
                  <div className="explore-grid">
                    {exploreData!.today_cards.map((card) => (
                      <ExploreEditorialCard key={card.id} card={card} installLabel={t("install")} />
                    ))}
                  </div>
                </section>
              )}

              {(exploreData?.history_cards?.length || 0) > 0 && (
                <section className="shelf-section">
                  <div className="shelf-header">
                    <h2>{t("historyPicks")}</h2>
                  </div>
                  <div className="explore-grid">
                    {exploreData!.history_cards.map((card) => (
                      <ExploreEditorialCard key={card.id} card={card} installLabel={t("install")} />
                    ))}
                  </div>
                </section>
              )}

              {(!exploreData || exploreData.cards.length === 0) && (
                <div className="panel">
                  <div className="panel-body" style={{ textAlign: "center", padding: 48, color: "var(--muted)" }}>
                    {t("emptyExplore")}
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      ) : loading && !homeData ? (
        <div style={{ padding: 64, textAlign: "center", color: "var(--muted)" }}>{t("loadingStore")}</div>
      ) : (
        <>
          {/* 1. Multi-Hero Featured Carousel (Admin Configured) */}
          <HeroBannerCarousel title={t("featuredHero")} banners={homeData?.hero_banners || []} />

          {/* 2. Worth Trying — 15 apps, 3 per block */}
          <PagedAppShelf
            title={t("worthTrying")}
            apps={homeData?.worth_trying || []}
          />

          {/* 3. Fresh Apps — 15 newest apps, 3 per block */}
          <PagedAppShelf
            title={t("freshApps")}
            apps={homeData?.fresh_apps || []}
          />

          {/* 4. Popular Apps — 15 hottest apps, 3 per block */}
          <PagedAppShelf
            title={t("popularApps")}
            apps={homeData?.popular_apps || []}
            showRank
          />
        </>
      )}
    </StoreShell>
  );
}

function ExploreEditorialCard({ card, installLabel }: { card: ExploreCardFeedItem; installLabel: string }) {
  const slugsParam = card.apps.map((a) => a.slug).join(",");
  const storyHref = `/explore/${encodeURIComponent(String(card.id))}?slugs=${encodeURIComponent(slugsParam)}&title=${encodeURIComponent(card.title)}`;

  // Full-bleed continuous artwork filling 100% of card height, with title + frosted glass app tray strictly anchored at BOTTOM!
  // Zero card-in-card nesting across every card_type; prefers card.cover_url (story hero cover) -> app.hero_cover_url -> icon fallback.
  const firstHero = card.apps.find((a) => a.hero_cover_url && !a.hero_cover_url.includes("/icon/"))?.hero_cover_url;
  const resolvedCover =
    card.cover_url && !card.cover_url.includes("/icon/")
      ? card.cover_url
      : firstHero || null;
  const isRealCover = Boolean(resolvedCover);
  const fallbackIcon = card.apps[0]?.icon_url || (card.cover_url?.includes("/icon/") ? card.cover_url : null);
  const isRank = card.card_type === "rank_chart";
  const maxApps = card.card_type === "two_column_pair" ? 2 : 3;

  return (
    <div
      className="explore-card"
      style={{
        position: "relative",
        minHeight: 388,
        height: "100%",
        display: "flex",
        flexDirection: "column",
        justifyContent: "flex-end",
        overflow: "hidden",
        background: "#0a1224",
        backgroundClip: "padding-box",
        color: "#fff",
      }}
    >
      {/* Accent gradient layer inside padding-box so crimson/accent never bleeds under the border corners */}
      <div
        aria-hidden="true"
        style={{
          position: "absolute",
          inset: 0,
          background: `linear-gradient(145deg, ${card.accent_color || "#0A59F7"} 0%, #0a1224 72%, #0a1224 100%)`,
          pointerEvents: "none",
        }}
      />
      {/* Full-bleed adaptive background artwork spanning 100% width x 100% height */}
      {isRealCover && resolvedCover ? (
        <img
          src={mediaUrl(resolvedCover)}
          alt={card.title}
          style={{
            position: "absolute",
            inset: 0,
            width: "100%",
            height: "100%",
            objectFit: "cover",
            objectPosition: "center 32%",
          }}
        />
      ) : fallbackIcon ? (
        <>
          <img
            src={mediaUrl(fallbackIcon)}
            alt=""
            aria-hidden="true"
            style={{
              position: "absolute",
              inset: -28,
              width: "calc(100% + 56px)",
              height: "calc(100% + 56px)",
              objectFit: "cover",
              filter: "blur(42px)",
              opacity: 0.5,
            }}
          />
          <div style={{ position: "absolute", top: 46, left: "50%", transform: "translateX(-50%)", zIndex: 1 }}>
            <div className="squircle has-img" style={{ width: 88, height: 88, borderRadius: 22, boxShadow: "0 16px 36px rgba(0,0,0,0.38)" }}>
              <img src={mediaUrl(fallbackIcon)} alt={card.title} />
            </div>
          </div>
        </>
      ) : null}

      {/* Seamless full-card gradient scrim melting into solid dock base at bottom corners */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background:
            "linear-gradient(180deg, rgba(6,10,20,0.04) 0%, rgba(6,10,20,0.16) 34%, rgba(10,18,36,0.78) 66%, rgba(10,18,36,1) 86%, rgba(10,18,36,1) 100%)",
          pointerEvents: "none",
        }}
      />

      {/* Full upper clickable hit area opening the Explore Story */}
      <Link
        href={storyHref}
        style={{
          position: "relative",
          zIndex: 2,
          flex: 1,
          minHeight: 168,
          padding: "20px 18px 14px",
          display: "flex",
          flexDirection: "column",
          justifyContent: "flex-end",
          color: "#fff",
        }}
      >
        <h3 style={{ margin: 0, fontSize: 20, fontWeight: 700, lineHeight: 1.3, textShadow: "0 2px 12px rgba(0,0,0,0.35)" }}>
          {card.title}
        </h3>
      </Link>

      {/* Bottom-anchored frosted glass app tray with matching bottom corner radii */}
      {card.apps.length > 0 && (
        <div
          style={{
            position: "relative",
            zIndex: 2,
            padding: "6px 14px 8px",
            background: "rgba(10, 18, 36, 0.94)",
            borderBottomLeftRadius: 15,
            borderBottomRightRadius: 15,
            borderTop: "1px solid rgba(255,255,255,0.14)",
          }}
        >
          {card.apps.slice(0, maxApps).map((app, idx) => (
            <Link
              key={app.id}
              href={`/apps/${encodeURIComponent(app.slug)}`}
              className="shelf-row"
              style={{
                color: "#fff",
                borderTop: idx > 0 ? "1px solid rgba(255,255,255,0.1)" : "none",
              }}
            >
              {isRank && (
                <span
                  style={{
                    width: 18,
                    textAlign: "center",
                    fontSize: 14,
                    fontWeight: 800,
                    color: idx === 0 ? "#FBBF24" : idx === 1 ? "#E2E8F0" : "#F59E0B",
                    flexShrink: 0,
                  }}
                >
                  {idx + 1}
                </span>
              )}
              <div className={`squircle ${app.icon_url ? "has-img" : ""}`} style={{ width: 42, height: 42, borderRadius: 11, fontSize: 15, flexShrink: 0 }}>
                {app.icon_url ? <img src={mediaUrl(app.icon_url)} alt={app.name} /> : app.name.slice(0, 1)}
              </div>
              <div style={{ flex: 1, minWidth: 0 }}>
                <strong style={{ display: "block", fontSize: 13.5, color: "#fff", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                  {app.name}
                </strong>
                <span style={{ display: "block", fontSize: 12, color: "rgba(255,255,255,0.74)", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                  {app.subtitle || app.developer_name}
                </span>
              </div>
              <span className="ag-pill-btn" style={{ background: "rgba(255,255,255,0.18)", color: "#fff" }}>
                {installLabel}
              </span>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}

export default function StoreHomePage() {
  return (
    <Suspense fallback={<div style={{ padding: 64, textAlign: "center" }}>Loading Qmart...</div>}>
      <StoreHomeInner />
    </Suspense>
  );
}

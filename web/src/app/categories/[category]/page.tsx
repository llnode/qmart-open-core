"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import {
  apiFetch,
  AppsHomeData,
  AppSummary,
  CategoryHubData,
  DeviceType,
  mediaUrl,
  safeOfficialStoreUrl,
} from "@/lib/api";
import StoreShell from "@/components/StoreShell";
import HeroBannerCarousel from "@/components/HeroBannerCarousel";
import PagedAppShelf from "@/components/PagedAppShelf";
import { useI18n } from "@/lib/i18n";

function safeDecodeParam(raw?: string): string {
  if (!raw) return "";
  try {
    return decodeURIComponent(raw);
  } catch {
    return raw;
  }
}

function CategoryPageInner() {
  const params = useParams<{ category: string }>();
  const searchParams = useSearchParams();
  const categoryName = safeDecodeParam(params?.category);
  const rankMode =
    searchParams.get("rank") === "downloads"
      ? "downloads"
      : searchParams.get("rank") === "rating"
      ? "rating"
      : null;

  const { locale, t, tCategory } = useI18n();
  const isZh = locale.startsWith("zh");
  const [deviceFilter, setDeviceFilter] = useState<"" | DeviceType>("");
  const [hub, setHub] = useState<CategoryHubData | null>(null);
  const [rankingApps, setRankingApps] = useState<AppSummary[]>([]);
  const [homeCats, setHomeCats] = useState<AppsHomeData["categories"]>([]);
  const [loading, setLoading] = useState(true);
  const [errorText, setErrorText] = useState<string | null>(null);

  useEffect(() => {
    if (!categoryName) return;
    let active = true;
    const load = async () => {
      setLoading(true);
      setErrorText(null);
      try {
        const dev = deviceFilter || "all";
        const catPath = encodeURIComponent(categoryName);
        const langQs = `&lang=${encodeURIComponent(locale)}`;
        const [catsRes, hubRes] = await Promise.all([
          apiFetch<AppsHomeData>(`/api/v1/store/apps-home?device=${encodeURIComponent(dev)}${langQs}`),
          apiFetch<CategoryHubData>(`/api/v1/store/categories/${catPath}?device=${encodeURIComponent(dev)}${langQs}`),
        ]);
        if (!active) return;
        setHomeCats(catsRes.categories);
        setHub(hubRes);

        if (rankMode) {
          const ranked = await apiFetch<AppSummary[]>(
            `/api/v1/store/categories/${catPath}/ranking?by=${rankMode}&device=${encodeURIComponent(dev)}&limit=100${langQs}`
          );
          if (!active) return;
          setRankingApps(ranked);
        } else {
          setRankingApps([]);
        }
      } catch (err) {
        if (!active) return;
        setErrorText(err instanceof Error ? err.message : "加载分类数据失败");
      } finally {
        if (active) setLoading(false);
      }
    };
    load();
    return () => {
      active = false;
    };
  }, [categoryName, deviceFilter, rankMode, locale]);

  const catUrl = `/categories/${encodeURIComponent(categoryName)}`;

  return (
    <StoreShell
      activeNav="category"
      activeCategory={categoryName}
      categories={homeCats}
      deviceFilter={deviceFilter}
      onDeviceChange={setDeviceFilter}
    >
      {errorText && <div className="alert alert-error">{errorText}</div>}

      <div className="page-heading" style={{ marginBottom: 0 }}>
        <div>
          <div className="eyebrow">CATEGORY HUB</div>
          <h1>
            {tCategory(categoryName)}
            {rankMode === "downloads"
              ? ` · ${t("downloadChart")}`
              : rankMode === "rating"
              ? ` · ${t("reputationChart")}`
              : ""}
          </h1>
        </div>

        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          {rankMode && (
            <Link href={catUrl} className="button">
              ← 返回分类主页
            </Link>
          )}
          <Link
            href={`${catUrl}?rank=downloads`}
            className={`button ${rankMode === "downloads" ? "button-primary" : ""}`}
          >
            {t("downloadChart")}
          </Link>
          <Link
            href={`${catUrl}?rank=rating`}
            className={`button ${rankMode === "rating" ? "button-primary" : ""}`}
          >
            {t("reputationChart")}
          </Link>
        </div>
      </div>

      {loading ? (
        <div style={{ padding: 64, textAlign: "center", color: "var(--muted)" }}>
          正在加载「{tCategory(categoryName)}」频道...
        </div>
      ) : rankMode ? (
        <section className="panel">
          <div className="panel-header">
            <div>
              <h2>
                {tCategory(categoryName)} · {rankMode === "downloads" ? t("downloadChart") : t("reputationChart")} (Top {rankingApps.length})
              </h2>
            </div>
          </div>
          <div className="panel-body" style={{ padding: "8px 16px" }}>
            {rankingApps.length === 0 ? (
              <div style={{ padding: 40, textAlign: "center", color: "var(--muted)" }}>暂无应用</div>
            ) : (
              rankingApps.map((app, idx) => {
                const rank = idx + 1;
                const cls = rank === 1 ? "top-1" : rank === 2 ? "top-2" : rank === 3 ? "top-3" : "";
                return (
                  <Link
                    key={app.id}
                    href={`/apps/${encodeURIComponent(app.slug)}`}
                    className="shelf-row"
                    style={{ padding: "12px 8px" }}
                  >
                    <span className={`rank-num ${cls}`} style={{ width: 32, fontSize: 15 }}>
                      {rank}
                    </span>
                    <div className={`squircle ${app.icon_url ? "has-img" : ""}`} style={{ width: 52, height: 52, borderRadius: 13 }}>
                      {app.icon_url ? (
                        <img src={mediaUrl(app.icon_url)} alt={app.name} />
                      ) : (
                        app.name.slice(0, 1).toUpperCase()
                      )}
                    </div>
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <div style={{ display: "flex", alignItems: "center", gap: 0 }}>
                        <strong style={{ fontSize: 14.5 }}>{app.name}</strong>
                        {app.is_claimed && (
                          <span className="verified-shield-only" title={t("verifiedBadge")} aria-label={t("verifiedBadge")}>
                            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.1" strokeLinecap="round" strokeLinejoin="round">
                              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
                              <path d="m9 12 2 2 4-4" />
                            </svg>
                          </span>
                        )}
                      </div>
                      <div style={{ fontSize: 12.5, color: "var(--muted)", marginTop: 2, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                        {app.subtitle || app.developer_name}
                      </div>
                      <div style={{ display: "flex", gap: 12, marginTop: 4, fontSize: 11.5, color: "var(--faint)" }}>
                        <span style={{ color: "#d97706", fontWeight: 600 }}>★ {(app.composite_rating || 4.0).toFixed(1)}</span>
                        <span>{app.developer_name}</span>
                        <span>
                          {app.download_count} {t("downloads")}
                        </span>
                        {app.latest_version && <span>v{app.latest_version}</span>}
                      </div>
                    </div>
                    <span className="button" style={{ height: 32, borderRadius: 999 }}>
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
              })
            )}
          </div>
        </section>
      ) : (
        <>
          {/* Category-specific Top Featured Hero Banners */}
          <HeroBannerCarousel
            title={`${tCategory(categoryName)} · 重磅推荐`}
            banners={hub?.hero_banners || []}
          />

          {/* Category Fresh Apps */}
          <PagedAppShelf
            title={t("freshApps")}
            apps={hub?.fresh_apps || []}
          />

          {/* Category Download Leaderboard (Top 15, 3 per block + Full Chart button) */}
          <PagedAppShelf
            title={t("downloadChart")}
            apps={hub?.top_downloads || []}
            showRank
            moreHref={`${catUrl}?rank=downloads`}
            moreLabel={t("viewAll")}
          />

          {/* Category Reputation Leaderboard (Top 15, 3 per block + Full Chart button) */}
          <PagedAppShelf
            title={t("reputationChart")}
            apps={hub?.top_rated || []}
            showRank
            moreHref={`${catUrl}?rank=rating`}
            moreLabel={t("viewAll")}
          />
        </>
      )}
    </StoreShell>
  );
}

export default function CategoryPage() {
  return (
    <Suspense fallback={<div style={{ padding: 64, textAlign: "center" }}>Loading category...</div>}>
      <CategoryPageInner />
    </Suspense>
  );
}

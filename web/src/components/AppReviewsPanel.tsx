"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch, AppReviewsSummary, DeviceType } from "@/lib/api";
import { useI18n } from "@/lib/i18n";

const DEV_TOKEN_KEY = "qmart_dev_token";
const ADMIN_TOKEN_KEY = "qmart_admin_token";

function formatDateTime(iso?: string | null): string {
  if (!iso) return "-";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export default function AppReviewsPanel({
  appSlug,
  latestVersion,
  onReviewed,
}: {
  appSlug: string;
  latestVersion?: string | null;
  onReviewed?: () => void;
}) {
  const { t } = useI18n();
  const [summary, setSummary] = useState<AppReviewsSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [token, setToken] = useState<string | null>(null);
  const [composerOpen, setComposerOpen] = useState(false);

  const [rating, setRating] = useState(5);
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [deviceType, setDeviceType] = useState<DeviceType>("phone");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ type: "error" | "success"; text: string } | null>(null);

  const loadReviews = async () => {
    setLoading(true);
    try {
      const data = await apiFetch<AppReviewsSummary>(
        `/api/v1/apps/${encodeURIComponent(appSlug)}/reviews`
      );
      setSummary(data);
    } catch {
      setSummary(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const saved =
      window.localStorage.getItem(DEV_TOKEN_KEY) ||
      window.localStorage.getItem(ADMIN_TOKEN_KEY);
    if (saved) setToken(saved);
    loadReviews();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [appSlug]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token) {
      setMsg({ type: "error", text: "请先登录后再发表评分与评论。" });
      return;
    }
    setBusy(true);
    setMsg(null);
    try {
      await apiFetch(
        `/api/v1/apps/${encodeURIComponent(appSlug)}/reviews`,
        {
          method: "POST",
          body: JSON.stringify({
            rating,
            title: title.trim(),
            content: content.trim(),
            device_type: deviceType,
            app_version: latestVersion || "",
          }),
        },
        token
      );
      setTitle("");
      setContent("");
      setComposerOpen(false);
      setMsg({ type: "success", text: "您的评分与评论已提交，综合评分已实时更新。" });
      await loadReviews();
      onReviewed?.();
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : "提交评论失败" });
    } finally {
      setBusy(false);
    }
  };

  const totalCount = summary?.user_rating_count || 0;

  return (
    <section className="panel" id="reviews-section">
      <div className="panel-header">
        <div>
          <h2>{t("ratingsAndReviews")}</h2>
        </div>
        <button
          type="button"
          className="button button-primary"
          style={{ height: 34 }}
          onClick={() => setComposerOpen((v) => !v)}
        >
          {composerOpen ? "收起评论框" : t("writeReview")}
        </button>
      </div>

      <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: 18 }}>
        {msg && <div className={`alert alert-${msg.type}`} style={{ marginBottom: 0 }}>{msg.text}</div>}

        {loading || !summary ? (
          <div style={{ padding: 24, textAlign: "center", color: "var(--muted)", fontSize: 13 }}>
            正在加载评分数据...
          </div>
        ) : (
          <>
            <div className="rating-summary-grid">
              <div style={{ display: "flex", flexDirection: "column", alignItems: "center", textAlign: "center", gap: 4 }}>
                <div style={{ fontSize: 48, fontWeight: 700, letterSpacing: "-1.5px", lineHeight: 1 }}>
                  {summary.composite_rating.toFixed(1)}
                </div>
                <div style={{ color: "#f59e0b", fontSize: 16, letterSpacing: 2 }}>
                  {"★".repeat(Math.round(summary.composite_rating))}
                  {"☆".repeat(Math.max(0, 5 - Math.round(summary.composite_rating)))}
                </div>
                <div style={{ fontSize: 12, color: "var(--muted)" }}>
                  满分 5.0 · {summary.user_rating_count} 条用户评价
                </div>
              </div>

              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {[5, 4, 3, 2, 1].map((star) => {
                  const cnt = summary.distribution[String(star)] || 0;
                  const pct = totalCount > 0 ? Math.round((cnt / totalCount) * 100) : 0;
                  return (
                    <div key={star} style={{ display: "flex", alignItems: "center", gap: 10, fontSize: 12 }}>
                      <span style={{ width: 28, textAlign: "right", color: "var(--muted)", fontWeight: 600 }}>
                        {star}★
                      </span>
                      <div className="rating-bar-track">
                        <div className="rating-bar-fill" style={{ width: `${pct}%` }} />
                      </div>
                      <span style={{ width: 32, fontSize: 11.5, color: "var(--faint)" }}>{cnt}</span>
                    </div>
                  );
                })}

                <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 6 }}>
                  {summary.has_github_source && (
                    <span className="ax-badge ax-badge-info">
                      {t("communityScore")} {summary.community_rating.toFixed(1)} (★{summary.github_stars} · Fork {summary.github_forks})
                    </span>
                  )}
                  <span className="ax-badge">
                    {t("userScore")} {summary.user_rating_count > 0 ? summary.user_rating_avg.toFixed(1) : "暂无"} ({summary.user_rating_count})
                  </span>
                </div>
              </div>
            </div>

            {summary.rating_policy_note && (
              <div
                style={{
                  padding: "10px 13px",
                  borderRadius: 8,
                  background: "var(--surface-2)",
                  border: "1px solid var(--border)",
                  fontSize: 12,
                  color: "var(--muted)",
                  lineHeight: 1.55,
                }}
              >
                🛡️ {summary.rating_policy_note}
              </div>
            )}

            {composerOpen && (
              <div
                style={{
                  padding: 16,
                  borderRadius: 10,
                  background: "var(--surface-2)",
                  border: "1px solid var(--border-strong)",
                }}
              >
                {!token ? (
                  <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 12, flexWrap: "wrap" }}>
                    <span style={{ fontSize: 13, color: "var(--muted)" }}>
                      登录后即可发表真实评价（为防刷分，每位用户对同一应用限评一次，开发者不可自评）。
                    </span>
                    <Link href="/developer" className="button button-primary" style={{ height: 34 }}>
                      前往登录
                    </Link>
                  </div>
                ) : (
                  <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                    <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 10 }}>
                      <div style={{ display: "flex", alignItems: "center", gap: 4 }}>
                        <span style={{ fontSize: 12.5, color: "var(--muted)", marginRight: 6 }}>您的评分：</span>
                        {[1, 2, 3, 4, 5].map((s) => (
                          <button
                            key={s}
                            type="button"
                            className="star-btn"
                            onClick={() => setRating(s)}
                            style={{ color: s <= rating ? "#f59e0b" : "var(--border-strong)" }}
                            aria-label={`${s} stars`}
                          >
                            ★
                          </button>
                        ))}
                        <strong style={{ marginLeft: 6, fontSize: 13 }}>{rating}.0</strong>
                      </div>

                      <div className="segmented">
                        {(
                          [
                            ["phone", t("phone")],
                            ["tablet", t("tablet")],
                            ["pc_2in1", t("pc2in1")],
                          ] as [DeviceType, string][]
                        ).map(([dev, lbl]) => (
                          <button
                            key={dev}
                            type="button"
                            className={deviceType === dev ? "active" : ""}
                            onClick={() => setDeviceType(dev)}
                          >
                            {lbl}
                          </button>
                        ))}
                      </div>
                    </div>

                    <input
                      className="input"
                      placeholder="评价标题（可选，例如：平板横屏适配很丝滑）"
                      value={title}
                      onChange={(e) => setTitle(e.target.value)}
                      maxLength={120}
                    />
                    <textarea
                      className="textarea"
                      rows={3}
                      placeholder="分享你在鸿蒙手机、平板或 PC 上的真实体验（详尽评价享有更高防刷分可信权重）…"
                      value={content}
                      onChange={(e) => setContent(e.target.value)}
                      maxLength={2000}
                    />
                    <div style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
                      <button type="button" className="button" onClick={() => setComposerOpen(false)}>
                        取消
                      </button>
                      <button type="submit" className="button button-primary" disabled={busy}>
                        {busy ? "提交中..." : t("submitReview")}
                      </button>
                    </div>
                  </form>
                )}
              </div>
            )}

            {summary.reviews.length === 0 ? (
              <div style={{ padding: "18px 0", textAlign: "center", color: "var(--muted)", fontSize: 13 }}>
                暂无用户文字评论，欢迎成为首位评价体验者。
              </div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                {summary.reviews.map((rv) => (
                  <div key={rv.id} className="review-card">
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
                      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                        <span
                          style={{
                            width: 28,
                            height: 28,
                            borderRadius: "50%",
                            background: "var(--surface-3)",
                            display: "inline-grid",
                            placeItems: "center",
                            fontSize: 12,
                            fontWeight: 700,
                          }}
                        >
                          {rv.author_name.slice(0, 1).toUpperCase()}
                        </span>
                        <strong style={{ fontSize: 13 }}>{rv.author_name}</strong>
                        <span style={{ color: "#f59e0b", fontSize: 13 }}>
                          {"★".repeat(rv.rating)}
                          {"☆".repeat(5 - rv.rating)}
                        </span>
                        {rv.is_verified_download && (
                          <span className="ax-badge ax-badge-success">已验证体验</span>
                        )}
                        {rv.is_flagged_anomaly && (
                          <span className="ax-badge ax-badge-warning">权重已降权</span>
                        )}
                      </div>
                      <span style={{ fontSize: 11.5, color: "var(--faint)" }}>
                        {rv.device_type} {rv.app_version ? `· v${rv.app_version}` : ""} · {formatDateTime(rv.created_at)}
                      </span>
                    </div>
                    {rv.title && <strong style={{ fontSize: 13.5 }}>{rv.title}</strong>}
                    {rv.content && (
                      <p style={{ margin: 0, fontSize: 13, color: "var(--text)", lineHeight: 1.65, whiteSpace: "pre-wrap" }}>
                        {rv.content}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </div>
    </section>
  );
}

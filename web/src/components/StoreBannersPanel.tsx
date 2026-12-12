"use client";

import React, { useEffect, useState } from "react";
import { apiFetch, AppSummary, mediaUrl, StoreBannerItem } from "@/lib/api";
import { useConsoleI18n } from "@/lib/consoleI18n";
import { OFFICIAL_CATEGORIES } from "./StoreShell";
import SearchableAppPicker from "./SearchableAppPicker";

const PRESET_COLORS = [
  "#0A59F7",
  "#4F46E5",
  "#0F766E",
  "#BE185D",
  "#D97706",
  "#2563EB",
  "#1D4ED8",
  "#7C3AED",
];

export default function StoreBannersPanel({
  token,
  publishedApps,
}: {
  token: string;
  publishedApps: AppSummary[];
}) {
  const { ct, tCategory, formatNumber } = useConsoleI18n();
  const [banners, setBanners] = useState<StoreBannerItem[]>([]);
  const [scopeFilter, setScopeFilter] = useState<"all" | "apps_top" | "category_top">("all");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ type: "error" | "success"; text: string } | null>(null);

  // Create / Edit Form
  const [editingId, setEditingId] = useState<number | null>(null);
  const [scope, setScope] = useState<"apps_top" | "category_top">("apps_top");
  const [category, setCategory] = useState<string>(OFFICIAL_CATEGORIES[0]);
  const [appId, setAppId] = useState<string>("");
  const [eyebrow, setEyebrow] = useState(() => ct("重磅精选"));
  const [title, setTitle] = useState("");
  const [subtitle, setSubtitle] = useState("");
  const [accentColor, setAccentColor] = useState("#0A59F7");
  const [sortOrder, setSortOrder] = useState(10);
  const [isPublished, setIsPublished] = useState(true);

  const loadBanners = async (isCancelled?: () => boolean) => {
    setLoading(true);
    try {
      const list = await apiFetch<StoreBannerItem[]>("/api/v1/admin/banners", {}, token);
      if (isCancelled?.()) return;
      setBanners(list);
    } catch (err) {
      if (isCancelled?.()) return;
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("加载推荐横幅失败") });
    } finally {
      if (!isCancelled?.()) setLoading(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    loadBanners(() => cancelled);
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  const resetForm = () => {
    setEditingId(null);
    setScope("apps_top");
    setCategory(OFFICIAL_CATEGORIES[0]);
    setAppId("");
    setEyebrow(ct("重磅精选"));
    setTitle("");
    setSubtitle("");
    setAccentColor("#0A59F7");
    setSortOrder(10);
    setIsPublished(true);
  };

  const startEdit = (b: StoreBannerItem) => {
    setEditingId(b.id);
    setScope(b.scope);
    setCategory(b.category || OFFICIAL_CATEGORIES[0]);
    setAppId(b.app_id ? String(b.app_id) : "");
    setEyebrow(b.eyebrow || "");
    setTitle(b.title);
    setSubtitle(b.subtitle || "");
    setAccentColor(b.accent_color || "#0A59F7");
    setSortOrder(b.sort_order);
    setIsPublished(b.is_published);
    setMsg(null);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) {
      setMsg({ type: "error", text: ct("请填写横幅标题") });
      return;
    }
    setBusy(true);
    setMsg(null);
    try {
      const parsedSort = Number(sortOrder);
      const payload = {
        scope,
        category: scope === "category_top" ? category : null,
        eyebrow: eyebrow.trim(),
        title: title.trim(),
        subtitle: subtitle.trim(),
        accent_color: accentColor,
        app_id: appId ? Number(appId) : null,
        sort_order: Number.isFinite(parsedSort) && parsedSort >= 0 ? Math.min(9999, Math.round(parsedSort)) : 100,
        is_published: isPublished,
      };
      if (editingId) {
        await apiFetch(
          `/api/v1/admin/banners/${editingId}`,
          { method: "PATCH", body: JSON.stringify(payload) },
          token
        );
        setMsg({ type: "success", text: ct("推荐横幅已更新。") });
      } else {
        await apiFetch(
          "/api/v1/admin/banners",
          { method: "POST", body: JSON.stringify(payload) },
          token
        );
        setMsg({ type: "success", text: ct("推荐横幅已创建并生效。") });
      }
      resetForm();
      await loadBanners();
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("保存失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleTogglePublish = async (b: StoreBannerItem) => {
    setBusy(true);
    setMsg(null);
    try {
      await apiFetch(
        `/api/v1/admin/banners/${b.id}`,
        { method: "PATCH", body: JSON.stringify({ is_published: !b.is_published }) },
        token
      );
      await loadBanners();
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("更新展示状态失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async (b: StoreBannerItem) => {
    if (!window.confirm(ct("确认删除重磅推荐「{title}」吗？", { title: b.title }))) return;
    setBusy(true);
    setMsg(null);
    try {
      await apiFetch(`/api/v1/admin/banners/${b.id}`, { method: "DELETE" }, token);
      if (editingId === b.id) resetForm();
      await loadBanners();
      setMsg({ type: "success", text: ct("已删除横幅「{title}」。", { title: b.title }) });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("删除横幅失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleUploadCover = async (bannerId: number, file: File) => {
    setBusy(true);
    setMsg(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      await apiFetch(`/api/v1/admin/banners/${bannerId}/cover`, { method: "POST", body: fd }, token);
      await loadBanners();
      setMsg({ type: "success", text: ct("横幅封面图已上传更新。") });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("上传封面失败") });
    } finally {
      setBusy(false);
    }
  };

  const visibleBanners = banners.filter((b) =>
    scopeFilter === "all" ? true : b.scope === scopeFilter
  );

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}

      <section className="panel">
        <div className="panel-header">
          <div>
            <h2>{editingId ? ct("编辑重磅推荐横幅 #{id}", { id: editingId }) : ct("新增重磅精选 / 分类顶部推荐")}</h2>
            <p>{ct("单独配置「应用首页顶部重磅精选」多图轮播，或 8 大分类频道顶部的独立重磅推荐")}</p>
          </div>
          {editingId && (
            <button type="button" className="button" onClick={resetForm}>
              {ct("取消编辑")}
            </button>
          )}
        </div>

        <form className="panel-body" onSubmit={handleSave} style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 12 }}>
            <div className="field" style={{ marginBottom: 0 }}>
              <label>{ct("推荐位置")}</label>
              <select
                className="input"
                value={scope}
                onChange={(e) => setScope(e.target.value as "apps_top" | "category_top")}
              >
                <option value="apps_top">{ct("首页顶部 · 重磅精选 (apps_top)")}</option>
                <option value="category_top">{ct("分类页顶部 · 分类重磅推荐 (category_top)")}</option>
              </select>
            </div>

            {scope === "category_top" && (
              <div className="field" style={{ marginBottom: 0 }}>
                <label>{ct("所属分类")}</label>
                <select className="input" value={category} onChange={(e) => setCategory(e.target.value)}>
                  {OFFICIAL_CATEGORIES.map((c) => (
                    <option key={c} value={c}>
                      {tCategory(c)}
                    </option>
                  ))}
                </select>
              </div>
            )}

            <div className="field" style={{ marginBottom: 0 }}>
              <label>{ct("角标 (Eyebrow)")}</label>
              <input className="input" value={eyebrow} onChange={(e) => setEyebrow(e.target.value)} placeholder={ct("重磅精选 / 编辑推荐")} />
            </div>

            <div className="field" style={{ marginBottom: 0 }}>
              <label>{ct("排序权重（越小越靠前）")}</label>
              <input
                className="input"
                type="number"
                value={sortOrder}
                onChange={(e) => setSortOrder(Number(e.target.value))}
              />
            </div>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: 12 }}>
            <div className="field" style={{ marginBottom: 0 }}>
              <label>{ct("主标题")}</label>
              <input
                className="input"
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder={ct("例如：Qly Mail · 专为鸿蒙多端打造的极速邮件客户端")}
              />
            </div>
            <div className="field" style={{ marginBottom: 0 }}>
              <label>{ct("副标题")}</label>
              <input
                className="input"
                value={subtitle}
                onChange={(e) => setSubtitle(e.target.value)}
                placeholder={ct("一句话推荐亮点")}
              />
            </div>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: 12 }}>
            <div className="field" style={{ marginBottom: 0 }}>
              <label>{ct("搜索并关联应用（点击横幅直达该应用）")}</label>
              <SearchableAppPicker
                apps={publishedApps}
                selectedIds={appId ? [Number(appId)] : []}
                onChange={(ids) => setAppId(ids[0] ? String(ids[0]) : "")}
                multiple={false}
                disabled={busy}
                compact={true}
                placeholder={ct("输入应用名、包名或分类搜索绑定...")}
                emptySelectedHint={ct("不绑定特定应用")}
              />
            </div>

            <div className="field" style={{ marginBottom: 0 }}>
              <label>{ct("渐变主色")}</label>
              <div style={{ display: "flex", gap: 6, alignItems: "center", flexWrap: "wrap" }}>
                {PRESET_COLORS.map((hex) => (
                  <button
                    key={hex}
                    type="button"
                    onClick={() => setAccentColor(hex)}
                    style={{
                      width: 26,
                      height: 26,
                      borderRadius: 6,
                      background: hex,
                      border: accentColor === hex ? "2px solid var(--text)" : "1px solid var(--border)",
                      cursor: "pointer",
                    }}
                    title={hex}
                  />
                ))}
                <input
                  className="input"
                  style={{ width: 100, height: 30, fontFamily: "monospace", fontSize: 12 }}
                  value={accentColor}
                  onChange={(e) => setAccentColor(e.target.value)}
                />
              </div>
            </div>
          </div>

          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 10 }}>
            <label style={{ display: "inline-flex", alignItems: "center", gap: 8, fontSize: 13, cursor: "pointer" }}>
              <input
                type="checkbox"
                checked={isPublished}
                onChange={(e) => setIsPublished(e.target.checked)}
                style={{ width: 16, height: 16, appearance: "auto" }}
              />
              {ct("立即上架展示")}
            </label>
            <button type="submit" className="button button-primary" disabled={busy}>
              {busy ? ct("保存中...") : editingId ? ct("保存横幅修改") : ct("发布推荐横幅")}
            </button>
          </div>
        </form>
      </section>

      <section className="panel">
        <div className="panel-header">
          <div>
            <h2>{ct("已配置的重磅推荐横幅 ({count})", { count: formatNumber(visibleBanners.length) })}</h2>
            <p>{ct("支持随时更换封面图、上下架切换与调整展示顺序")}</p>
          </div>
          <div className="segmented">
            <button type="button" className={scopeFilter === "all" ? "active" : ""} onClick={() => setScopeFilter("all")}>
              {ct("全部 ({count})", { count: formatNumber(banners.length) })}
            </button>
            <button type="button" className={scopeFilter === "apps_top" ? "active" : ""} onClick={() => setScopeFilter("apps_top")}>
              {ct("首页重磅精选 ({count})", {
                count: formatNumber(banners.filter((b) => b.scope === "apps_top").length),
              })}
            </button>
            <button type="button" className={scopeFilter === "category_top" ? "active" : ""} onClick={() => setScopeFilter("category_top")}>
              {ct("分类顶部推荐 ({count})", {
                count: formatNumber(banners.filter((b) => b.scope === "category_top").length),
              })}
            </button>
          </div>
        </div>

        <div className="panel-body">
          {loading ? (
            <div style={{ padding: 36, textAlign: "center", color: "var(--muted)" }}>{ct("加载中...")}</div>
          ) : visibleBanners.length === 0 ? (
            <div style={{ padding: 36, textAlign: "center", color: "var(--muted)" }}>{ct("暂无横幅")}</div>
          ) : (
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(320px, 1fr))", gap: 14 }}>
              {visibleBanners.map((b) => (
                <div
                  key={b.id}
                  style={{
                    border: "1px solid var(--border)",
                    borderRadius: 12,
                    overflow: "hidden",
                    background: "var(--surface-2)",
                    display: "flex",
                    flexDirection: "column",
                  }}
                >
                  <div
                    style={{
                      height: 112,
                      padding: 14,
                      position: "relative",
                      color: "#fff",
                      background: `linear-gradient(135deg, ${b.accent_color || "#0A59F7"}, #0f172a)`,
                      display: "flex",
                      flexDirection: "column",
                      justifyContent: "flex-end",
                    }}
                  >
                    {b.cover_url && (
                      <img
                        src={mediaUrl(b.cover_url)}
                        alt={b.title}
                        style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover", opacity: 0.4 }}
                      />
                    )}
                    <div style={{ position: "relative", zIndex: 2 }}>
                      <div style={{ fontSize: 11, opacity: 0.85 }}>
                        {b.scope === "apps_top"
                          ? ct("首页重磅精选 · #{order}", { order: b.sort_order })
                          : ct("分类：{category} · #{order}", {
                              category: b.category ? tCategory(b.category) : "-",
                              order: b.sort_order,
                            })}
                      </div>
                      <strong style={{ display: "block", fontSize: 15, marginTop: 2 }}>{b.title}</strong>
                    </div>
                  </div>
                  <div style={{ padding: 12, display: "flex", flexDirection: "column", gap: 8 }}>
                    <div style={{ fontSize: 12, color: "var(--muted)" }}>
                      {ct("关联应用：{app}", {
                        app: b.app ? `${b.app.name} (${b.app.slug})` : ct("未绑定"),
                      })}{" "}
                      ·{" "}
                      {b.is_published ? (
                        <span style={{ color: "var(--success)", fontWeight: 600 }}>{ct("已上架")}</span>
                      ) : (
                        <span>{ct("已下架")}</span>
                      )}
                    </div>
                    <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                      <button type="button" className="button" style={{ height: 28, fontSize: 12 }} onClick={() => startEdit(b)}>
                        {ct("编辑")}
                      </button>
                      <label className="button" style={{ height: 28, fontSize: 12, cursor: "pointer" }}>
                        {ct("上传封面")}
                        <input
                          type="file"
                          accept="image/*"
                          style={{ display: "none" }}
                          onChange={(e) => {
                            const f = e.target.files?.[0];
                            if (f) handleUploadCover(b.id, f);
                            e.target.value = "";
                          }}
                        />
                      </label>
                      <button
                        type="button"
                        className="button"
                        style={{ height: 28, fontSize: 12 }}
                        disabled={busy}
                        onClick={() => handleTogglePublish(b)}
                      >
                        {b.is_published ? ct("下架") : ct("上架")}
                      </button>
                      <button
                        type="button"
                        className="button button-danger"
                        style={{ height: 28, fontSize: 12 }}
                        disabled={busy}
                        onClick={() => handleDelete(b)}
                      >
                        {ct("删除")}
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </section>
    </div>
  );
}

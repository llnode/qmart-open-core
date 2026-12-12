"use client";

/**
 * Qmart Open Core — Staff App Metadata & Artwork Editor (`AdminAppEditPanel`).
 *
 * RBAC & Compliance Invariants:
 * - Both super admins and Community Volunteers can edit catalog text, icons, hero covers,
 *   device form factors, and regional Huawei AppGallery / AppTest availability without ever
 *   altering developer ownership or claim state.
 * - Matches server RBAC (`_ADMIN_ONLY_APP_FIELDS`): `github_repo` is read-only for volunteers
 *   editing another user's app and is ONLY included in `PATCH /api/v1/admin/apps/{id}` when
 *   actually changed; admin-only trust/metric fields (`auto_publish_github`, `github_stars`,
 *   `github_forks`) are never sent by non-admins so volunteers never trigger HTTP 403.
 * - Validates regional availability tokens before submission so typos are never promoted to `GLOBAL`.
 */

import React, { useState } from "react";
import { apiFetch, AppDetail, DeviceType, mediaUrl, parseAndValidateRegions } from "@/lib/api";
import { useConsoleI18n } from "@/lib/consoleI18n";
import { OFFICIAL_CATEGORIES } from "./StoreShell";
import { AxIcon } from "./UiControls";

const ALL_DEVICES: DeviceType[] = ["phone", "tablet", "pc_2in1"];

export default function AdminAppEditPanel({
  token,
  app,
  onSaved,
  onClose,
  standalone = false,
  isAdmin = false,
  currentUserId,
}: {
  token: string;
  app: AppDetail;
  onSaved: (updated: AppDetail) => void;
  onClose?: () => void;
  standalone?: boolean;
  isAdmin?: boolean;
  currentUserId?: number;
}) {
  const { ct, tCategory, tDevice } = useConsoleI18n();
  const isDeveloperOwned = Boolean(app.is_claimed || (!app.is_curated && app.owner_role === "developer"));
  const isOwnApp = Boolean(currentUserId != null && app.developer_id === currentUserId);
  const canEditGitHubRepo = Boolean(isAdmin || isOwnApp);
  const initialDeveloperOverride = (app.developer_name_override || "").trim();
  const initialGithubRepo = (app.github_repo || "").trim();
  const ownerDisplayLabel = app.owner_display_name || app.developer_name;
  const [name, setName] = useState(app.name);
  const [subtitle, setSubtitle] = useState(app.subtitle || "");
  const [description, setDescription] = useState(app.description || "");
  const [category, setCategory] = useState(app.category || OFFICIAL_CATEGORIES[0]);
  const [developerNameOverride, setDeveloperNameOverride] = useState(initialDeveloperOverride);
  const [githubRepo, setGithubRepo] = useState(app.github_repo || "");
  const [iconUrl, setIconUrl] = useState(app.icon_url || "");
  const [heroCoverUrl, setHeroCoverUrl] = useState(app.hero_cover_url || "");
  const [heroCoverSource, setHeroCoverSource] = useState(app.hero_cover_source || "none");
  const [appgalleryUrl, setAppgalleryUrl] = useState(app.appgallery_url || "");
  const [apptestUrl, setApptestUrl] = useState(app.apptest_url || "");
  const [appgalleryRegions, setAppgalleryRegions] = useState((app.appgallery_regions || []).join(","));
  const [apptestRegions, setApptestRegions] = useState((app.apptest_regions || []).join(","));
  const [devices, setDevices] = useState<DeviceType[]>(
    (app.supported_devices?.length ? app.supported_devices : ["phone"]) as DeviceType[]
  );
  const [isFeatured, setIsFeatured] = useState(app.is_featured);
  const [featuredRank, setFeaturedRank] = useState(app.featured_rank);
  const [status, setStatus] = useState(app.status);
  const [busy, setBusy] = useState(false);
  const [imgBusy, setImgBusy] = useState(false);
  const [errorText, setErrorText] = useState<string | null>(null);
  const [infoText, setInfoText] = useState<string | null>(null);

  const toggleDevice = (d: DeviceType) => {
    setDevices((prev) =>
      prev.includes(d) ? (prev.length > 1 ? prev.filter((x) => x !== d) : prev) : [...prev, d]
    );
  };

  const handleUploadIcon = async (file: File) => {
    setImgBusy(true);
    setErrorText(null);
    setInfoText(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const updated = await apiFetch<AppDetail>(
        `/api/v1/admin/apps/${app.id}/icon`,
        { method: "POST", body: fd },
        token
      );
      setIconUrl(updated.icon_url || "");
      setHeroCoverUrl(updated.hero_cover_url || "");
      setHeroCoverSource(updated.hero_cover_source || "none");
      setInfoText(ct("应用图标已上传更新"));
      onSaved(updated);
    } catch (err) {
      setErrorText(err instanceof Error ? err.message : ct("上传应用图标失败"));
    } finally {
      setImgBusy(false);
    }
  };

  const handleUploadHeroCover = async (file: File) => {
    setImgBusy(true);
    setErrorText(null);
    setInfoText(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const updated = await apiFetch<AppDetail>(
        `/api/v1/admin/apps/${app.id}/hero-cover`,
        { method: "POST", body: fd },
        token
      );
      setHeroCoverUrl(updated.hero_cover_url || "");
      setHeroCoverSource(updated.hero_cover_source || "custom");
      setInfoText(ct("详情页自定义顶部背景图已上传生效"));
      onSaved(updated);
    } catch (err) {
      setErrorText(err instanceof Error ? err.message : ct("上传顶部背景图失败"));
    } finally {
      setImgBusy(false);
    }
  };

  const handleRegenerateHeroCover = async () => {
    setImgBusy(true);
    setErrorText(null);
    setInfoText(null);
    try {
      const updated = await apiFetch<AppDetail>(
        `/api/v1/admin/apps/${app.id}/hero-cover/regenerate`,
        { method: "POST" },
        token
      );
      setHeroCoverUrl(updated.hero_cover_url || "");
      setHeroCoverSource(updated.hero_cover_source || "generated");
      setInfoText(ct("已按应用功能与图标配色重新生成顶部背景图"));
      onSaved(updated);
    } catch (err) {
      setErrorText(err instanceof Error ? err.message : ct("重新生成背景图失败"));
    } finally {
      setImgBusy(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorText(null);
    setInfoText(null);
    const agCheck = parseAndValidateRegions(appgalleryRegions);
    const atCheck = parseAndValidateRegions(apptestRegions);
    const invalidTokens = Array.from(new Set([...agCheck.invalid, ...atCheck.invalid]));
    if (invalidTokens.length > 0) {
      setErrorText(
        ct("区域代码无效：{tokens}（仅支持 GLOBAL / ALL / OVERSEAS 或 2 位 ISO 国家码，不含 XX/T1）", {
          tokens: invalidTokens.join(", "),
        })
      );
      return;
    }
    setBusy(true);
    try {
      const parsedRank = Number(featuredRank);
      const payloadBody: Record<string, unknown> = {
        name: name.trim(),
        subtitle: subtitle.trim(),
        description: description.trim(),
        category,
        supported_devices: devices,
        icon_url: iconUrl.trim() || null,
        hero_cover_url: heroCoverUrl.trim() || null,
        appgallery_url: appgalleryUrl.trim() || null,
        apptest_url: apptestUrl.trim() || null,
        appgallery_regions: agCheck.regions,
        apptest_regions: atCheck.regions,
        is_featured: isFeatured,
        featured_rank: Number.isFinite(parsedRank) && parsedRank >= 1 ? Math.min(9999, Math.round(parsedRank)) : 100,
        status,
      };
      // Only include `github_repo` when actually changed and permitted by RBAC so volunteers
      // editing metadata on another developer's app never trigger HTTP 403.
      const trimmedRepo = githubRepo.trim();
      if (canEditGitHubRepo && trimmedRepo !== initialGithubRepo) {
        payloadBody.github_repo = trimmedRepo || null;
      }
      // Only send developer_name_override for unclaimed platform-curated apps when explicitly modified
      if (!isDeveloperOwned && developerNameOverride.trim() !== initialDeveloperOverride) {
        payloadBody.developer_name_override = developerNameOverride.trim();
      }
      const updated = await apiFetch<AppDetail>(
        `/api/v1/admin/apps/${app.id}`,
        {
          method: "PATCH",
          body: JSON.stringify(payloadBody),
        },
        token
      );
      onSaved(updated);
    } catch (err) {
      setErrorText(err instanceof Error ? err.message : ct("保存应用信息失败"));
    } finally {
      setBusy(false);
    }
  };

  return (
    <form
      onSubmit={handleSubmit}
      className={standalone ? "panel" : undefined}
      style={
        standalone
          ? {
              padding: 20,
              display: "flex",
              flexDirection: "column",
              gap: 14,
            }
          : {
              padding: 16,
              borderRadius: 10,
              background: "var(--surface-2)",
              border: "1px solid var(--border-strong)",
              display: "flex",
              flexDirection: "column",
              gap: 12,
            }
      }
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
        <strong style={{ fontSize: standalone ? 15 : 14 }}>
          {ct("运营 / 志愿者直接编辑应用信息与图片 · #{id}", { id: app.id })}
        </strong>
        {onClose && (
          <button type="button" className="button" style={{ height: 28, fontSize: 12 }} onClick={onClose}>
            {ct("收起编辑")}
          </button>
        )}
      </div>

      <div
        style={{
          padding: "9px 12px",
          borderRadius: 8,
          background: "var(--surface)",
          border: "1px solid var(--border)",
          fontSize: 12.5,
          color: "var(--muted)",
          display: "flex",
          alignItems: "center",
          gap: 8,
          flexWrap: "wrap",
        }}
      >
        <span className={`ax-badge ${isDeveloperOwned ? "ax-badge-success" : ""}`}>
          {app.is_claimed
            ? ct("已认领")
            : isDeveloperOwned
            ? ct("开发者提交")
            : ct("平台收录")}
        </span>
        <span>
          {isDeveloperOwned
            ? ct("当前归属开发者：{owner}（管理员协助编辑不会变更应用归属、账号绑定或认领状态）", {
                owner: ownerDisplayLabel,
              })
            : ct("当前为平台收录应用（尚未被开发者认领），编辑不会影响后续开发者自主认领")}
        </span>
      </div>

      {errorText && <div className="alert alert-error" style={{ marginBottom: 0 }}>{errorText}</div>}
      {infoText && <div className="alert alert-success" style={{ marginBottom: 0 }}>{infoText}</div>}

      {/* Visual Media Controls: App Icon + Top Hero Background Image */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(min(260px, 100%), 1fr))",
          gap: 14,
          padding: 12,
          borderRadius: 10,
          background: "var(--surface)",
          border: "1px solid var(--border)",
        }}
      >
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          <span style={{ fontSize: 12, fontWeight: 600, color: "var(--muted)" }}>{ct("应用图标")}</span>
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <div className={`squircle ${iconUrl ? "has-img" : ""}`} style={{ width: 64, height: 64, borderRadius: 16 }}>
              {iconUrl ? <img src={mediaUrl(iconUrl)} alt={name} /> : name.slice(0, 1).toUpperCase()}
            </div>
            <label className="button" style={{ height: 32, fontSize: 12, cursor: imgBusy ? "wait" : "pointer" }}>
              <AxIcon name="image" size={13} />
              {imgBusy ? ct("处理中...") : ct("上传替换图标")}
              <input
                type="file"
                accept="image/png,image/jpeg,image/webp"
                hidden
                disabled={imgBusy}
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) handleUploadIcon(f);
                  e.target.value = "";
                }}
              />
            </label>
          </div>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8, flexWrap: "wrap" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <span style={{ fontSize: 12, fontWeight: 600, color: "var(--muted)" }}>{ct("详情页顶部背景图")}</span>
              <span className={`ax-badge ${heroCoverSource === "custom" ? "ax-badge-info" : "ax-badge-success"}`}>
                {heroCoverSource === "custom"
                  ? ct("自定义")
                  : heroCoverSource === "ai"
                  ? ct("AI 专属精绘")
                  : heroCoverUrl
                  ? ct("系统自动生成")
                  : ct("未生成")}
              </span>
            </div>
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
              <label className="button" style={{ height: 30, fontSize: 12, cursor: imgBusy ? "wait" : "pointer" }}>
                <AxIcon name="upload" size={13} />
                {ct("上传自定义背景图")}
                <input
                  type="file"
                  accept="image/png,image/jpeg,image/webp"
                  hidden
                  disabled={imgBusy}
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    if (f) handleUploadHeroCover(f);
                    e.target.value = "";
                  }}
                />
              </label>
              <button
                type="button"
                className="button"
                style={{ height: 30, fontSize: 12 }}
                disabled={imgBusy}
                onClick={handleRegenerateHeroCover}
              >
                <AxIcon name="refresh" size={13} />
                {ct("重新自动生成")}
              </button>
            </div>
          </div>
          <div
            style={{
              width: "100%",
              maxWidth: 360,
              aspectRatio: "16 / 9",
              borderRadius: 10,
              overflow: "hidden",
              border: "1px solid var(--border)",
              background: "var(--surface-2)",
            }}
          >
            {heroCoverUrl ? (
              <img
                src={mediaUrl(heroCoverUrl)}
                alt={ct("{name} 顶部背景图", { name })}
                style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }}
              />
            ) : (
              <div style={{ width: "100%", height: "100%", display: "grid", placeItems: "center", fontSize: 12, color: "var(--faint)" }}>
                {ct("保存或点击「重新自动生成」即可生成")}
              </div>
            )}
          </div>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 12 }}>
        <div className="field" style={{ marginBottom: 0 }}>
          <label>{ct("应用名称")}</label>
          <input className="input" required value={name} onChange={(e) => setName(e.target.value)} />
        </div>
        <div className="field" style={{ marginBottom: 0 }}>
          <label>
            {isDeveloperOwned
              ? ct("归属开发者（只读，不可被管理员编辑覆盖）")
              : ct("开发者显示名（默认使用 GitHub 用户名）")}
          </label>
          {isDeveloperOwned ? (
            <input className="input" value={ownerDisplayLabel} disabled readOnly />
          ) : (
            <input
              className="input"
              value={developerNameOverride}
              onChange={(e) => setDeveloperNameOverride(e.target.value)}
              placeholder={ct("留空则自动使用 GitHub owner")}
            />
          )}
        </div>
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
        <div className="field" style={{ marginBottom: 0 }}>
          <label>{ct("发布状态")}</label>
          <select className="input" value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="published">{ct("已发布 (published)")}</option>
            <option value="pending_review">{ct("待审核 (pending_review)")}</option>
            <option value="unpublished">{ct("已下架 (unpublished)")}</option>
            <option value="rejected">{ct("已驳回 (rejected)")}</option>
            <option value="draft">{ct("草稿 (draft)")}</option>
          </select>
        </div>
      </div>

      <div className="field" style={{ marginBottom: 0 }}>
        <label>{ct("一句话功能简介（简洁说明应用做什么）")}</label>
        <input className="input" value={subtitle} onChange={(e) => setSubtitle(e.target.value)} maxLength={200} />
      </div>

      <div className="field" style={{ marginBottom: 0 }}>
        <label>{ct("详细介绍")}</label>
        <textarea
          className="textarea"
          rows={5}
          value={description}
          onChange={(e) => setDescription(e.target.value)}
        />
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 12 }}>
        <div className="field" style={{ marginBottom: 0 }}>
          <label>
            {canEditGitHubRepo
              ? ct("GitHub 仓库 (owner/repo)")
              : ct("GitHub 仓库（仅管理员或原作者可修改）")}
          </label>
          <input
            className="input"
            value={githubRepo}
            onChange={(e) => setGithubRepo(e.target.value)}
            placeholder="owner/repo"
            disabled={!canEditGitHubRepo}
            readOnly={!canEditGitHubRepo}
          />
        </div>
        <div className="field" style={{ marginBottom: 0 }}>
          <label>{ct("图标 URL")}</label>
          <input className="input" value={iconUrl} onChange={(e) => setIconUrl(e.target.value)} placeholder="/media/..." />
        </div>
        <div className="field" style={{ marginBottom: 0 }}>
          <label>{ct("华为应用市场 AppGallery 链接（可选）")}</label>
          <input
            className="input"
            value={appgalleryUrl}
            onChange={(e) => setAppgalleryUrl(e.target.value)}
            placeholder="https://appgallery.huawei.com/app/detail?id=..."
          />
        </div>
        <div className="field" style={{ marginBottom: 0 }}>
          <label>{ct("华为 AppTest 邀测链接（可选）")}</label>
          <input
            className="input"
            value={apptestUrl}
            onChange={(e) => setApptestUrl(e.target.value)}
            placeholder="https://appgallery.huawei.com/apptest/..."
          />
        </div>
        <div className="field" style={{ marginBottom: 0 }}>
          <label>{ct("AppGallery 可用区域（留空=全球，支持 CN / OVERSEAS / ISO 国家码）")}</label>
          <input
            className="input"
            value={appgalleryRegions}
            onChange={(e) => setAppgalleryRegions(e.target.value)}
            placeholder={ct("GLOBAL 或 CN 或 CN,HK,SG 或 OVERSEAS")}
          />
        </div>
        <div className="field" style={{ marginBottom: 0 }}>
          <label>{ct("AppTest 可用区域（留空=全球，支持 CN / OVERSEAS / ISO 国家码）")}</label>
          <input
            className="input"
            value={apptestRegions}
            onChange={(e) => setApptestRegions(e.target.value)}
            placeholder={ct("GLOBAL 或 CN 或 OVERSEAS")}
          />
        </div>
        <div className="field" style={{ marginBottom: 0 }}>
          <label>{ct("精选排序权重（越小越前）")}</label>
          <input
            className="input"
            type="number"
            min={1}
            max={9999}
            value={featuredRank}
            onChange={(e) => setFeaturedRank(Number(e.target.value))}
          />
        </div>
      </div>

      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 12 }}>
        <div style={{ display: "flex", gap: 14, alignItems: "center", flexWrap: "wrap" }}>
          <span style={{ fontSize: 12, color: "var(--muted)" }}>{ct("支持形态：")}</span>
          {ALL_DEVICES.map((d) => (
            <label key={d} style={{ display: "inline-flex", alignItems: "center", gap: 5, fontSize: 12.5, cursor: "pointer" }}>
              <input
                type="checkbox"
                checked={devices.includes(d)}
                onChange={() => toggleDevice(d)}
                style={{ width: 15, height: 15, appearance: "auto" }}
              />
              {tDevice(d)}
            </label>
          ))}
          <label style={{ display: "inline-flex", alignItems: "center", gap: 5, fontSize: 12.5, cursor: "pointer", marginLeft: 10 }}>
            <input
              type="checkbox"
              checked={isFeatured}
              onChange={(e) => setIsFeatured(e.target.checked)}
              style={{ width: 15, height: 15, appearance: "auto" }}
            />
            {ct("设为精选推荐")}
          </label>
        </div>

        <button type="submit" className="button button-primary" disabled={busy}>
          {busy ? ct("保存中...") : ct("保存修改并立即生效")}
        </button>
      </div>
    </form>
  );
}

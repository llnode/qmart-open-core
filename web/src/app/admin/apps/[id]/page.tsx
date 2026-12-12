"use client";

/**
 * Qmart Open Core — Dedicated Single-App Review, Edit & Wizard Workspace (`/admin/apps/[id]`).
 *
 * RBAC & Queue Invariants:
 * - Supports stepping through the active review queue (`prev`/`next`/`nextPending`) while
 *   switching between Review, Metadata Edit (`AdminAppEditPanel`), and Package/Media Wizard (`AppListingWizard`).
 * - Strictly respects super-admin vs Community Volunteer boundaries:
 *   - `auto_publish_github` in `publishApp()` and the `trusted-source` toggle button are super-admin only.
 *   - Passes `isAdmin={isSuperAdmin}` + `currentUserId={user.id}` to `AdminAppEditPanel`, and
 *     `isAdmin={isSuperAdmin}` + `isStaff={true}` to `AppListingWizard`.
 *   - Hides the super-admin-only `developers` navigation item and skips `/api/v1/admin/developers`
 *     fetches for volunteers; displays live queue badge counts for both `claims` and `takedowns`.
 */

import React, { Suspense, useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import ConsoleShell, { ConsoleAuthBar, ConsoleNavGroup } from "@/components/ConsoleShell";
import AdminAppEditPanel from "@/components/AdminAppEditPanel";
import AppListingWizard from "@/components/AppListingWizard";
import { AxIcon, formatMinApi } from "@/components/UiControls";
import {
  AdminDevelopersOverview,
  AdminInstallStats,
  AdminReviewQueuesSummary,
  ApiError,
  apiFetch,
  AppDetail,
  AppSummary,
  DeviceType,
  formatBytes,
  mediaUrl,
  safeGitHubRepoUrl,
  safeGetItem,
  safeOfficialStoreUrl,
  safeRemoveItem,
  TakedownAdminOut,
  UserInfo,
  VideoDeviceType,
} from "@/lib/api";
import { useConsoleI18n } from "@/lib/consoleI18n";

const ADMIN_TOKEN_KEY = "qmart_admin_token";

type WorkspaceTab = "review" | "edit" | "wizard";

const SHARED_STAFF_NAV_KEYS = new Set([
  "installs",
  "pending",
  "curate",
  "banners",
  "explore",
  "claims",
  "takedowns",
  "published",
  "featured",
  "all",
]);

const ADMIN_ALLOWED_NAV_KEYS = new Set([...SHARED_STAFF_NAV_KEYS, "developers", "volunteers", "email"]);
const VOLUNTEER_ALLOWED_NAV_KEYS = new Set([...SHARED_STAFF_NAV_KEYS, "volunteer_me"]);

function clampNavForRole(raw: string, role?: string | null): string {
  if (role === "admin") return ADMIN_ALLOWED_NAV_KEYS.has(raw) ? raw : "pending";
  if (role === "volunteer") return VOLUNTEER_ALLOWED_NAV_KEYS.has(raw) ? raw : "pending";
  return SHARED_STAFF_NAV_KEYS.has(raw) ? raw : "pending";
}

function normalizeTab(raw: string | null): WorkspaceTab {
  if (raw === "edit" || raw === "wizard") return raw;
  return "review";
}

function AdminAppWorkspaceInner() {
  const params = useParams<{ id: string }>();
  const searchParams = useSearchParams();
  const router = useRouter();
  const { ct, tCategory, tDevice, formatDateTime, formatNumber } = useConsoleI18n();

  const rawId = params?.id || "";
  const appId = Number(rawId);
  const fromParam = searchParams.get("from") || "pending";
  const subParam = searchParams.get("sub") || "";
  const modeParam = searchParams.get("mode");

  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<UserInfo | null>(null);
  const [authChecked, setAuthChecked] = useState(false);

  const activeNavKey = clampNavForRole(fromParam, user?.role);

  const [app, setApp] = useState<AppDetail | null>(null);
  const [allApps, setAllApps] = useState<AppSummary[]>([]);
  const [installStats, setInstallStats] = useState<AdminInstallStats | null>(null);
  const [devOverview, setDevOverview] = useState<AdminDevelopersOverview | null>(null);
  const [openClaimsCount, setOpenClaimsCount] = useState(0);
  const [openTakedownsCount, setOpenTakedownsCount] = useState(0);

  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [tab, setTab] = useState<WorkspaceTab>(() => normalizeTab(modeParam));
  const [rejectReason, setRejectReason] = useState("");
  const [msg, setMsg] = useState<{ type: "error" | "success"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setTab(normalizeTab(modeParam));
  }, [modeParam, rawId]);

  useEffect(() => {
    const saved = safeGetItem(ADMIN_TOKEN_KEY);
    if (!saved) {
      setAuthChecked(true);
      return;
    }
    let active = true;
    setToken(saved);
    apiFetch<UserInfo>("/api/v1/auth/me", {}, saved)
      .then((u) => {
        if (!active) return;
        if (u.role !== "admin" && u.role !== "volunteer") throw new Error("not staff");
        setUser(u);
      })
      .catch(() => {
        if (!active) return;
        safeRemoveItem(ADMIN_TOKEN_KEY);
        setToken(null);
        setUser(null);
      })
      .finally(() => {
        if (active) setAuthChecked(true);
      });
    return () => {
      active = false;
    };
  }, []);

  const loadWorkspace = useCallback(
    async (tk = token, showSpinner = true, signal?: AbortSignal, role = user?.role) => {
      if (!tk || !Number.isFinite(appId) || appId <= 0) {
        if (!Number.isFinite(appId) || appId <= 0) {
          setLoadError(ct("无效的应用 ID"));
          setLoading(false);
        }
        return;
      }
      if (showSpinner) setLoading(true);
      setLoadError(null);
      try {
        const opts = signal ? { signal } : {};
        const [detail, list, statsRes, devsRes, tdRes, queuesRes] = await Promise.all([
          apiFetch<AppDetail>(`/api/v1/admin/apps/${appId}`, opts, tk),
          apiFetch<AppSummary[]>("/api/v1/admin/apps", opts, tk).catch(() => null),
          apiFetch<AdminInstallStats>("/api/v1/admin/stats/installs", opts, tk).catch(() => null),
          role === "admin"
            ? apiFetch<AdminDevelopersOverview>("/api/v1/admin/developers", opts, tk).catch(() => null)
            : Promise.resolve(null),
          apiFetch<TakedownAdminOut[]>("/api/v1/admin/takedowns", opts, tk).catch(() => null),
          apiFetch<AdminReviewQueuesSummary>("/api/v1/admin/queues/summary", opts, tk).catch(() => null),
        ]);
        if (signal?.aborted) return;
        setApp(detail);
        if (list) setAllApps(list);
        if (statsRes) setInstallStats(statsRes);
        if (devsRes) setDevOverview(devsRes);
        if (queuesRes) {
          setOpenClaimsCount(queuesRes.pending_claims_count);
          setOpenTakedownsCount(queuesRes.pending_takedowns_count);
        } else if (tdRes) {
          setOpenTakedownsCount(tdRes.filter((t) => t.status === "submitted" || t.status === "under_review").length);
        }
      } catch (err) {
        if (signal?.aborted) return;
        if (err instanceof ApiError && (err.status === 401 || err.status === 403)) {
          safeRemoveItem(ADMIN_TOKEN_KEY);
          setToken(null);
          setUser(null);
          return;
        }
        setLoadError(err instanceof Error ? err.message : ct("加载应用详情失败"));
      } finally {
        if (showSpinner && !signal?.aborted) setLoading(false);
      }
    },
    [appId, token, user?.role, ct]
  );

  useEffect(() => {
    if (!token || !user || (user.role !== "admin" && user.role !== "volunteer")) return;
    const ctrl = new AbortController();
    setMsg(null);
    setRejectReason("");
    loadWorkspace(token, true, ctrl.signal, user.role);
    return () => {
      ctrl.abort();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, user, appId]);

  const backHref = useMemo(() => {
    const qs = new URLSearchParams();
    qs.set("nav", activeNavKey);
    if (activeNavKey === "pending" && (subParam === "rejected" || subParam === "history" || subParam === "pending")) {
      qs.set("sub", subParam);
    }
    return `/admin?${qs.toString()}`;
  }, [activeNavKey, subParam]);

  const buildSiblingHref = useCallback(
    (targetId: number, targetMode: WorkspaceTab = tab) => {
      const qs = new URLSearchParams();
      qs.set("from", activeNavKey);
      if (activeNavKey === "pending" && subParam) qs.set("sub", subParam);
      if (targetMode !== "review") qs.set("mode", targetMode);
      return `/admin/apps/${targetId}?${qs.toString()}`;
    },
    [activeNavKey, subParam, tab]
  );

  const switchTab = (next: WorkspaceTab) => {
    setTab(next);
    if (typeof window !== "undefined") {
      const url = new URL(window.location.href);
      if (next === "review") url.searchParams.delete("mode");
      else url.searchParams.set("mode", next);
      window.history.replaceState({}, "", url.toString());
    }
  };

  const pendingApps = useMemo(() => allApps.filter((a) => a.status === "pending_review"), [allApps]);
  const rejectedAndUnpublishedApps = useMemo(
    () => allApps.filter((a) => a.status === "rejected" || a.status === "unpublished"),
    [allApps]
  );
  const publishedApps = useMemo(() => allApps.filter((a) => a.status === "published"), [allApps]);
  const featuredApps = useMemo(() => publishedApps.filter((a) => a.is_featured), [publishedApps]);

  const queueApps = useMemo(() => {
    if (activeNavKey === "pending") {
      if (subParam === "rejected") return rejectedAndUnpublishedApps;
      return pendingApps;
    }
    if (activeNavKey === "published") return publishedApps;
    if (activeNavKey === "featured") return featuredApps;
    return allApps;
  }, [activeNavKey, subParam, pendingApps, rejectedAndUnpublishedApps, publishedApps, featuredApps, allApps]);

  const currentQueueIdx = useMemo(() => queueApps.findIndex((a) => a.id === appId), [queueApps, appId]);
  const prevQueueApp = currentQueueIdx > 0 ? queueApps[currentQueueIdx - 1] : null;
  const nextQueueApp = currentQueueIdx >= 0 && currentQueueIdx < queueApps.length - 1 ? queueApps[currentQueueIdx + 1] : null;
  const nextPendingApp = useMemo(
    () => pendingApps.find((a) => a.id !== appId) || null,
    [pendingApps, appId]
  );

  const statusBadge = (status: string) => {
    if (status === "published") return <span className="ax-badge ax-badge-success"><i />{ct("已发布")}</span>;
    if (status === "pending_review") return <span className="ax-badge ax-badge-warning"><i />{ct("待审核")}</span>;
    if (status === "rejected") return <span className="ax-badge ax-badge-danger"><i />{ct("已驳回")}</span>;
    if (status === "unpublished") return <span className="ax-badge"><i />{ct("已下架")}</span>;
    return <span className="ax-badge"><i />{ct("草稿")}</span>;
  };

  const handleLogout = () => {
    safeRemoveItem(ADMIN_TOKEN_KEY);
    setToken(null);
    setUser(null);
    router.push("/admin");
  };

  const refreshAllLists = async (tk = token) => {
    if (!tk) return;
    const list = await apiFetch<AppSummary[]>("/api/v1/admin/apps", {}, tk).catch(() => null);
    if (list) setAllApps(list);
  };

  const publishApp = async (featured: boolean, trusted?: boolean) => {
    if (!token || !app) return;
    setMsg(null);
    setBusy(true);
    try {
      const publishBody: Record<string, unknown> = {
        is_featured: featured,
        featured_rank: featured ? 10 : 100,
      };
      // Only super admins may toggle `auto_publish_github`; volunteers omit it to avoid HTTP 403.
      if (user?.role === "admin" && trusted !== undefined) {
        publishBody.auto_publish_github = trusted;
      }
      const updated = await apiFetch<AppDetail>(
        `/api/v1/admin/apps/${app.id}/publish`,
        {
          method: "POST",
          body: JSON.stringify(publishBody),
        },
        token
      );
      setApp(updated);
      await refreshAllLists();
      setMsg({
        type: "success",
        text: featured
          ? ct("应用「{name}」已发布上架并设为精选。", { name: updated.name })
          : ct("应用「{name}」已发布上架。", { name: updated.name }),
      });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("发布失败") });
    } finally {
      setBusy(false);
    }
  };

  const toggleTrusted = async () => {
    if (!token || !app) return;
    setMsg(null);
    setBusy(true);
    try {
      const updated = await apiFetch<AppDetail>(
        `/api/v1/admin/apps/${app.id}/trusted-source`,
        { method: "PATCH", body: JSON.stringify({ auto_publish_github: !app.auto_publish_github }) },
        token
      );
      setApp(updated);
      await refreshAllLists();
      setMsg({
        type: "success",
        text: updated.auto_publish_github
          ? ct("已将「{name}」设为可信 GitHub 源，后续新 Release 将自动同步上架。", { name: updated.name })
          : ct("已关闭「{name}」的 GitHub 新版自动上架。", { name: updated.name }),
      });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("操作失败") });
    } finally {
      setBusy(false);
    }
  };

  const rejectApp = async () => {
    if (!token || !app) return;
    if (rejectReason.trim().length < 2) {
      setMsg({ type: "error", text: ct("请先填写至少 2 个字的驳回原因") });
      return;
    }
    setMsg(null);
    setBusy(true);
    try {
      const updated = await apiFetch<AppDetail>(
        `/api/v1/admin/apps/${app.id}/reject`,
        { method: "POST", body: JSON.stringify({ review_note: rejectReason.trim() }) },
        token
      );
      setApp(updated);
      setRejectReason("");
      await refreshAllLists();
      setMsg({ type: "success", text: ct("已驳回应用「{name}」。", { name: updated.name }) });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("操作失败") });
    } finally {
      setBusy(false);
    }
  };

  const unpublishApp = async () => {
    if (!token || !app) return;
    setMsg(null);
    setBusy(true);
    try {
      const trimmedNote = rejectReason.trim();
      const updated = await apiFetch<AppDetail>(
        `/api/v1/admin/apps/${app.id}/unpublish`,
        {
          method: "POST",
          body: JSON.stringify({ review_note: trimmedNote || null }),
        },
        token
      );
      setApp(updated);
      setRejectReason("");
      await refreshAllLists();
      setMsg({ type: "success", text: ct("应用「{name}」已下架。", { name: updated.name }) });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("操作失败") });
    } finally {
      setBusy(false);
    }
  };

  const syncGitHub = async () => {
    if (!token || !app) return;
    setMsg(null);
    setBusy(true);
    try {
      const res = await apiFetch<{ repo: string; synced_count: number; auto_published: boolean }>(
        `/api/v1/admin/apps/${app.id}/sync-github`,
        { method: "POST" },
        token
      );
      await loadWorkspace(token, false);
      setMsg({
        type: "success",
        text: res.auto_published
          ? ct("已从 {repo} 同步，新增 {count} 个版本（已按可信源自动上线）。", {
              repo: res.repo,
              count: res.synced_count,
            })
          : ct("已从 {repo} 同步，新增 {count} 个版本。", {
              repo: res.repo,
              count: res.synced_count,
            }),
      });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("同步失败") });
    } finally {
      setBusy(false);
    }
  };

  if (!authChecked) {
    return (
      <div className="auth-page">
        <div className="auth-card" style={{ textAlign: "center", padding: 32, color: "var(--muted)" }}>
          {ct("加载中...")}
        </div>
      </div>
    );
  }

  if (!token || !user) {
    return (
      <div className="auth-page">
        <div className="auth-card">
          <ConsoleAuthBar />
          <div className="brand-mark" style={{ marginBottom: 14 }}>
            <img src="/qmart-logo.png" alt="Qmart" className="logo-img" />
            <span className="brand-name">Qmart</span>
            <span className="admin-tag">Admin &amp; Volunteer</span>
          </div>
          <p style={{ margin: "0 0 18px", color: "var(--muted)", fontSize: 13 }}>
            {ct("请先登录管理员或社区志愿者账号，再进入应用审批与编辑工作台。")}
          </p>
          <Link href="/admin" className="button button-primary" style={{ width: "100%", height: 38 }}>
            {ct("登录运营审核后台")}
          </Link>
        </div>
      </div>
    );
  }

  const isSuperAdmin = user.role === "admin";
  const isVolunteer = user.role === "volunteer";

  const groups: ConsoleNavGroup[] = [
    {
      label: ct("审核与发布"),
      items: [
        { key: "installs", label: ct("Qmart 装机量统计"), icon: "overview", badge: installStats?.total_unique_devices },
        { key: "pending", label: ct("待审核队列"), icon: "clock", badge: pendingApps.length },
        { key: "curate", label: ct("GitHub 一键收录"), icon: "plus" },
        { key: "banners", label: ct("重磅推荐横幅"), icon: "image" },
        { key: "explore", label: ct("探索页推荐编排"), icon: "overview" },
        { key: "claims", label: ct("应用认领审核"), icon: "check", badge: openClaimsCount || undefined },
        { key: "takedowns", label: ct("DMCA / 下架工单"), icon: "shield", badge: openTakedownsCount || undefined },
        { key: "published", label: ct("已发布应用"), icon: "check", badge: publishedApps.length },
        { key: "featured", label: ct("精选推荐位"), icon: "star", badge: featuredApps.length },
        { key: "all", label: ct("全部应用"), icon: "list", badge: allApps.length },
      ],
    },
    {
      label: ct("用户与社区"),
      items: isSuperAdmin
        ? [
            { key: "developers", label: ct("开发者管理"), icon: "users", badge: devOverview?.total_developers },
            { key: "volunteers", label: ct("社区志愿者管理"), icon: "shield" },
            { key: "email", label: ct("邮件通知设置"), icon: "bell" },
          ]
        : [
            { key: "volunteer_me", label: ct("志愿者身份与离职"), icon: "shield" },
          ],
    },
  ];

  const screenshotGroups: Array<{ key: DeviceType; label: string }> = [
    { key: "phone", label: tDevice("phone") },
    { key: "tablet", label: tDevice("tablet") },
    { key: "pc_2in1", label: tDevice("pc_2in1") },
  ];

  const videoGroups: Array<{ key: VideoDeviceType; label: string }> = [
    { key: "universal", label: ct("全端通用") },
    { key: "phone", label: tDevice("phone") },
    { key: "tablet", label: tDevice("tablet") },
    { key: "pc_2in1", label: tDevice("pc_2in1") },
  ];

  const totalScreenshots = app
    ? app.screenshots.phone.length + app.screenshots.tablet.length + app.screenshots.pc_2in1.length
    : 0;
  const totalVideos = app
    ? videoGroups.reduce((sum, g) => sum + (app.videos?.[g.key]?.length || 0), 0)
    : 0;

  return (
    <ConsoleShell
      admin={true}
      portalBadge={isVolunteer ? "Volunteer" : "Admin"}
      portalTitle={isVolunteer ? "Qmart Volunteer" : "Qmart Admin"}
      workspaceName={user.display_name}
      workspaceSubtitle={isVolunteer ? ct("社区志愿者 · {email}", { email: user.email }) : user.email}
      workspaceAvatarUrl={user.avatar_url}
      groups={groups}
      activeKey={activeNavKey}
      onSelect={(k) => router.push(`/admin?nav=${encodeURIComponent(k)}`)}
      onLogout={handleLogout}
      breadcrumb={app ? ct("审查详情 · {name}", { name: app.name }) : ct("应用审批与编辑")}
    >
      {/* Top navigation & queue stepper bar */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: 12,
          flexWrap: "wrap",
          marginBottom: 16,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
          <Link href={backHref} className="button">
            <AxIcon name="arrowLeft" size={14} />
            {ct("返回应用列表")}
          </Link>
          {currentQueueIdx >= 0 && queueApps.length > 1 && (
            <span className="ax-badge">
              {formatNumber(currentQueueIdx + 1)} / {formatNumber(queueApps.length)}
            </span>
          )}
          {prevQueueApp && (
            <Link href={buildSiblingHref(prevQueueApp.id)} className="button" title={prevQueueApp.name}>
              ← {ct("上一个")}
            </Link>
          )}
          {nextQueueApp && (
            <Link href={buildSiblingHref(nextQueueApp.id)} className="button" title={nextQueueApp.name}>
              {ct("下一个")} →
            </Link>
          )}
          {!nextQueueApp && nextPendingApp && (
            <Link
              href={`/admin/apps/${nextPendingApp.id}?from=pending`}
              className="button button-primary"
              title={nextPendingApp.name}
            >
              {ct("处理下一个待审核 ({count})", { count: formatNumber(pendingApps.length) })} →
            </Link>
          )}
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
          <button
            type="button"
            className="button"
            disabled={loading || busy}
            onClick={() => loadWorkspace(token, false)}
          >
            <AxIcon name="refresh" size={14} />
            {ct("刷新数据")}
          </button>
          {app?.status === "published" && (
            <a href={`/apps/${encodeURIComponent(app.slug)}`} target="_blank" rel="noreferrer" className="button">
              <AxIcon name="external" size={14} />
              {ct("查看商店公开页")}
            </a>
          )}
        </div>
      </div>

      {loading ? (
        <div className="panel" style={{ padding: 48, textAlign: "center", color: "var(--muted)" }}>
          {ct("加载中...")}
        </div>
      ) : loadError || !app ? (
        <div className="panel" style={{ padding: 28 }}>
          <div className="alert alert-error" style={{ marginBottom: 16 }}>
            {loadError || ct("未找到该应用")}
          </div>
          <Link href={backHref} className="button">
            <AxIcon name="arrowLeft" size={14} />
            {ct("返回应用列表")}
          </Link>
        </div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          {/* App Identity & Primary Approval Decision Bar */}
          <div className="panel">
            <div
              className="panel-body"
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "flex-start",
                gap: 18,
                flexWrap: "wrap",
              }}
            >
              <div style={{ display: "flex", alignItems: "flex-start", gap: 16, minWidth: 260, flex: 1 }}>
                <div
                  className={`squircle ${app.icon_url ? "has-img" : ""}`}
                  style={{ width: 68, height: 68, borderRadius: 17, flexShrink: 0, fontSize: 24 }}
                >
                  {app.icon_url ? <img src={mediaUrl(app.icon_url)} alt={app.name} /> : app.name.slice(0, 1).toUpperCase()}
                </div>
                <div style={{ display: "flex", flexDirection: "column", gap: 6, minWidth: 0 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                    <h1 style={{ margin: 0, fontSize: 22, fontWeight: 650, letterSpacing: "-0.3px" }}>{app.name}</h1>
                    <span style={{ fontSize: 12, color: "var(--muted)", fontFamily: "monospace" }}>#{app.id}</span>
                    {statusBadge(app.status)}
                    {app.is_killer_app && (
                      <span className="ax-badge ax-badge-warning">
                        {app.killer_score != null
                          ? ct("杀手级 {score}", { score: formatNumber(app.killer_score) })
                          : ct("杀手级")}
                      </span>
                    )}
                    {app.is_featured && <span className="ax-badge ax-badge-info">{ct("精选")}</span>}
                    {app.is_claimed ? (
                      <span className="ax-badge ax-badge-success">{ct("已认领")}</span>
                    ) : !app.is_curated && app.owner_role === "developer" ? (
                      <span className="ax-badge ax-badge-success">{ct("开发者提交")}</span>
                    ) : (
                      <span className="ax-badge">{ct("平台收录")}</span>
                    )}
                    {app.auto_publish_github && <span className="ax-badge">{ct("可信源")}</span>}
                  </div>
                  {app.subtitle && (
                    <div style={{ fontSize: 13.5, color: "var(--muted)", lineHeight: 1.5 }}>{app.subtitle}</div>
                  )}
                  <div
                    style={{
                      display: "flex",
                      alignItems: "center",
                      gap: 10,
                      flexWrap: "wrap",
                      fontSize: 12,
                      color: "var(--muted)",
                    }}
                  >
                    <code style={{ color: "var(--text)" }}>{app.bundle_name}</code>
                    <span>·</span>
                    <span>{tCategory(app.category)}</span>
                    <span>·</span>
                    <span>{formatMinApi(app.min_api_version)}</span>
                    {app.latest_version && (
                      <>
                        <span>·</span>
                        <span>v{app.latest_version}</span>
                      </>
                    )}
                    <span>·</span>
                    <span>{app.developer_name}</span>
                    <span>·</span>
                    <span>{ct("累计下载 {count}", { count: formatNumber(app.download_count) })}</span>
                    {app.github_repo && (
                      <>
                        <span>·</span>
                        {safeGitHubRepoUrl(app.github_repo) ? (
                          <a
                            href={safeGitHubRepoUrl(app.github_repo)}
                            target="_blank"
                            rel="noopener noreferrer"
                            style={{ color: "var(--blue)" }}
                          >
                            GitHub: {app.github_repo}
                            {app.github_stars ? ` (★${formatNumber(app.github_stars)})` : ""}
                          </a>
                        ) : (
                          <span>
                            GitHub: {app.github_repo}
                            {app.github_stars ? ` (★${formatNumber(app.github_stars)})` : ""}
                          </span>
                        )}
                      </>
                    )}
                  </div>
                </div>
              </div>

              {/* Primary Review Action Buttons */}
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
                {app.github_repo && (
                  <>
                    <button type="button" className="button" disabled={busy} onClick={syncGitHub}>
                      <AxIcon name="refresh" size={14} />
                      {ct("同步 GitHub")}
                    </button>
                    {isSuperAdmin && (
                      <button type="button" className="button" disabled={busy} onClick={toggleTrusted}>
                        {app.auto_publish_github ? ct("关闭可信源自动发版") : ct("设为可信 GitHub 源")}
                      </button>
                    )}
                  </>
                )}
                <button type="button" className="button button-success" disabled={busy} onClick={() => publishApp(false)}>
                  <AxIcon name="check" size={14} />
                  {ct("通过并发布")}
                </button>
                <button
                  type="button"
                  className="button button-primary"
                  disabled={busy}
                  onClick={() => publishApp(true, isSuperAdmin ? Boolean(app.github_repo) : undefined)}
                >
                  <AxIcon name="star" size={14} />
                  {ct("发布并设为精选")}
                </button>
                {app.status === "published" && (
                  <button type="button" className="button button-danger" disabled={busy} onClick={unpublishApp}>
                    {ct("下架")}
                  </button>
                )}
              </div>
            </div>
          </div>

          {/* Feedback & Review Note Alerts */}
          {msg && (
            <div
              className={`alert alert-${msg.type}`}
              style={{
                marginBottom: 0,
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                gap: 12,
                flexWrap: "wrap",
              }}
            >
              <span>{msg.text}</span>
              {msg.type === "success" && nextPendingApp && (
                <Link
                  href={`/admin/apps/${nextPendingApp.id}?from=pending`}
                  className="button button-primary"
                  style={{ height: 30, fontSize: 12 }}
                >
                  {ct("处理下一个待审核 ({count})", { count: formatNumber(pendingApps.length) })} →
                </Link>
              )}
            </div>
          )}

          {(app.review_note || app.status === "rejected" || app.status === "unpublished") && (
            <div
              className={`alert ${app.status === "published" ? "alert-success" : "alert-error"}`}
              style={{ marginBottom: 0 }}
            >
              <strong>
                {app.status === "rejected"
                  ? ct("当前状态：已驳回")
                  : app.status === "unpublished"
                  ? ct("当前状态：已下架")
                  : ct("审核备注")}
              </strong>
              {" — "}
              {app.review_note || ct("（未填写原因）")}
            </div>
          )}

          {/* Dedicated Workspace Mode Tabs */}
          <div className="ax-tabs" style={{ marginBottom: 2 }}>
            <button type="button" className={tab === "review" ? "active" : ""} onClick={() => switchTab("review")}>
              {ct("审查与审批")}
            </button>
            <button type="button" className={tab === "edit" ? "active" : ""} onClick={() => switchTab("edit")}>
              {ct("编辑应用信息与图片")}
            </button>
            <button type="button" className={tab === "wizard" ? "active" : ""} onClick={() => switchTab("wizard")}>
              {ct("素材与安装包向导")}
            </button>
          </div>

          {tab === "review" && (
            <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
              {/* Reject / Unpublish Form Panel */}
              <div className="panel">
                <div className="panel-header">
                  <div>
                    <h2>{ct("审核驳回 / 下架处理")}</h2>
                    <p>{ct("填写清晰原因后驳回申请，或在已上架状态下附带原因执行下架")}</p>
                  </div>
                </div>
                <div className="panel-body" style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
                  <input
                    className="input"
                    style={{ flex: 1, minWidth: 260 }}
                    placeholder={ct("填写驳回原因（例如：截图分辨率不符 / 缺少有效 HAP 版本）")}
                    value={rejectReason}
                    onChange={(e) => setRejectReason(e.target.value)}
                  />
                  <button type="button" className="button button-danger" disabled={busy} onClick={rejectApp}>
                    {ct("驳回申请")}
                  </button>
                  {app.status === "published" && (
                    <button type="button" className="button" disabled={busy} onClick={unpublishApp}>
                      {ct("附原因下架")}
                    </button>
                  )}
                </div>
              </div>

              {/* Description, Metadata & Links */}
              <div className="panel">
                <div className="panel-header">
                  <div>
                    <h2>{ct("应用简介与基础元数据")}</h2>
                    <p>
                      {ct("{bundle} · {minApi} · 手机 {phone} 张 / 平板 {tablet} 张 / PC {pc} 张", {
                        bundle: app.bundle_name,
                        minApi: formatMinApi(app.min_api_version),
                        phone: formatNumber(app.screenshots.phone.length),
                        tablet: formatNumber(app.screenshots.tablet.length),
                        pc: formatNumber(app.screenshots.pc_2in1.length),
                      })}
                    </p>
                  </div>
                  <button type="button" className="button" onClick={() => switchTab("edit")}>
                    {ct("编辑应用信息")}
                  </button>
                </div>
                <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                  <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center", fontSize: 12.5 }}>
                    <span style={{ color: "var(--muted)" }}>{ct("支持形态：")}</span>
                    {(app.supported_devices?.length ? app.supported_devices : ["phone"]).map((d) => (
                      <span key={d} className="ax-badge">
                        {tDevice(d)}
                      </span>
                    ))}
                    <span style={{ color: "var(--muted)", marginInlineStart: 8 }}>
                      {ct("更新时间：{time}", { time: formatDateTime(app.updated_at) })}
                    </span>
                    {app.published_at && (
                      <span style={{ color: "var(--muted)" }}>
                        · {ct("发布时间：{time}", { time: formatDateTime(app.published_at) })}
                      </span>
                    )}
                  </div>

                  {(safeOfficialStoreUrl(app.appgallery_url, "appgallery") || safeOfficialStoreUrl(app.apptest_url, "apptest")) && (
                    <div style={{ display: "flex", gap: 14, flexWrap: "wrap", fontSize: 12.5 }}>
                      {safeOfficialStoreUrl(app.appgallery_url, "appgallery") && (
                        <a href={safeOfficialStoreUrl(app.appgallery_url, "appgallery")} target="_blank" rel="noopener noreferrer" style={{ color: "var(--blue)" }}>
                          AppGallery ↗
                        </a>
                      )}
                      {safeOfficialStoreUrl(app.apptest_url, "apptest") && (
                        <a href={safeOfficialStoreUrl(app.apptest_url, "apptest")} target="_blank" rel="noopener noreferrer" style={{ color: "var(--blue)" }}>
                          AppTest ↗
                        </a>
                      )}
                    </div>
                  )}

                  <div
                    style={{
                      padding: 14,
                      borderRadius: 8,
                      background: "var(--surface-2)",
                      border: "1px solid var(--border)",
                      fontSize: 13.5,
                      lineHeight: 1.7,
                      whiteSpace: "pre-wrap",
                      maxHeight: 280,
                      overflowY: "auto",
                    }}
                  >
                    {app.description?.trim() || ct("暂无详细介绍")}
                  </div>
                </div>
              </div>

              {/* Hero Cover + Screenshots + Videos */}
              <div className="panel">
                <div className="panel-header">
                  <div>
                    <h2>
                      {ct("媒体素材预览（截图 {screenshots} · 视频 {videos}）", {
                        screenshots: formatNumber(totalScreenshots),
                        videos: formatNumber(totalVideos),
                      })}
                    </h2>
                    <p>{ct("点击任意截图可在新标签页查看原图分辨率")}</p>
                  </div>
                  <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                    <button type="button" className="button" onClick={() => switchTab("edit")}>
                      {ct("替换图标 / 背景图")}
                    </button>
                    <button type="button" className="button" onClick={() => switchTab("wizard")}>
                      {ct("在向导中编辑素材")}
                    </button>
                  </div>
                </div>
                <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: 18 }}>
                  {mediaUrl(app.hero_cover_url) && (
                    <div>
                      <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
                        <strong>{ct("详情页顶部背景图")}</strong>
                        <span
                          className={`ax-badge ${
                            app.hero_cover_source === "custom" ? "ax-badge-info" : "ax-badge-success"
                          }`}
                        >
                          {app.hero_cover_source === "custom"
                            ? ct("自定义")
                            : app.hero_cover_source === "ai"
                            ? ct("AI 专属精绘")
                            : ct("系统自动生成")}
                        </span>
                      </div>
                      <a href={mediaUrl(app.hero_cover_url)} target="_blank" rel="noopener noreferrer" style={{ display: "inline-block" }}>
                        <img
                          src={mediaUrl(app.hero_cover_url)}
                          alt="hero cover"
                          style={{
                            width: "100%",
                            maxWidth: 460,
                            aspectRatio: "16 / 9",
                            objectFit: "cover",
                            borderRadius: 10,
                            border: "1px solid var(--border)",
                            display: "block",
                          }}
                        />
                      </a>
                    </div>
                  )}

                  {screenshotGroups.map((g) => {
                    const list = app.screenshots[g.key] || [];
                    return (
                      <div key={g.key}>
                        <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
                          <strong>
                            {g.label} ({formatNumber(list.length)})
                          </strong>
                        </div>
                        {list.length === 0 ? (
                          <div style={{ fontSize: 12.5, color: "var(--muted)" }}>{ct("暂未上传该形态截图")}</div>
                        ) : (
                          <div className="media-strip">
                            {list.map((img) => {
                              const safeImgUrl = mediaUrl(img.url);
                              if (!safeImgUrl) return null;
                              return (
                                <a
                                  key={img.id}
                                  href={safeImgUrl}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="media-thumb"
                                  title={`${img.width}×${img.height}`}
                                  style={{ textDecoration: "none", color: "inherit" }}
                                >
                                  <img src={safeImgUrl} alt="review" style={{ height: 180, display: "block" }} />
                                  {img.width > 0 && img.height > 0 && (
                                    <div
                                      style={{
                                        fontSize: 11,
                                        color: "var(--muted)",
                                        padding: "4px 6px",
                                        textAlign: "center",
                                        background: "var(--surface-2)",
                                      }}
                                    >
                                      {img.width}×{img.height}
                                    </div>
                                  )}
                                </a>
                              );
                            })}
                          </div>
                        )}
                      </div>
                    );
                  })}

                  {totalVideos > 0 && (
                    <div>
                      <strong style={{ display: "block", marginBottom: 8 }}>{ct("应用宣传视频")}</strong>
                      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: 12 }}>
                        {videoGroups.flatMap((g) =>
                          (app.videos?.[g.key] || []).map((vid) => (
                            <div
                              key={vid.id}
                              style={{
                                border: "1px solid var(--border)",
                                borderRadius: 10,
                                padding: 10,
                                background: "var(--surface-2)",
                              }}
                            >
                              <div style={{ fontSize: 12, color: "var(--muted)", marginBottom: 6 }}>
                                {g.label} · {vid.width}×{vid.height} · {formatBytes(vid.file_size)}
                              </div>
                              <video
                                controls
                                preload="metadata"
                                poster={vid.poster_url ? mediaUrl(vid.poster_url) : undefined}
                                src={mediaUrl(vid.url)}
                                style={{ width: "100%", maxHeight: 240, borderRadius: 8, background: "#000" }}
                              />
                            </div>
                          ))
                        )}
                      </div>
                    </div>
                  )}
                </div>
              </div>

              {/* Permissions */}
              <div className="panel">
                <div className="panel-header">
                  <div>
                    <h2>
                      {ct("解析出的 HarmonyOS 权限 ({count})", { count: formatNumber(app.permissions.length) })}
                    </h2>
                  </div>
                </div>
                <div className="panel-body">
                  <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                    {app.permissions.length === 0 ? (
                      <span style={{ color: "var(--muted)", fontSize: 12.5 }}>{ct("无声明权限")}</span>
                    ) : (
                      app.permissions.map((p) => (
                        <span key={p.name} className="ax-badge" title={p.name}>
                          {p.label}
                        </span>
                      ))
                    )}
                  </div>
                </div>
              </div>

              {/* Releases */}
              <div className="panel">
                <div className="panel-header">
                  <div>
                    <h2>{ct("安装包版本 ({count})", { count: formatNumber(app.releases.length) })}</h2>
                  </div>
                </div>
                <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                  {app.releases.length === 0 ? (
                    <span style={{ color: "var(--muted)", fontSize: 12.5 }}>{ct("暂无安装包版本")}</span>
                  ) : (
                    app.releases.map((r) => (
                      <div
                        key={r.id}
                        style={{
                          padding: "11px 14px",
                          border: "1px solid var(--border)",
                          borderRadius: 8,
                          display: "flex",
                          flexDirection: "column",
                          gap: 6,
                        }}
                      >
                        <div
                          style={{
                            display: "flex",
                            justifyContent: "space-between",
                            alignItems: "center",
                            flexWrap: "wrap",
                            gap: 8,
                          }}
                        >
                          <span>
                            <strong>{r.tag_name}</strong> · {r.asset_name} ({r.package_kind || "hap"} ·{" "}
                            {r.is_signed ? ct("已签名") : ct("未签名")})
                          </span>
                          <span style={{ color: "var(--muted)", fontSize: 12 }}>
                            {formatBytes(r.asset_size)} {r.sha256 ? `· SHA256 ${r.sha256.slice(0, 12)}...` : ""}
                            {r.published_at ? ` · ${formatDateTime(r.published_at)}` : ""}
                          </span>
                        </div>
                        {r.release_notes?.trim() && (
                          <div
                            style={{
                              fontSize: 12.5,
                              color: "var(--muted)",
                              whiteSpace: "pre-wrap",
                              lineHeight: 1.5,
                              maxHeight: 110,
                              overflowY: "auto",
                            }}
                          >
                            {r.release_notes.trim()}
                          </div>
                        )}
                      </div>
                    ))
                  )}
                </div>
              </div>
            </div>
          )}

          {tab === "edit" && (
            <AdminAppEditPanel
              key={`${app.id}-${app.updated_at}`}
              token={token}
              app={app}
              standalone={true}
              isAdmin={isSuperAdmin}
              currentUserId={user.id}
              onSaved={async (updated) => {
                setApp(updated);
                await refreshAllLists();
                setMsg({ type: "success", text: ct("应用「{name}」信息已更新并立即生效。", { name: updated.name }) });
              }}
            />
          )}

          {tab === "wizard" && (
            <AppListingWizard
              token={token}
              isAdmin={isSuperAdmin}
              isStaff={true}
              initialApp={app}
              onChanged={async (updated) => {
                setApp(updated);
                await refreshAllLists();
              }}
            />
          )}
        </div>
      )}
    </ConsoleShell>
  );
}

export default function AdminAppWorkspacePage() {
  return (
    <Suspense fallback={null}>
      <AdminAppWorkspaceInner />
    </Suspense>
  );
}

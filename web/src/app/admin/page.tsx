"use client";

/**
 * Qmart Open Core — Admin & Community Volunteer Operations Console (`/admin`).
 *
 * Role-Based Access Control (RBAC) & Architecture:
 * - Shared staff views (`SHARED_STAFF_NAV_KEYS`): installs telemetry, review queue & history,
 *   GitHub curation wizard, banners, Explore curation, ownership claims, DMCA takedowns, and catalog tables.
 * - Super-admin-only views (`ADMIN_ONLY_NAV_KEYS`): developer PII directory (`developers`),
 *   volunteer management (`volunteers`), and Cloudflare email settings (`email`).
 * - Clamps `?nav=` immediately via `effectiveNav` so volunteers never see a 1-frame heading/table
 *   mismatch or fire forbidden `/api/v1/admin/developers` requests; passes `isAdmin={isSuperAdmin}`
 *   + `isStaff={true}` to `AppListingWizard` so volunteers can publish without sending `auto_publish_github`.
 */

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import ConsoleShell, { ConsoleAuthBar, ConsoleNavGroup } from "@/components/ConsoleShell";
import AppListingWizard from "@/components/AppListingWizard";
import ExploreCuratorPanel from "@/components/ExploreCuratorPanel";
import AdminClaimsPanel from "@/components/AdminClaimsPanel";
import AdminTakedownsPanel from "@/components/AdminTakedownsPanel";
import StoreBannersPanel from "@/components/StoreBannersPanel";
import AdminInstallStatsPanel from "@/components/AdminInstallStatsPanel";
import AdminDevelopersPanel from "@/components/AdminDevelopersPanel";
import AdminVolunteersPanel from "@/components/AdminVolunteersPanel";
import AdminEmailSettingsPanel from "@/components/AdminEmailSettingsPanel";
import VolunteerSelfPanel from "@/components/VolunteerSelfPanel";
import { AxIcon } from "@/components/UiControls";
import {
  AdminDevelopersOverview,
  AdminInstallStats,
  AdminReviewHistory,
  AdminReviewHistoryItem,
  AdminReviewQueuesSummary,
  ApiError,
  apiFetch,
  AppDetail,
  AppSummary,
  AuthResponse,
  GoogleLoginPoll,
  GoogleLoginStart,
  safeExternalUrl,
  safeGetItem,
  safeRemoveItem,
  safeSetItem,
  TakedownAdminOut,
  UserInfo,
} from "@/lib/api";
import { useConsoleI18n } from "@/lib/consoleI18n";

const ADMIN_TOKEN_KEY = "qmart_admin_token";

const SHARED_STAFF_NAV_KEYS = [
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
];

const ADMIN_ONLY_NAV_KEYS = ["developers", "volunteers", "email"];
const ADMIN_ALLOWED_NAV_KEYS = new Set([...SHARED_STAFF_NAV_KEYS, ...ADMIN_ONLY_NAV_KEYS]);
const VOLUNTEER_ALLOWED_NAV_KEYS = new Set([...SHARED_STAFF_NAV_KEYS, "volunteer_me"]);
const VALID_NAV_KEYS = new Set([...SHARED_STAFF_NAV_KEYS, ...ADMIN_ONLY_NAV_KEYS, "volunteer_me"]);

function clampNavForRole(targetNav: string, role?: string | null): string {
  if (role === "admin") {
    return ADMIN_ALLOWED_NAV_KEYS.has(targetNav) ? targetNav : "pending";
  }
  if (role === "volunteer") {
    return VOLUNTEER_ALLOWED_NAV_KEYS.has(targetNav) ? targetNav : "pending";
  }
  return VALID_NAV_KEYS.has(targetNav) ? targetNav : "pending";
}

export default function AdminConsolePage() {
  const router = useRouter();
  const { ct, formatDateTime, formatNumber } = useConsoleI18n();
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<UserInfo | null>(null);

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [googleTx, setGoogleTx] = useState<GoogleLoginStart | null>(null);
  const pollTimerRef = useRef<number | null>(null);
  const pollActiveRef = useRef(false);

  const [nav, setNav] = useState("pending");
  const [pendingSubTab, setPendingSubTab] = useState<"pending" | "rejected" | "history">("pending");
  const [historyOutcomeFilter, setHistoryOutcomeFilter] = useState<"all" | "negative" | "approved" | "rejected" | "blocked" | "unpublished">("all");
  const [allApps, setAllApps] = useState<AppSummary[]>([]);
  const [reviewHistory, setReviewHistory] = useState<AdminReviewHistory | null>(null);
  const [installStats, setInstallStats] = useState<AdminInstallStats | null>(null);
  const [devOverview, setDevOverview] = useState<AdminDevelopersOverview | null>(null);
  const [takedowns, setTakedowns] = useState<TakedownAdminOut[]>([]);
  const [queuesSummary, setQueuesSummary] = useState<AdminReviewQueuesSummary | null>(null);
  const [tableSearch, setTableSearch] = useState("");
  const [wizardApp, setWizardApp] = useState<AppDetail | null>(null);
  const [msg, setMsg] = useState<{ type: "error" | "success"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  const syncUrlParams = (nextNav: string, nextSub?: "pending" | "rejected" | "history") => {
    if (typeof window === "undefined") return;
    const url = new URL(window.location.href);
    url.searchParams.set("nav", nextNav);
    if (nextNav === "pending" && nextSub && nextSub !== "pending") {
      url.searchParams.set("sub", nextSub);
    } else {
      url.searchParams.delete("sub");
    }
    window.history.replaceState({}, "", url.toString());
  };

  const selectNav = (nextNav: string, nextSub?: "pending" | "rejected" | "history") => {
    const allowedNav = clampNavForRole(nextNav, user?.role);
    setNav(allowedNav);
    if (nextSub) setPendingSubTab(nextSub);
    syncUrlParams(allowedNav, nextSub ?? (allowedNav === "pending" ? pendingSubTab : undefined));
  };

  const buildAppDetailHref = (
    appId: number,
    mode: "review" | "edit" = "review",
    overrideNav?: string,
    overrideSub?: "pending" | "rejected" | "history"
  ) => {
    const qs = new URLSearchParams();
    const targetNav = overrideNav || clampNavForRole(nav, user?.role);
    qs.set("from", targetNav);
    const targetSub = overrideSub ?? (targetNav === "pending" ? pendingSubTab : undefined);
    if (targetNav === "pending" && targetSub && targetSub !== "pending") {
      qs.set("sub", targetSub);
    }
    if (mode !== "review") qs.set("mode", mode);
    return `/admin/apps/${appId}?${qs.toString()}`;
  };

  useEffect(() => {
    if (typeof window === "undefined") return;
    const sp = new URLSearchParams(window.location.search);
    const qNav = sp.get("nav");
    const qSub = sp.get("sub");
    if (qNav && VALID_NAV_KEYS.has(qNav)) {
      setNav(qNav);
    }
    if (qSub === "pending" || qSub === "rejected" || qSub === "history") {
      setPendingSubTab(qSub);
    }
  }, []);

  const statusBadge = (status: string) => {
    if (status === "published") return <span className="ax-badge ax-badge-success"><i />{ct("已发布")}</span>;
    if (status === "pending_review") return <span className="ax-badge ax-badge-warning"><i />{ct("待审核")}</span>;
    if (status === "rejected") return <span className="ax-badge ax-badge-danger"><i />{ct("已驳回")}</span>;
    if (status === "unpublished") return <span className="ax-badge"><i />{ct("已下架")}</span>;
    if (status === "taken_down") return <span className="ax-badge ax-badge-danger"><i />{ct("已下架")}</span>;
    if (status === "under_review") return <span className="ax-badge ax-badge-info"><i />{ct("核查中")}</span>;
    if (status === "counter_notice") return <span className="ax-badge ax-badge-success"><i />{ct("已收抗辩")}</span>;
    if (status === "submitted") return <span className="ax-badge ax-badge-warning"><i />{ct("待受理")}</span>;
    return <span className="ax-badge"><i />{ct("草稿")}</span>;
  };

  const reviewOutcomeBadge = (outcome: string) => {
    if (outcome === "approved") return <span className="ax-badge ax-badge-success"><i />{ct("审核通过")}</span>;
    if (outcome === "rejected") return <span className="ax-badge ax-badge-danger"><i />{ct("人工驳回")}</span>;
    if (outcome === "blocked") return <span className="ax-badge ax-badge-danger"><i />{ct("拒绝录入")}</span>;
    if (outcome === "unpublished") return <span className="ax-badge ax-badge-warning"><i />{ct("下架处理")}</span>;
    return <span className="ax-badge"><i />{outcome}</span>;
  };

  // Clamp `?nav=` against role-allowed keys once the authenticated role is known
  useEffect(() => {
    if (!user) return;
    const allowed = clampNavForRole(nav, user.role);
    if (allowed !== nav) {
      setNav(allowed);
      syncUrlParams(allowed);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user?.role, nav]);

  // Unconditional unmount cleanup for Google login polling
  useEffect(() => {
    return () => {
      pollActiveRef.current = false;
      if (pollTimerRef.current !== null) {
        window.clearTimeout(pollTimerRef.current);
        pollTimerRef.current = null;
      }
    };
  }, []);

  useEffect(() => {
    const saved = safeGetItem(ADMIN_TOKEN_KEY);
    if (!saved) return;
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
      });
    return () => {
      active = false;
    };
  }, []);

  const loadAllApps = async (tk = token, role = user?.role) => {
    if (!tk) return;
    try {
      const [list, historyRes, statsRes, devsRes, tdRes, queuesRes] = await Promise.all([
        apiFetch<AppSummary[]>("/api/v1/admin/apps", {}, tk),
        apiFetch<AdminReviewHistory>("/api/v1/admin/review-history?limit=200", {}, tk).catch(() => null),
        apiFetch<AdminInstallStats>("/api/v1/admin/stats/installs", {}, tk).catch(() => null),
        role === "admin"
          ? apiFetch<AdminDevelopersOverview>("/api/v1/admin/developers", {}, tk).catch(() => null)
          : Promise.resolve(null),
        apiFetch<TakedownAdminOut[]>("/api/v1/admin/takedowns", {}, tk).catch(() => null),
        apiFetch<AdminReviewQueuesSummary>("/api/v1/admin/queues/summary", {}, tk).catch(() => null),
      ]);
      setAllApps(list);
      if (historyRes) setReviewHistory(historyRes);
      if (statsRes) setInstallStats(statsRes);
      if (devsRes) setDevOverview(devsRes);
      if (tdRes) setTakedowns(tdRes);
      if (queuesRes) setQueuesSummary(queuesRes);
    } catch (err) {
      if (err instanceof ApiError && (err.status === 401 || err.status === 403)) {
        safeRemoveItem(ADMIN_TOKEN_KEY);
        setToken(null);
        setUser(null);
        setMsg({ type: "error", text: err.message || ct("登录权限已变更或会话已失效，请重新登录。") });
        return;
      }
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("加载运营数据失败") });
    }
  };

  useEffect(() => {
    if (token && (user?.role === "admin" || user?.role === "volunteer")) loadAllApps(token, user.role);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, user]);

  const stopGooglePolling = () => {
    pollActiveRef.current = false;
    if (pollTimerRef.current !== null) {
      window.clearTimeout(pollTimerRef.current);
      pollTimerRef.current = null;
    }
    setGoogleTx(null);
  };

  const handleStartAdminGoogleLogin = async () => {
    setMsg(null);
    setBusy(true);
    stopGooglePolling();
    try {
      const started = await apiFetch<GoogleLoginStart>("/api/v1/auth/google/start", { method: "POST" });
      const authUrl = safeExternalUrl(started.authorization_url);
      if (!authUrl) throw new Error(ct("无效的 Google 授权链接"));
      setGoogleTx({ ...started, authorization_url: authUrl });
      window.open(authUrl, "_blank", "noopener,noreferrer");

      pollActiveRef.current = true;
      const pollOnce = async () => {
        if (!pollActiveRef.current) return;
        const expiresAtMs = started.expires_at < 1e12 ? started.expires_at * 1000 : started.expires_at;
        if (started.expires_at > 0 && Date.now() >= expiresAtMs) {
          stopGooglePolling();
          setMsg({ type: "error", text: ct("Google 登录已失效") });
          return;
        }
        try {
          const res = await apiFetch<GoogleLoginPoll>("/api/v1/auth/google/poll", {
            method: "POST",
            body: JSON.stringify({ transaction_id: started.transaction_id }),
          });
          if (!pollActiveRef.current) return;
          if (res.status === "complete" && res.access_token && res.user) {
            stopGooglePolling();
            if (res.user.role !== "admin" && res.user.role !== "volunteer") {
              setMsg({
                type: "error",
                text: ct("账号 {email} 不是管理员或社区志愿者，无权访问运营后台。", { email: res.user.email }),
              });
              return;
            }
            safeSetItem(ADMIN_TOKEN_KEY, res.access_token);
            setToken(res.access_token);
            setUser(res.user);
            return;
          }
          pollTimerRef.current = window.setTimeout(pollOnce, 3200);
        } catch (err) {
          if (!pollActiveRef.current) return;
          stopGooglePolling();
          setMsg({ type: "error", text: err instanceof Error ? err.message : ct("Google 登录已失效") });
        }
      };
      pollTimerRef.current = window.setTimeout(pollOnce, 3200);
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("发起 Google 登录失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    setBusy(true);
    try {
      const res = await apiFetch<AuthResponse>("/api/v1/auth/login", {
        method: "POST",
        body: JSON.stringify({ email_or_username: email, password }),
      });
      if (res.user.role !== "admin" && res.user.role !== "volunteer") {
        setMsg({ type: "error", text: ct("拒绝访问：仅管理员或 Qmart Community Volunteer 账号可登录运营后台。") });
        return;
      }
      safeSetItem(ADMIN_TOKEN_KEY, res.access_token);
      setToken(res.access_token);
      setUser(res.user);
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("登录失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleLogout = () => {
    stopGooglePolling();
    safeRemoveItem(ADMIN_TOKEN_KEY);
    setToken(null);
    setUser(null);
  };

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
            {ct("Qmart 管理员与社区志愿者（Community Volunteer）联合审核上架后台。")}
          </p>
          {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}

          <div style={{ marginBottom: 16 }}>
            <button
              type="button"
              className="button"
              style={{ width: "100%", height: 40, justifyContent: "center" }}
              disabled={busy}
              onClick={handleStartAdminGoogleLogin}
            >
              <AxIcon name="google" size={16} />
              {ct("使用管理员 / 志愿者 Google 账号登录")}
            </button>
            {googleTx && (
              <div style={{ marginTop: 10, padding: 10, borderRadius: 8, background: "var(--surface-2)", border: "1px solid var(--border)", fontSize: 12 }}>
                {ct("正在等待浏览器完成 Google 授权…")}{" "}
                <a href={googleTx.authorization_url} target="_blank" rel="noreferrer" style={{ color: "var(--blue)", textDecoration: "underline" }}>
                  {ct("重新打开授权页")}
                </a>{" "}
                ·{" "}
                <button type="button" className="button button-ghost" style={{ height: 22, padding: "0 4px", fontSize: 12 }} onClick={stopGooglePolling}>
                  {ct("取消")}
                </button>
              </div>
            )}
          </div>

          <div style={{ textAlign: "center", color: "var(--faint)", fontSize: 11, margin: "12px 0" }}>
            {ct("或使用邮箱 / 用户名密码登录")}
          </div>

          <form onSubmit={handleLogin}>
            <div className="field">
              <label>{ct("账号（邮箱或用户名）")}</label>
              <input
                className="input"
                required
                placeholder="admin@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>
            <div className="field">
              <label>{ct("密码")}</label>
              <input className="input" type="password" required value={password} onChange={(e) => setPassword(e.target.value)} />
            </div>
            <button className="button button-primary" style={{ width: "100%", height: 38 }} disabled={busy}>
              {ct("登录运营审核后台")}
            </button>
          </form>

          <div style={{ marginTop: 16, paddingTop: 14, borderTop: "1px solid var(--border)", textAlign: "center", fontSize: 12.5 }}>
            <Link href="/volunteer/join" style={{ color: "var(--blue)" }}>
              {ct("持有 Qmart Community Volunteer 邀请码？前往激活入驻 →")}
            </Link>
          </div>
        </div>
      </div>
    );
  }

  const isSuperAdmin = user.role === "admin";
  const isVolunteer = user.role === "volunteer";
  const effectiveNav = clampNavForRole(nav, user.role);

  const pendingApps = allApps.filter((a) => a.status === "pending_review");
  const rejectedAndUnpublishedApps = allApps.filter((a) => a.status === "rejected" || a.status === "unpublished");
  const publishedApps = allApps.filter((a) => a.status === "published");
  const featuredApps = publishedApps.filter((a) => a.is_featured);

  const baseVisibleApps =
    effectiveNav === "pending"
      ? pendingSubTab === "rejected"
        ? rejectedAndUnpublishedApps
        : pendingApps
      : effectiveNav === "published"
      ? publishedApps
      : effectiveNav === "featured"
      ? featuredApps
      : allApps;

  const qLower = tableSearch.trim().toLowerCase();
  const visibleApps = qLower
    ? baseVisibleApps.filter(
        (a) =>
          a.name.toLowerCase().includes(qLower) ||
          a.bundle_name.toLowerCase().includes(qLower) ||
          a.slug.toLowerCase().includes(qLower) ||
          (a.github_repo || "").toLowerCase().includes(qLower) ||
          (a.review_note || "").toLowerCase().includes(qLower) ||
          a.developer_name.toLowerCase().includes(qLower)
      )
    : baseVisibleApps;

  const historyItems: AdminReviewHistoryItem[] = (reviewHistory?.items || []).filter((item) => {
    if (historyOutcomeFilter === "negative") {
      if (item.outcome !== "rejected" && item.outcome !== "blocked" && item.outcome !== "unpublished") return false;
    } else if (historyOutcomeFilter !== "all" && item.outcome !== historyOutcomeFilter) {
      return false;
    }
    if (!qLower) return true;
    const hay = `${item.app_name} ${item.bundle_name || ""} ${item.github_repo || ""} ${item.actor_name} ${item.reason} ${item.category || ""}`.toLowerCase();
    return hay.includes(qLower);
  });

  const negativeHistoryCount =
    (reviewHistory?.rejected_count ?? 0) +
    (reviewHistory?.blocked_count ?? 0) +
    (reviewHistory?.unpublished_count ?? 0);

  const openTakedownsCount =
    queuesSummary?.pending_takedowns_count ??
    takedowns.filter(
      (t) => t.status === "submitted" || t.status === "under_review" || t.status === "counter_notice"
    ).length;
  const openClaimsCount = queuesSummary?.pending_claims_count;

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

  const titleMap: Record<string, string> = {
    installs: ct("Qmart 客户端装机量统计"),
    developers: ct("注册开发者统计与账号管理"),
    pending: ct("待审核队列"),
    curate: ct("GitHub 一键收录与直发"),
    banners: ct("首页与分类重磅推荐横幅"),
    explore: ct("探索页推荐编排"),
    claims: ct("开发者应用认领审核"),
    takedowns: ct("DMCA / 合规下架工单"),
    published: ct("已发布应用"),
    featured: ct("精选推荐位"),
    all: ct("全部应用"),
    volunteers: ct("Qmart Community Volunteer 团队管理"),
    email: ct("Cloudflare 邮件通知与多语言模板"),
    volunteer_me: ct("我的社区志愿者身份与离职"),
  };

  return (
    <ConsoleShell
      admin={true}
      portalBadge={isVolunteer ? "Volunteer" : "Admin"}
      portalTitle={isVolunteer ? "Qmart Volunteer" : "Qmart Admin"}
      workspaceName={user.display_name}
      workspaceSubtitle={isVolunteer ? ct("社区志愿者 · {email}", { email: user.email }) : user.email}
      workspaceAvatarUrl={user.avatar_url}
      groups={groups}
      activeKey={effectiveNav}
      onSelect={(k) => {
        selectNav(k);
        setMsg(null);
        if (k === "curate") setWizardApp(null);
      }}
      onLogout={handleLogout}
      breadcrumb={titleMap[effectiveNav] || ct("管理后台")}
    >
      <div className="page-heading">
        <div>
          <div className="eyebrow">{isVolunteer ? "QMART COMMUNITY VOLUNTEER" : "ADMIN OPERATIONS"}</div>
          <h1>{titleMap[effectiveNav]}</h1>
          <p>
            {isVolunteer
              ? ct("感谢协助共建 Qmart 社区！你可以审核待上架应用、管理已发布内容、设置图标/顶部背景图与截图，并编排首页横幅与探索卡片。")
              : ct("核验包体元数据、HarmonyOS 权限、SHA-256、图标/顶部背景图与三端截图后发布，或邀请 Qmart Community Volunteer 共同维护。")}
          </p>
        </div>
        {effectiveNav !== "curate" && (
          <button
            type="button"
            className="button button-primary"
            onClick={() => {
              setWizardApp(null);
              selectNav("curate");
            }}
          >
            <AxIcon name="plus" size={15} />
            {ct("GitHub 一键收录应用")}
          </button>
        )}
      </div>

      {effectiveNav === "installs" ? (
        <AdminInstallStatsPanel token={token} />
      ) : effectiveNav === "developers" && isSuperAdmin ? (
        <AdminDevelopersPanel
          token={token}
          isSuperAdmin={isSuperAdmin}
          currentUserId={user.id}
          onChanged={(ov) => setDevOverview(ov)}
          onInspectApp={(appId) => {
            router.push(`/admin/apps/${appId}?from=developers`);
          }}
        />
      ) : effectiveNav === "volunteers" && isSuperAdmin ? (
        <AdminVolunteersPanel token={token} />
      ) : effectiveNav === "email" && isSuperAdmin ? (
        <AdminEmailSettingsPanel token={token} />
      ) : effectiveNav === "volunteer_me" && isVolunteer ? (
        <VolunteerSelfPanel
          token={token}
          onResigned={(farewell) => {
            safeRemoveItem(ADMIN_TOKEN_KEY);
            setToken(null);
            setUser(null);
            setMsg({ type: "success", text: farewell });
          }}
        />
      ) : effectiveNav === "curate" ? (
        <AppListingWizard
          token={token}
          isAdmin={isSuperAdmin}
          isStaff={true}
          initialApp={wizardApp}
          onChanged={(updated) => {
            setWizardApp(updated);
            loadAllApps();
          }}
        />
      ) : effectiveNav === "banners" ? (
        <StoreBannersPanel token={token} publishedApps={publishedApps} />
      ) : effectiveNav === "explore" ? (
        <ExploreCuratorPanel token={token} publishedApps={publishedApps} />
      ) : effectiveNav === "claims" ? (
        <AdminClaimsPanel token={token} userRole={user?.role} onChanged={() => loadAllApps()} />
      ) : effectiveNav === "takedowns" ? (
        <AdminTakedownsPanel token={token} userRole={user?.role} allApps={allApps} onChanged={() => loadAllApps()} />
      ) : (
        <>
          <div className="stats-grid">
            <div className="stat-card" style={{ cursor: "pointer" }} onClick={() => selectNav("installs")}>
              <div className="stat-top"><span>{ct("Qmart 客户端装机量")}</span></div>
              <strong>{formatNumber(installStats?.total_unique_devices ?? 0)}</strong>
              <div className="stat-meta">
                {ct("今日活跃 {active} · Release 下载 {downloads} →", {
                  active: formatNumber(installStats?.active_today ?? 0),
                  downloads: formatNumber(installStats?.qmart_github_downloads ?? 0),
                })}
              </div>
            </div>
            {isSuperAdmin && (
              <div className="stat-card" style={{ cursor: "pointer" }} onClick={() => selectNav("developers")}>
                <div className="stat-top"><span>{ct("注册开发者")}</span></div>
                <strong>{formatNumber(devOverview?.total_developers ?? 0)}</strong>
                <div className="stat-meta">
                  {ct("今日新增 +{today} · 已交应用 {withApps} →", {
                    today: formatNumber(devOverview?.registered_today ?? 0),
                    withApps: formatNumber(devOverview?.developers_with_apps ?? 0),
                  })}
                </div>
              </div>
            )}
            <div
              className="stat-card"
              style={{ cursor: "pointer" }}
              onClick={() => {
                selectNav("pending", "pending");
              }}
            >
              <div className="stat-top"><span>{ct("待审核应用")}</span></div>
              <strong>{formatNumber(pendingApps.length)}</strong>
              <div className="stat-meta">{ct("首次上架必审 →")}</div>
            </div>
            <div
              className="stat-card"
              style={{ cursor: "pointer" }}
              onClick={() => {
                selectNav("pending", "history");
                setHistoryOutcomeFilter("negative");
              }}
            >
              <div className="stat-top"><span>{ct("拒绝 / 下架记录")}</span></div>
              <strong>{formatNumber(negativeHistoryCount)}</strong>
              <div className="stat-meta">
                {ct("已驳回/下架应用 {rejected} · 历史审核 {total} →", {
                  rejected: formatNumber(rejectedAndUnpublishedApps.length),
                  total: formatNumber(reviewHistory?.total ?? 0),
                })}
              </div>
            </div>
            <div className="stat-card" style={{ cursor: "pointer" }} onClick={() => selectNav("published")}>
              <div className="stat-top"><span>{ct("已发布上架")}</span></div>
              <strong>{formatNumber(publishedApps.length)}</strong>
              <div className="stat-meta">
                {ct("可信自动跟进 {count} →", {
                  count: formatNumber(allApps.filter((a) => a.auto_publish_github).length),
                })}
              </div>
            </div>
            <div className="stat-card" style={{ cursor: "pointer" }} onClick={() => selectNav("all")}>
              <div className="stat-top"><span>{ct("总应用数")}</span></div>
              <strong>{formatNumber(allApps.length)}</strong>
              <div className="stat-meta">{ct("含草稿、已驳回与已下架 →")}</div>
            </div>
          </div>

          {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}

          <div className="panel">
            <div className="panel-header" style={{ flexWrap: "wrap", gap: 12 }}>
              <div>
                <h2>
                  {effectiveNav === "pending"
                    ? pendingSubTab === "rejected"
                      ? ct("已驳回与已下架应用 ({count})", { count: formatNumber(visibleApps.length) })
                      : pendingSubTab === "history"
                      ? ct("历史审核与拒绝记录 ({count})", { count: formatNumber(historyItems.length) })
                      : ct("待审核队列 ({count})", { count: formatNumber(visibleApps.length) })
                    : `${titleMap[effectiveNav]} (${formatNumber(visibleApps.length)})`}
                </h2>
                <p>
                  {effectiveNav === "pending" && pendingSubTab === "history"
                    ? ct("汇总所有人工审核通过/驳回/下架日志，以及系统自动安全拦截与防搬运拒绝记录")
                    : effectiveNav === "pending" && pendingSubTab === "rejected"
                    ? ct("展示所有当前处于已驳回或已下架状态的应用及处理原因，可点击「审查 / 编辑」复核或重新上架")
                    : ct("点击「审查 / 编辑」查看完整媒体、权限或直接修改已发布应用的全部信息")}
                </p>
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
                {effectiveNav === "pending" && (
                  <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                    <button
                      type="button"
                      className={`button ${pendingSubTab === "pending" ? "button-primary" : ""}`}
                      onClick={() => selectNav("pending", "pending")}
                    >
                      {ct("待审核 ({count})", { count: formatNumber(pendingApps.length) })}
                    </button>
                    <button
                      type="button"
                      className={`button ${pendingSubTab === "rejected" ? "button-primary" : ""}`}
                      onClick={() => selectNav("pending", "rejected")}
                    >
                      {ct("已驳回 / 已下架 ({count})", { count: formatNumber(rejectedAndUnpublishedApps.length) })}
                    </button>
                    <button
                      type="button"
                      className={`button ${pendingSubTab === "history" ? "button-primary" : ""}`}
                      onClick={() => selectNav("pending", "history")}
                    >
                      {ct("历史审核结果 ({count})", { count: formatNumber(reviewHistory?.total ?? 0) })}
                    </button>
                  </div>
                )}
                <div className="search-box">
                  <AxIcon name="search" size={14} />
                  <input
                    placeholder={
                      effectiveNav === "pending" && pendingSubTab === "history"
                        ? ct("搜索应用、仓库、拒绝原因、审核人...")
                        : ct("搜索应用名、包名、开发者、备注...")
                    }
                    value={tableSearch}
                    onChange={(e) => setTableSearch(e.target.value)}
                  />
                </div>
              </div>
            </div>

            {effectiveNav === "pending" && pendingSubTab === "history" ? (
              <>
                <div
                  style={{
                    display: "flex",
                    gap: 8,
                    flexWrap: "wrap",
                    padding: "10px 16px",
                    borderBottom: "1px solid var(--border)",
                    background: "var(--surface-2)",
                  }}
                >
                  {[
                    { key: "all", label: ct("全部记录 ({count})", { count: formatNumber(reviewHistory?.total ?? 0) }) },
                    { key: "negative", label: ct("全部拒绝与下架 ({count})", { count: formatNumber(negativeHistoryCount) }) },
                    { key: "rejected", label: ct("人工驳回 ({count})", { count: formatNumber(reviewHistory?.rejected_count ?? 0) }) },
                    { key: "blocked", label: ct("拒绝录入 / 拦截 ({count})", { count: formatNumber(reviewHistory?.blocked_count ?? 0) }) },
                    { key: "unpublished", label: ct("下架处理 ({count})", { count: formatNumber(reviewHistory?.unpublished_count ?? 0) }) },
                    { key: "approved", label: ct("审核通过 ({count})", { count: formatNumber(reviewHistory?.approved_count ?? 0) }) },
                  ].map((tab) => (
                    <button
                      key={tab.key}
                      type="button"
                      className={`button ${historyOutcomeFilter === tab.key ? "button-primary" : ""}`}
                      style={{ height: 30, fontSize: 12, padding: "0 10px" }}
                      onClick={() => setHistoryOutcomeFilter(tab.key as typeof historyOutcomeFilter)}
                    >
                      {tab.label}
                    </button>
                  ))}
                </div>
                <div className="table-wrap">
                  <table className="ax-table">
                    <thead>
                      <tr>
                        <th>{ct("审核结果")}</th>
                        <th>{ct("应用 / 来源仓库")}</th>
                        <th>{ct("审核 / 拒绝原因")}</th>
                        <th>{ct("审核人")}</th>
                        <th>{ct("时间")}</th>
                        <th style={{ textAlign: "right" }}>{ct("操作")}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {historyItems.length === 0 ? (
                        <tr>
                          <td colSpan={6} style={{ textAlign: "center", padding: 36, color: "var(--muted)" }}>
                            {ct("暂无匹配的审核历史记录")}
                          </td>
                        </tr>
                      ) : (
                        historyItems.map((item) => (
                          <tr key={item.id}>
                            <td>
                              <div style={{ display: "flex", flexDirection: "column", gap: 4, alignItems: "flex-start" }}>
                                {reviewOutcomeBadge(item.outcome)}
                                <span style={{ fontSize: 11, color: "var(--muted)" }}>
                                  {item.source === "auto_moderation"
                                    ? item.category
                                      ? ct("自动安全审核 · {category}", { category: item.category })
                                      : ct("自动安全审核")
                                    : item.source === "staff_review"
                                    ? ct("人工审核")
                                    : ct("历史状态记录")}
                                </span>
                              </div>
                            </td>
                            <td>
                              <div>
                                <strong>{item.app_name}</strong>{" "}
                                {item.current_status && item.current_status !== "blocked" && statusBadge(item.current_status)}
                              </div>
                              <div style={{ fontSize: 12, color: "var(--muted)", fontFamily: "monospace" }}>
                                {item.github_repo || item.bundle_name || "-"}
                              </div>
                            </td>
                            <td style={{ maxWidth: 380, whiteSpace: "normal", lineHeight: 1.5, fontSize: 13 }}>
                              {item.reason || "-"}
                            </td>
                            <td>
                              <div style={{ fontSize: 13 }}>{item.actor_name}</div>
                              <div style={{ fontSize: 11, color: "var(--muted)" }}>{item.actor_role}</div>
                            </td>
                            <td style={{ fontSize: 12, color: "var(--muted)", whiteSpace: "nowrap" }}>
                              {formatDateTime(item.created_at)}
                            </td>
                            <td style={{ textAlign: "right", whiteSpace: "nowrap" }}>
                              {item.app_id ? (
                                <div style={{ display: "inline-flex", gap: 6, justifyContent: "flex-end" }}>
                                  <Link
                                    href={buildAppDetailHref(item.app_id, "review", "pending", "history")}
                                    className="button"
                                  >
                                    {ct("审查 / 编辑")}
                                  </Link>
                                </div>
                              ) : (
                                <span style={{ fontSize: 12, color: "var(--muted)" }}>{ct("入库前已拦截")}</span>
                              )}
                            </td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </>
            ) : (
              <div className="table-wrap">
                <table className="ax-table">
                  <thead>
                    <tr>
                      <th>{ct("应用")}</th>
                      <th>{ct("包名")}</th>
                      <th>{ct("来源")}</th>
                      <th>{effectiveNav === "pending" && pendingSubTab === "rejected" ? ct("驳回 / 下架原因") : ct("版本")}</th>
                      <th>{ct("状态")}</th>
                      <th style={{ textAlign: "right" }}>{ct("操作")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {visibleApps.length === 0 ? (
                      <tr>
                        <td colSpan={6} style={{ textAlign: "center", padding: 36 }}>
                          <div style={{ color: "var(--muted)", marginBottom: effectiveNav === "pending" ? 12 : 0 }}>
                            {effectiveNav === "pending" && pendingSubTab === "pending"
                              ? ct("当前待审核队列为空")
                              : ct("当前列表为空")}
                          </div>
                          {effectiveNav === "pending" && pendingSubTab === "pending" && (
                            <div style={{ display: "flex", justifyContent: "center", gap: 8, flexWrap: "wrap" }}>
                              <button
                                type="button"
                                className="button"
                                onClick={() => selectNav("pending", "rejected")}
                              >
                                {ct("查看已驳回 / 已下架 ({count})", { count: formatNumber(rejectedAndUnpublishedApps.length) })}
                              </button>
                              <button
                                type="button"
                                className="button button-primary"
                                onClick={() => {
                                  selectNav("pending", "history");
                                  setHistoryOutcomeFilter("all");
                                }}
                              >
                                {ct("查看历史审核与拒绝记录 ({count})", { count: formatNumber(reviewHistory?.total ?? 0) })}
                              </button>
                            </div>
                          )}
                        </td>
                      </tr>
                    ) : (
                      visibleApps.map((app) => (
                        <tr key={app.id}>
                          <td>
                            <Link
                              href={buildAppDetailHref(app.id, "review")}
                              style={{ fontWeight: 600, color: "var(--text)", textDecoration: "none" }}
                            >
                              {app.name}
                            </Link>{" "}
                            {app.is_killer_app && (
                              <span className="ax-badge ax-badge-warning">
                                {app.killer_score != null
                                  ? ct("杀手级 {score}", { score: formatNumber(app.killer_score) })
                                  : ct("杀手级")}
                              </span>
                            )}{" "}
                            {app.is_featured && <span className="ax-badge ax-badge-info">{ct("精选")}</span>}{" "}
                            {app.is_claimed && <span className="ax-badge ax-badge-success">{ct("已认领")}</span>}{" "}
                            {app.auto_publish_github && <span className="ax-badge">{ct("可信源")}</span>}
                          </td>
                          <td style={{ fontFamily: "monospace", fontSize: 12 }}>{app.bundle_name}</td>
                          <td>
                            {app.github_repo
                              ? `${app.github_repo}${app.github_stars ? ` (★${formatNumber(app.github_stars)})` : ""}`
                              : ct("本地上传包")}
                          </td>
                          <td style={{ maxWidth: 340, whiteSpace: "normal", fontSize: 12.5, lineHeight: 1.45 }}>
                            {effectiveNav === "pending" && pendingSubTab === "rejected" ? (
                              <span>{app.review_note || ct("（未填写原因）")}</span>
                            ) : (
                              <span>{app.latest_version ? `v${app.latest_version}` : "-"}</span>
                            )}
                          </td>
                          <td>
                            <div style={{ display: "flex", flexDirection: "column", gap: 4, alignItems: "flex-start" }}>
                              {statusBadge(app.status)}
                              {effectiveNav === "pending" && pendingSubTab === "rejected" && (
                                <span style={{ fontSize: 11, color: "var(--muted)" }}>{formatDateTime(app.updated_at)}</span>
                              )}
                            </div>
                          </td>
                          <td style={{ textAlign: "right", whiteSpace: "nowrap" }}>
                            <div style={{ display: "inline-flex", gap: 6, justifyContent: "flex-end" }}>
                              <Link
                                href={buildAppDetailHref(app.id, "review")}
                                className={`button ${effectiveNav === "pending" && pendingSubTab === "pending" ? "button-primary" : ""}`}
                              >
                                {effectiveNav === "pending" && pendingSubTab === "pending" ? ct("审批") : ct("审查")}
                              </Link>
                              <Link href={buildAppDetailHref(app.id, "edit")} className="button">
                                {ct("编辑")}
                              </Link>
                            </div>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {effectiveNav === "pending" && pendingSubTab === "pending" && reviewHistory && reviewHistory.items.length > 0 && (
            <div className="panel">
              <div className="panel-header">
                <div>
                  <h2>{ct("最近历史审核与拒绝记录 ({count})", { count: formatNumber(reviewHistory.total) })}</h2>
                  <p>
                    {ct("通过 {approved} · 人工驳回 {rejected} · 拒绝录入/拦截 {blocked} · 下架处理 {unpublished}", {
                      approved: formatNumber(reviewHistory.approved_count),
                      rejected: formatNumber(reviewHistory.rejected_count),
                      blocked: formatNumber(reviewHistory.blocked_count),
                      unpublished: formatNumber(reviewHistory.unpublished_count),
                    })}
                  </p>
                </div>
                <button
                  type="button"
                  className="button"
                  onClick={() => {
                    selectNav("pending", "history");
                    setHistoryOutcomeFilter("all");
                  }}
                >
                  {ct("查看全部历史记录 →")}
                </button>
              </div>
              <div className="table-wrap">
                <table className="ax-table">
                  <thead>
                    <tr>
                      <th>{ct("审核结果")}</th>
                      <th>{ct("应用 / 来源仓库")}</th>
                      <th>{ct("审核 / 拒绝原因")}</th>
                      <th>{ct("审核人")}</th>
                      <th>{ct("时间")}</th>
                      <th style={{ textAlign: "right" }}>{ct("操作")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {reviewHistory.items.slice(0, 12).map((item) => (
                      <tr key={`preview-${item.id}`}>
                        <td>{reviewOutcomeBadge(item.outcome)}</td>
                        <td>
                          <strong>{item.app_name}</strong>
                          <div style={{ fontSize: 12, color: "var(--muted)", fontFamily: "monospace" }}>
                            {item.github_repo || item.bundle_name || "-"}
                          </div>
                        </td>
                        <td style={{ maxWidth: 380, whiteSpace: "normal", lineHeight: 1.45, fontSize: 12.5 }}>
                          {item.reason || "-"}
                        </td>
                        <td style={{ fontSize: 12.5 }}>{item.actor_name}</td>
                        <td style={{ fontSize: 12, color: "var(--muted)", whiteSpace: "nowrap" }}>
                          {formatDateTime(item.created_at)}
                        </td>
                        <td style={{ textAlign: "right", whiteSpace: "nowrap" }}>
                          {item.app_id ? (
                            <Link
                              href={buildAppDetailHref(item.app_id, "review", "pending", "pending")}
                              className="button"
                            >
                              {ct("审查 / 编辑")}
                            </Link>
                          ) : (
                            <span style={{ fontSize: 12, color: "var(--muted)" }}>{ct("入库前已拦截")}</span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
    </ConsoleShell>
  );
}

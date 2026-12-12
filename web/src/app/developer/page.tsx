"use client";

/**
 * Qmart Open Core — Developer Self-Service Console (`/developer`).
 *
 * Role & Architecture:
 * - Provides developer sign-in/registration (email/password and optional Google OAuth relay with
 *   unmount-safe polling cleanup) and lists all applications owned or claimed by the signed-in user.
 * - Embeds `AppListingWizard` in developer mode (`isAdmin={false}`, `isStaff={false}`) so developers
 *   can import GitHub releases, upload HarmonyOS / OpenHarmony packages, manage 3-device media,
 *   configure regional Huawei AppGallery / AppTest URLs, and submit for staff review.
 */

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import ConsoleShell, { ConsoleAuthBar, ConsoleNavGroup } from "@/components/ConsoleShell";
import AppListingWizard from "@/components/AppListingWizard";
import { AxIcon } from "@/components/UiControls";
import {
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
  UserInfo,
} from "@/lib/api";
import { useConsoleI18n } from "@/lib/consoleI18n";

const TOKEN_KEY = "qmart_dev_token";
const ADMIN_TOKEN_KEY = "qmart_admin_token";

export default function DeveloperConsolePage() {
  const { ct, t, formatNumber } = useConsoleI18n();
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<UserInfo | null>(null);
  const [authMode, setAuthMode] = useState<"login" | "register">("login");

  const [email, setEmail] = useState("");
  const [username, setUsername] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [githubUsername, setGithubUsername] = useState("");
  const [password, setPassword] = useState("");

  const [googleTx, setGoogleTx] = useState<GoogleLoginStart | null>(null);
  const pollTimerRef = useRef<number | null>(null);
  const pollActiveRef = useRef(false);

  const [nav, setNav] = useState("overview");
  const [myApps, setMyApps] = useState<AppSummary[]>([]);
  const [activeApp, setActiveApp] = useState<AppDetail | null>(null);
  const [msg, setMsg] = useState<{ type: "error" | "success"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  const statusBadge = (status: string) => {
    if (status === "published") return <span className="ax-badge ax-badge-success"><i />{ct("已发布")}</span>;
    if (status === "pending_review") return <span className="ax-badge ax-badge-warning"><i />{ct("审核中")}</span>;
    if (status === "rejected") return <span className="ax-badge ax-badge-danger"><i />{ct("已驳回")}</span>;
    if (status === "unpublished") return <span className="ax-badge"><i />{ct("已下架")}</span>;
    return <span className="ax-badge"><i />{ct("草稿")}</span>;
  };

  const stopGooglePolling = () => {
    pollActiveRef.current = false;
    if (pollTimerRef.current !== null) {
      window.clearTimeout(pollTimerRef.current);
      pollTimerRef.current = null;
    }
    setGoogleTx(null);
  };

  // Unconditional unmount cleanup so an active Google login poll never leaks after leaving the page
  useEffect(() => {
    return () => {
      pollActiveRef.current = false;
      if (pollTimerRef.current !== null) {
        window.clearTimeout(pollTimerRef.current);
        pollTimerRef.current = null;
      }
    };
  }, []);

  const syncRoleTokens = (accessToken: string, u: UserInfo) => {
    safeSetItem(TOKEN_KEY, accessToken);
    if (u.role === "admin" || u.role === "volunteer") {
      safeSetItem(ADMIN_TOKEN_KEY, accessToken);
    } else {
      // Prevent stale staff tokens on a shared browser from persisting when a non-staff developer signs in
      safeRemoveItem(ADMIN_TOKEN_KEY);
    }
  };

  useEffect(() => {
    const saved = safeGetItem(TOKEN_KEY);
    if (!saved) return;
    let active = true;
    setToken(saved);
    apiFetch<UserInfo>("/api/v1/auth/me", {}, saved)
      .then((u) => {
        if (!active) return;
        setUser(u);
        syncRoleTokens(saved, u);
      })
      .catch(() => {
        if (!active) return;
        safeRemoveItem(TOKEN_KEY);
        safeRemoveItem(ADMIN_TOKEN_KEY);
        setToken(null);
      });
    return () => {
      active = false;
    };
  }, []);

  const loadMyApps = async (tk = token) => {
    if (!tk) return;
    try {
      const list = await apiFetch<AppSummary[]>("/api/v1/developer/apps", {}, tk);
      setMyApps(list);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        safeRemoveItem(TOKEN_KEY);
        safeRemoveItem(ADMIN_TOKEN_KEY);
        setToken(null);
        setUser(null);
        setMsg({ type: "error", text: err.message || ct("登录会话已失效，请重新登录。") });
        return;
      }
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("加载我的应用列表失败") });
    }
  };

  useEffect(() => {
    if (token && user) loadMyApps(token);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, user]);

  const handleStartGoogleLogin = async () => {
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
            syncRoleTokens(res.access_token, res.user);
            setToken(res.access_token);
            setUser(res.user);
            setMsg({ type: "success", text: ct("Google 登录成功，欢迎 {name}！", { name: res.user.display_name }) });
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

  const handleAuth = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    setBusy(true);
    try {
      const res =
        authMode === "register"
          ? await apiFetch<AuthResponse>("/api/v1/auth/register", {
              method: "POST",
              body: JSON.stringify({
                email,
                username,
                display_name: displayName || username,
                password,
                github_username: githubUsername || null,
              }),
            })
          : await apiFetch<AuthResponse>("/api/v1/auth/login", {
              method: "POST",
              body: JSON.stringify({ email_or_username: email, password }),
            });
      syncRoleTokens(res.access_token, res.user);
      setToken(res.access_token);
      setUser(res.user);
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("认证失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleLogout = () => {
    stopGooglePolling();
    safeRemoveItem(TOKEN_KEY);
    safeRemoveItem(ADMIN_TOKEN_KEY);
    setToken(null);
    setUser(null);
    setActiveApp(null);
  };

  const openEditor = async (id: number) => {
    if (!token) return;
    setMsg(null);
    setBusy(true);
    try {
      const detail = await apiFetch<AppDetail>(`/api/v1/developer/apps/${id}`, {}, token);
      setActiveApp(detail);
      setNav("wizard");
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("加载应用详情失败") });
    } finally {
      setBusy(false);
    }
  };

  if (!token || !user) {
    return (
      <div className="auth-page">
        <div className="auth-card">
          <ConsoleAuthBar />
          <div className="brand-mark" style={{ marginBottom: 18 }}>
            <img src="/qmart-logo.png" alt="Qmart" className="logo-img" />
            <span className="brand-name">{ct("Qmart 开发者控制台")}</span>
          </div>

          {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}

          <div style={{ marginBottom: 18 }}>
            <button
              type="button"
              className="button"
              style={{ width: "100%", height: 40, justifyContent: "center", fontWeight: 500 }}
              disabled={busy}
              onClick={handleStartGoogleLogin}
            >
              <AxIcon name="google" size={16} />
              {ct("使用 Google 账号一键登录")}
            </button>
            {googleTx && (
              <div style={{ marginTop: 10, padding: 10, borderRadius: 8, background: "var(--surface-2)", border: "1px solid var(--border)", fontSize: 12 }}>
                {ct("正在等待浏览器完成 Google 授权…")}{" "}
                <a
                  href={googleTx.authorization_url}
                  target="_blank"
                  rel="noreferrer"
                  style={{ color: "var(--blue)", textDecoration: "underline" }}
                >
                  {ct("重新打开授权页")}
                </a>{" "}
                ·{" "}
                <button type="button" className="button button-ghost" style={{ height: 22, padding: "0 4px", fontSize: 12 }} onClick={stopGooglePolling}>
                  {ct("取消")}
                </button>
              </div>
            )}
          </div>

          <div style={{ textAlign: "center", color: "var(--faint)", fontSize: 11, margin: "14px 0" }}>
            {ct("或使用邮箱账号登录 / 注册")}
          </div>

          <div className="ax-tabs">
            <button type="button" className={authMode === "login" ? "active" : ""} onClick={() => setAuthMode("login")}>
              {ct("邮箱登录")}
            </button>
            <button type="button" className={authMode === "register" ? "active" : ""} onClick={() => setAuthMode("register")}>
              {ct("邮箱注册")}
            </button>
          </div>

          <form onSubmit={handleAuth}>
            <div className="field">
              <label>{authMode === "register" ? ct("邮箱") : ct("邮箱或用户名")}</label>
              <input className="input" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="dev@example.com" />
            </div>
            {authMode === "register" && (
              <>
                <div className="field">
                  <label>{ct("用户名")}</label>
                  <input className="input" required value={username} onChange={(e) => setUsername(e.target.value)} placeholder="qdev" />
                </div>
                <div className="field">
                  <label>{ct("开发者展示名")}</label>
                  <input className="input" required value={displayName} onChange={(e) => setDisplayName(e.target.value)} placeholder="Q Studio" />
                </div>
                <div className="field">
                  <label>{ct("GitHub 用户名（可选）")}</label>
                  <input className="input" value={githubUsername} onChange={(e) => setGithubUsername(e.target.value)} />
                </div>
              </>
            )}
            <div className="field">
              <label>{ct("密码（至少 8 位）")}</label>
              <input className="input" type="password" required minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} />
            </div>
            <button className="button button-primary" style={{ width: "100%", height: 38 }} disabled={busy}>
              {authMode === "register" ? ct("注册并进入控制台") : ct("登录控制台")}
            </button>
          </form>

          <div style={{ marginTop: 16, textAlign: "center", fontSize: 12, color: "var(--faint)" }}>
            <Link href="/">← {t("backToStore")}</Link>
          </div>
        </div>
      </div>
    );
  }

  const publishedCount = myApps.filter((a) => a.status === "published").length;
  const pendingCount = myApps.filter((a) => a.status === "pending_review").length;
  const totalDownloads = myApps.reduce((acc, a) => acc + a.download_count, 0);

  const groups: ConsoleNavGroup[] = [
    {
      label: ct("工作台"),
      items: [
        { key: "overview", label: ct("概览"), icon: "overview" },
        { key: "apps", label: ct("我的应用"), icon: "apps", badge: myApps.length },
        { key: "wizard", label: ct("发布 / 上架向导"), icon: "plus" },
      ],
    },
    {
      label: ct("规范"),
      items: [{ key: "spec", label: ct("分辨率与审核规范"), icon: "book" }],
    },
  ];

  const breadcrumbMap: Record<string, string> = {
    overview: ct("概览"),
    apps: ct("我的应用"),
    wizard: activeApp ? ct("上架向导 · {name}", { name: activeApp.name }) : ct("新建应用上架向导"),
    spec: ct("分辨率与审核规范"),
  };

  return (
    <ConsoleShell
      admin={false}
      portalTitle={t("developerConsole")}
      workspaceName={user.display_name}
      workspaceSubtitle={user.email}
      workspaceAvatarUrl={user.avatar_url}
      groups={groups}
      activeKey={nav}
      onSelect={(k) => {
        setMsg(null);
        if (k === "wizard") setActiveApp(null);
        setNav(k);
      }}
      onLogout={handleLogout}
      breadcrumb={breadcrumbMap[nav] || ct("概览")}
    >
      {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}

      {(nav === "overview" || nav === "apps") && (
        <>
          <div className="page-heading">
            <div>
              <div className="eyebrow">DEVELOPER WORKSPACE</div>
              <h1>{nav === "overview" ? ct("开发者工作台") : ct("我的鸿蒙应用")}</h1>
              <p>{ct("支持 GitHub Release 一键抓取或直接上传 .hap / .app / .zip，自动解析图标、包名、权限与版本。")}</p>
            </div>
            <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
              {user.role === "admin" && (
                <Link href="/admin" className="button">
                  <AxIcon name="shield" size={14} />
                  {ct("进入 Admin 管理后台")}
                </Link>
              )}
              <button
                type="button"
                className="button button-primary"
                onClick={() => {
                  setActiveApp(null);
                  setNav("wizard");
                }}
              >
                <AxIcon name="plus" size={15} />
                {ct("发起应用上架（3 步向导）")}
              </button>
            </div>
          </div>

          {nav === "overview" && (
            <div className="stats-grid">
              <div className="stat-card">
                <div className="stat-top"><span>{ct("应用总数")}</span></div>
                <strong>{formatNumber(myApps.length)}</strong>
                <div className="stat-meta">{ct("支持 Phone / Tablet / PC 2in1")}</div>
              </div>
              <div className="stat-card">
                <div className="stat-top"><span>{ct("已发布上架")}</span></div>
                <strong>{formatNumber(publishedCount)}</strong>
                <div className="stat-meta">{ct("Qmart 商店公开可见")}</div>
              </div>
              <div className="stat-card">
                <div className="stat-top"><span>{ct("等待审核")}</span></div>
                <strong>{formatNumber(pendingCount)}</strong>
                <div className="stat-meta">{ct("管理员审核后开放")}</div>
              </div>
              <div className="stat-card">
                <div className="stat-top"><span>{ct("累计下载")}</span></div>
                <strong>{formatNumber(totalDownloads)}</strong>
                <div className="stat-meta">{ct("Web 与鸿蒙原生客户端")}</div>
              </div>
            </div>
          )}

          <div className="panel">
            <div className="panel-header">
              <div>
                <h2>{ct("我的应用列表")}</h2>
                <p>{ct("点击任意应用继续 3 步上架向导、补充三端截图或同步最新 Release")}</p>
              </div>
            </div>
            <div className="table-wrap">
              <table className="ax-table">
                <thead>
                  <tr>
                    <th>{ct("应用名称")}</th>
                    <th>{ct("包名")}</th>
                    <th>{ct("来源")}</th>
                    <th>{ct("最新版本")}</th>
                    <th>{ct("状态")}</th>
                    <th style={{ textAlign: "right" }}>{ct("操作")}</th>
                  </tr>
                </thead>
                <tbody>
                  {myApps.length === 0 ? (
                    <tr>
                      <td colSpan={6} style={{ textAlign: "center", padding: 36 }}>
                        {ct("暂无应用，点击右上角「发起应用上架」开始。")}
                      </td>
                    </tr>
                  ) : (
                    myApps.map((app) => (
                      <tr key={app.id}>
                        <td>
                          <strong>{app.name}</strong>
                          {app.auto_publish_github && (
                            <span className="ax-badge ax-badge-info" style={{ marginLeft: 6 }}>
                              {ct("可信自动跟进")}
                            </span>
                          )}
                        </td>
                        <td style={{ fontFamily: "monospace", fontSize: 12 }}>{app.bundle_name}</td>
                        <td>{app.github_repo ? `GitHub: ${app.github_repo}` : ct("本地上传包")}</td>
                        <td>{app.latest_version ? `v${app.latest_version}` : "-"}</td>
                        <td>{statusBadge(app.status)}</td>
                        <td style={{ textAlign: "right" }}>
                          <button type="button" className="button" onClick={() => openEditor(app.id)}>
                            {ct("进入上架向导")}
                          </button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}

      {nav === "wizard" && (
        <>
          <div className="page-heading">
            <div>
              <div className="eyebrow">3-STEP LISTING WIZARD</div>
              <h1>{activeApp ? ct("管理应用 · {name}", { name: activeApp.name }) : ct("新建鸿蒙应用上架")}</h1>
              <p>{ct("Step 1 导入包体并自动解析 → Step 2 上传三端截图与视频 → Step 3 提交管理员审核。")}</p>
            </div>
          </div>
          <AppListingWizard
            token={token}
            isAdmin={false}
            initialApp={activeApp}
            onChanged={(updated) => {
              setActiveApp(updated);
              loadMyApps();
            }}
          />
        </>
      )}

      {nav === "spec" && (
        <div className="panel">
          <div className="panel-header">
            <div>
              <h2>{ct("Qmart 应用上架与媒体分辨率规范")}</h2>
              <p>{ct("服务端在上传时自动按以下标准校验安装包、图片与视频")}</p>
            </div>
          </div>
          <div className="panel-body" style={{ lineHeight: 1.85 }}>
            <p><strong>{ct("1. 安装包来源（Step 1）")}</strong></p>
            <ul>
              <li>{ct("支持输入 GitHub 仓库链接自动抓取 Release（自动解析 HAP/APP 图标、包名、minAPI、权限清单、README 说明与更新日志）。")}</li>
              <li>{ct("支持直接上传 .hap / .app / .hsp / .zip 压缩包（同样自动解析包名与默认图标，可手动覆盖图标与说明）。")}</li>
            </ul>
            <p><strong>{ct("2. 三端应用截图（Step 2，每种形态最多 10 张，PNG/JPG/WebP，单张 ≤ 5 MB）")}</strong></p>
            <ul>
              <li>{ct("手机（Phone）：推荐 1080 × 1920 或 1260 × 2720（竖屏短边 ≥ 720px，或横屏游戏 1920 × 1080）。")}</li>
              <li>{ct("平板（Tablet）：推荐横屏 2560 × 1600 或 1920 × 1200（长边 ≥ 1600px，比例 4:3 ~ 16:9）。")}</li>
              <li>{ct("PC / 2in1：推荐横屏 2560 × 1440 或 1920 × 1080（长边 ≥ 1920px，比例 3:2 ~ 16:9）。")}</li>
            </ul>
            <p><strong>{ct("3. 应用宣传视频（可选，MP4 H.264 + AAC，≤ 90 秒，≤ 100 MB）")}</strong></p>
            <ul>
              <li>{ct("手机推荐 1080 × 1920 / 1920 × 1080；平板推荐 1920 × 1200；PC/2in1 推荐 1920 × 1080（最高 2K）。")}</li>
            </ul>
          </div>
        </div>
      )}
    </ConsoleShell>
  );
}

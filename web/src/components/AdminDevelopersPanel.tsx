"use client";

/**
 * Qmart Open Core — Super-Admin Developer Account Directory & Management Panel.
 *
 * RBAC & Privacy Invariants:
 * - Backed exclusively by `require_admin` endpoints (`GET/PATCH /api/v1/admin/developers*`)
 *   because developer email addresses and account statuses are PII restricted to super admins.
 * - Supports 14-day signup trends, multi-facet filtering, session revocation, account disable/enable,
 *   and safe URL rendering (`mediaUrl`, `safeGitHubUserUrl`) for avatars and GitHub profile links.
 */

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  AdminDeveloperDetail,
  AdminDeveloperItem,
  AdminDevelopersOverview,
  apiFetch,
  mediaUrl,
  safeGitHubUserUrl,
} from "@/lib/api";
import { useConsoleI18n } from "@/lib/consoleI18n";
import { AxIcon, AxSelect } from "./UiControls";

export default function AdminDevelopersPanel({
  token,
  isSuperAdmin,
  currentUserId,
  onInspectApp,
  onChanged,
}: {
  token: string;
  isSuperAdmin: boolean;
  currentUserId: number;
  onInspectApp?: (appId: number) => void;
  onChanged?: (overview: AdminDevelopersOverview) => void;
}) {
  const { ct, formatDateTime, formatNumber } = useConsoleI18n();
  const [data, setData] = useState<AdminDevelopersOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ type: "error" | "success"; text: string } | null>(null);

  // Filters
  const [search, setSearch] = useState("");
  const [roleFilter, setRoleFilter] = useState("all");
  const [providerFilter, setProviderFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [hasAppsFilter, setHasAppsFilter] = useState("all");

  // Detail & edit state
  const [selectedDetail, setSelectedDetail] = useState<AdminDeveloperDetail | null>(null);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [editDisplayName, setEditDisplayName] = useState("");
  const [editGithub, setEditGithub] = useState("");
  const [actionReason, setActionReason] = useState("");

  const roleFilterOptions = useMemo(
    () => [
      { value: "all", label: ct("全部角色") },
      { value: "developer", label: ct("仅开发者") },
      { value: "volunteer", label: ct("社区志愿者") },
      { value: "admin", label: ct("管理员") },
    ],
    [ct]
  );

  const providerFilterOptions = useMemo(
    () => [
      { value: "all", label: ct("全部来源") },
      { value: "google", label: "Google" },
      { value: "email", label: ct("邮箱密码") },
      { value: "both", label: ct("双绑定") },
    ],
    [ct]
  );

  const hasAppsFilterOptions = useMemo(
    () => [
      { value: "all", label: ct("全部应用") },
      { value: "yes", label: ct("已有应用") },
      { value: "no", label: ct("暂无应用") },
    ],
    [ct]
  );

  const statusFilterOptions = useMemo(
    () => [
      { value: "all", label: ct("全部状态") },
      { value: "active", label: ct("正常启用") },
      { value: "disabled", label: ct("已停用") },
    ],
    [ct]
  );

  const roleBadge = (role: string) => {
    if (role === "admin") return <span className="ax-badge ax-badge-info"><i />{ct("管理员")}</span>;
    if (role === "volunteer") return <span className="ax-badge ax-badge-warning"><i />{ct("社区志愿者")}</span>;
    return <span className="ax-badge ax-badge-success"><i />{ct("开发者")}</span>;
  };

  const providerBadge = (provider: string) => {
    if (provider === "google") return <span className="ax-badge">Google</span>;
    if (provider === "both") return <span className="ax-badge ax-badge-info">{ct("Google + 邮箱")}</span>;
    return <span className="ax-badge">{ct("邮箱密码")}</span>;
  };

  const appStatusLabel = (status: string) => {
    if (status === "published") return <span className="ax-badge ax-badge-success"><i />{ct("已发布")}</span>;
    if (status === "pending_review") return <span className="ax-badge ax-badge-warning"><i />{ct("待审核")}</span>;
    if (status === "rejected") return <span className="ax-badge ax-badge-danger"><i />{ct("已驳回")}</span>;
    if (status === "unpublished") return <span className="ax-badge"><i />{ct("已下架")}</span>;
    return <span className="ax-badge"><i />{ct("草稿")}</span>;
  };

  const loadData = async (isCancelled?: () => boolean) => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (roleFilter !== "all") params.set("role", roleFilter);
      if (providerFilter !== "all") params.set("auth_provider", providerFilter);
      if (statusFilter !== "all") params.set("status", statusFilter);
      if (hasAppsFilter !== "all") params.set("has_apps", hasAppsFilter);
      const qs = params.toString();
      const res = await apiFetch<AdminDevelopersOverview>(
        `/api/v1/admin/developers${qs ? `?${qs}` : ""}`,
        {},
        token
      );
      if (isCancelled?.()) return;
      setData(res);
      if (onChanged && !qs) onChanged(res);
    } catch (err) {
      if (isCancelled?.()) return;
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("加载开发者数据失败") });
    } finally {
      if (!isCancelled?.()) setLoading(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    loadData(() => cancelled);
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, roleFilter, providerFilter, statusFilter, hasAppsFilter]);

  const inspectDeveloper = async (userId: number) => {
    setLoadingDetail(true);
    setMsg(null);
    try {
      const det = await apiFetch<AdminDeveloperDetail>(`/api/v1/admin/developers/${userId}`, {}, token);
      setSelectedDetail(det);
      setEditDisplayName(det.developer.display_name);
      setEditGithub(det.developer.github_username || "");
      setActionReason("");
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("加载开发者详情失败") });
    } finally {
      setLoadingDetail(false);
    }
  };

  const patchDeveloper = async (
    target: AdminDeveloperItem,
    body: {
      display_name?: string;
      github_username?: string;
      is_active?: boolean;
      revoke_sessions?: boolean;
      reason?: string;
    },
    successText: string
  ) => {
    setBusy(true);
    setMsg(null);
    try {
      await apiFetch<AdminDeveloperItem>(
        `/api/v1/admin/developers/${target.id}`,
        {
          method: "PATCH",
          body: JSON.stringify(body),
        },
        token
      );
      await loadData();
      await inspectDeveloper(target.id);
      setMsg({ type: "success", text: successText });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("更新开发者账号失败") });
    } finally {
      setBusy(false);
    }
  };

  if (loading && !data) {
    return (
      <div className="panel">
        <div className="panel-body" style={{ padding: 48, textAlign: "center", color: "var(--muted)" }}>
          {ct("正在汇总注册开发者统计与账号列表...")}
        </div>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="panel">
        <div className="panel-body">
          {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}
          <button type="button" className="button" onClick={() => loadData()}>
            {ct("重新加载")}
          </button>
        </div>
      </div>
    );
  }

  const qLower = search.trim().toLowerCase();
  const visibleDevelopers = qLower
    ? data.developers.filter(
        (d) =>
          d.email.toLowerCase().includes(qLower) ||
          d.username.toLowerCase().includes(qLower) ||
          d.display_name.toLowerCase().includes(qLower) ||
          (d.github_username || "").toLowerCase().includes(qLower)
      )
    : data.developers;

  const maxDaily = Math.max(1, ...data.daily_registrations_14d.map((d) => d.count));
  const googleCount = data.by_auth_provider.google || 0;
  const emailCount = data.by_auth_provider.email || 0;
  const bothCount = data.by_auth_provider.both || 0;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
      {/* Top KPI Cards */}
      <div className="stats-grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))" }}>
        <div className="stat-card">
          <div className="stat-top"><span>{ct("注册开发者总数")}</span></div>
          <strong>{formatNumber(data.total_developers)}</strong>
          <div className="stat-meta">
            {ct("总账号 {total}（志愿者 {volunteers} · 管理员 {admins}）", {
              total: formatNumber(data.total_users),
              volunteers: formatNumber(data.total_volunteers),
              admins: formatNumber(data.total_admins),
            })}
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-top"><span>{ct("今日新增注册")}</span></div>
          <strong>{formatNumber(data.registered_today)}</strong>
          <div className="stat-meta">
            {ct("近 7 天 +{d7} · 近 30 天 +{d30}", {
              d7: formatNumber(data.registered_7d),
              d30: formatNumber(data.registered_30d),
            })}
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-top"><span>{ct("已提交应用开发者")}</span></div>
          <strong>{formatNumber(data.developers_with_apps)}</strong>
          <div className="stat-meta">
            {ct("已上架 {published} · 已认领 {claimed}", {
              published: formatNumber(data.developers_with_published_apps),
              claimed: formatNumber(data.developers_with_claimed_apps),
            })}
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-top"><span>{ct("认证登录方式")}</span></div>
          <strong>{formatNumber(googleCount + bothCount)}</strong>
          <div className="stat-meta">
            {ct("Google {google} · 邮箱 {email} · 双绑定 {both}", {
              google: formatNumber(googleCount),
              email: formatNumber(emailCount),
              both: formatNumber(bothCount),
            })}
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-top"><span>{ct("账号状态")}</span></div>
          <strong>{formatNumber(data.active_users)}</strong>
          <div className="stat-meta">
            {ct("正常启用 {active} · 已停用 {disabled}", {
              active: formatNumber(data.active_users),
              disabled: formatNumber(data.disabled_users),
            })}
          </div>
        </div>
      </div>

      {/* 14-day Daily Signup Trend */}
      <div className="panel">
        <div className="panel-header">
          <div>
            <h2>{ct("近 14 天新增注册趋势")}</h2>
            <p>{ct("按北京时间自然日统计每日新增注册账号数（蓝色柱为开发者注册数）")}</p>
          </div>
          <button type="button" className="button" disabled={loading} onClick={() => loadData()}>
            <AxIcon name="refresh" size={14} />
            {loading ? ct("刷新中...") : ct("刷新数据")}
          </button>
        </div>
        <div className="panel-body">
          {data.daily_registrations_14d.length === 0 ? (
            <div style={{ padding: "24px 0", textAlign: "center", color: "var(--muted)", fontSize: 13 }}>
              {ct("暂无近 14 天注册趋势数据")}
            </div>
          ) : (
            <div
              style={{
                display: "grid",
                gridTemplateColumns: `repeat(${Math.max(1, data.daily_registrations_14d.length)}, minmax(0, 1fr))`,
                gap: 8,
                alignItems: "end",
                height: 148,
                paddingTop: 10,
              }}
            >
              {data.daily_registrations_14d.map((item) => {
                const barH = item.count > 0 ? Math.max(8, Math.round((item.count / maxDaily) * 100)) : 3;
                return (
                  <div
                    key={item.date}
                    title={ct("{date} · 总新增 {count}（其中开发者 {developers}）", {
                      date: item.date,
                      count: formatNumber(item.count),
                      developers: formatNumber(item.developers),
                    })}
                    style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 6 }}
                  >
                    <span style={{ fontSize: 10.5, color: "var(--muted)", fontWeight: 600 }}>
                      {item.count > 0 ? formatNumber(item.count) : ""}
                    </span>
                    <div
                      style={{
                        width: 14,
                        height: barH,
                        borderRadius: "4px 4px 2px 2px",
                        background: "var(--blue)",
                        opacity: item.count > 0 ? 0.92 : 0.14,
                      }}
                    />
                    <span style={{ fontSize: 10, color: "var(--faint)" }}>{item.date.slice(5)}</span>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}

      {/* Filterable Developer Directory */}
      <div className="panel">
        <div className="panel-header" style={{ flexWrap: "wrap", gap: 12 }}>
          <div>
            <h2>{ct("开发者账号列表 ({count})", { count: formatNumber(visibleDevelopers.length) })}</h2>
            <p>
              {ct("查看注册开发者信息、登录方式、提交与认领的应用数量；管理员可编辑资料、强制下线或停用异常账号")}
            </p>
          </div>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
            <div className="search-box">
              <AxIcon name="search" size={14} />
              <input
                placeholder={ct("搜索邮箱、用户名、昵称、GitHub...")}
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>
            <AxSelect
              compact
              style={{ width: 126 }}
              value={roleFilter}
              onChange={setRoleFilter}
              options={roleFilterOptions}
            />
            <AxSelect
              compact
              style={{ width: 126 }}
              value={providerFilter}
              onChange={setProviderFilter}
              options={providerFilterOptions}
            />
            <AxSelect
              compact
              style={{ width: 118 }}
              value={hasAppsFilter}
              onChange={setHasAppsFilter}
              options={hasAppsFilterOptions}
            />
            <AxSelect
              compact
              style={{ width: 114 }}
              value={statusFilter}
              onChange={setStatusFilter}
              options={statusFilterOptions}
            />
          </div>
        </div>

        <div className="table-wrap">
          <table className="ax-table">
            <thead>
              <tr>
                <th>{ct("开发者")}</th>
                <th>{ct("角色 / 状态")}</th>
                <th>{ct("登录方式 / GitHub")}</th>
                <th>{ct("应用与认领")}</th>
                <th>{ct("注册时间")}</th>
                <th style={{ textAlign: "right" }}>{ct("操作")}</th>
              </tr>
            </thead>
            <tbody>
              {visibleDevelopers.length === 0 ? (
                <tr>
                  <td colSpan={6} style={{ textAlign: "center", padding: 36, color: "var(--muted)" }}>
                    {ct("没有匹配的开发者账号")}
                  </td>
                </tr>
              ) : (
                visibleDevelopers.map((dev) => {
                  const safeAvatar = mediaUrl(dev.avatar_url);
                  return (
                  <tr key={dev.id} style={selectedDetail?.developer.id === dev.id ? { background: "var(--surface-2)" } : undefined}>
                    <td>
                      <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                        {safeAvatar ? (
                          <img
                            src={safeAvatar}
                            alt={dev.display_name}
                            style={{ width: 32, height: 32, borderRadius: "50%", objectFit: "cover", flex: "none" }}
                          />
                        ) : (
                          <div
                            style={{
                              width: 32,
                              height: 32,
                              borderRadius: "50%",
                              background: "var(--surface-2)",
                              border: "1px solid var(--border)",
                              display: "flex",
                              alignItems: "center",
                              justifyContent: "center",
                              fontWeight: 700,
                              fontSize: 12,
                              color: "var(--muted)",
                              flex: "none",
                            }}
                          >
                            {(dev.display_name || dev.username || "D").slice(0, 1).toUpperCase()}
                          </div>
                        )}
                        <div style={{ minWidth: 0 }}>
                          <div style={{ fontWeight: 600 }}>
                            {dev.display_name}{" "}
                            <span style={{ color: "var(--faint)", fontWeight: 400, fontSize: 12 }}>
                              @{dev.username}
                            </span>
                          </div>
                          <div style={{ fontSize: 12, color: "var(--muted)", fontFamily: "monospace" }}>
                            {dev.email}
                          </div>
                        </div>
                      </div>
                    </td>
                    <td>
                      <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center" }}>
                        {roleBadge(dev.role)}
                        {!dev.is_active && <span className="ax-badge ax-badge-danger"><i />{ct("已停用")}</span>}
                      </div>
                    </td>
                    <td>
                      <div style={{ display: "flex", flexDirection: "column", gap: 4, alignItems: "flex-start" }}>
                        {providerBadge(dev.auth_provider)}
                        {dev.github_username ? (
                          safeGitHubUserUrl(dev.github_username) ? (
                            <a
                              href={safeGitHubUserUrl(dev.github_username)}
                              target="_blank"
                              rel="noopener noreferrer"
                              style={{ fontSize: 12, color: "var(--blue)", textDecoration: "none" }}
                            >
                              github.com/{dev.github_username}
                            </a>
                          ) : (
                            <span style={{ fontSize: 12, color: "var(--muted)" }}>{dev.github_username}</span>
                          )
                        ) : (
                          <span style={{ fontSize: 11.5, color: "var(--faint)" }}>{ct("未绑定 GitHub")}</span>
                        )}
                      </div>
                    </td>
                    <td>
                      <div style={{ fontSize: 12.5 }}>
                        <strong>{ct("{count} 个应用", { count: formatNumber(dev.apps_total) })}</strong>
                        {dev.apps_published > 0 && (
                          <span style={{ color: "var(--muted)" }}>
                            {" "}{ct("（已上架 {count}）", { count: formatNumber(dev.apps_published) })}
                          </span>
                        )}
                      </div>
                      <div style={{ fontSize: 11.5, color: "var(--muted)" }}>
                        {dev.total_downloads > 0
                          ? ct("已认领 {claimed} · 评论 {reviews} · 下载 {downloads}", {
                              claimed: formatNumber(dev.claimed_apps_count),
                              reviews: formatNumber(dev.reviews_count),
                              downloads: formatNumber(dev.total_downloads),
                            })
                          : ct("已认领 {claimed} · 评论 {reviews}", {
                              claimed: formatNumber(dev.claimed_apps_count),
                              reviews: formatNumber(dev.reviews_count),
                            })}
                      </div>
                    </td>
                    <td style={{ fontSize: 12, color: "var(--muted)", whiteSpace: "nowrap" }}>
                      {formatDateTime(dev.created_at)}
                    </td>
                    <td style={{ textAlign: "right" }}>
                      <button
                        type="button"
                        className="button"
                        disabled={loadingDetail}
                        onClick={() => inspectDeveloper(dev.id)}
                      >
                        {isSuperAdmin ? ct("查看 / 管理") : ct("查看详情")}
                      </button>
                    </td>
                  </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Selected Developer Detail & Management Panel */}
      {selectedDetail && (
        <div className="panel">
          <div className="panel-header">
            <div>
              <h2>
                {ct("账号详情 · {name}", { name: selectedDetail.developer.display_name })}{" "}
                <span style={{ fontSize: 13, fontWeight: 400, color: "var(--muted)" }}>
                  #{selectedDetail.developer.id} · @{selectedDetail.developer.username}
                </span>
              </h2>
              <p>
                {ct("{email} · 注册于 {time}", {
                  email: selectedDetail.developer.email,
                  time: formatDateTime(selectedDetail.developer.created_at),
                })}
              </p>
            </div>
            <button type="button" className="button" onClick={() => setSelectedDetail(null)}>
              {ct("关闭详情")}
            </button>
          </div>

          <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: 18 }}>
            {/* Super Admin Account Controls */}
            {isSuperAdmin && (
              <div
                style={{
                  padding: 16,
                  borderRadius: 10,
                  background: "var(--surface-2)",
                  border: "1px solid var(--border)",
                  display: "flex",
                  flexDirection: "column",
                  gap: 12,
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
                  <strong>{ct("账号信息与状态管理")}</strong>
                  <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                    <button
                      type="button"
                      className="button"
                      disabled={busy}
                      onClick={() =>
                        patchDeveloper(
                          selectedDetail.developer,
                          { revoke_sessions: true, reason: actionReason.trim() || undefined },
                          ct("已强制下线 {name} 的全部活跃登录会话。", {
                            name: selectedDetail.developer.display_name,
                          })
                        )
                      }
                    >
                      {ct("强制下线会话")}
                    </button>
                    {selectedDetail.developer.role !== "admin" &&
                      selectedDetail.developer.id !== currentUserId &&
                      (selectedDetail.developer.is_active ? (
                        <button
                          type="button"
                          className="button button-danger"
                          disabled={busy}
                          onClick={() => {
                            if (
                              !window.confirm(
                                ct(
                                  "确认停用开发者「{name} ({email})」？停用后将立即吊销其所有登录态且无法登录提交应用。",
                                  {
                                    name: selectedDetail.developer.display_name,
                                    email: selectedDetail.developer.email,
                                  }
                                )
                              )
                            ) {
                              return;
                            }
                            patchDeveloper(
                              selectedDetail.developer,
                              { is_active: false, reason: actionReason.trim() || undefined },
                              ct("已停用账号 {name} 并吊销其现有登录态。", {
                                name: selectedDetail.developer.display_name,
                              })
                            );
                          }}
                        >
                          {ct("停用账号")}
                        </button>
                      ) : (
                        <button
                          type="button"
                          className="button button-success"
                          disabled={busy}
                          onClick={() =>
                            patchDeveloper(
                              selectedDetail.developer,
                              { is_active: true, reason: actionReason.trim() || undefined },
                              ct("已恢复启用账号 {name}。", {
                                name: selectedDetail.developer.display_name,
                              })
                            )
                          }
                        >
                          {ct("恢复启用账号")}
                        </button>
                      ))}
                  </div>
                </div>

                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))", gap: 10 }}>
                  <div className="field" style={{ margin: 0 }}>
                    <label>{ct("显示名称")}</label>
                    <input
                      className="input"
                      value={editDisplayName}
                      onChange={(e) => setEditDisplayName(e.target.value)}
                    />
                  </div>
                  <div className="field" style={{ margin: 0 }}>
                    <label>{ct("GitHub 用户名（可选）")}</label>
                    <input
                      className="input"
                      placeholder={ct("例如：llnode")}
                      value={editGithub}
                      onChange={(e) => setEditGithub(e.target.value)}
                    />
                  </div>
                  <div className="field" style={{ margin: 0 }}>
                    <label>{ct("审计备注 / 原因（可选）")}</label>
                    <input
                      className="input"
                      placeholder={ct("记录到操作审计日志")}
                      value={actionReason}
                      onChange={(e) => setActionReason(e.target.value)}
                    />
                  </div>
                </div>

                <div>
                  <button
                    type="button"
                    className="button button-primary"
                    disabled={busy || !editDisplayName.trim()}
                    onClick={() =>
                      patchDeveloper(
                        selectedDetail.developer,
                        {
                          display_name: editDisplayName.trim(),
                          github_username: editGithub.trim(),
                          reason: actionReason.trim() || undefined,
                        },
                        ct("已保存账号 {name} 的资料更新。", {
                          name: editDisplayName.trim(),
                        })
                      )
                    }
                  >
                    {ct("保存资料修改")}
                  </button>
                </div>
              </div>
            )}

            {/* Developer's Apps */}
            <div>
              <strong style={{ display: "block", marginBottom: 8 }}>
                {ct("名下及已认领的应用 ({count})", { count: formatNumber(selectedDetail.apps.length) })}
              </strong>
              {selectedDetail.apps.length === 0 ? (
                <div style={{ padding: 20, borderRadius: 8, border: "1px dashed var(--border)", color: "var(--muted)", fontSize: 13 }}>
                  {ct("该账号尚未提交或认领任何应用。")}
                </div>
              ) : (
                <div className="table-wrap">
                  <table className="ax-table">
                    <thead>
                      <tr>
                        <th>{ct("应用")}</th>
                        <th>{ct("包名")}</th>
                        <th>{ct("版本")}</th>
                        <th>{ct("下载量")}</th>
                        <th>{ct("状态")}</th>
                        <th style={{ textAlign: "right" }}>{ct("操作")}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {selectedDetail.apps.slice(0, 30).map((app) => (
                        <tr key={app.id}>
                          <td>
                            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                              {app.icon_url && (
                                <img
                                  src={mediaUrl(app.icon_url)}
                                  alt={app.name}
                                  style={{ width: 24, height: 24, borderRadius: 6, objectFit: "cover" }}
                                />
                              )}
                              <strong>{app.name}</strong>
                              {app.is_claimed && <span className="ax-badge ax-badge-success">{ct("已认领")}</span>}
                            </div>
                          </td>
                          <td style={{ fontFamily: "monospace", fontSize: 12 }}>{app.bundle_name}</td>
                          <td>{app.latest_version ? `v${app.latest_version}` : "-"}</td>
                          <td>{formatNumber(app.download_count)}</td>
                          <td>{appStatusLabel(app.status)}</td>
                          <td style={{ textAlign: "right", whiteSpace: "nowrap" }}>
                            <div style={{ display: "inline-flex", gap: 6, justifyContent: "flex-end" }}>
                              <Link href={`/admin/apps/${app.id}?from=developers`} className="button">
                                {ct("审查")}
                              </Link>
                              <Link href={`/admin/apps/${app.id}?from=developers&mode=edit`} className="button">
                                {ct("编辑")}
                              </Link>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  {selectedDetail.apps.length > 30 && (
                    <div style={{ padding: "8px 12px", fontSize: 12, color: "var(--muted)" }}>
                      {ct("仅展示最近更新的前 30 款应用（共 {count} 款）。", {
                        count: formatNumber(selectedDetail.apps.length),
                      })}
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Recent Claim Requests */}
            {selectedDetail.recent_claims.length > 0 && (
              <div>
                <strong style={{ display: "block", marginBottom: 8 }}>
                  {ct("最近认领申请 ({count})", { count: formatNumber(selectedDetail.recent_claims.length) })}
                </strong>
                <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                  {selectedDetail.recent_claims.map((c) => (
                    <div
                      key={c.id}
                      style={{
                        padding: "8px 12px",
                        border: "1px solid var(--border)",
                        borderRadius: 8,
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                        gap: 8,
                        fontSize: 12.5,
                      }}
                    >
                      <span>
                        <strong>{c.app_name}</strong>{" · "}
                        {ct("方式 {method} · 状态 {status}", {
                          method: c.method,
                          status: c.status,
                        })}
                      </span>
                      <span style={{ color: "var(--muted)", fontSize: 12 }}>{formatDateTime(c.created_at)}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

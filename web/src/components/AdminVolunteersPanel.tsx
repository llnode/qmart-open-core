"use client";

import React, { useEffect, useRef, useState } from "react";
import {
  apiFetch,
  VolunteerInviteItem,
  VolunteerMemberItem,
  VolunteerOffboardResult,
  VolunteerOverviewData,
} from "@/lib/api";
import { useConsoleI18n } from "@/lib/consoleI18n";
import { AxIcon } from "./UiControls";

export default function AdminVolunteersPanel({ token }: { token: string }) {
  const { ct, formatDateTime, formatNumber } = useConsoleI18n();
  const [data, setData] = useState<VolunteerOverviewData | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ type: "error" | "success"; text: string } | null>(null);

  // Create invite form
  const [invitedName, setInvitedName] = useState("");
  const [email, setEmail] = useState("");
  const [note, setNote] = useState("");
  const [expiresDays, setExpiresDays] = useState(7);
  const [latestInvite, setLatestInvite] = useState<VolunteerInviteItem | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  // Offboard modal state
  const [offboardTarget, setOffboardTarget] = useState<VolunteerMemberItem | null>(null);
  const [offboardReason, setOffboardReason] = useState("");

  const inviteStatusBadge = (status: string) => {
    if (status === "pending") return <span className="ax-badge ax-badge-warning"><i />{ct("待接受")}</span>;
    if (status === "accepted") return <span className="ax-badge ax-badge-success"><i />{ct("已入驻")}</span>;
    if (status === "revoked") return <span className="ax-badge ax-badge-danger"><i />{ct("已撤销")}</span>;
    return <span className="ax-badge"><i />{ct("已过期")}</span>;
  };

  const copyTimerRef = useRef<number | null>(null);

  const loadData = async (isCancelled?: () => boolean) => {
    setLoading(true);
    try {
      const res = await apiFetch<VolunteerOverviewData>("/api/v1/admin/volunteers", {}, token);
      if (isCancelled?.()) return;
      setData(res);
    } catch (err) {
      if (isCancelled?.()) return;
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("加载志愿者数据失败") });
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
  }, [token]);

  useEffect(() => {
    return () => {
      if (copyTimerRef.current !== null) {
        window.clearTimeout(copyTimerRef.current);
        copyTimerRef.current = null;
      }
    };
  }, []);

  const copyText = async (text: string, tag: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(tag);
      if (copyTimerRef.current !== null) {
        window.clearTimeout(copyTimerRef.current);
      }
      copyTimerRef.current = window.setTimeout(() => {
        setCopiedId((cur) => (cur === tag ? null : cur));
        copyTimerRef.current = null;
      }, 2200);
    } catch {
      setMsg({ type: "error", text: ct("复制失败，请手动选中复制") });
    }
  };

  const handleCreateInvite = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    setBusy(true);
    try {
      const created = await apiFetch<VolunteerInviteItem>(
        "/api/v1/admin/volunteers/invites",
        {
          method: "POST",
          body: JSON.stringify({
            email: email.trim() || null,
            invited_name: invitedName.trim(),
            note: note.trim(),
            expires_in_days: expiresDays,
          }),
        },
        token
      );
      setLatestInvite(created);
      setInvitedName("");
      setEmail("");
      setNote("");
      await loadData();
      setMsg({
        type: "success",
        text: ct("已生成 Qmart Community Volunteer 邀请链接（邀请码 {code}），请复制发送给受邀人。", {
          code: created.invite_code,
        }),
      });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("创建邀请失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleRevokeInvite = async (inv: VolunteerInviteItem) => {
    setMsg(null);
    setBusy(true);
    try {
      await apiFetch<VolunteerInviteItem>(`/api/v1/admin/volunteers/invites/${inv.id}/revoke`, { method: "POST" }, token);
      if (latestInvite?.id === inv.id) setLatestInvite(null);
      await loadData();
      setMsg({ type: "success", text: ct("已撤销邀请 {code}。", { code: inv.invite_code }) });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("撤销邀请失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleConfirmOffboard = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!offboardTarget) return;
    setMsg(null);
    setBusy(true);
    try {
      const res = await apiFetch<VolunteerOffboardResult>(
        `/api/v1/admin/volunteers/${offboardTarget.user_id}/offboard`,
        {
          method: "POST",
          body: JSON.stringify({ reason: offboardReason.trim() }),
        },
        token
      );
      setOffboardTarget(null);
      setOffboardReason("");
      await loadData();
      setMsg({ type: "success", text: res.message });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("办理离职失败") });
    } finally {
      setBusy(false);
    }
  };

  const activeVols = data?.active_volunteers || [];
  const offboardedVols = data?.offboarded_volunteers || [];
  const invites = data?.invites || [];
  const pendingInvites = invites.filter((i) => i.status === "pending");
  const auditLogs = data?.recent_audit_logs || [];

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-top"><span>{ct("在任社区志愿者")}</span></div>
          <strong>{formatNumber(activeVols.length)}</strong>
          <div className="stat-meta">Qmart Community Volunteer</div>
        </div>
        <div className="stat-card">
          <div className="stat-top"><span>{ct("待接受邀请")}</span></div>
          <strong>{formatNumber(pendingInvites.length)}</strong>
          <div className="stat-meta">{ct("单次有效，可随时撤销")}</div>
        </div>
        <div className="stat-card">
          <div className="stat-top"><span>{ct("历史已离职")}</span></div>
          <strong>{formatNumber(offboardedVols.length)}</strong>
          <div className="stat-meta">{ct("权限即时回收，记录归档")}</div>
        </div>
        <div className="stat-card">
          <div className="stat-top"><span>{ct("近期审计记录")}</span></div>
          <strong>{formatNumber(auditLogs.length)}</strong>
          <div className="stat-meta">{ct("审核、改图、入离职全留痕")}</div>
        </div>
      </div>

      {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}

      {/* 1. Create Volunteer Invite */}
      <div className="panel">
        <div className="panel-header">
          <div>
            <h2>{ct("邀请 Qmart Community Volunteer")}</h2>
            <p>
              {ct("受邀人通过专属链接可新注册或使用已有账号/Google 登录加入，协助开展应用审核、上架下架、设置图标/顶部背景图与截图、横幅与探索编排等工作（无权管理其他志愿者）。")}
            </p>
          </div>
        </div>
        <div className="panel-body">
          <form onSubmit={handleCreateInvite} style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: 12 }}>
              <div className="field" style={{ marginBottom: 0 }}>
                <label>{ct("受邀人称呼 / 备注名（可选）")}</label>
                <input
                  className="input"
                  value={invitedName}
                  onChange={(e) => setInvitedName(e.target.value)}
                  placeholder={ct("例如：小林 / 影音区审核")}
                />
              </div>
              <div className="field" style={{ marginBottom: 0 }}>
                <label>{ct("绑定受邀邮箱（可选，留空为单次通用邀请链接）")}</label>
                <input
                  className="input"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder={ct("留空则任何获得链接的人仅可激活 1 次")}
                />
              </div>
              <div className="field" style={{ marginBottom: 0 }}>
                <label>{ct("邀请有效期")}</label>
                <select className="input" value={expiresDays} onChange={(e) => setExpiresDays(Number(e.target.value))}>
                  <option value={3}>{ct("3 天")}</option>
                  <option value={7}>{ct("7 天（推荐）")}</option>
                  <option value={14}>{ct("14 天")}</option>
                  <option value={30}>{ct("30 天")}</option>
                </select>
              </div>
            </div>
            <div className="field" style={{ marginBottom: 0 }}>
              <label>{ct("分工与欢迎附言（受邀人在激活页可见）")}</label>
              <input
                className="input"
                value={note}
                onChange={(e) => setNote(e.target.value)}
                placeholder={ct("例如：欢迎加入 Qmart 社区志愿者团队，协助审核新上架应用并完善应用图标与顶部背景图！")}
              />
            </div>
            <div>
              <button type="submit" className="button button-primary" disabled={busy}>
                <AxIcon name="plus" size={14} />
                {busy ? ct("正在生成邀请...") : ct("生成志愿者邀请链接")}
              </button>
            </div>
          </form>

          {latestInvite && (
            <div
              style={{
                marginTop: 16,
                padding: 14,
                borderRadius: 10,
                background: "var(--surface-2)",
                border: "1px solid var(--border-strong)",
                display: "flex",
                flexDirection: "column",
                gap: 8,
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                <strong style={{ fontSize: 13.5 }}>
                  {ct("最新邀请链接已就绪 · 邀请码 {code}", { code: latestInvite.invite_code })}
                </strong>
                <div style={{ display: "flex", gap: 8 }}>
                  <button
                    type="button"
                    className="button button-primary"
                    style={{ height: 30, fontSize: 12 }}
                    onClick={() => copyText(latestInvite.invite_url, `url-${latestInvite.id}`)}
                  >
                    {copiedId === `url-${latestInvite.id}` ? ct("已复制链接 ✓") : ct("复制邀请链接")}
                  </button>
                  <button
                    type="button"
                    className="button"
                    style={{ height: 30, fontSize: 12 }}
                    onClick={() => copyText(latestInvite.invite_code, `code-${latestInvite.id}`)}
                  >
                    {copiedId === `code-${latestInvite.id}` ? ct("已复制邀请码 ✓") : ct("复制邀请码")}
                  </button>
                </div>
              </div>
              <code
                style={{
                  fontSize: 12,
                  padding: "8px 10px",
                  borderRadius: 6,
                  background: "var(--surface)",
                  border: "1px solid var(--border)",
                  wordBreak: "break-all",
                }}
              >
                {latestInvite.invite_url}
              </code>
              <span style={{ fontSize: 12, color: "var(--muted)" }}>
                {ct("受邀邮箱：{email} · 过期时间：{time}", {
                  email: latestInvite.email || ct("未限定（单次通用链接）"),
                  time: formatDateTime(latestInvite.expires_at),
                })}
              </span>
            </div>
          )}
        </div>
      </div>

      {/* 2. Active Volunteers */}
      <div className="panel">
        <div className="panel-header">
          <div>
            <h2>{ct("在任 Qmart Community Volunteer ({count})", { count: formatNumber(activeVols.length) })}</h2>
            <p>{ct("办理离职将立即收回后台审核与编排权限并强制失效其当前登录会话，同时保留其个人普通账号与历史贡献记录。")}</p>
          </div>
          <button type="button" className="button" disabled={loading} onClick={() => loadData()}>
            <AxIcon name="refresh" size={14} />
            {ct("刷新")}
          </button>
        </div>
        <div className="table-wrap">
          <table className="ax-table">
            <thead>
              <tr>
                <th>{ct("志愿者")}</th>
                <th>{ct("邮箱 / 用户名")}</th>
                <th>{ct("入职时间")}</th>
                <th>{ct("邀请人")}</th>
                <th>{ct("累计操作")}</th>
                <th style={{ textAlign: "right" }}>{ct("管理操作")}</th>
              </tr>
            </thead>
            <tbody>
              {activeVols.length === 0 ? (
                <tr>
                  <td colSpan={6} style={{ textAlign: "center", padding: 30, color: "var(--muted)" }}>
                    {ct("暂无在任社区志愿者，可在上方生成邀请链接邀请第一位社区伙伴加入")}
                  </td>
                </tr>
              ) : (
                activeVols.map((v) => (
                  <tr key={v.membership_id}>
                    <td>
                      <strong>{v.display_name}</strong>{" "}
                      <span className="ax-badge ax-badge-success">Community Volunteer</span>
                      {v.note && <div style={{ fontSize: 11.5, color: "var(--muted)", marginTop: 2 }}>{v.note}</div>}
                    </td>
                    <td style={{ fontSize: 12.5 }}>
                      {v.email} <span style={{ color: "var(--faint)" }}>(@{v.username})</span>
                    </td>
                    <td style={{ fontSize: 12.5 }}>{formatDateTime(v.joined_at)}</td>
                    <td style={{ fontSize: 12.5 }}>{v.invited_by_name || "-"}</td>
                    <td>
                      <span className="ax-badge">{ct("{count} 次", { count: formatNumber(v.actions_count) })}</span>
                    </td>
                    <td style={{ textAlign: "right" }}>
                      <button
                        type="button"
                        className="button button-danger"
                        style={{ height: 30, fontSize: 12 }}
                        onClick={() => {
                          setOffboardTarget(v);
                          setOffboardReason("");
                        }}
                      >
                        {ct("办理离职 / 收回权限")}
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Admin Offboard Confirmation Box */}
      {offboardTarget && (
        <div className="panel" style={{ borderColor: "#ef4444" }}>
          <div className="panel-header">
            <div>
              <h2>{ct("办理志愿者离职 · {name}", { name: offboardTarget.display_name })}</h2>
              <p>
                {ct("确认后将立即把账号 {email} 降级为普通开发者账号、吊销全部在线管理会话，并归档至已离职档案。", {
                  email: offboardTarget.email,
                })}
              </p>
            </div>
            <button type="button" className="button" onClick={() => setOffboardTarget(null)}>
              {ct("取消")}
            </button>
          </div>
          <div className="panel-body">
            <form onSubmit={handleConfirmOffboard} style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
              <input
                className="input"
                style={{ flex: "1 1 320px" }}
                placeholder={ct("填写离职原因或交接备注（例如：任期届满 / 个人申请退出 / 权限调整）")}
                value={offboardReason}
                onChange={(e) => setOffboardReason(e.target.value)}
              />
              <button type="submit" className="button button-danger" disabled={busy}>
                {busy ? ct("正在处理...") : ct("确认办理离职并立即收回权限")}
              </button>
            </form>
          </div>
        </div>
      )}

      {/* 3. Invite History */}
      <div className="panel">
        <div className="panel-header">
          <div>
            <h2>{ct("邀请记录 ({count})", { count: formatNumber(invites.length) })}</h2>
            <p>{ct("支持随时复制未使用的邀请链接或一键撤销尚未接受的邀请。")}</p>
          </div>
        </div>
        <div className="table-wrap">
          <table className="ax-table">
            <thead>
              <tr>
                <th>{ct("邀请码")}</th>
                <th>{ct("受邀对象")}</th>
                <th>{ct("状态")}</th>
                <th>{ct("过期时间")}</th>
                <th>{ct("激活账号")}</th>
                <th style={{ textAlign: "right" }}>{ct("操作")}</th>
              </tr>
            </thead>
            <tbody>
              {invites.length === 0 ? (
                <tr>
                  <td colSpan={6} style={{ textAlign: "center", padding: 28, color: "var(--muted)" }}>
                    {ct("暂无邀请记录")}
                  </td>
                </tr>
              ) : (
                invites.map((inv) => (
                  <tr key={inv.id}>
                    <td style={{ fontFamily: "monospace", fontWeight: 600 }}>{inv.invite_code}</td>
                    <td>
                      <div>{inv.invited_name || (inv.email ? inv.email : ct("单次通用邀请"))}</div>
                      {inv.email && inv.invited_name && (
                        <div style={{ fontSize: 11.5, color: "var(--faint)" }}>{inv.email}</div>
                      )}
                      {inv.note && <div style={{ fontSize: 11.5, color: "var(--muted)" }}>{inv.note}</div>}
                    </td>
                    <td>{inviteStatusBadge(inv.status)}</td>
                    <td style={{ fontSize: 12 }}>{formatDateTime(inv.expires_at)}</td>
                    <td style={{ fontSize: 12 }}>
                      {inv.accepted_by_name ? `${inv.accepted_by_name} (${inv.accepted_by_email || ""})` : "-"}
                    </td>
                    <td style={{ textAlign: "right" }}>
                      {inv.status === "pending" ? (
                        <div style={{ display: "inline-flex", gap: 6 }}>
                          <button
                            type="button"
                            className="button"
                            style={{ height: 28, fontSize: 12 }}
                            onClick={() => copyText(inv.invite_url, `row-${inv.id}`)}
                          >
                            {copiedId === `row-${inv.id}` ? ct("已复制 ✓") : ct("复制链接")}
                          </button>
                          <button
                            type="button"
                            className="button button-danger"
                            style={{ height: 28, fontSize: 12 }}
                            disabled={busy}
                            onClick={() => handleRevokeInvite(inv)}
                          >
                            {ct("撤销")}
                          </button>
                        </div>
                      ) : (
                        <span style={{ fontSize: 12, color: "var(--faint)" }}>
                          {inv.accepted_at ? formatDateTime(inv.accepted_at) : inv.revoked_at ? formatDateTime(inv.revoked_at) : "-"}
                        </span>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* 4. Offboarded History */}
      {offboardedVols.length > 0 && (
        <div className="panel">
          <div className="panel-header">
            <div>
              <h2>{ct("已离职志愿者档案 ({count})", { count: formatNumber(offboardedVols.length) })}</h2>
              <p>{ct("如需再次邀请回归社区志愿工作，可在上方重新发起邀请。")}</p>
            </div>
          </div>
          <div className="table-wrap">
            <table className="ax-table">
              <thead>
                <tr>
                  <th>{ct("志愿者")}</th>
                  <th>{ct("任期")}</th>
                  <th>{ct("离职方式")}</th>
                  <th>{ct("离职说明")}</th>
                  <th>{ct("历史操作数")}</th>
                </tr>
              </thead>
              <tbody>
                {offboardedVols.map((v) => (
                  <tr key={v.membership_id}>
                    <td>
                      <strong>{v.display_name}</strong>
                      <div style={{ fontSize: 11.5, color: "var(--faint)" }}>{v.email}</div>
                    </td>
                    <td style={{ fontSize: 12 }}>
                      {formatDateTime(v.joined_at)} → {formatDateTime(v.offboarded_at)}
                    </td>
                    <td>
                      <span className="ax-badge">
                        {v.offboard_type === "self_resigned" ? ct("自主申请离职") : ct("管理员办理离职")}
                      </span>
                    </td>
                    <td style={{ fontSize: 12.5 }}>{v.offboard_reason || "-"}</td>
                    <td>{ct("{count} 次", { count: formatNumber(v.actions_count) })}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* 5. Staff Audit Log */}
      <div className="panel">
        <div className="panel-header">
          <div>
            <h2>{ct("运营与志愿者审计日志（最近 {count} 条）", { count: formatNumber(auditLogs.length) })}</h2>
            <p>{ct("追踪管理员与社区志愿者的审核、上架、改图与入离职全过程。")}</p>
          </div>
        </div>
        <div className="table-wrap">
          <table className="ax-table">
            <thead>
              <tr>
                <th>{ct("时间")}</th>
                <th>{ct("操作人")}</th>
                <th>{ct("动作")}</th>
                <th>{ct("详情摘要")}</th>
              </tr>
            </thead>
            <tbody>
              {auditLogs.length === 0 ? (
                <tr>
                  <td colSpan={4} style={{ textAlign: "center", padding: 24, color: "var(--muted)" }}>
                    {ct("暂无审计日志")}
                  </td>
                </tr>
              ) : (
                auditLogs.map((log) => (
                  <tr key={log.id}>
                    <td style={{ fontSize: 12, whiteSpace: "nowrap" }}>{formatDateTime(log.created_at)}</td>
                    <td style={{ whiteSpace: "nowrap" }}>
                      <strong>{log.actor_name}</strong>{" "}
                      <span className={`ax-badge ${log.actor_role === "volunteer" ? "ax-badge-success" : "ax-badge-info"}`}>
                        {log.actor_role === "volunteer" ? "Volunteer" : "Admin"}
                      </span>
                    </td>
                    <td style={{ fontFamily: "monospace", fontSize: 11.5 }}>{log.action}</td>
                    <td style={{ fontSize: 12.5 }}>{log.summary}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

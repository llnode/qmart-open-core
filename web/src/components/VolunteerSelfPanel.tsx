"use client";

import React, { useEffect, useState } from "react";
import { apiFetch, VolunteerMeData, VolunteerOffboardResult } from "@/lib/api";
import { useConsoleI18n } from "@/lib/consoleI18n";
import { AxIcon } from "./UiControls";

export default function VolunteerSelfPanel({
  token,
  onResigned,
}: {
  token: string;
  onResigned: (message: string) => void;
}) {
  const { ct, formatDateTime, formatNumber } = useConsoleI18n();
  const [profile, setProfile] = useState<VolunteerMeData | null>(null);
  const [loading, setLoading] = useState(true);
  const [reason, setReason] = useState("");
  const [confirmed, setConfirmed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [errorText, setErrorText] = useState<string | null>(null);
  const [loadFailed, setLoadFailed] = useState(false);

  const loadProfile = async (isCancelled?: () => boolean) => {
    setLoading(true);
    setLoadFailed(false);
    setErrorText(null);
    try {
      const data = await apiFetch<VolunteerMeData>("/api/v1/volunteers/me", {}, token);
      if (isCancelled?.()) return;
      setProfile(data);
    } catch (err) {
      if (isCancelled?.()) return;
      if (err instanceof Error && err.message) {
        setErrorText(err.message);
      } else {
        setLoadFailed(true);
      }
    } finally {
      if (!isCancelled?.()) setLoading(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    loadProfile(() => cancelled);
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  const handleSelfResign = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!confirmed) {
      setLoadFailed(false);
      setErrorText(ct("请先勾选离职确认项"));
      return;
    }
    setBusy(true);
    setLoadFailed(false);
    setErrorText(null);
    try {
      const res = await apiFetch<VolunteerOffboardResult>(
        "/api/v1/volunteers/me/resign",
        {
          method: "POST",
          body: JSON.stringify({ reason: reason.trim() }),
        },
        token
      );
      onResigned(res.message);
    } catch (err) {
      setErrorText(err instanceof Error ? err.message : ct("离职处理失败"));
      setBusy(false);
    }
  };

  if (loading) {
    return (
      <div className="panel">
        <div className="panel-body" style={{ textAlign: "center", padding: 48, color: "var(--muted)" }}>
          {ct("正在加载社区志愿者档案...")}
        </div>
      </div>
    );
  }

  const displayError = errorText || (loadFailed ? ct("加载志愿者身份信息失败") : null);

  // Never display an active volunteer badge or resignation form when profile failed to load.
  if (!profile) {
    return (
      <div className="panel">
        <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: 12, alignItems: "flex-start" }}>
          <div className="alert alert-error" style={{ marginBottom: 0, width: "100%" }}>
            {displayError || ct("加载志愿者身份信息失败")}
          </div>
          <button type="button" className="button" onClick={() => loadProfile()}>
            <AxIcon name="refresh" size={14} />
            {ct("重新加载")}
          </button>
        </div>
      </div>
    );
  }

  const mem = profile.membership;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
      {displayError && <div className="alert alert-error">{displayError}</div>}

      <div className="panel">
        <div className="panel-header">
          <div>
            <h2>{ct("Qmart Community Volunteer 身份与职责")}</h2>
            <p>{ct("感谢你与我们一起共建干净、开放、高水准的 HarmonyOS 原生应用商店。")}</p>
          </div>
          <span className="ax-badge ax-badge-success">
            <i />
            {ct("在任社区志愿者")}
          </span>
        </div>
        <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))", gap: 10 }}>
            <div className="detail-meta-box">
              <span>{ct("志愿者账号")}</span>
              <strong>{profile?.user.display_name}</strong>
            </div>
            <div className="detail-meta-box">
              <span>{ct("绑定邮箱")}</span>
              <strong>{profile?.user.email}</strong>
            </div>
            <div className="detail-meta-box">
              <span>{ct("加入时间")}</span>
              <strong>{formatDateTime(mem?.joined_at)}</strong>
            </div>
            <div className="detail-meta-box">
              <span>{ct("邀请管理员")}</span>
              <strong>{mem?.invited_by_name || "Qmart Admin"}</strong>
            </div>
            <div className="detail-meta-box">
              <span>{ct("累计协助运营次数")}</span>
              <strong>{ct("{count} 次", { count: formatNumber(mem?.actions_count ?? profile?.recent_actions.length ?? 0) })}</strong>
            </div>
          </div>

          <div
            style={{
              padding: 14,
              borderRadius: 10,
              background: "var(--surface-2)",
              border: "1px solid var(--border)",
              fontSize: 13,
              lineHeight: 1.7,
              color: "var(--muted)",
            }}
          >
            <strong style={{ color: "var(--text)", display: "block", marginBottom: 4 }}>{ct("已授权的协作权限范围：")}</strong>
            {ct("• 审核开发者提交的待审核应用，执行通过上架、驳回或下架处理")}<br />
            {ct("• 从 GitHub 一键收录开源鸿蒙应用、手动同步 Release 版本、复核开发者应用认领")}<br />
            {ct("• 编辑应用介绍与分类，上传/更换应用图标、详情页顶部背景图与三端截图，编排首页横幅与探索推荐卡片")}
          </div>
        </div>
      </div>

      {/* Personal Audit Log */}
      <div className="panel">
        <div className="panel-header">
          <div>
            <h2>{ct("我的近期协助记录 ({count})", { count: formatNumber(profile?.recent_actions.length || 0) })}</h2>
            <p>{ct("你的所有社区贡献都会永久保留审计归档。")}</p>
          </div>
        </div>
        <div className="table-wrap">
          <table className="ax-table">
            <thead>
              <tr>
                <th>{ct("时间")}</th>
                <th>{ct("动作")}</th>
                <th>{ct("摘要")}</th>
              </tr>
            </thead>
            <tbody>
              {!profile?.recent_actions.length ? (
                <tr>
                  <td colSpan={3} style={{ textAlign: "center", padding: 24, color: "var(--muted)" }}>
                    {ct("暂无操作记录")}
                  </td>
                </tr>
              ) : (
                profile.recent_actions.map((log) => (
                  <tr key={log.id}>
                    <td style={{ fontSize: 12, whiteSpace: "nowrap" }}>{formatDateTime(log.created_at)}</td>
                    <td style={{ fontFamily: "monospace", fontSize: 11.5 }}>{log.action}</td>
                    <td style={{ fontSize: 12.5 }}>{log.summary}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Self-Resignation */}
      <div className="panel" style={{ borderColor: "rgba(239, 68, 68, 0.35)" }}>
        <div className="panel-header">
          <div>
            <h2>{ct("自主申请离职（退出 Qmart Community Volunteer）")}</h2>
            <p>
              {ct("随时可自主退出志愿者身份。确认离职后：你的后台审核与管理权限将立即收回、当前登录会话立即失效；你的个人账号将平稳回归为普通开发者账号（已发布的个人应用与历史审核贡献完整保留）。")}
            </p>
          </div>
        </div>
        <div className="panel-body">
          <form onSubmit={handleSelfResign} style={{ display: "flex", flexDirection: "column", gap: 12, maxWidth: 640 }}>
            <div className="field" style={{ marginBottom: 0 }}>
              <label>{ct("离职说明或交接备注（可选）")}</label>
              <textarea
                className="textarea"
                rows={3}
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                placeholder={ct("例如：近期时间安排变动，感谢与大家共同维护 Qmart 社区")}
              />
            </div>
            <label style={{ display: "inline-flex", alignItems: "center", gap: 8, fontSize: 13, cursor: "pointer" }}>
              <input
                type="checkbox"
                checked={confirmed}
                onChange={(e) => setConfirmed(e.target.checked)}
                style={{ width: 16, height: 16, appearance: "auto" }}
              />
              {ct("我确认退出 Qmart Community Volunteer 身份，并知晓提交后将立即收回管理权限并退出登录")}
            </label>
            <div>
              <button type="submit" className="button button-danger" disabled={busy || !confirmed}>
                <AxIcon name="logout" size={14} />
                {busy ? ct("正在办理离职...") : ct("确认离职并退出志愿者后台")}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}

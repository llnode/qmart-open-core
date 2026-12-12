"use client";

/**
 * Qmart Open Core — Developer Ownership Claim Review Panel (`AdminClaimsPanel`).
 *
 * RBAC & Verification Invariants:
 * - Lists incoming app ownership claim tickets (`github_oidc`, `github_file`, `github_release`,
 *   `dns_txt`, `hap_cert`, and `manual`) with status filtering and audit notes.
 * - Matches server RBAC (`claims.py`): Community Volunteers may inspect claims, request more info,
 *   or approve/reject auto-verified repo/DNS claims, while `requires_admin_only` claims (`hap_cert`
 *   and `manual`), official-email secondary confirmation, and claim revocation are restricted to
 *   super admins (`userRole === "admin"`).
 */

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch, AppClaimItem, AppClaimOfficialEmailResult, safeExternalUrl } from "@/lib/api";
import { useConsoleI18n } from "@/lib/consoleI18n";
import { AxIcon } from "./UiControls";

type FilterTab = "all" | "pending_admin" | "needs_more_info" | "approved" | "closed";

export default function AdminClaimsPanel({
  token,
  userRole,
  onChanged,
}: {
  token: string;
  userRole?: string;
  onChanged?: () => void;
}) {
  const { ct, formatNumber } = useConsoleI18n();
  const isSuperAdmin = userRole === "admin";
  const [claims, setClaims] = useState<AppClaimItem[]>([]);
  const [filterTab, setFilterTab] = useState<FilterTab>("all");
  const [noteById, setNoteById] = useState<Record<number, string>>({});
  const [officialPanelId, setOfficialPanelId] = useState<number | null>(null);
  const [officialEmailById, setOfficialEmailById] = useState<Record<number, string>>({});
  const [officialSourceById, setOfficialSourceById] = useState<Record<number, string>>({});
  const [officialNoteById, setOfficialNoteById] = useState<Record<number, string>>({});
  const [lastConfirmUrlById, setLastConfirmUrlById] = useState<Record<number, string>>({});
  const [busyId, setBusyId] = useState<number | null>(null);
  const [msg, setMsg] = useState<{ type: "error" | "success"; text: string } | null>(null);

  const statusBadgeMap: Record<string, { label: string; cls: string }> = {
    pending_proof: { label: ct("待提交证明"), cls: "" },
    needs_more_info: { label: ct("待补充材料"), cls: "ax-badge-warning" },
    pending_admin: { label: ct("待终审"), cls: "ax-badge-warning" },
    approved: { label: ct("已通过认领"), cls: "ax-badge-success" },
    rejected: { label: ct("已驳回"), cls: "ax-badge-danger" },
    expired: { label: ct("已过期"), cls: "" },
    revoked: { label: ct("已撤销"), cls: "ax-badge-danger" },
  };

  const officialBadgeMap: Record<string, { label: string; cls: string }> = {
    sent: { label: ct("官方邮箱待确认"), cls: "ax-badge-info" },
    confirmed: { label: ct("官方邮箱已确认"), cls: "ax-badge-success" },
    denied: { label: ct("官方已否认拦截"), cls: "ax-badge-danger" },
    expired: { label: ct("官方确认链接已过期"), cls: "ax-badge-warning" },
  };

  const loadClaims = async (isCancelled?: () => boolean) => {
    try {
      const rows = await apiFetch<AppClaimItem[]>("/api/v1/admin/claims", {}, token);
      if (isCancelled?.()) return;
      setClaims(rows);
    } catch (err) {
      if (isCancelled?.()) return;
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("加载认领列表失败") });
    }
  };

  useEffect(() => {
    let active = true;
    loadClaims(() => !active);
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  const handleAction = async (claimId: number, action: "approve" | "reject" | "request-info") => {
    const note = (noteById[claimId] || "").trim();
    if (action === "request-info" && note.length < 2) {
      setMsg({ type: "error", text: ct("请先在备注栏填写具体需要补充的权属证明材料。") });
      return;
    }
    setBusyId(claimId);
    setMsg(null);
    try {
      await apiFetch<AppClaimItem>(
        `/api/v1/admin/claims/${claimId}/${action}`,
        {
          method: "POST",
          body: JSON.stringify({ review_note: note }),
        },
        token
      );
      await loadClaims();
      onChanged?.();
      setMsg({
        type: "success",
        text:
          action === "approve"
            ? ct("已通过认领申请，应用所有权已转移至开发者。")
            : action === "request-info"
            ? ct("已退回并通知开发者补充材料（有效期已自动延长 72 小时）。")
            : ct("已驳回该认领申请。"),
      });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("操作失败") });
    } finally {
      setBusyId(null);
    }
  };

  const handleRevoke = async (claimId: number) => {
    const reason = (noteById[claimId] || "").trim() || window.prompt(ct("请输入撤销该认领的原因（将恢复原归属并邮件通知原认领者）："))?.trim() || "";
    if (reason.length < 2) {
      setMsg({ type: "error", text: ct("请提供至少 2 个字的撤销原因。") });
      return;
    }
    setBusyId(claimId);
    setMsg(null);
    try {
      await apiFetch<AppClaimItem>(
        `/api/v1/admin/claims/${claimId}/revoke`,
        {
          method: "POST",
          body: JSON.stringify({ reason }),
        },
        token
      );
      await loadClaims();
      onChanged?.();
      setMsg({ type: "success", text: ct("已撤销该开发者认领并恢复应用原归属。") });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("撤销失败") });
    } finally {
      setBusyId(null);
    }
  };

  const handleSendOfficialEmail = async (claim: AppClaimItem) => {
    const claimId = claim.id;
    const officialEmail = (officialEmailById[claimId] ?? claim.official_contact_email ?? "").trim();
    const sourceNote = (officialSourceById[claimId] ?? claim.official_email_source ?? "").trim();
    const note = (officialNoteById[claimId] ?? "").trim();
    if (!officialEmail || !officialEmail.includes("@")) {
      setMsg({ type: "error", text: ct("请输入独立查证后的官方开发者邮箱。") });
      return;
    }
    if (sourceNote.length < 2) {
      setMsg({ type: "error", text: ct("请填写官方邮箱的查证来源（如 GitHub commit / 官网联系页 / AppGallery）。") });
      return;
    }
    setBusyId(claimId);
    setMsg(null);
    try {
      const res = await apiFetch<AppClaimOfficialEmailResult>(
        `/api/v1/admin/claims/${claimId}/send-official-confirmation`,
        {
          method: "POST",
          body: JSON.stringify({
            official_email: officialEmail,
            source_note: sourceNote,
            note,
          }),
        },
        token
      );
      setLastConfirmUrlById((prev) => ({ ...prev, [claimId]: res.confirm_url }));
      setOfficialPanelId(null);
      await loadClaims();
      setMsg({
        type: res.email_sent ? "success" : "error",
        text: res.email_sent
          ? ct("已向官方查证邮箱 {email} 发送 72 小时有效确认邮件。", { email: officialEmail })
          : ct("确认链接已生成，但邮件未发出：{detail}", { detail: res.delivery_detail }),
      });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("发送官方确认邮件失败") });
    } finally {
      setBusyId(null);
    }
  };

  const filteredClaims = claims.filter((c) => {
    if (filterTab === "pending_admin") return c.status === "pending_admin";
    if (filterTab === "needs_more_info") return c.status === "needs_more_info" || c.status === "pending_proof";
    if (filterTab === "approved") return c.status === "approved";
    if (filterTab === "closed") return c.status === "rejected" || c.status === "expired" || c.status === "revoked";
    return true;
  });

  const pendingAdminCount = claims.filter((c) => c.status === "pending_admin").length;
  const needsInfoCount = claims.filter((c) => c.status === "needs_more_info" || c.status === "pending_proof").length;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}
      <div className="panel">
        <div className="panel-header">
          <div>
            <h2>{ct("开发者应用认领审核 ({count})", { count: formatNumber(claims.length) })}</h2>
            <p>
              {ct("GitHub Actions OIDC、仓库文件与 DNS 核验支持自动验证；人工与证书认领仅限超级管理员放行，并支持向独立查证的官方邮箱发送二次确认信。")}
            </p>
          </div>
          <button type="button" className="button" onClick={() => loadClaims()}>
            <AxIcon name="refresh" size={14} />
            {ct("刷新列表")}
          </button>
        </div>

        <div style={{ display: "flex", gap: 8, padding: "0 18px 12px", flexWrap: "wrap" }}>
          {(
            [
              ["all", ct("全部 ({n})", { n: formatNumber(claims.length) })],
              ["pending_admin", ct("待终审 ({n})", { n: formatNumber(pendingAdminCount) })],
              ["needs_more_info", ct("待提交/补件 ({n})", { n: formatNumber(needsInfoCount) })],
              ["approved", ct("已通过")],
              ["closed", ct("已驳回/撤销/过期")],
            ] as [FilterTab, string][]
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              className={`button ${filterTab === key ? "button-primary" : ""}`}
              style={{ height: 30, fontSize: 12, padding: "0 12px" }}
              onClick={() => setFilterTab(key)}
            >
              {label}
            </button>
          ))}
        </div>

        <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          {filteredClaims.length === 0 ? (
            <div style={{ padding: 36, textAlign: "center", color: "var(--muted)", fontSize: 13 }}>
              {ct("当前筛选条件下暂无认领记录。")}
            </div>
          ) : (
            filteredClaims.map((c) => {
              const badge = statusBadgeMap[c.status] || { label: c.status, cls: "" };
              const offBadge = c.official_confirm_status ? officialBadgeMap[c.official_confirm_status] : undefined;
              const isOpen = c.status === "pending_admin" || c.status === "needs_more_info" || c.status === "pending_proof";
              const canApprove =
                c.status === "pending_admin" &&
                c.official_confirm_status !== "denied" &&
                (!c.requires_admin_only || isSuperAdmin);

              return (
                <div
                  key={c.id}
                  style={{
                    border: "1px solid var(--border)",
                    borderRadius: 9,
                    padding: 14,
                    background: "var(--surface-2)",
                    display: "flex",
                    flexDirection: "column",
                    gap: 8,
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                      <strong style={{ fontSize: 14 }}>{c.app_name}</strong>
                      <span style={{ fontFamily: "monospace", fontSize: 11.5, color: "var(--muted)" }}>{c.bundle_name}</span>
                      <span className={`ax-badge ${badge.cls}`}><i />{badge.label}</span>
                      <span className="ax-badge ax-badge-info">
                        {c.method === "github_oidc" ? "GitHub Actions OIDC" : c.method}
                      </span>
                      {c.auto_verified && <span className="ax-badge ax-badge-success">{ct("系统自动核验通过")}</span>}
                      {c.requires_admin_only && isOpen && (
                        <span className="ax-badge ax-badge-warning">{ct("仅超级管理员终审")}</span>
                      )}
                      {offBadge && <span className={`ax-badge ${offBadge.cls}`}>{offBadge.label}</span>}
                    </div>
                    <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                      <span style={{ fontSize: 12, color: "var(--muted)" }}>
                        {ct("申请人：{name} ({email})", { name: c.claimant_name, email: c.claimant_email })}
                      </span>
                      <Link
                        href={`/admin/apps/${c.app_id}?from=claims`}
                        className="button"
                        style={{ height: 28, fontSize: 12, padding: "0 10px" }}
                      >
                        {ct("审查 / 编辑")}
                      </Link>
                    </div>
                  </div>

                  <div style={{ fontSize: 12, color: "var(--muted)" }}>
                    {ct("挑战码：")}<code style={{ color: "var(--blue)" }}>{c.challenge_token}</code>
                    {c.github_repo && <> · {ct("仓库：")}<code>{c.github_repo}</code></>}
                  </div>

                  {c.proof_url && (
                    <div style={{ fontSize: 12.5 }}>
                      <strong>{ct("公开证明链接：")}</strong>
                      {safeExternalUrl(c.proof_url) ? (
                        <a href={safeExternalUrl(c.proof_url)} target="_blank" rel="noopener noreferrer" style={{ color: "var(--blue)", wordBreak: "break-all" }}>
                          {c.proof_url}
                        </a>
                      ) : (
                        <code style={{ wordBreak: "break-all" }}>{c.proof_url}</code>
                      )}
                    </div>
                  )}

                  {c.proof_detail && (
                    <div style={{ fontSize: 12.5, padding: "8px 10px", background: "var(--surface)", borderRadius: 6, border: "1px solid var(--border)" }}>
                      <strong>{ct("权属证明：")}</strong> {c.proof_detail}
                    </div>
                  )}

                  {c.official_contact_email && (
                    <div style={{ fontSize: 12.5, padding: "8px 10px", background: "var(--surface)", borderRadius: 6, border: "1px solid var(--border)" }}>
                      <strong>{ct("官方查证邮箱：")}</strong>
                      <code>{c.official_contact_email}</code>
                      {c.official_email_source && <> · {ct("来源：")}{c.official_email_source}</>}
                      {c.official_confirm_note && <> · {ct("官方附言：")}{c.official_confirm_note}</>}
                    </div>
                  )}

                  {lastConfirmUrlById[c.id] && (
                    <div style={{ fontSize: 11.5, color: "var(--muted)", wordBreak: "break-all" }}>
                      {ct("确认链接：")}<code>{lastConfirmUrlById[c.id]}</code>
                    </div>
                  )}

                  {c.review_note && (
                    <div style={{ fontSize: 12, color: "var(--muted)" }}>{ct("审核备注：{note}", { note: c.review_note })}</div>
                  )}

                  {isSuperAdmin && isOpen && officialPanelId === c.id && (
                    <div
                      style={{
                        padding: 12,
                        borderRadius: 8,
                        background: "var(--surface)",
                        border: "1px solid var(--border-strong)",
                        display: "flex",
                        flexDirection: "column",
                        gap: 8,
                      }}
                    >
                      <div style={{ fontSize: 12.5, fontWeight: 600 }}>
                        {ct("向独立查证的官方开发者邮箱发送二次确认信")}
                      </div>
                      <div style={{ fontSize: 11.5, color: "var(--muted)" }}>
                        {ct("请勿直接照抄申请人私下填写的邮箱，应从 GitHub 提交记录、官网或 AppGallery 等独立官方渠道查证后再发送。")}
                      </div>
                      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 8 }}>
                        <input
                          className="input"
                          type="email"
                          placeholder={ct("官方开发者邮箱（如 dev@example.com）")}
                          value={officialEmailById[c.id] ?? c.official_contact_email ?? ""}
                          onChange={(e) => setOfficialEmailById((prev) => ({ ...prev, [c.id]: e.target.value }))}
                        />
                        <input
                          className="input"
                          placeholder={ct("独立查证来源（如 GitHub commit / 官网联系页）")}
                          value={officialSourceById[c.id] ?? c.official_email_source ?? ""}
                          onChange={(e) => setOfficialSourceById((prev) => ({ ...prev, [c.id]: e.target.value }))}
                        />
                      </div>
                      <input
                        className="input"
                        placeholder={ct("给官方开发者的补充说明（可选）")}
                        value={officialNoteById[c.id] ?? ""}
                        onChange={(e) => setOfficialNoteById((prev) => ({ ...prev, [c.id]: e.target.value }))}
                      />
                      <div style={{ display: "flex", gap: 8 }}>
                        <button
                          type="button"
                          className="button button-primary"
                          disabled={busyId === c.id}
                          onClick={() => handleSendOfficialEmail(c)}
                        >
                          {ct("发送官方确认邮件")}
                        </button>
                        <button
                          type="button"
                          className="button"
                          onClick={() => setOfficialPanelId(null)}
                        >
                          {ct("取消")}
                        </button>
                      </div>
                    </div>
                  )}

                  {isOpen && (
                    <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap", marginTop: 4 }}>
                      <input
                        className="input"
                        style={{ flex: 1, minWidth: 220 }}
                        placeholder={ct("审核备注 / 补件说明 / 驳回原因")}
                        value={noteById[c.id] || ""}
                        onChange={(e) => setNoteById((prev) => ({ ...prev, [c.id]: e.target.value }))}
                      />
                      {isSuperAdmin && (
                        <button
                          type="button"
                          className="button"
                          disabled={busyId === c.id}
                          onClick={() => setOfficialPanelId(officialPanelId === c.id ? null : c.id)}
                        >
                          {c.official_confirm_status === "sent" ? ct("重发官方确认信") : ct("发官方邮箱确认")}
                        </button>
                      )}
                      <button
                        type="button"
                        className="button"
                        disabled={busyId === c.id}
                        onClick={() => handleAction(c.id, "request-info")}
                      >
                        {ct("要求补件")}
                      </button>
                      <button
                        type="button"
                        className="button button-success"
                        disabled={busyId === c.id || !canApprove}
                        title={
                          c.status !== "pending_admin"
                            ? ct("仅待终审 (pending_admin) 状态可通过")
                            : c.requires_admin_only && !isSuperAdmin
                            ? ct("人工/证书认领仅限超级管理员终审放行")
                            : ""
                        }
                        onClick={() => handleAction(c.id, "approve")}
                      >
                        {ct("通过并转移所有权")}
                      </button>
                      <button
                        type="button"
                        className="button button-danger"
                        disabled={busyId === c.id}
                        onClick={() => handleAction(c.id, "reject")}
                      >
                        {ct("驳回")}
                      </button>
                    </div>
                  )}

                  {c.status === "approved" && isSuperAdmin && (
                    <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap", marginTop: 4 }}>
                      <input
                        className="input"
                        style={{ flex: 1, minWidth: 220 }}
                        placeholder={ct("如需撤销认领，请填写撤销原因")}
                        value={noteById[c.id] || ""}
                        onChange={(e) => setNoteById((prev) => ({ ...prev, [c.id]: e.target.value }))}
                      />
                      <button
                        type="button"
                        className="button button-danger"
                        disabled={busyId === c.id}
                        onClick={() => handleRevoke(c.id)}
                      >
                        {ct("撤销认领并恢复原归属")}
                      </button>
                    </div>
                  )}
                </div>
              );
            })
          )}
        </div>
      </div>
    </div>
  );
}

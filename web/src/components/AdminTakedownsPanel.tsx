"use client";

/**
 * AdminTakedownsPanel — Compliance & Takedown Queue for Qmart Open Core.
 *
 * Allows staff to review incoming DMCA, EU DSA illegal-content, malware,
 * trademark, and privacy takedown requests, optionally bind an unlinked
 * report to a catalog app, and transition status (`under_review`,
 * `taken_down`, `rejected`, `counter_notice`) with audit notes.
 */

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  AppSummary,
  listAdminTakedowns,
  resolveAdminTakedown,
  safeExternalUrl,
  TakedownAdminOut,
  TakedownResolutionStatus,
} from "@/lib/api";
import { useConsoleI18n } from "@/lib/consoleI18n";
import SearchableAppPicker from "./SearchableAppPicker";
import { AxIcon } from "./UiControls";

type TakedownFilter =
  | "open"
  | "all"
  | "submitted"
  | "under_review"
  | "taken_down"
  | "rejected"
  | "counter_notice";

export default function AdminTakedownsPanel({
  token,
  userRole,
  allApps = [],
  onChanged,
}: {
  token: string;
  userRole?: string;
  allApps?: AppSummary[];
  onChanged?: () => void;
}) {
  const { ct, formatDateTime, formatNumber } = useConsoleI18n();
  const isSuperAdmin = userRole === "admin";
  const appIdBySlug = useMemo(() => {
    const map = new Map<string, number>();
    allApps.forEach((a) => {
      if (a.slug) map.set(a.slug.toLowerCase(), a.id);
    });
    return map;
  }, [allApps]);
  const [items, setItems] = useState<TakedownAdminOut[]>([]);
  const [loading, setLoading] = useState(true);
  const [filterTab, setFilterTab] = useState<TakedownFilter>("open");
  const [search, setSearch] = useState("");
  const [noteById, setNoteById] = useState<Record<number, string>>({});
  const [linkedAppIdById, setLinkedAppIdById] = useState<Record<number, number | null>>({});
  const [busyId, setBusyId] = useState<number | null>(null);
  const [msg, setMsg] = useState<{ type: "error" | "success"; text: string } | null>(null);

  const loadTakedowns = async (isCancelled?: () => boolean) => {
    setLoading(true);
    try {
      const rows = await listAdminTakedowns(token);
      if (isCancelled?.()) return;
      setItems(rows);
    } catch (err) {
      if (isCancelled?.()) return;
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("加载下架工单失败") });
    } finally {
      if (!isCancelled?.()) setLoading(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    loadTakedowns(() => cancelled);
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  const statusBadge = (status: string) => {
    if (status === "submitted") return <span className="ax-badge ax-badge-warning"><i />{ct("待受理")}</span>;
    if (status === "under_review") return <span className="ax-badge ax-badge-info"><i />{ct("核查中")}</span>;
    if (status === "taken_down") return <span className="ax-badge ax-badge-danger"><i />{ct("已下架")}</span>;
    if (status === "rejected") return <span className="ax-badge"><i />{ct("已驳回")}</span>;
    if (status === "counter_notice") return <span className="ax-badge ax-badge-success"><i />{ct("已收抗辩")}</span>;
    return <span className="ax-badge">{status}</span>;
  };

  const reportTypeLabel = (rt: string): string => {
    if (rt === "dmca") return "DMCA";
    if (rt === "trademark") return ct("商标侵权");
    if (rt === "malware") return ct("恶意软件");
    if (rt === "illegal_content") return ct("违法违规 (DSA)");
    if (rt === "privacy") return ct("隐私删除");
    return rt;
  };

  const canTransition = (currentStatus: string, decision: TakedownResolutionStatus): boolean => {
    if (currentStatus === "taken_down") {
      // Only Super Admins may reopen or record counter-notice on an already taken-down ticket
      if (!isSuperAdmin) return false;
      return decision === "under_review" || decision === "counter_notice";
    }
    if (currentStatus === "rejected" || currentStatus === "counter_notice") {
      // Backend requires reopening via `under_review` before taking down again (HTTP 409 otherwise).
      return decision === "under_review";
    }
    return true;
  };

  const handleResolve = async (row: TakedownAdminOut, decision: TakedownResolutionStatus) => {
    if (!canTransition(row.status, decision)) return;
    const slugMatchId = row.app_slug ? appIdBySlug.get(row.app_slug.toLowerCase()) ?? null : null;
    const explicitLinkedId = row.app_id ?? linkedAppIdById[row.id] ?? null;
    const effectiveAppId = explicitLinkedId ?? slugMatchId;
    const note = (noteById[row.id] ?? row.resolution_note ?? "").trim();

    if (decision === "taken_down") {
      if (effectiveAppId === null && !note) {
        setMsg({
          type: "error",
          text: ct("未关联目录应用时，执行下架必须先填写处置说明，或在上方关联目标应用。"),
        });
        return;
      }
      const targetName = row.app_slug || (effectiveAppId !== null ? `#${effectiveAppId}` : "");
      const confirmed = window.confirm(
        effectiveAppId !== null
          ? ct("确认对工单 {ref} 执行下架吗？关联应用（{target}）将立即下架并取消精选。", {
              ref: row.reference_id,
              target: targetName,
            })
          : ct("确认将未关联目录应用的工单 {ref} 标记为已下架吗？请确认已在处置说明中记录具体处理结果。", {
              ref: row.reference_id,
            })
      );
      if (!confirmed) return;
    }
    setBusyId(row.id);
    setMsg(null);
    try {
      const updated = await resolveAdminTakedown(token, row.id, {
        decision,
        resolution_note: note,
        app_id: explicitLinkedId,
      });
      setItems((prev) => prev.map((it) => (it.id === updated.id ? updated : it)));
      onChanged?.();
      setMsg({
        type: "success",
        text:
          decision === "taken_down"
            ? ct("工单 {ref} 已执行下架处理。", { ref: updated.reference_id })
            : decision === "under_review"
            ? ct("工单 {ref} 已标记为核查中。", { ref: updated.reference_id })
            : decision === "counter_notice"
            ? ct("工单 {ref} 已登记抗辩状态。", { ref: updated.reference_id })
            : ct("工单 {ref} 已驳回。", { ref: updated.reference_id }),
      });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("处置工单失败") });
    } finally {
      setBusyId(null);
    }
  };

  const openCount = useMemo(
    () =>
      items.filter(
        (r) => r.status === "submitted" || r.status === "under_review" || r.status === "counter_notice"
      ).length,
    [items]
  );
  const submittedCount = useMemo(() => items.filter((r) => r.status === "submitted").length, [items]);
  const reviewCount = useMemo(() => items.filter((r) => r.status === "under_review").length, [items]);
  const takenDownCount = useMemo(() => items.filter((r) => r.status === "taken_down").length, [items]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return items.filter((r) => {
      if (
        filterTab === "open" &&
        r.status !== "submitted" &&
        r.status !== "under_review" &&
        r.status !== "counter_notice"
      ) {
        return false;
      }
      if (filterTab !== "open" && filterTab !== "all" && r.status !== filterTab) return false;
      if (!q) return true;
      const hay = [
        r.reference_id,
        r.app_slug,
        r.report_type,
        r.reporter_name,
        r.reporter_email,
        r.reporter_org,
        r.infringing_url,
        r.copyrighted_work,
        r.description,
        r.resolution_note || "",
      ]
        .join(" ")
        .toLowerCase();
      return hay.includes(q);
    });
  }, [items, filterTab, search]);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}
      <div className="panel">
        <div className="panel-header" style={{ flexWrap: "wrap", gap: 12 }}>
          <div>
            <h2>{ct("DMCA / 合规下架工单 ({count})", { count: formatNumber(items.length) })}</h2>
            <p>
              {ct("处理通过 /dmca 提交的著作权、商标、恶意软件、违法违规及隐私投诉；选择「执行下架」将自动下架关联应用并记入审计日志。")}
            </p>
          </div>
          <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
            <div className="search-box">
              <AxIcon name="search" size={14} />
              <input
                placeholder={ct("搜索编号、应用 slug、投诉人、URL...")}
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>
            <button type="button" className="button" disabled={loading} onClick={() => loadTakedowns()}>
              <AxIcon name="refresh" size={14} />
              {ct("刷新列表")}
            </button>
          </div>
        </div>

        <div style={{ display: "flex", gap: 8, padding: "0 18px 12px", flexWrap: "wrap" }}>
          {(
            [
              ["open", ct("待处理 ({n})", { n: formatNumber(openCount) })],
              ["submitted", ct("新提交 ({n})", { n: formatNumber(submittedCount) })],
              ["under_review", ct("核查中 ({n})", { n: formatNumber(reviewCount) })],
              ["taken_down", ct("已下架 ({n})", { n: formatNumber(takenDownCount) })],
              ["rejected", ct("已驳回")],
              ["counter_notice", ct("已收抗辩")],
              ["all", ct("全部 ({n})", { n: formatNumber(items.length) })],
            ] as [TakedownFilter, string][]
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
          {loading ? (
            <div style={{ padding: 36, textAlign: "center", color: "var(--muted)", fontSize: 13 }}>
              {ct("加载中...")}
            </div>
          ) : filtered.length === 0 ? (
            <div style={{ padding: 36, textAlign: "center", color: "var(--muted)", fontSize: 13 }}>
              {ct("当前筛选条件下暂无下架工单。")}
            </div>
          ) : (
            filtered.map((row) => {
              const safeUrl = safeExternalUrl(row.infringing_url);
              const matchedAppId =
                row.app_id ?? (row.app_slug ? appIdBySlug.get(row.app_slug.toLowerCase()) ?? null : null);
              const lockedForVolunteer = row.status === "taken_down" && !isSuperAdmin;
              return (
                <div
                  key={row.id}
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
                      <code style={{ fontWeight: 700, fontSize: 13.5, color: "var(--blue)" }}>{row.reference_id}</code>
                      {statusBadge(row.status)}
                      <span className="ax-badge ax-badge-info">{reportTypeLabel(row.report_type)}</span>
                      {row.app_slug && (
                        <span style={{ fontFamily: "monospace", fontSize: 12, color: "var(--text)" }}>
                          {row.app_slug}
                        </span>
                      )}
                      {row.statement_good_faith && row.statement_accuracy && (
                        <span className="ax-badge ax-badge-success">{ct("已签署法定声明")}</span>
                      )}
                    </div>
                    <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                      <span style={{ fontSize: 12, color: "var(--muted)" }}>
                        {formatDateTime(row.created_at)}
                      </span>
                      {matchedAppId !== null && (
                        <Link
                          href={`/admin/apps/${matchedAppId}?from=takedowns`}
                          className="button"
                          style={{ height: 28, fontSize: 12, padding: "0 10px" }}
                        >
                          {ct("审查关联应用")}
                        </Link>
                      )}
                    </div>
                  </div>

                  <div style={{ fontSize: 12.5, color: "var(--muted)", display: "flex", gap: 12, flexWrap: "wrap" }}>
                    <span>
                      <strong>{ct("投诉人：")}</strong>
                      {row.reporter_name} ({row.reporter_email})
                    </span>
                    {row.reporter_org && (
                      <span>
                        <strong>{ct("机构：")}</strong>
                        {row.reporter_org}
                      </span>
                    )}
                    {row.signature && (
                      <span>
                        <strong>{ct("电子签名：")}</strong>
                        {row.signature}
                      </span>
                    )}
                  </div>

                  {row.infringing_url && (
                    <div style={{ fontSize: 12.5 }}>
                      <strong>{ct("举报链接：")}</strong>
                      {safeUrl ? (
                        <a
                          href={safeUrl}
                          target="_blank"
                          rel="noopener noreferrer"
                          style={{ color: "var(--blue)", wordBreak: "break-all" }}
                        >
                          {row.infringing_url}
                        </a>
                      ) : (
                        <code style={{ wordBreak: "break-all" }}>{row.infringing_url}</code>
                      )}
                    </div>
                  )}

                  {row.copyrighted_work && (
                    <div style={{ fontSize: 12.5, padding: "8px 10px", background: "var(--surface)", borderRadius: 6, border: "1px solid var(--border)", whiteSpace: "pre-wrap" }}>
                      <strong>{ct("权利作品 / 商标说明：")}</strong>
                      {row.copyrighted_work}
                    </div>
                  )}

                  <div style={{ fontSize: 12.5, padding: "8px 10px", background: "var(--surface)", borderRadius: 6, border: "1px solid var(--border)", whiteSpace: "pre-wrap", lineHeight: 1.55 }}>
                    <strong>{ct("事实与理由：")}</strong>
                    {row.description}
                  </div>

                  {row.resolution_note && (
                    <div style={{ fontSize: 12, color: "var(--muted)" }}>
                      <strong>{ct("当前处理说明：")}</strong>
                      {row.resolution_note}
                      {row.resolved_at ? ` · ${formatDateTime(row.resolved_at)}` : ""}
                    </div>
                  )}

                  {!row.app_id && (
                    <div
                      style={{
                        padding: "10px 12px",
                        borderRadius: 8,
                        background: "var(--surface)",
                        border: "1px dashed var(--border-strong)",
                        display: "flex",
                        flexDirection: "column",
                        gap: 6,
                      }}
                    >
                      <span style={{ fontSize: 12, fontWeight: 600, color: "var(--muted)" }}>
                        {ct("关联目录应用（可选，用于在执行下架时同步下架对应应用）")}
                      </span>
                      {allApps.length > 0 ? (
                        <SearchableAppPicker
                          apps={allApps}
                          selectedIds={linkedAppIdById[row.id] ? [linkedAppIdById[row.id] as number] : []}
                          onChange={(ids) =>
                            setLinkedAppIdById((prev) => ({ ...prev, [row.id]: ids[0] ?? null }))
                          }
                          multiple={false}
                          disabled={busyId === row.id}
                          compact={true}
                          placeholder={ct("搜索并关联目标应用（输入应用名、slug 或包名）...")}
                          emptySelectedHint={ct("尚未关联应用")}
                        />
                      ) : (
                        <input
                          className="input"
                          type="number"
                          min={1}
                          style={{ maxWidth: 220, height: 32 }}
                          placeholder={ct("输入目标应用 ID（可选）")}
                          value={linkedAppIdById[row.id] ?? ""}
                          onChange={(e) => {
                            const n = Number(e.target.value);
                            setLinkedAppIdById((prev) => ({
                              ...prev,
                              [row.id]: Number.isFinite(n) && n > 0 ? Math.round(n) : null,
                            }));
                          }}
                        />
                      )}
                    </div>
                  )}

                  <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap", marginTop: 4 }}>
                    <input
                      className="input"
                      style={{ flex: 1, minWidth: 220 }}
                      maxLength={4000}
                      disabled={busyId === row.id || lockedForVolunteer}
                      placeholder={
                        lockedForVolunteer
                          ? ct("仅超级管理员可对已下架工单重新流转状态")
                          : ct("填写处置说明（公开查询编号时可见）")
                      }
                      value={noteById[row.id] ?? row.resolution_note ?? ""}
                      onChange={(e) => setNoteById((prev) => ({ ...prev, [row.id]: e.target.value }))}
                    />
                    <button
                      type="button"
                      className="button"
                      disabled={busyId === row.id || !canTransition(row.status, "under_review")}
                      onClick={() => handleResolve(row, "under_review")}
                    >
                      {ct("标记核查中")}
                    </button>
                    <button
                      type="button"
                      className="button button-danger"
                      disabled={busyId === row.id || !canTransition(row.status, "taken_down")}
                      onClick={() => handleResolve(row, "taken_down")}
                    >
                      {ct("执行下架")}
                    </button>
                    <button
                      type="button"
                      className="button"
                      disabled={busyId === row.id || !canTransition(row.status, "rejected")}
                      onClick={() => handleResolve(row, "rejected")}
                    >
                      {ct("驳回通知")}
                    </button>
                    <button
                      type="button"
                      className="button button-success"
                      disabled={busyId === row.id || !canTransition(row.status, "counter_notice")}
                      onClick={() => handleResolve(row, "counter_notice")}
                    >
                      {ct("登记抗辩")}
                    </button>
                  </div>
                </div>
              );
            })
          )}
        </div>
      </div>
    </div>
  );
}

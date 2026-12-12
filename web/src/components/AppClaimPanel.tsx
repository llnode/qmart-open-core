"use client";

/**
 * AppClaimPanel — Developer Ownership Claim Drawer (Open Core).
 *
 * Lets original authors claim platform-curated catalog entries via GitHub repo
 * challenge files, GitHub Release notes, GitHub Actions OIDC, DNS TXT records,
 * signed-certificate SHA-256 verification, or manual ownership review.
 */

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  apiFetch,
  AppClaimItem,
  AppClaimStatus,
  ClaimMethod,
  safeGetItem,
} from "@/lib/api";
import { useConsoleI18n } from "@/lib/consoleI18n";
import { AxIcon } from "./UiControls";

const DEV_TOKEN_KEY = "qmart_dev_token";
const ADMIN_TOKEN_KEY = "qmart_admin_token";

export default function AppClaimPanel({
  appId,
  appSlug,
  osFamily = "harmonyos",
  externalOpen,
  onOpenChange,
  onClaimed,
}: {
  appId: number;
  appSlug: string;
  osFamily?: "harmonyos" | "openharmony";
  externalOpen?: boolean;
  onOpenChange?: (v: boolean) => void;
  onClaimed?: () => void;
}) {
  const { ct } = useConsoleI18n();
  const osQs = osFamily === "openharmony" ? "?os_family=openharmony" : "";

  const methodMeta: Record<ClaimMethod, { title: string; desc: string; auto: boolean }> = {
    github_file: {
      title: ct("GitHub 仓库文件验证（推荐 · 自动核验后管理员快审）"),
      desc: ct("在仓库默认分支写入 .well-known/qmart-claim.txt 或 README.md 包含挑战码"),
      auto: true,
    },
    github_release: {
      title: ct("GitHub Release 说明验证（自动核验后管理员快审）"),
      desc: ct("在仓库最近 3 个已发布 Release 正文中加入挑战码"),
      auto: true,
    },
    github_oidc: {
      title: ct("GitHub Actions OIDC 自动化验证（推荐 · 自动签发验证）"),
      desc: ct("通过仓库 GitHub Actions 工作流签发 OIDC 令牌自动完成权属核验与发布同步"),
      auto: true,
    },
    dns_txt: {
      title: ct("域名 DNS TXT 解析验证（自动核验后管理员快审）"),
      desc: ct("在包名对应域名下添加 _qmart-claim TXT 记录"),
      auto: true,
    },
    hap_cert: {
      title: ct("签名证书指纹核验（管理员终审）"),
      desc: ct("提交已签名发布包证书 SHA-256 指纹与公开项目主页链接，由管理员核验权属"),
      auto: false,
    },
    manual: {
      title: ct("人工权属申诉（管理员终审 · 支持官方邮箱二次确认）"),
      desc: ct("提供官网、GitHub 或 AppGallery 开发者页等公开证明，审核人员可能向官方公示邮箱发确认信"),
      auto: false,
    },
  };

  /** Guard against newly introduced server ClaimMethod values to prevent runtime crashes. */
  const getMethodMeta = (m: string): { title: string; desc: string; auto: boolean } =>
    (methodMeta as Record<string, { title: string; desc: string; auto: boolean }>)[m] ?? {
      title: m,
      desc: ct("请按页面指引提交权属证明"),
      auto: false,
    };

  const claimStatusLabel = (status: AppClaimItem["status"]): string => {
    if (status === "pending_proof") return ct("待提交证明");
    if (status === "needs_more_info") return ct("待补充材料");
    if (status === "pending_admin") return ct("待管理员终审");
    if (status === "approved") return ct("已通过");
    if (status === "rejected") return ct("已驳回");
    if (status === "expired") return ct("已过期");
    if (status === "revoked") return ct("已撤销");
    return status;
  };

  const [statusInfo, setStatusInfo] = useState<AppClaimStatus | null>(null);
  const [internalOpen, setInternalOpen] = useState(false);
  const open = externalOpen !== undefined ? externalOpen : internalOpen;
  const setOpen = (v: boolean) => {
    setInternalOpen(v);
    onOpenChange?.(v);
  };

  const [devToken, setDevToken] = useState<string | null>(null);
  const [method, setMethod] = useState<ClaimMethod>("github_file");
  const [claim, setClaim] = useState<AppClaimItem | null>(null);
  const [proofDetail, setProofDetail] = useState("");
  const [proofUrl, setProofUrl] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ type: "error" | "success"; text: string } | null>(null);

  useEffect(() => {
    let active = true;
    // Reset claim state when switching between apps
    setClaim(null);
    setProofDetail("");
    setProofUrl("");
    setMsg(null);
    setStatusInfo(null);

    const saved = safeGetItem(DEV_TOKEN_KEY) || safeGetItem(ADMIN_TOKEN_KEY);
    setDevToken(saved);

    apiFetch<AppClaimStatus>(`/api/v1/apps/${encodeURIComponent(appSlug)}/claim-status${osQs}`)
      .then((res) => {
        if (!active) return;
        setStatusInfo(res);
        if (res.supported_methods.length > 0) {
          setMethod(res.supported_methods[0]);
        }
      })
      .catch(() => undefined);

    if (saved) {
      apiFetch<AppClaimItem[]>("/api/v1/developer/claims", {}, saved)
        .then((rows) => {
          if (!active) return;
          const activeClaim = rows.find(
            (r) =>
              r.app_id === appId &&
              (r.status === "needs_more_info" || r.status === "pending_admin" || r.status === "pending_proof")
          );
          if (activeClaim) {
            setClaim(activeClaim);
            setMethod(activeClaim.method);
            setProofDetail(activeClaim.proof_detail || "");
            setProofUrl(activeClaim.proof_url || "");
            if (activeClaim.status === "needs_more_info") {
              setInternalOpen(true);
            }
          }
        })
        .catch(() => undefined);
    }
    return () => {
      active = false;
    };
  }, [appId, appSlug, osQs]);

  const handleStartClaim = async () => {
    if (!devToken) {
      setMsg({ type: "error", text: ct("请先前往「开发者控制台」登录后再发起应用认领。") });
      return;
    }
    setBusy(true);
    setMsg(null);
    try {
      const created = await apiFetch<AppClaimItem>(
        `/api/v1/apps/${appId}/claims${osQs}`,
        {
          method: "POST",
          body: JSON.stringify({
            method,
            proof_detail: proofDetail,
            proof_url: proofUrl.trim() || undefined,
          }),
        },
        devToken
      );
      setClaim(created);
      setProofDetail(created.proof_detail || "");
      setProofUrl(created.proof_url || "");
      setMsg({ type: "success", text: ct("已生成 48 小时有效认领挑战码，请按下方步骤完成证明并提交审核。") });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("发起认领失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleVerifyClaim = async () => {
    if (!devToken || !claim) return;
    setBusy(true);
    setMsg(null);
    try {
      const verified = await apiFetch<AppClaimItem>(
        `/api/v1/claims/${claim.id}/verify`,
        {
          method: "POST",
          body: JSON.stringify({
            proof_detail: proofDetail || undefined,
            proof_url: proofUrl.trim() || undefined,
          }),
        },
        devToken
      );
      setClaim(verified);
      if (verified.status === "approved") {
        setMsg({ type: "success", text: ct("认领已通过！您现在可以在开发者控制台修改此应用的全部信息。") });
        setStatusInfo((prev) => (prev ? { ...prev, is_claimed: true } : prev));
        onClaimed?.();
      } else {
        setMsg({
          type: "success",
          text: ct("权属证明已提交至管理员审核！通过后您将获得完整编辑权限并点亮「已认证」徽章。"),
        });
      }
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("验证未通过，请确认挑战码已生效") });
    } finally {
      setBusy(false);
    }
  };

  const copyToken = async (tok: string) => {
    try {
      await navigator.clipboard.writeText(tok);
      setMsg({ type: "success", text: ct("已复制认领挑战码到剪贴板") });
    } catch {
      setMsg({ type: "success", text: ct("请手动复制挑战码：{token}", { token: tok }) });
    }
  };

  if (!statusInfo) return null;

  return (
    <section className="panel" id="claim-section">
      <div className="panel-header">
        <div>
          <h2>{ct("开发者所有权与认领")}</h2>
          <p>
            {statusInfo.is_claimed
              ? ct("该应用已由官方开发者（{owner}）完成权属认证", { owner: statusInfo.owner_display_name || "-" })
              : ct("该应用当前尚未被认领。如果您是原作者或维护者，可提交权属认领，经审核通过后即可自由修改应用名称、介绍、截图与版本。")}
          </p>
        </div>
        {statusInfo.is_claimed ? (
          <span className="badge-platinum">
            <AxIcon name="shield" size={13} />
            {ct("已认证")}
          </span>
        ) : (
          <button type="button" className="button" onClick={() => setOpen(!open)}>
            <AxIcon name="check" size={14} />
            {open ? ct("收起认领流程") : ct("认领应用")}
          </button>
        )}
      </div>

      {!statusInfo.is_claimed && open && (
        <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          {msg && <div className={`alert alert-${msg.type}`} style={{ marginBottom: 0 }}>{msg.text}</div>}

          {!devToken ? (
            <div
              style={{
                padding: 16,
                borderRadius: 8,
                background: "var(--surface-2)",
                border: "1px solid var(--border)",
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                gap: 12,
                flexWrap: "wrap",
              }}
            >
              <span style={{ fontSize: 13, color: "var(--muted)" }}>
                {ct("认领应用需先登录 Qmart 开发者账号（支持 Google 登录或邮箱注册）。登录返回后即可完成权属验证并提交审核。")}
              </span>
              <Link href="/developer" className="button button-primary" style={{ height: 34 }}>
                {ct("前往开发者控制台登录")}
              </Link>
            </div>
          ) : (
            <>
              <div>
                <div style={{ fontSize: 12, fontWeight: 600, color: "var(--muted)", marginBottom: 8 }}>
                  {ct("1. 选择所有权验证方式")}
                </div>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(230px, 1fr))", gap: 8 }}>
                  {statusInfo.supported_methods.map((m) => {
                    const meta = getMethodMeta(m);
                    const active = method === m;
                    return (
                      <button
                        key={m}
                        type="button"
                        onClick={() => {
                          setMethod(m);
                          setClaim(null);
                          setMsg(null);
                        }}
                        style={{
                          textAlign: "left",
                          padding: "10px 12px",
                          borderRadius: 8,
                          border: active ? "1.5px solid var(--blue)" : "1px solid var(--border)",
                          background: active ? "var(--surface-2)" : "var(--surface)",
                          cursor: "pointer",
                        }}
                      >
                        <div style={{ fontSize: 12.5, fontWeight: 600, color: "var(--text)" }}>{meta.title}</div>
                        <div style={{ fontSize: 11.5, color: "var(--muted)", marginTop: 4 }}>{meta.desc}</div>
                      </button>
                    );
                  })}
                </div>
                {statusInfo.github_repo && (
                  <div
                    style={{
                      marginTop: 8,
                      padding: "8px 10px",
                      borderRadius: 8,
                      background: "var(--surface-2)",
                      border: "1px solid var(--border)",
                      fontSize: 11.5,
                      color: "var(--muted)",
                      lineHeight: 1.55,
                    }}
                  >
                    <strong>GitHub Actions OIDC:</strong>{" "}
                    {ct("开源维护者也可直接在仓库 GitHub Actions 工作流中请求 OIDC 令牌并调用 POST /api/v1/claims/oidc 零密钥自动认领并同步 AppGallery / AppTest 区域链接。")}
                  </div>
                )}
              </div>

              {!claim ? (
                <div>
                  <button type="button" className="button button-primary" disabled={busy} onClick={handleStartClaim}>
                    {busy ? ct("正在生成挑战码...") : ct("生成唯一认领挑战码")}
                  </button>
                </div>
              ) : (
                <div
                  style={{
                    padding: 14,
                    borderRadius: 8,
                    background: "var(--surface-2)",
                    border: "1px solid var(--border-strong)",
                    display: "flex",
                    flexDirection: "column",
                    gap: 10,
                  }}
                >
                  {claim.status === "needs_more_info" && claim.review_note && (
                    <div className="alert alert-error" style={{ marginBottom: 0 }}>
                      <strong>{ct("审核人员要求补充材料：")}</strong>
                      {claim.review_note}
                    </div>
                  )}

                  {claim.official_confirm_status === "sent" && (
                    <div className="alert alert-success" style={{ marginBottom: 0 }}>
                      {ct("审核人员已向公开官方邮箱（{email}）发送二次确认邮件，请查收并点击邮件内的确认链接。", {
                        email: claim.official_contact_email || "-",
                      })}
                    </div>
                  )}
                  {claim.official_confirm_status === "confirmed" && (
                    <div className="alert alert-success" style={{ marginBottom: 0 }}>
                      {ct("官方公示邮箱已完成二次确认，当前正等待超级管理员最终放行。")}
                    </div>
                  )}

                  <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10, flexWrap: "wrap" }}>
                    <div>
                      <span style={{ fontSize: 11.5, color: "var(--muted)", display: "block" }}>{ct("认领挑战码")}</span>
                      <code style={{ fontSize: 14, fontWeight: 700, color: "var(--blue)" }}>{claim.challenge_token}</code>
                    </div>
                    <button type="button" className="button" style={{ height: 30, fontSize: 12 }} onClick={() => copyToken(claim.challenge_token)}>
                      {ct("复制挑战码")}
                    </button>
                  </div>

                  <div style={{ fontSize: 12.5, color: "var(--text)", lineHeight: 1.65 }}>
                    {claim.verification_instructions}
                  </div>

                  {!getMethodMeta(claim.method).auto && (
                    <>
                      <div className="field" style={{ marginBottom: 0 }}>
                        <label>{ct("官方公开证明链接（官网 / GitHub 主页 / AppGallery 页面）")}</label>
                        <input
                          className="input"
                          type="url"
                          value={proofUrl}
                          onChange={(e) => setProofUrl(e.target.value)}
                          placeholder="https://github.com/yourname 或官网/开发者主页链接"
                        />
                      </div>
                      <div className="field" style={{ marginBottom: 0 }}>
                        <label>{ct("权属证明说明（签名证书 SHA-256 / 公开邮箱线索 / 补充说明）")}</label>
                        <textarea
                          className="textarea"
                          rows={3}
                          value={proofDetail}
                          onChange={(e) => setProofDetail(e.target.value)}
                          placeholder={ct("请说明您与原作者的关系、证书指纹或包含挑战码的公开证据")}
                        />
                      </div>
                    </>
                  )}

                  <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" }}>
                    <button
                      type="button"
                      className="button button-primary"
                      disabled={busy || claim.status === "approved" || claim.status === "pending_admin"}
                      onClick={handleVerifyClaim}
                    >
                      {busy
                        ? ct("核验并提交中...")
                        : claim.status === "pending_admin"
                        ? ct("已提交等待审核")
                        : claim.status === "needs_more_info"
                        ? ct("重新提交补充材料")
                        : getMethodMeta(claim.method).auto
                        ? ct("我已添加，核验并提交审核")
                        : ct("提交权属证明待审核")}
                    </button>
                    <span style={{ fontSize: 12, color: "var(--muted)" }}>
                      {ct("当前状态：{status}", { status: claimStatusLabel(claim.status) })}
                    </span>
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      )}
    </section>
  );
}

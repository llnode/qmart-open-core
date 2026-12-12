"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { apiFetch, AppClaimOfficialPublicInfo } from "@/lib/api";

export default function OfficialClaimConfirmPage() {
  const params = useParams<{ token: string }>();
  const token = typeof params?.token === "string" ? params.token : "";

  const [info, setInfo] = useState<AppClaimOfficialPublicInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [doneMsg, setDoneMsg] = useState<{ type: "success" | "error"; text: string } | null>(null);

  useEffect(() => {
    if (!token) return;
    let active = true;
    setLoading(true);
    apiFetch<AppClaimOfficialPublicInfo>(`/api/v1/claims/official-confirm/${encodeURIComponent(token)}`)
      .then((res) => {
        if (!active) return;
        setInfo(res);
        setError(null);
      })
      .catch((err) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "无法加载认领确认信息，链接可能无效或已过期。");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [token]);

  const submitDecision = async (decision: "confirm" | "deny") => {
    if (!token) return;
    setBusy(true);
    setDoneMsg(null);
    try {
      const updated = await apiFetch<AppClaimOfficialPublicInfo>(
        `/api/v1/claims/official-confirm/${encodeURIComponent(token)}`,
        {
          method: "POST",
          body: JSON.stringify({ decision, note: note.trim() }),
        }
      );
      setInfo(updated);
      setDoneMsg(
        decision === "confirm"
          ? {
              type: "success",
              text: "已确认本人/团队授权！Qmart 管理员将立即看到您的官方邮箱确认标识并完成最终放行。",
            }
          : {
              type: "error",
              text: "已记录您的否认反馈并自动拦截驳回此次认领申请。感谢您保护应用权属安全。",
            }
      );
    } catch (err) {
      setDoneMsg({
        type: "error",
        text: err instanceof Error ? err.message : "提交确认失败，请稍后重试。",
      });
    } finally {
      setBusy(false);
    }
  };

  return (
    <main style={{ maxWidth: 680, margin: "40px auto", padding: "0 16px" }}>
      <div className="panel">
        <div className="panel-header">
          <div>
            <h2>Qmart 官方开发者权属二次确认</h2>
            <p>为防止应用被冒领，我们向公开官方联系邮箱发出此一次性安全核验页。</p>
          </div>
          <Link href="/" className="button" style={{ height: 32, fontSize: 12.5 }}>
            返回 Qmart
          </Link>
        </div>

        <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          {loading ? (
            <div style={{ padding: 28, textAlign: "center", color: "var(--muted)" }}>正在加载确认信息...</div>
          ) : error || !info ? (
            <div className="alert alert-error">{error || "确认链接无效"}</div>
          ) : (
            <>
              {doneMsg && <div className={`alert alert-${doneMsg.type}`}>{doneMsg.text}</div>}

              <div
                style={{
                  padding: 16,
                  borderRadius: 10,
                  background: "var(--surface-2)",
                  border: "1px solid var(--border)",
                  display: "grid",
                  gap: 10,
                  fontSize: 13.5,
                }}
              >
                <div><strong>应用名称：</strong>{info.app_name}</div>
                <div><strong>应用包名：</strong><code>{info.bundle_name}</code></div>
                {info.github_repo && <div><strong>绑定仓库：</strong><code>{info.github_repo}</code></div>}
                <div><strong>认领申请人：</strong>{info.claimant_name}（<code>{info.claimant_email_masked}</code>）</div>
                <div><strong>验证方式：</strong><code>{info.method}</code> · 挑战码 <code>{info.challenge_token}</code></div>
                <div>
                  <strong>您的官方邮箱：</strong><code>{info.official_email_masked}</code>
                  {info.official_email_source && <>（查证来源：{info.official_email_source}）</>}
                </div>
              </div>

              {info.can_respond ? (
                <>
                  <div className="field" style={{ marginBottom: 0 }}>
                    <label>补充说明（可选，例如注明团队成员身份或举报原因）</label>
                    <textarea
                      className="textarea"
                      rows={3}
                      value={note}
                      onChange={(e) => setNote(e.target.value)}
                      placeholder="例如：确系本人小号申请 / 非本人授权，请拦截"
                    />
                  </div>
                  <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
                    <button
                      type="button"
                      className="button button-success"
                      disabled={busy}
                      onClick={() => submitDecision("confirm")}
                    >
                      {busy ? "提交中..." : "确认是我本人 / 团队授权的认领"}
                    </button>
                    <button
                      type="button"
                      className="button button-danger"
                      disabled={busy}
                      onClick={() => submitDecision("deny")}
                    >
                      {busy ? "提交中..." : "非本人操作，立即拒绝并拦截"}
                    </button>
                  </div>
                </>
              ) : (
                <div
                  className={
                    info.official_confirm_status === "confirmed"
                      ? "alert alert-success"
                      : info.official_confirm_status === "denied" || info.official_confirm_status === "expired"
                        ? "alert alert-error"
                        : "alert"
                  }
                  style={{ marginBottom: 0 }}
                >
                  {info.official_confirm_status === "confirmed"
                    ? "您已完成确认（官方邮箱已核验通过）。"
                    : info.official_confirm_status === "denied"
                    ? "您已否认此次认领，系统已自动拦截并驳回该申请。"
                    : info.official_confirm_status === "expired"
                    ? "该确认链接已超过 72 小时有效期，请联系 Qmart 管理员重新发送。"
                    : "该认领申请已结束，无需再进行操作。"}
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </main>
  );
}

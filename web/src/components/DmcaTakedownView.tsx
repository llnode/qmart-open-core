"use client";

/**
 * Qmart Open Core — Public DMCA / EU DSA / Security Notice-and-Action Form (`/dmca`).
 *
 * Compliance & UX Notes:
 * - Scoped exclusively to Qmart Open Core catalog listings under U.S. DMCA (17 U.S.C. § 512),
 *   EU Digital Services Act (DSA), and PRC Civil Code Art. 1195.
 * - Enforces mandatory statutory attestations (copyrighted work identification, good-faith,
 *   accuracy under penalty of perjury, and electronic signature) for `dmca` and `trademark` notices.
 * - Supports anonymous reference-ID ticket tracking (`GET /api/v1/takedowns/{ref}`) with masked reporter email.
 */

import React, { useState } from "react";
import Link from "next/link";
import StoreShell from "@/components/StoreShell";
import { AxIcon } from "@/components/UiControls";
import { apiFetch, TakedownPublicOut, TakedownReportType } from "@/lib/api";
import { useI18n } from "@/lib/i18n";

export default function DmcaTakedownView() {
  const { locale, t } = useI18n();
  const isZh = locale.startsWith("zh");

  const [reportType, setReportType] = useState<TakedownReportType>("dmca");
  const [appSlug, setAppSlug] = useState("");
  const [reporterName, setReporterName] = useState("");
  const [reporterEmail, setReporterEmail] = useState("");
  const [reporterOrg, setReporterOrg] = useState("");
  const [copyrightedWork, setCopyrightedWork] = useState("");
  const [infringingUrl, setInfringingUrl] = useState("");
  const [description, setDescription] = useState("");
  const [goodFaith, setGoodFaith] = useState(false);
  const [accuracy, setAccuracy] = useState(false);
  const [signature, setSignature] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [submittedReceipt, setSubmittedReceipt] = useState<TakedownPublicOut | null>(null);

  const [lookupId, setLookupId] = useState("");
  const [lookupBusy, setLookupBusy] = useState(false);
  const [lookupError, setLookupError] = useState<string | null>(null);
  const [lookupResult, setLookupResult] = useState<TakedownPublicOut | null>(null);

  const requiresLegalAttestation = reportType === "dmca" || reportType === "trademark";

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setSubmittedReceipt(null);
    if (requiresLegalAttestation && !copyrightedWork.trim()) {
      setErrorMsg(
        isZh
          ? "DMCA / 商标侵权通知必须填写权利作品、商标注册号或原始出处说明"
          : "DMCA and trademark notices must identify the copyrighted work or trademark."
      );
      return;
    }
    if (requiresLegalAttestation && (!goodFaith || !accuracy)) {
      setErrorMsg(
        isZh
          ? "DMCA / 商标侵权通知必须勾选善意声明与准确性声明"
          : "DMCA and trademark notices require both the good-faith and accuracy statements."
      );
      return;
    }
    if (requiresLegalAttestation && !signature.trim()) {
      setErrorMsg(
        isZh
          ? "DMCA / 商标侵权通知必须提供权利人或其授权代理人的电子签名"
          : "DMCA and trademark notices require an electronic signature."
      );
      return;
    }
    setSubmitting(true);
    try {
      const res = await apiFetch<TakedownPublicOut>("/api/v1/takedowns", {
        method: "POST",
        body: JSON.stringify({
          app_slug: appSlug.trim(),
          report_type: reportType,
          reporter_name: reporterName.trim(),
          reporter_email: reporterEmail.trim(),
          reporter_org: reporterOrg.trim(),
          copyrighted_work: copyrightedWork.trim(),
          infringing_url: infringingUrl.trim(),
          description: description.trim(),
          statement_good_faith: goodFaith,
          statement_accuracy: accuracy,
          signature: signature.trim(),
        }),
      });
      setSubmittedReceipt(res);
      setLookupId(res.reference_id);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : isZh ? "提交失败，请检查表单内容" : "Submission failed");
    } finally {
      setSubmitting(false);
    }
  };

  const handleLookup = async (e: React.FormEvent) => {
    e.preventDefault();
    const ref = lookupId.trim().toUpperCase();
    if (!ref) return;
    setLookupBusy(true);
    setLookupError(null);
    setLookupResult(null);
    try {
      const res = await apiFetch<TakedownPublicOut>(`/api/v1/takedowns/${encodeURIComponent(ref)}`);
      setLookupResult(res);
    } catch (err) {
      setLookupError(err instanceof Error ? err.message : isZh ? "未查询到该通知编号" : "Notice reference not found");
    } finally {
      setLookupBusy(false);
    }
  };

  return (
    <StoreShell activeNav="dmca">
      <div className="privacy-page">
        <section className="panel privacy-hero">
          <div className="panel-body privacy-hero-body">
            <div className="privacy-hero-top">
              <Link href="/" className="icon-button" style={{ height: 32 }}>
                <AxIcon name="arrowLeft" size={14} />
                <span>{t("backToStore")}</span>
              </Link>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                <Link href="/open-core/terms" className="button" style={{ height: 30, fontSize: 12 }}>
                  {isZh ? "Open Core 使用条款" : "Open Core Terms"}
                </Link>
                <Link href="/open-core/privacy" className="button" style={{ height: 30, fontSize: 12 }}>
                  {isZh ? "Open Core 隐私政策" : "Open Core Privacy"}
                </Link>
              </div>
            </div>

            <div className="privacy-hero-identity">
              <div className="squircle privacy-hero-logo has-img">
                <img src="/qmart-logo.png" alt="Qmart Open Core" />
              </div>
              <div style={{ minWidth: 0, flex: 1 }}>
                <div className="privacy-badge-row">
                  <span className="privacy-pill privacy-pill-blue">
                    <AxIcon name="shield" size={13} />
                    {isZh ? "DMCA / EU DSA / 侵权与安全下架通道" : "DMCA / EU DSA / Security Notice-and-Action"}
                  </span>
                </div>
                <h1 className="privacy-title">
                  {isZh ? "知识产权与合规下架通知" : "DMCA & Legal Takedown Notice"}
                </h1>
                <p className="privacy-lead">
                  {isZh
                    ? "适用于 Qmart Open Core 全部目录条目。依据美国 DMCA（17 U.S.C. § 512）、欧盟《数字服务法》（DSA）及《中华人民共和国民法典》第 1195 条提供规范化侵权、恶意软件及违规内容投诉与快速下架通道。亦可直接发送书面通知至 legal@qabc.net。"
                    : "Applies to all Qmart Open Core catalog listings. Provides a formal Notice-and-Action mechanism under the U.S. DMCA (17 U.S.C. § 512), EU Digital Services Act (DSA), and applicable intellectual property laws. Written notices may also be sent to legal@qabc.net."}
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* Status Lookup Card */}
        <section className="panel">
          <div className="panel-header">
            <div>
              <h2>{isZh ? "查询已有通知处理进度" : "Track an Existing Notice"}</h2>
              <p>{isZh ? "输入提交后返回的工单编号（例如 TD-A1B2C3D4）实时查询审核状态" : "Enter your reference ID (e.g. TD-A1B2C3D4) to check review status"}</p>
            </div>
          </div>
          <div className="panel-body">
            <form onSubmit={handleLookup} style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
              <input
                className="input"
                style={{ flex: 1, minWidth: 220 }}
                value={lookupId}
                onChange={(e) => setLookupId(e.target.value)}
                placeholder="TD-XXXXXXXX"
              />
              <button type="submit" className="button" disabled={lookupBusy}>
                {lookupBusy ? (isZh ? "查询中..." : "Checking...") : isZh ? "查询状态" : "Check Status"}
              </button>
            </form>
            {lookupError && <div className="alert alert-error" style={{ marginTop: 12 }}>{lookupError}</div>}
            {lookupResult && (
              <div
                style={{
                  marginTop: 12,
                  padding: 12,
                  borderRadius: 10,
                  background: "var(--surface-2)",
                  border: "1px solid var(--border)",
                  fontSize: 13,
                  lineHeight: 1.7,
                }}
              >
                <div><strong>{lookupResult.reference_id}</strong> · {lookupResult.report_type.toUpperCase()} · <code>{lookupResult.status}</code></div>
                {lookupResult.app_slug && <div>{isZh ? "涉及应用：" : "Target App: "}<code>{lookupResult.app_slug}</code></div>}
                <div>{isZh ? "联系邮箱：" : "Reporter: "}{lookupResult.reporter_email_masked}</div>
                {lookupResult.resolution_note && (
                  <div>{isZh ? "处理说明：" : "Resolution Note: "}{lookupResult.resolution_note}</div>
                )}
              </div>
            )}
          </div>
        </section>

        {/* Submission Form */}
        <section className="panel">
          <div className="panel-header">
            <div>
              <h2>{isZh ? "提交正式下架通知" : "Submit a Takedown Notice"}</h2>
              <p>{isZh ? "请如实填写权利证明或违规详情；虚假陈述可能承担法定法律责任（包括 DMCA § 512(f)）" : "Provide accurate details; material misrepresentations may carry statutory liability (including under 17 U.S.C. § 512(f))."}</p>
            </div>
          </div>
          <div className="panel-body">
            {submittedReceipt && (
              <div
                style={{
                  marginBottom: 16,
                  padding: 14,
                  borderRadius: 10,
                  border: "1px solid rgba(5, 150, 105, 0.35)",
                  background: "rgba(5, 150, 105, 0.08)",
                  fontSize: 13,
                  lineHeight: 1.7,
                }}
              >
                <strong>{isZh ? "已受理您的下架通知" : "Notice Received"}</strong>
                <div>
                  {isZh ? "工单编号：" : "Reference ID: "}
                  <code style={{ fontWeight: 700 }}>{submittedReceipt.reference_id}</code>
                </div>
                <div>
                  {isZh
                    ? "请妥善保存该编号以便随时查询处理进度，审核团队将尽快核查并处理。"
                    : "Save this reference ID to track processing status. Our compliance team will review promptly."}
                </div>
              </div>
            )}

            {errorMsg && <div className="alert alert-error" style={{ marginBottom: 14 }}>{errorMsg}</div>}

            <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: 14 }}>
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 12 }}>
                <div className="field" style={{ marginBottom: 0 }}>
                  <label>{isZh ? "通知类型 *" : "Notice Type *"}</label>
                  <select
                    className="input"
                    value={reportType}
                    onChange={(e) => setReportType(e.target.value as typeof reportType)}
                  >
                    <option value="dmca">{isZh ? "DMCA / 著作权侵权" : "DMCA / Copyright Infringement"}</option>
                    <option value="trademark">{isZh ? "商标侵权 / 品牌冒充" : "Trademark / Impersonation"}</option>
                    <option value="malware">{isZh ? "恶意软件 / 安全威胁" : "Malware / Security Threat"}</option>
                    <option value="illegal_content">{isZh ? "EU DSA / 违法违规内容" : "EU DSA / Illegal Content"}</option>
                    <option value="privacy">{isZh ? "隐私侵权 / 个人信息删除" : "Privacy Violation / Data Erasure"}</option>
                  </select>
                </div>
                <div className="field" style={{ marginBottom: 0 }}>
                  <label>{isZh ? "涉及应用 Slug（可选）" : "Target App Slug (optional)"}</label>
                  <input
                    className="input"
                    maxLength={128}
                    value={appSlug}
                    onChange={(e) => setAppSlug(e.target.value)}
                    placeholder="e.g. qtube"
                  />
                </div>
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 12 }}>
                <div className="field" style={{ marginBottom: 0 }}>
                  <label>{isZh ? "权利人或代理人姓名 *" : "Full Legal Name *"}</label>
                  <input className="input" required minLength={2} maxLength={120} value={reporterName} onChange={(e) => setReporterName(e.target.value)} />
                </div>
                <div className="field" style={{ marginBottom: 0 }}>
                  <label>{isZh ? "联系邮箱 *" : "Contact Email *"}</label>
                  <input className="input" type="email" required minLength={5} maxLength={255} value={reporterEmail} onChange={(e) => setReporterEmail(e.target.value)} />
                </div>
                <div className="field" style={{ marginBottom: 0 }}>
                  <label>{isZh ? "所属公司 / 机构（可选）" : "Organization (optional)"}</label>
                  <input className="input" maxLength={160} value={reporterOrg} onChange={(e) => setReporterOrg(e.target.value)} />
                </div>
              </div>

              <div className="field" style={{ marginBottom: 0 }}>
                <label>{isZh ? "涉嫌侵权或违规页面的完整 URL" : "Infringing or Reported URL(s)"}</label>
                <input
                  className="input"
                  maxLength={600}
                  value={infringingUrl}
                  onChange={(e) => setInfringingUrl(e.target.value)}
                  placeholder="https://mart.qabc.net/apps/..."
                />
              </div>

              <div className="field" style={{ marginBottom: 0 }}>
                <label>
                  {isZh
                    ? `权利作品 / 商标注册号或原始出处说明${requiresLegalAttestation ? " *" : "（可选）"}`
                    : `Identification of Copyrighted Work / Trademark${requiresLegalAttestation ? " *" : " (optional)"}`}
                </label>
                <textarea
                  className="textarea"
                  rows={2}
                  required={requiresLegalAttestation}
                  maxLength={4000}
                  value={copyrightedWork}
                  onChange={(e) => setCopyrightedWork(e.target.value)}
                />
              </div>

              <div className="field" style={{ marginBottom: 0 }}>
                <label>{isZh ? "详细事实与法律理由说明 *" : "Detailed Explanation & Evidence *"}</label>
                <textarea
                  className="textarea"
                  rows={4}
                  required
                  minLength={10}
                  maxLength={6000}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                />
              </div>

              <label style={{ display: "flex", alignItems: "flex-start", gap: 8, fontSize: 13, cursor: "pointer" }}>
                <input
                  type="checkbox"
                  checked={goodFaith}
                  required={requiresLegalAttestation}
                  onChange={(e) => setGoodFaith(e.target.checked)}
                  style={{ width: 16, height: 16, marginTop: 2, appearance: "auto" }}
                />
                <span>
                  {isZh
                    ? "善意声明：本人有充分理由相信，上述被投诉材料的使用未获得权利人、其代理人或法律的授权。"
                    : "Good-Faith Statement: I have a good-faith belief that use of the disputed material is not authorized by the rightsholder, its agent, or the law."}
                </span>
              </label>

              <label style={{ display: "flex", alignItems: "flex-start", gap: 8, fontSize: 13, cursor: "pointer" }}>
                <input
                  type="checkbox"
                  checked={accuracy}
                  required={requiresLegalAttestation}
                  onChange={(e) => setAccuracy(e.target.checked)}
                  style={{ width: 16, height: 16, marginTop: 2, appearance: "auto" }}
                />
                <span>
                  {isZh
                    ? "准确性声明（伪证处罚条款）：本人声明本通知中的信息准确无误，且本人系权利人或已获正式授权代表权利人行事，并愿对虚假陈述承担法律责任。"
                    : "Accuracy Statement (Under Penalty of Perjury): I state that the information in this notice is accurate and that I am the rightsholder or authorized to act on the rightsholder's behalf."}
                </span>
              </label>

              <div className="field" style={{ marginBottom: 0 }}>
                <label>
                  {isZh
                    ? `电子签名（请输入您的法定全名${requiresLegalAttestation ? " *" : ""}）`
                    : `Electronic Signature (Type your full legal name${requiresLegalAttestation ? " *" : ""})`}
                </label>
                <input
                  className="input"
                  maxLength={160}
                  required={requiresLegalAttestation}
                  value={signature}
                  onChange={(e) => setSignature(e.target.value)}
                  placeholder={reporterName || (isZh ? "张三 / Jane Doe" : "Jane Doe")}
                />
              </div>

              <div>
                <button type="submit" className="button button-primary" disabled={submitting}>
                  {submitting ? (isZh ? "提交中..." : "Submitting...") : isZh ? "提交正式下架通知" : "Submit Notice"}
                </button>
              </div>
            </form>
          </div>
        </section>
      </div>
    </StoreShell>
  );
}

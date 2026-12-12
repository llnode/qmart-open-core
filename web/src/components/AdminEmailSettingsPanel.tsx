"use client";

/**
 * Qmart Open Core — Super-Admin Cloudflare Email Settings & Template Preview Panel.
 *
 * Architecture & Self-Hosting Invariants:
 * - Strictly backed by `require_admin` endpoints (`/api/v1/admin/email-settings*`).
 * - Uses generic RFC-2606 placeholder defaults (`example.com`, `noreply@example.com`) so
 *   self-hosted deployments never accidentally inherit reference-instance sender addresses.
 * - Renders live HTML email previews inside a zero-privilege `sandbox=""` iframe and exposes
 *   explicit opt-in test delivery plus recent delivery audit logs.
 */

import React, { useEffect, useState } from "react";
import {
  AdminEmailPreview,
  AdminEmailSettings,
  AdminEmailTestResult,
  AdminEmailVerifyResult,
  apiFetch,
} from "@/lib/api";
import { useConsoleI18n } from "@/lib/consoleI18n";
import { AxIcon, AxSwitch } from "./UiControls";

export default function AdminEmailSettingsPanel({ token }: { token: string }) {
  const { ct, formatDateTime, formatNumber } = useConsoleI18n();

  const [settings, setSettings] = useState<AdminEmailSettings | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [verifying, setVerifying] = useState(false);
  const [msg, setMsg] = useState<{ type: "error" | "success"; text: string } | null>(null);

  // Editable form state
  const [accountId, setAccountId] = useState("");
  const [newApiToken, setNewApiToken] = useState("");
  const [sendingDomain, setSendingDomain] = useState("example.com");
  const [fromEmail, setFromEmail] = useState("noreply@example.com");
  const [fromName, setFromName] = useState("Qmart");
  const [replyToEmail, setReplyToEmail] = useState("noreply@example.com");
  const [defaultLocale, setDefaultLocale] = useState("auto");
  const [autoSendOnPublish, setAutoSendOnPublish] = useState(false);
  const [autoSendOnClaim, setAutoSendOnClaim] = useState(false);

  // Live multilingual preview state
  const [previewTemplateKey, setPreviewTemplateKey] = useState<"app_published" | "app_claimed">("app_published");
  const [previewLocale, setPreviewLocale] = useState("zh-Hans");
  const [previewFeatured, setPreviewFeatured] = useState(false);
  const [previewMode, setPreviewMode] = useState<"html" | "text">("html");
  const [preview, setPreview] = useState<AdminEmailPreview | null>(null);
  const [previewBusy, setPreviewBusy] = useState(false);

  // Explicit admin test send state
  const [testToEmail, setTestToEmail] = useState("");
  const [testBusy, setTestBusy] = useState(false);

  const applySettings = (res: AdminEmailSettings) => {
    setSettings(res);
    setAccountId(res.cloudflare_account_id || "");
    setSendingDomain(res.sending_domain || "example.com");
    setFromEmail(res.from_email || "noreply@example.com");
    setFromName(res.from_name || "Qmart");
    setReplyToEmail(res.reply_to_email || "noreply@example.com");
    setDefaultLocale(res.default_locale || "auto");
    setAutoSendOnPublish(Boolean(res.auto_send_on_publish));
    setAutoSendOnClaim(Boolean(res.auto_send_on_claim));
  };

  const loadSettings = async (isCancelled?: () => boolean): Promise<AdminEmailSettings | null> => {
    setLoading(true);
    try {
      const res = await apiFetch<AdminEmailSettings>("/api/v1/admin/email-settings", {}, token);
      if (isCancelled?.()) return null;
      applySettings(res);
      return res;
    } catch (err) {
      if (!isCancelled?.()) {
        setMsg({ type: "error", text: err instanceof Error ? err.message : ct("加载邮件配置失败") });
      }
      return null;
    } finally {
      if (!isCancelled?.()) setLoading(false);
    }
  };

  const loadPreview = async (
    loc = previewLocale,
    featured = previewFeatured,
    tplKey: "app_published" | "app_claimed" = previewTemplateKey,
    isCancelled?: () => boolean
  ) => {
    setPreviewBusy(true);
    try {
      const res = await apiFetch<AdminEmailPreview>(
        "/api/v1/admin/email-settings/preview",
        {
          method: "POST",
          body: JSON.stringify({
            template_key: tplKey,
            locale: loc,
            is_featured: featured,
          }),
        },
        token
      );
      if (isCancelled?.()) return;
      setPreview(res);
    } catch {
      // Ignore transient preview errors
    } finally {
      if (!isCancelled?.()) setPreviewBusy(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    loadSettings(() => cancelled);
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  useEffect(() => {
    let cancelled = false;
    loadPreview(previewLocale, previewFeatured, previewTemplateKey, () => cancelled);
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, previewLocale, previewFeatured, previewTemplateKey]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    setBusy(true);
    try {
      const body: Record<string, unknown> = {
        cloudflare_account_id: accountId.trim(),
        sending_domain: sendingDomain.trim(),
        from_email: fromEmail.trim(),
        from_name: fromName.trim(),
        reply_to_email: replyToEmail.trim(),
        default_locale: defaultLocale,
        auto_send_on_publish: autoSendOnPublish,
        auto_send_on_claim: autoSendOnClaim,
      };
      if (newApiToken.trim()) {
        body.cloudflare_api_token = newApiToken.trim();
      }
      const updated = await apiFetch<AdminEmailSettings>(
        "/api/v1/admin/email-settings",
        { method: "PATCH", body: JSON.stringify(body) },
        token
      );
      applySettings(updated);
      setNewApiToken("");
      setMsg({ type: "success", text: ct("Cloudflare 邮件配置已保存并立即生效。") });
      loadPreview(previewLocale, previewFeatured, previewTemplateKey);
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("保存邮件配置失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleVerifyToken = async () => {
    setMsg(null);
    setVerifying(true);
    try {
      const res = await apiFetch<AdminEmailVerifyResult>(
        "/api/v1/admin/email-settings/verify",
        { method: "POST" },
        token
      );
      const refreshed = await loadSettings();
      // Preserve discovered_account_id if server config has not persisted it yet
      if (res.discovered_account_id && !refreshed?.cloudflare_account_id) {
        setAccountId(res.discovered_account_id);
      }
      setMsg({
        type: res.valid ? "success" : "error",
        text: res.detail || (res.valid ? ct("Cloudflare API Token 验证通过") : ct("Cloudflare API Token 验证失败")),
      });
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("验证失败") });
    } finally {
      setVerifying(false);
    }
  };

  const handleSendTest = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!testToEmail.trim()) return;
    setMsg(null);
    setTestBusy(true);
    try {
      const res = await apiFetch<AdminEmailTestResult>(
        "/api/v1/admin/email-settings/test",
        {
          method: "POST",
          body: JSON.stringify({
            to_email: testToEmail.trim(),
            template_key: previewTemplateKey,
            locale: previewLocale,
            is_featured: previewFeatured,
          }),
        },
        token
      );
      setMsg({
        type: res.ok ? "success" : "error",
        text: res.ok
          ? ct("测试邮件已发送至 {email}（语言：{locale}）。", { email: testToEmail.trim(), locale: res.locale })
          : res.detail || ct("发送测试邮件失败"),
      });
      await loadSettings();
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("发送测试邮件失败") });
    } finally {
      setTestBusy(false);
    }
  };

  const logStatusBadge = (st: string) => {
    if (st === "sent") return <span className="ax-badge ax-badge-success"><i />{ct("已发送")}</span>;
    if (st === "failed") return <span className="ax-badge ax-badge-danger"><i />{ct("发送失败")}</span>;
    return <span className="ax-badge ax-badge-warning"><i />{ct("已跳过")}</span>;
  };

  const logTemplateBadge = (tpl: string) => {
    if (tpl === "app_claimed") return <span className="ax-badge ax-badge-success">{ct("认领接管")}</span>;
    if (tpl === "app_published") return <span className="ax-badge ax-badge-info">{ct("应用上架")}</span>;
    if (tpl === "test_claim") return <span className="ax-badge">{ct("测试邮件")} · {ct("认领接管")}</span>;
    return <span className="ax-badge">{ct("测试邮件")}</span>;
  };

  if (loading && !settings) {
    return (
      <div className="panel" style={{ padding: 36, textAlign: "center", color: "var(--muted)" }}>
        {ct("加载中...")}
      </div>
    );
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      {msg && <div className={`alert alert-${msg.type}`} style={{ marginBottom: 0 }}>{msg.text}</div>}

      {/* 1. Cloudflare Email Sending Settings */}
      <form className="panel" onSubmit={handleSave}>
        <div className="panel-header" style={{ flexWrap: "wrap", gap: 10 }}>
          <div>
            <h2>{ct("Cloudflare 邮件发送配置")}</h2>
            <p>{ct("集成 Cloudflare Email Sending REST API，在开发者应用上架或认领接管成功后自动发送多语言通知邮件")}</p>
          </div>
          <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
            <span className={`ax-badge ${settings?.api_token_configured ? "ax-badge-success" : "ax-badge-warning"}`}>
              <i />
              {settings?.api_token_configured
                ? ct("令牌已配置 · {preview}", { preview: settings.api_token_preview })
                : ct("未配置 API Token")}
            </span>
            <button
              type="button"
              className="button"
              disabled={verifying || !settings?.api_token_configured}
              onClick={handleVerifyToken}
            >
              <AxIcon name="check" size={14} />
              {verifying ? ct("验证中...") : ct("验证 API Token")}
            </button>
          </div>
        </div>

        <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: 12 }}>
            <div className="field" style={{ marginBottom: 0 }}>
              <label>{ct("Cloudflare API Token")}</label>
              <input
                className="input"
                type="password"
                autoComplete="new-password"
                value={newApiToken}
                onChange={(e) => setNewApiToken(e.target.value)}
                placeholder={
                  settings?.api_token_configured
                    ? ct("已配置（{preview}），留空则保持当前令牌不变", { preview: settings.api_token_preview })
                    : ct("粘贴具有 Email Sending: Edit 权限的 API 令牌")
                }
              />
            </div>

            <div className="field" style={{ marginBottom: 0 }}>
              <label>{ct("Cloudflare Account ID（发信接口必填）")}</label>
              <input
                className="input"
                value={accountId}
                onChange={(e) => setAccountId(e.target.value)}
                placeholder={ct("32 位 Account ID（来自 Cloudflare 控制台 URL）")}
              />
            </div>

            <div className="field" style={{ marginBottom: 0 }}>
              <label>{ct("发件域名")}</label>
              <input
                className="input"
                required
                value={sendingDomain}
                onChange={(e) => setSendingDomain(e.target.value)}
                placeholder="example.com"
              />
            </div>

            <div className="field" style={{ marginBottom: 0 }}>
              <label>{ct("发件邮箱")}</label>
              <input
                className="input"
                type="email"
                required
                value={fromEmail}
                onChange={(e) => setFromEmail(e.target.value)}
                placeholder="noreply@example.com"
              />
            </div>

            <div className="field" style={{ marginBottom: 0 }}>
              <label>{ct("发件人名称")}</label>
              <input
                className="input"
                required
                value={fromName}
                onChange={(e) => setFromName(e.target.value)}
                placeholder="Qmart"
              />
            </div>

            <div className="field" style={{ marginBottom: 0 }}>
              <label>{ct("回复邮箱 (Reply-To)")}</label>
              <input
                className="input"
                type="email"
                value={replyToEmail}
                onChange={(e) => setReplyToEmail(e.target.value)}
                placeholder="noreply@example.com"
              />
            </div>

            <div className="field" style={{ marginBottom: 0 }}>
              <label>{ct("模板语言策略")}</label>
              <select
                className="input"
                value={defaultLocale}
                onChange={(e) => setDefaultLocale(e.target.value)}
              >
                <option value="auto">{ct("自动识别（按开发者偏好 / 应用文案语言匹配 24 语种）")}</option>
                {(settings?.supported_locales || []).map((opt) => (
                  <option key={opt.locale} value={opt.locale}>
                    {opt.name} ({opt.locale})
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div
            style={{
              padding: "14px 16px",
              borderRadius: 10,
              background: "var(--surface-2)",
              border: "1px solid var(--border)",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 16,
              flexWrap: "wrap",
            }}
          >
            <div style={{ display: "flex", flexDirection: "column", gap: 12, flex: "1 1 360px" }}>
              <AxSwitch
                checked={autoSendOnPublish}
                onChange={setAutoSendOnPublish}
                label={ct("应用审核通过上架时自动发送感谢 / 祝贺邮件")}
                description={ct("仅向开发者自主提交或已认领的真实邮箱发送，同一应用首次上架仅发一次，且不会阻塞发布流程")}
              />
              <div style={{ height: 1, background: "var(--border)", opacity: 0.7 }} />
              <AxSwitch
                checked={autoSendOnClaim}
                onChange={setAutoSendOnClaim}
                label={ct("开发者认领 / 接管应用成功后自动发送移交确认邮件")}
                description={ct("认领审核通过并转移应用所有权时自动通知接管开发者，同一开发者对同一应用仅发一次，且不会阻塞审批流程")}
              />
            </div>
            <button type="submit" className="button button-primary" disabled={busy}>
              {busy ? ct("保存中...") : ct("保存邮件配置")}
            </button>
          </div>
        </div>
      </form>

      {/* 2. Live 24-Language Notification Email Template Preview */}
      <div className="panel">
        <div className="panel-header" style={{ flexWrap: "wrap", gap: 10 }}>
          <div>
            <h2>{ct("24 种语言通知邮件模板预览")}</h2>
            <p>{ct("切换邮件模板、任意语种或精选状态，实时预览开发者实际收到的 HTML 与纯文本邮件效果")}</p>
          </div>
          <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
            <div className="segmented">
              <button
                type="button"
                className={previewTemplateKey === "app_published" ? "active" : ""}
                onClick={() => setPreviewTemplateKey("app_published")}
              >
                {ct("应用上架祝贺")}
              </button>
              <button
                type="button"
                className={previewTemplateKey === "app_claimed" ? "active" : ""}
                onClick={() => setPreviewTemplateKey("app_claimed")}
              >
                {ct("认领 / 接管成功")}
              </button>
            </div>
            <select
              className="input"
              style={{ width: "auto", minWidth: 190 }}
              value={previewLocale}
              onChange={(e) => setPreviewLocale(e.target.value)}
            >
              {(settings?.supported_locales || []).map((opt) => (
                <option key={opt.locale} value={opt.locale}>
                  {opt.name} ({opt.locale})
                </option>
              ))}
            </select>
            {previewTemplateKey === "app_published" && (
              <button
                type="button"
                className={`button ${previewFeatured ? "button-primary" : ""}`}
                onClick={() => setPreviewFeatured((v) => !v)}
              >
                <AxIcon name="star" size={14} />
                {previewFeatured ? ct("精选上架版") : ct("标准上架版")}
              </button>
            )}
            <div className="segmented">
              <button
                type="button"
                className={previewMode === "html" ? "active" : ""}
                onClick={() => setPreviewMode("html")}
              >
                HTML
              </button>
              <button
                type="button"
                className={previewMode === "text" ? "active" : ""}
                onClick={() => setPreviewMode("text")}
              >
                {ct("纯文本")}
              </button>
            </div>
          </div>
        </div>

        <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          {preview ? (
            <>
              <div
                style={{
                  padding: "10px 14px",
                  borderRadius: 8,
                  background: "var(--surface-2)",
                  border: "1px solid var(--border)",
                  display: "flex",
                  flexDirection: "column",
                  gap: 4,
                  fontSize: 13,
                }}
              >
                <div>
                  <strong style={{ color: "var(--muted)", marginInlineEnd: 8 }}>{ct("邮件主题：")}</strong>
                  <strong>{preview.subject}</strong>
                </div>
                <div style={{ fontSize: 12, color: "var(--muted)" }}>
                  <span style={{ marginInlineEnd: 8 }}>{ct("摘要预览：")}</span>
                  {preview.preheader}
                </div>
              </div>

              {previewMode === "html" ? (
                <iframe
                  title="Email template preview"
                  srcDoc={preview.html}
                  sandbox=""
                  style={{
                    width: "100%",
                    height: 820,
                    border: "1px solid var(--border)",
                    borderRadius: 12,
                    background: "#EEF1F6",
                    opacity: previewBusy ? 0.65 : 1,
                  }}
                />
              ) : (
                <pre
                  style={{
                    margin: 0,
                    padding: 16,
                    borderRadius: 10,
                    background: "var(--surface-2)",
                    border: "1px solid var(--border)",
                    whiteSpace: "pre-wrap",
                    fontSize: 12.5,
                    lineHeight: 1.65,
                    maxHeight: 540,
                    overflowY: "auto",
                  }}
                >
                  {preview.text}
                </pre>
              )}
            </>
          ) : (
            <div style={{ padding: 24, textAlign: "center", color: "var(--muted)" }}>{ct("加载中...")}</div>
          )}
        </div>
      </div>

      {/* 3. Explicit Manual Test Send */}
      <form className="panel" onSubmit={handleSendTest}>
        <div className="panel-header">
          <div>
            <h2>{ct("手动发送测试邮件")}</h2>
            <p>{ct("仅在您填写收件人并点击按钮时才会调用 Cloudflare 发送一封带 [Test] 前缀的当前预览模板与语种测试邮件")}</p>
          </div>
        </div>
        <div className="panel-body" style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
          <input
            className="input"
            type="email"
            required
            style={{ flex: 1, minWidth: 260 }}
            value={testToEmail}
            onChange={(e) => setTestToEmail(e.target.value)}
            placeholder={ct("输入测试收件邮箱（例如 your@email.com）")}
          />
          <button
            type="submit"
            className="button button-primary"
            disabled={testBusy || !settings?.api_token_configured || !accountId.trim()}
          >
            {testBusy ? ct("发送中...") : ct("发送测试邮件 ({locale})", { locale: previewLocale })}
          </button>
        </div>
      </form>

      {/* 4. Delivery Logs */}
      <div className="panel">
        <div className="panel-header">
          <div>
            <h2>
              {ct("最近邮件投递记录 ({count})", {
                count: formatNumber(settings?.recent_logs?.length ?? 0),
              })}
            </h2>
            <p>{ct("记录每次应用上架、认领接管与测试邮件的发送状态、语言及 Cloudflare 返回结果")}</p>
          </div>
          <button type="button" className="button" onClick={() => loadSettings()}>
            <AxIcon name="refresh" size={14} />
            {ct("刷新列表")}
          </button>
        </div>
        <div className="table-wrap">
          <table className="ax-table">
            <thead>
              <tr>
                <th>{ct("状态")}</th>
                <th>{ct("模板")}</th>
                <th>{ct("收件人")}</th>
                <th>{ct("应用")}</th>
                <th>{ct("语言")}</th>
                <th>{ct("邮件主题")}</th>
                <th>{ct("时间")}</th>
              </tr>
            </thead>
            <tbody>
              {!settings?.recent_logs?.length ? (
                <tr>
                  <td colSpan={7} style={{ textAlign: "center", padding: 30, color: "var(--muted)" }}>
                    {ct("暂无邮件发送记录")}
                  </td>
                </tr>
              ) : (
                settings.recent_logs.map((log) => (
                  <tr key={log.id}>
                    <td>
                      <div style={{ display: "flex", flexDirection: "column", gap: 4, alignItems: "flex-start" }}>
                        {logStatusBadge(log.status)}
                        {log.error_detail && (
                          <span style={{ fontSize: 11, color: "var(--muted)", maxWidth: 220, whiteSpace: "normal" }}>
                            {log.error_detail}
                          </span>
                        )}
                      </div>
                    </td>
                    <td>{logTemplateBadge(log.template_key)}</td>
                    <td style={{ fontFamily: "monospace", fontSize: 12 }}>{log.recipient_email}</td>
                    <td>{log.app_name || "-"}</td>
                    <td><span className="ax-badge">{log.locale}</span></td>
                    <td style={{ maxWidth: 320, whiteSpace: "normal", fontSize: 12.5 }}>{log.subject}</td>
                    <td style={{ fontSize: 12, color: "var(--muted)", whiteSpace: "nowrap" }}>
                      {formatDateTime(log.created_at)}
                    </td>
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

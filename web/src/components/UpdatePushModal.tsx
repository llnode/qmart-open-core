"use client";

/**
 * Qmart Open Core — Opt-In App Update Push Settings Modal.
 *
 * Privacy & Architecture Notes:
 * - Supports linking either MeoW (6-digit nickname challenge verification) or standard
 *   RFC 8291 VAPID browser WebPush without ever scanning locally installed packages.
 * - Lazily queries `/api/v1/push/status` only when a `qmart_webpush_client_id` already exists;
 *   unsubscribing clears both server subscription and local `qmart_watched_app_slugs` cache.
 * - Reports server-authoritative `configured` / `enabled` / `meow_verified` state back to
 *   `StoreShell` so the topbar push badge never drifts out of sync with this modal.
 */

import React, { useEffect, useState } from "react";
import { AxIcon } from "./UiControls";
import { useI18n } from "@/lib/i18n";
import {
  confirmMeowChallenge,
  fetchPushStatus,
  isWebPushSupported,
  PushStatusData,
  requestMeowChallenge,
  sendTestPush,
  setMeowEnabled,
  subscribeWebPush,
  unsubscribeWebPush,
} from "@/lib/webpush";

interface UpdatePushModalProps {
  open: boolean;
  onClose: () => void;
  onStatusChange?: (status: PushStatusData) => void;
}

export default function UpdatePushModal({
  open,
  onClose,
  onStatusChange,
}: UpdatePushModalProps) {
  const { locale } = useI18n();
  const isZh = locale.startsWith("zh");

  const [tab, setTab] = useState<"meow" | "webpush">("meow");
  const [status, setStatus] = useState<PushStatusData | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  const [nickname, setNickname] = useState("");
  const [code, setCode] = useState("");
  const [challengeSentTo, setChallengeSentTo] = useState("");
  const [feedback, setFeedback] = useState<{ kind: "ok" | "err"; text: string } | null>(null);

  useEffect(() => {
    if (!open) return;
    let active = true;
    setLoading(true);
    setFeedback(null);
    fetchPushStatus(false)
      .then((st) => {
        if (!active) return;
        setStatus(st);
        if (st.meow_nickname) setNickname(st.meow_nickname);
        if (st.configured && st.channel === "webpush") setTab("webpush");
        else setTab("meow");
        onStatusChange?.(st);
      })
      .catch(() => {
        if (!active) return;
        setStatus(null);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;

  const isMeowBound = Boolean(status?.configured && status.channel === "meow" && status.meow_verified);
  const isWebPushBound = Boolean(status?.configured && status.channel === "webpush");

  const handleSendChallenge = async (e?: React.FormEvent) => {
    e?.preventDefault();
    if (busy) return;
    const clean = nickname.trim();
    if (!clean) {
      setFeedback({ kind: "err", text: isZh ? "请输入你的 MeoW 昵称" : "Enter your MeoW nickname" });
      return;
    }
    setBusy(true);
    setFeedback(null);
    try {
      const res = await requestMeowChallenge(clean);
      setChallengeSentTo(res.nickname);
      setCode("");
      setFeedback({
        kind: "ok",
        text: isZh ? "验证码已发送到 MeoW，10 分钟内有效" : "Verification code sent to MeoW (valid for 10 min)",
      });
    } catch (err) {
      setFeedback({
        kind: "err",
        text: err instanceof Error ? err.message : isZh ? "发送验证码失败" : "Failed to send verification code",
      });
    } finally {
      setBusy(false);
    }
  };

  const handleConfirmMeow = async (e?: React.FormEvent) => {
    e?.preventDefault();
    if (busy) return;
    const cleanCode = code.trim();
    if (cleanCode.length < 6) {
      setFeedback({ kind: "err", text: isZh ? "请输入 6 位验证码" : "Enter the 6-digit code" });
      return;
    }
    setBusy(true);
    setFeedback(null);
    try {
      const st = await confirmMeowChallenge(cleanCode, true);
      setStatus(st);
      setChallengeSentTo("");
      setCode("");
      onStatusChange?.(st);
      setFeedback({
        kind: "ok",
        text: isZh ? `MeoW 推送已开启（${st.meow_nickname}）` : `MeoW push enabled (${st.meow_nickname})`,
      });
    } catch (err) {
      setFeedback({
        kind: "err",
        text: err instanceof Error ? err.message : isZh ? "验证失败" : "Verification failed",
      });
    } finally {
      setBusy(false);
    }
  };

  const handleToggleMeowEnabled = async () => {
    if (busy || !isMeowBound || !status) return;
    setBusy(true);
    setFeedback(null);
    try {
      const next = await setMeowEnabled(!status.enabled);
      setStatus(next);
      onStatusChange?.(next);
      setFeedback({
        kind: "ok",
        text: next.enabled
          ? isZh ? "已恢复 MeoW 更新提醒" : "MeoW notifications resumed"
          : isZh ? "已暂停 MeoW 更新提醒" : "MeoW notifications paused",
      });
    } catch (err) {
      setFeedback({
        kind: "err",
        text: err instanceof Error ? err.message : isZh ? "操作失败" : "Operation failed",
      });
    } finally {
      setBusy(false);
    }
  };

  const handleTest = async () => {
    if (busy) return;
    setBusy(true);
    setFeedback(null);
    try {
      await sendTestPush();
      setFeedback({
        kind: "ok",
        text:
          status?.channel === "meow"
            ? isZh ? "测试通知已发送，请查看 MeoW" : "Test notification sent. Check MeoW."
            : isZh ? "测试通知已发送，请查看接收端" : "Test notification sent.",
      });
    } catch (err) {
      setFeedback({
        kind: "err",
        text: err instanceof Error ? err.message : isZh ? "测试推送失败" : "Failed to send test push",
      });
    } finally {
      setBusy(false);
    }
  };

  const handleEnableWebPush = async () => {
    if (busy) return;
    setBusy(true);
    setFeedback(null);
    try {
      const res = await subscribeWebPush();
      if (res.ok && res.status) {
        setStatus(res.status);
        onStatusChange?.(res.status);
        setFeedback({ kind: "ok", text: res.message });
      } else {
        setFeedback({ kind: "err", text: res.message });
      }
    } catch (err) {
      setFeedback({
        kind: "err",
        text: err instanceof Error ? err.message : isZh ? "WebPush 订阅失败" : "WebPush subscription failed",
      });
    } finally {
      setBusy(false);
    }
  };

  const handleUnsubscribe = async () => {
    if (busy) return;
    setBusy(true);
    setFeedback(null);
    try {
      const st = await unsubscribeWebPush();
      setStatus(st);
      setChallengeSentTo("");
      setCode("");
      onStatusChange?.(st);
      setFeedback({
        kind: "ok",
        text: isZh ? "已解除更新推送订阅" : "Update push subscription removed",
      });
    } catch (err) {
      setFeedback({
        kind: "err",
        text: err instanceof Error ? err.message : isZh ? "解绑失败" : "Failed to unlink subscription",
      });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div
      className="push-modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label={isZh ? "应用更新推送设置" : "Update Push Settings"}
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="push-modal-card">
        <div className="push-modal-header">
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <AxIcon name="bell" size={16} />
            <h3>{isZh ? "应用更新推送" : "App Update Push"}</h3>
          </div>
          <button
            type="button"
            className="icon-button"
            style={{ width: 30, height: 30, padding: 0, justifyContent: "center" }}
            onClick={onClose}
            aria-label="Close"
          >
            ×
          </button>
        </div>

        <div className="push-modal-body">
          <div className="segmented" style={{ width: "100%" }}>
            <button
              type="button"
              style={{ flex: 1, justifyContent: "center" }}
              className={tab === "meow" ? "active" : ""}
              onClick={() => {
                setTab("meow");
                setFeedback(null);
              }}
            >
              {isZh ? "MeoW 推送（鸿蒙推荐）" : "MeoW Push"}
            </button>
            <button
              type="button"
              style={{ flex: 1, justifyContent: "center" }}
              className={tab === "webpush" ? "active" : ""}
              onClick={() => {
                setTab("webpush");
                setFeedback(null);
              }}
            >
              {isZh ? "浏览器 WebPush" : "Browser WebPush"}
            </button>
          </div>

          {loading ? (
            <div style={{ padding: "28px 0", textAlign: "center", color: "var(--muted)", fontSize: 13 }}>
              {isZh ? "正在读取推送状态..." : "Loading push status..."}
            </div>
          ) : tab === "meow" ? (
            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              <div className="push-modal-status-box">
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }}>
                  <strong style={{ fontSize: 13.5 }}>
                    {isMeowBound
                      ? isZh
                        ? `已绑定 MeoW：${status?.meow_nickname}`
                        : `MeoW linked: ${status?.meow_nickname}`
                      : isZh
                        ? "尚未绑定 MeoW"
                        : "MeoW not linked"}
                  </strong>
                  {isMeowBound && (
                    <span
                      className="ax-badge"
                      style={{
                        background: status?.enabled
                          ? "color-mix(in srgb, var(--success) 14%, var(--surface))"
                          : "var(--surface-3)",
                        color: status?.enabled ? "var(--success)" : "var(--muted)",
                      }}
                    >
                      {status?.enabled ? (isZh ? "已开启" : "Active") : isZh ? "已暂停" : "Paused"}
                    </span>
                  )}
                </div>
                <p style={{ margin: "5px 0 0", fontSize: 12, color: "var(--muted)", lineHeight: 1.5 }}>
                  {isZh
                    ? "Qmart Open Core 不扫描本机已安装应用列表。此处仅用于绑定并验证 MeoW 推送通道；应用更新推送仅对已订阅关注的应用生效。"
                    : "Qmart Open Core does not scan local installed apps. This dialog links and verifies your MeoW push channel; update alerts apply only to explicitly followed apps."}
                </p>
              </div>

              <form onSubmit={handleSendChallenge} style={{ display: "flex", gap: 8 }}>
                <input
                  className="input"
                  style={{ flex: 1, height: 36 }}
                  placeholder={isZh ? "输入你的 MeoW 昵称" : "Enter your MeoW nickname"}
                  value={nickname}
                  onChange={(e) => setNickname(e.target.value)}
                  disabled={busy}
                />
                <button
                  type="submit"
                  className="button button-primary"
                  style={{ height: 36, flex: "none" }}
                  disabled={busy}
                >
                  {busy
                    ? isZh ? "发送中..." : "Sending..."
                    : challengeSentTo
                      ? isZh ? "重新发送" : "Resend"
                      : isZh ? "发送验证码" : "Send Code"}
                </button>
              </form>

              {challengeSentTo && (
                <form
                  onSubmit={handleConfirmMeow}
                  style={{
                    display: "flex",
                    flexDirection: "column",
                    gap: 8,
                    padding: 12,
                    borderRadius: 10,
                    background: "var(--surface-2)",
                    border: "1px solid var(--border)",
                  }}
                >
                  <span style={{ fontSize: 12, color: "var(--muted)" }}>
                    {isZh
                      ? `已向「${challengeSentTo}」发送 6 位验证码（10 分钟内有效）`
                      : `6-digit code sent to "${challengeSentTo}" (valid for 10 min)`}
                  </span>
                  <div style={{ display: "flex", gap: 8 }}>
                    <input
                      className="input"
                      style={{ flex: 1, height: 36, letterSpacing: "0.14em" }}
                      inputMode="numeric"
                      maxLength={6}
                      placeholder={isZh ? "输入 6 位验证码" : "6-digit code"}
                      value={code}
                      onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
                      disabled={busy}
                    />
                    <button
                      type="submit"
                      className="button button-primary"
                      style={{ height: 36, flex: "none" }}
                      disabled={busy}
                    >
                      {isZh ? "验证并开启" : "Verify & Enable"}
                    </button>
                  </div>
                </form>
              )}

              {isMeowBound && (
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  <button type="button" className="button" style={{ flex: 1, height: 34 }} disabled={busy} onClick={handleTest}>
                    {isZh ? "发送测试通知" : "Send Test"}
                  </button>
                  <button
                    type="button"
                    className="button"
                    style={{ flex: 1, height: 34 }}
                    disabled={busy}
                    onClick={handleToggleMeowEnabled}
                  >
                    {status?.enabled
                      ? isZh ? "暂停提醒" : "Pause"
                      : isZh ? "恢复提醒" : "Resume"}
                  </button>
                  <button
                    type="button"
                    className="button"
                    style={{ height: 34, color: "var(--danger)", borderColor: "color-mix(in srgb, var(--danger) 35%, var(--border))" }}
                    disabled={busy}
                    onClick={handleUnsubscribe}
                  >
                    {isZh ? "解除绑定" : "Unlink"}
                  </button>
                </div>
              )}
            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              <div className="push-modal-status-box">
                <strong style={{ fontSize: 13.5 }}>
                  {isWebPushBound
                    ? isZh ? "浏览器 WebPush 已开启" : "Browser WebPush enabled"
                    : isZh ? "浏览器 WebPush 未开启" : "Browser WebPush not enabled"}
                </strong>
                <p style={{ margin: "5px 0 0", fontSize: 12, color: "var(--muted)", lineHeight: 1.5 }}>
                  {isZh
                    ? "通过浏览器标准 RFC 8291 WebPush 测试并接收浏览器推送；Open Core 网页端不扫描本机已装应用。"
                    : "Verify and receive browser push notifications via standard RFC 8291 WebPush. Open Core web does not scan locally installed apps."}
                </p>
              </div>

              {!isWebPushSupported() ? (
                <div style={{ fontSize: 12.5, color: "var(--muted)" }}>
                  {isZh
                    ? "当前浏览器不支持 WebPush（请使用 HTTPS 或切换到 MeoW 推送）。"
                    : "This browser does not support WebPush. Try MeoW Push instead."}
                </div>
              ) : isWebPushBound ? (
                <div style={{ display: "flex", gap: 8 }}>
                  <button type="button" className="button" style={{ flex: 1, height: 36 }} disabled={busy} onClick={handleTest}>
                    {isZh ? "发送测试通知" : "Send Test"}
                  </button>
                  <button
                    type="button"
                    className="button"
                    style={{ height: 36, color: "var(--danger)", borderColor: "color-mix(in srgb, var(--danger) 35%, var(--border))" }}
                    disabled={busy}
                    onClick={handleUnsubscribe}
                  >
                    {isZh ? "关闭订阅" : "Unsubscribe"}
                  </button>
                </div>
              ) : (
                <button
                  type="button"
                  className="button button-primary"
                  style={{ width: "100%", height: 38, justifyContent: "center" }}
                  disabled={busy}
                  onClick={handleEnableWebPush}
                >
                  {busy ? (isZh ? "正在订阅..." : "Subscribing...") : isZh ? "开启浏览器 WebPush 提醒" : "Enable Browser WebPush"}
                </button>
              )}
            </div>
          )}

          {feedback && (
            <div
              style={{
                padding: "9px 12px",
                borderRadius: 8,
                fontSize: 12.5,
                lineHeight: 1.45,
                background:
                  feedback.kind === "ok"
                    ? "color-mix(in srgb, var(--success) 12%, var(--surface))"
                    : "color-mix(in srgb, var(--danger) 12%, var(--surface))",
                color: feedback.kind === "ok" ? "var(--success)" : "var(--danger)",
                border:
                  feedback.kind === "ok"
                    ? "1px solid color-mix(in srgb, var(--success) 28%, transparent)"
                    : "1px solid color-mix(in srgb, var(--danger) 28%, transparent)",
              }}
            >
              {feedback.text}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

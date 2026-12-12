"use client";

import React, { Suspense, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import {
  apiFetch,
  AuthResponse,
  GoogleLoginPoll,
  GoogleLoginStart,
  safeExternalUrl,
  safeSetItem,
  VolunteerInvitePreview,
} from "@/lib/api";
import { useConsoleI18n } from "@/lib/consoleI18n";
import { ConsoleAuthBar } from "@/components/ConsoleShell";
import { AxIcon } from "@/components/UiControls";

const ADMIN_TOKEN_KEY = "qmart_admin_token";

function VolunteerJoinContent() {
  const { ct, formatDateTime } = useConsoleI18n();
  const searchParams = useSearchParams();
  const router = useRouter();

  const inviteStatusLabel = (status: string): string => {
    if (status === "pending") return ct("待接受");
    if (status === "accepted") return ct("已使用");
    if (status === "revoked") return ct("已撤销");
    if (status === "expired") return ct("已过期");
    return status;
  };

  const initialToken = (searchParams.get("token") || searchParams.get("code") || "").trim();
  const [tokenInput, setTokenInput] = useState(initialToken);
  const [activeToken, setActiveToken] = useState(initialToken);

  const [preview, setPreview] = useState<VolunteerInvitePreview | null>(null);
  const [loadingPreview, setLoadingPreview] = useState(Boolean(initialToken));
  const [mode, setMode] = useState<"register" | "login" | "google">("register");

  // New volunteer registration form
  const [email, setEmail] = useState("");
  const [username, setUsername] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [password, setPassword] = useState("");

  // Existing account login form
  const [loginIdent, setLoginIdent] = useState("");
  const [loginPassword, setLoginPassword] = useState("");

  // Google login relay
  const [googleTx, setGoogleTx] = useState<GoogleLoginStart | null>(null);
  const pollRef = useRef<number | null>(null);
  const pollActiveRef = useRef(false);
  const redirectTimerRef = useRef<number | null>(null);

  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ type: "error" | "success"; text: string } | null>(null);

  const stopGooglePoll = () => {
    pollActiveRef.current = false;
    if (pollRef.current !== null) {
      window.clearTimeout(pollRef.current);
      pollRef.current = null;
    }
    setGoogleTx(null);
  };

  useEffect(() => {
    return () => {
      pollActiveRef.current = false;
      if (pollRef.current !== null) {
        window.clearTimeout(pollRef.current);
        pollRef.current = null;
      }
      if (redirectTimerRef.current !== null) {
        window.clearTimeout(redirectTimerRef.current);
        redirectTimerRef.current = null;
      }
    };
  }, []);

  const resetInviteCode = () => {
    stopGooglePoll();
    setPreview(null);
    setActiveToken("");
    setTokenInput("");
    setMsg(null);
  };

  const fetchPreview = async (tk: string) => {
    const clean = tk.trim();
    if (!clean) {
      setPreview(null);
      setLoadingPreview(false);
      return;
    }
    setLoadingPreview(true);
    setMsg(null);
    try {
      const data = await apiFetch<VolunteerInvitePreview>(`/api/v1/volunteers/invites/${encodeURIComponent(clean)}`);
      setPreview(data);
      setActiveToken(clean);
      if (data.invited_name && !displayName) {
        setDisplayName(data.invited_name);
      }
    } catch (err) {
      setPreview(null);
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("未找到有效的邀请链接或邀请码") });
    } finally {
      setLoadingPreview(false);
    }
  };

  useEffect(() => {
    if (initialToken) {
      fetchPreview(initialToken);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialToken]);

  const finishJoin = (auth: AuthResponse) => {
    safeSetItem(ADMIN_TOKEN_KEY, auth.access_token);
    setMsg({
      type: "success",
      text: ct("欢迎加入 Qmart Community Volunteer，{name}！正在前往运营审核后台...", { name: auth.user.display_name }),
    });
    if (redirectTimerRef.current !== null) window.clearTimeout(redirectTimerRef.current);
    redirectTimerRef.current = window.setTimeout(() => {
      router.push("/admin");
    }, 900);
  };

  const handleRegisterAccept = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeToken) return;
    setMsg(null);
    setBusy(true);
    try {
      const res = await apiFetch<AuthResponse>(
        `/api/v1/volunteers/invites/${encodeURIComponent(activeToken)}/register`,
        {
          method: "POST",
          body: JSON.stringify({
            email: email.trim(),
            username: username.trim(),
            display_name: displayName.trim(),
            password,
          }),
        }
      );
      finishJoin(res);
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("注册并加入失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleExistingLoginAccept = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeToken) return;
    setMsg(null);
    setBusy(true);
    try {
      const loginRes = await apiFetch<AuthResponse>("/api/v1/auth/login", {
        method: "POST",
        body: JSON.stringify({
          email_or_username: loginIdent.trim(),
          password: loginPassword,
        }),
      });
      const accepted = await apiFetch<AuthResponse>(
        `/api/v1/volunteers/invites/${encodeURIComponent(activeToken)}/accept`,
        { method: "POST" },
        loginRes.access_token
      );
      finishJoin(accepted);
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("登录并接受邀请失败") });
    } finally {
      setBusy(false);
    }
  };

  const handleGoogleAccept = async () => {
    if (!activeToken) return;
    setMsg(null);
    setBusy(true);
    stopGooglePoll();
    try {
      const started = await apiFetch<GoogleLoginStart>("/api/v1/auth/google/start", { method: "POST" });
      const authUrl = safeExternalUrl(started.authorization_url);
      if (!authUrl) throw new Error(ct("无效的 Google 授权链接"));
      setGoogleTx({ ...started, authorization_url: authUrl });
      window.open(authUrl, "_blank", "noopener,noreferrer");

      pollActiveRef.current = true;
      const pollOnce = async () => {
        if (!pollActiveRef.current) return;
        const expiresAtMs = started.expires_at < 1e12 ? started.expires_at * 1000 : started.expires_at;
        if (started.expires_at > 0 && Date.now() >= expiresAtMs) {
          stopGooglePoll();
          setMsg({ type: "error", text: ct("Google 登录已失效") });
          return;
        }
        try {
          const polled = await apiFetch<GoogleLoginPoll>("/api/v1/auth/google/poll", {
            method: "POST",
            body: JSON.stringify({ transaction_id: started.transaction_id }),
          });
          if (!pollActiveRef.current) return;
          if (polled.status === "complete" && polled.access_token) {
            stopGooglePoll();
            try {
              const accepted = await apiFetch<AuthResponse>(
                `/api/v1/volunteers/invites/${encodeURIComponent(activeToken)}/accept`,
                { method: "POST" },
                polled.access_token
              );
              finishJoin(accepted);
            } catch (acceptErr) {
              setMsg({
                type: "error",
                text: acceptErr instanceof Error ? acceptErr.message : ct("Google 账号接受志愿者邀请失败"),
              });
            }
            return;
          }
          pollRef.current = window.setTimeout(pollOnce, 3200);
        } catch (pollErr) {
          if (!pollActiveRef.current) return;
          stopGooglePoll();
          setMsg({ type: "error", text: pollErr instanceof Error ? pollErr.message : ct("Google 登录已失效") });
        }
      };
      pollRef.current = window.setTimeout(pollOnce, 3200);
    } catch (err) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : ct("发起 Google 登录失败") });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-card" style={{ maxWidth: 520 }}>
        <ConsoleAuthBar />
        <div className="brand-mark" style={{ marginBottom: 12 }}>
          <img src="/qmart-logo.png" alt="Qmart" className="logo-img" />
          <span className="brand-name">Qmart</span>
          <span
            className="admin-tag"
            style={{ background: "rgba(16, 185, 129, 0.14)", color: "#059669", borderColor: "rgba(16, 185, 129, 0.35)" }}
          >
            Community Volunteer
          </span>
        </div>

        <h1 style={{ margin: "0 0 6px", fontSize: 20, fontWeight: 700 }}>{ct("社区志愿者邀请激活")}</h1>
        <p style={{ margin: "0 0 18px", color: "var(--muted)", fontSize: 13, lineHeight: 1.6 }}>
          {ct("接受管理员邀请后，你将成为 Qmart Community Volunteer，可登录运营后台协助审核应用、上架管理及配置应用图标与顶部背景图。")}
        </p>

        {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}

        {/* Manual invite code lookup if user came directly without ?token= */}
        {!preview && !loadingPreview && (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              fetchPreview(tokenInput);
            }}
            style={{ display: "flex", flexDirection: "column", gap: 10, marginBottom: 14 }}
          >
            <div className="field" style={{ marginBottom: 0 }}>
              <label>{ct("输入管理员发给你的邀请码或 Token")}</label>
              <input
                className="input"
                required
                value={tokenInput}
                onChange={(e) => setTokenInput(e.target.value)}
                placeholder={ct("例如 QVOL-XXXXXX")}
              />
            </div>
            <button type="submit" className="button button-primary" style={{ height: 38 }}>
              {ct("验证邀请码")}
            </button>
          </form>
        )}

        {loadingPreview && (
          <div style={{ padding: 24, textAlign: "center", color: "var(--muted)", fontSize: 13 }}>
            {ct("正在校验志愿者邀请链接...")}
          </div>
        )}

        {preview && (
          <>
            <div
              style={{
                padding: 14,
                borderRadius: 10,
                background: "var(--surface-2)",
                border: "1px solid var(--border)",
                marginBottom: 16,
                fontSize: 12.5,
                lineHeight: 1.7,
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, marginBottom: 6, flexWrap: "wrap" }}>
                <strong>{ct("邀请码：{code}", { code: preview.invite_code })}</strong>
                <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                  <span className={`ax-badge ${preview.valid ? "ax-badge-success" : "ax-badge-danger"}`}>
                    {preview.valid ? ct("邀请有效") : inviteStatusLabel(preview.status)}
                  </span>
                  <button
                    type="button"
                    className="button"
                    style={{ height: 24, padding: "0 8px", fontSize: 11 }}
                    onClick={resetInviteCode}
                  >
                    {ct("更换邀请码")}
                  </button>
                </div>
              </div>
              <div style={{ color: "var(--muted)" }}>
                {preview.invited_name
                  ? ct("邀请人：{inviter} · 受邀人：{invitee}", {
                      inviter: preview.inviter_name,
                      invitee: preview.invited_name,
                    })
                  : ct("邀请人：{inviter}", { inviter: preview.inviter_name })}
              </div>
              {preview.email_bound && preview.masked_email && (
                <div style={{ color: "var(--muted)" }}>
                  {ct("限定受邀邮箱：{email}", { email: preview.masked_email })}
                </div>
              )}
              <div style={{ color: "var(--muted)" }}>
                {ct("有效期至：{date}", { date: formatDateTime(preview.expires_at) })}
              </div>
              {preview.note && (
                <div style={{ marginTop: 6, paddingTop: 6, borderTop: "1px solid var(--border)", color: "var(--text)" }}>
                  “{preview.note}”
                </div>
              )}
            </div>

            {!preview.valid ? (
              <div style={{ display: "flex", flexDirection: "column", gap: 10, marginBottom: 14 }}>
                <div className="alert alert-error" style={{ marginBottom: 0 }}>
                  {preview.reason || ct("该邀请当前不可用，请联系 Qmart 管理员重新发送邀请链接。")}
                </div>
                <button type="button" className="button" style={{ alignSelf: "flex-start" }} onClick={resetInviteCode}>
                  {ct("输入其他邀请码")}
                </button>
              </div>
            ) : (
              <>
                <div className="segmented" style={{ width: "100%", marginBottom: 16, display: "grid", gridTemplateColumns: "1fr 1fr 1fr" }}>
                  <button type="button" className={mode === "register" ? "active" : ""} onClick={() => setMode("register")}>
                    {ct("新账号注册")}
                  </button>
                  <button type="button" className={mode === "login" ? "active" : ""} onClick={() => setMode("login")}>
                    {ct("已有账号登录")}
                  </button>
                  <button type="button" className={mode === "google" ? "active" : ""} onClick={() => setMode("google")}>
                    {ct("Google 登录")}
                  </button>
                </div>

                {mode === "register" && (
                  <form onSubmit={handleRegisterAccept}>
                    <div className="field">
                      <label>
                        {preview.email_bound && preview.masked_email
                          ? ct("邮箱（须与 {email} 一致）", { email: preview.masked_email })
                          : ct("邮箱")}
                      </label>
                      <input
                        className="input"
                        type="email"
                        required
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                        placeholder="you@example.com"
                      />
                    </div>
                    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10 }}>
                      <div className="field">
                        <label>{ct("用户名（字母/数字）")}</label>
                        <input
                          className="input"
                          required
                          pattern="[a-zA-Z0-9_-]{2,64}"
                          value={username}
                          onChange={(e) => setUsername(e.target.value)}
                          placeholder="volunteer_id"
                        />
                      </div>
                      <div className="field">
                        <label>{ct("显示昵称")}</label>
                        <input
                          className="input"
                          required
                          value={displayName}
                          onChange={(e) => setDisplayName(e.target.value)}
                          placeholder={ct("社区昵称")}
                        />
                      </div>
                    </div>
                    <div className="field">
                      <label>{ct("设置登录密码（至少 8 位）")}</label>
                      <input
                        className="input"
                        type="password"
                        required
                        minLength={8}
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        placeholder={ct("至少 8 位密码")}
                      />
                    </div>
                    <button type="submit" className="button button-primary" style={{ width: "100%", height: 40 }} disabled={busy}>
                      {busy ? ct("正在激活志愿者账号...") : ct("完成注册并加入社区志愿者")}
                    </button>
                  </form>
                )}

                {mode === "login" && (
                  <form onSubmit={handleExistingLoginAccept}>
                    <div className="field">
                      <label>{ct("已有 Qmart 账号邮箱或用户名")}</label>
                      <input
                        className="input"
                        required
                        value={loginIdent}
                        onChange={(e) => setLoginIdent(e.target.value)}
                        placeholder={ct("输入你的邮箱或用户名")}
                      />
                    </div>
                    <div className="field">
                      <label>{ct("账号密码")}</label>
                      <input
                        className="input"
                        type="password"
                        required
                        value={loginPassword}
                        onChange={(e) => setLoginPassword(e.target.value)}
                      />
                    </div>
                    <button type="submit" className="button button-primary" style={{ width: "100%", height: 40 }} disabled={busy}>
                      {busy ? ct("正在登录并激活...") : ct("登录并接受志愿者邀请")}
                    </button>
                  </form>
                )}

                {mode === "google" && (
                  <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                    <button
                      type="button"
                      className="button button-primary"
                      style={{ width: "100%", height: 42, justifyContent: "center" }}
                      disabled={busy}
                      onClick={handleGoogleAccept}
                    >
                      <AxIcon name="google" size={16} />
                      {ct("使用 Google 账号登录并接受邀请")}
                    </button>
                    {googleTx && (
                      <div style={{ padding: 10, borderRadius: 8, background: "var(--surface-2)", border: "1px solid var(--border)", fontSize: 12 }}>
                        {ct("正在等待浏览器完成 Google 授权…")}{" "}
                        <a href={googleTx.authorization_url} target="_blank" rel="noreferrer" style={{ color: "var(--blue)", textDecoration: "underline" }}>
                          {ct("重新打开授权页")}
                        </a>{" "}
                        ·{" "}
                        <button type="button" className="button button-ghost" style={{ height: 22, padding: "0 4px", fontSize: 12 }} onClick={stopGooglePoll}>
                          {ct("取消")}
                        </button>
                      </div>
                    )}
                  </div>
                )}
              </>
            )}
          </>
        )}

        <div style={{ marginTop: 18, paddingTop: 14, borderTop: "1px solid var(--border)", display: "flex", justifyContent: "space-between", fontSize: 12.5 }}>
          <Link href="/admin" style={{ color: "var(--blue)" }}>
            {ct("已是志愿者？直接登录后台 →")}
          </Link>
          <Link href="/" style={{ color: "var(--muted)" }}>
            {ct("返回 Qmart 商店")}
          </Link>
        </div>
      </div>
    </div>
  );
}

export default function VolunteerJoinPage() {
  const { ct } = useConsoleI18n();
  return (
    <Suspense
      fallback={
        <div className="auth-page">
          <div className="auth-card" style={{ textAlign: "center", color: "var(--muted)" }}>
            {ct("正在加载邀请信息...")}
          </div>
        </div>
      }
    >
      <VolunteerJoinContent />
    </Suspense>
  );
}

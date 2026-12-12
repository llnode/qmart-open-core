"""HTML & plaintext email templates for Qmart Open Core developer claim verification and status updates.

Security invariants:
  - All dynamic fields are HTML-escaped via `html.escape()`.
  - CTA hyperlinks are constrained to `https://` / `http://` via `_safe_cta_url()`
    so malformed links cannot inject `javascript:` or other active URI schemes.
"""
from __future__ import annotations

from html import escape

from .email_templates import RenderedEmail, normalize_email_locale


def _safe_cta_url(url: str | None) -> str:
    """Allow only absolute http(s) URLs in email CTA anchors (case-insensitive)."""
    raw = (url or "").strip()
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in raw):
        return "#"
    if raw.lower().startswith(("https://", "http://")):
        return raw
    return "#"


def _pick_claim_lang(locale: str | None) -> str:
    loc = normalize_email_locale(locale) or "zh-Hans"
    if loc == "zh-Hant":
        return "zh-Hant"
    if loc == "zh-Hans":
        return "zh-Hans"
    return "en-US"


def _wrap_claim_email_html(
    *,
    lang: str,
    eyebrow: str,
    headline: str,
    greeting: str,
    intro: str,
    rows: list[tuple[str, str]],
    notice_html: str = "",
    cta_primary: tuple[str, str] | None = None,
    cta_secondary: tuple[str, str] | None = None,
    closing: str = "",
    footer: str = "",
    accent: str = "#0A59F7",
) -> str:
    rows_html = "".join(
        f"""
        <tr>
          <td style="padding:10px 0;color:#64748B;font-size:13px;width:136px;vertical-align:top;border-bottom:1px solid #EEF2F7;">{escape(k)}</td>
          <td style="padding:10px 0;color:#0F172A;font-size:13.5px;font-weight:600;vertical-align:top;border-bottom:1px solid #EEF2F7;word-break:break-word;">{escape(v)}</td>
        </tr>
        """
        for k, v in rows
        if v
    )
    buttons_html = ""
    if cta_primary or cta_secondary:
        btns = []
        if cta_primary:
            label, url = cta_primary
            btns.append(
                f'<a href="{escape(_safe_cta_url(url))}" style="display:inline-block;padding:12px 22px;border-radius:10px;'
                f'background:{escape(accent)};color:#FFFFFF;text-decoration:none;font-weight:600;font-size:14px;">'
                f"{escape(label)}</a>"
            )
        if cta_secondary:
            label, url = cta_secondary
            btns.append(
                f'<a href="{escape(_safe_cta_url(url))}" style="display:inline-block;padding:12px 20px;border-radius:10px;'
                f'background:#F1F5F9;color:#0F172A;border:1px solid #CBD5E1;text-decoration:none;font-weight:600;font-size:14px;">'
                f"{escape(label)}</a>"
            )
        buttons_html = f'<div style="margin:24px 0 8px;display:flex;gap:12px;flex-wrap:wrap;">{" &nbsp; ".join(btns)}</div>'

    return f"""<!doctype html>
<html lang="{escape(lang)}" dir="ltr">
<head><meta charset="utf-8" /><meta name="viewport" content="width=device-width,initial-scale=1" /></head>
<body style="margin:0;padding:0;background:#F4F6FA;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Segoe UI',Roboto,sans-serif;color:#0F172A;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="padding:28px 16px;">
    <tr>
      <td align="center">
        <table role="presentation" width="600" cellspacing="0" cellpadding="0" style="max-width:600px;width:100%;background:#FFFFFF;border-radius:16px;border:1px solid #E2E8F0;overflow:hidden;">
          <tr>
            <td style="padding:28px 32px 20px;background:linear-gradient(135deg,#0B1433 0%,#1A2F6C 100%);color:#FFFFFF;">
              <div style="font-size:11px;letter-spacing:0.12em;text-transform:uppercase;color:#93C5FD;font-weight:700;">{escape(eyebrow)}</div>
              <h1 style="margin:10px 0 0;font-size:22px;line-height:1.35;font-weight:700;color:#FFFFFF;">{escape(headline)}</h1>
            </td>
          </tr>
          <tr>
            <td style="padding:28px 32px;">
              <p style="margin:0 0 12px;font-size:15px;font-weight:600;color:#0F172A;">{escape(greeting)}</p>
              <p style="margin:0 0 20px;font-size:14.5px;line-height:1.7;color:#334155;">{escape(intro)}</p>
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin:0 0 18px;border-top:1px solid #EEF2F7;">
                {rows_html}
              </table>
              {notice_html}
              {buttons_html}
              <p style="margin:22px 0 0;font-size:13.5px;line-height:1.7;color:#475569;">{escape(closing)}</p>
            </td>
          </tr>
          <tr>
            <td style="padding:18px 32px;background:#F8FAFC;border-top:1px solid #E2E8F0;font-size:12px;line-height:1.6;color:#64748B;">
              {escape(footer)}
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""


def render_claim_official_confirm_email(
    *,
    locale: str,
    app_name: str,
    bundle_name: str,
    github_repo: str | None,
    claimant_name: str,
    claimant_email: str,
    challenge_token: str,
    source_note: str,
    staff_note: str,
    confirm_url: str,
    public_base_url: str,
    support_email: str,
) -> RenderedEmail:
    lang = _pick_claim_lang(locale)
    base = public_base_url.rstrip("/")

    if lang == "zh-Hant":
        eyebrow = "QMART 官方開發者權屬核驗"
        subject = f"【請確認】有人在 Qmart 申請認領您的應用「{app_name}」"
        headline = f"請確認「{app_name}」的開發者認領申請"
        greeting = "您好："
        intro = (
            f"我們在 Qmart 鴻蒙應用商店收到一筆針對「{app_name}」的開發者認領申請。"
            f"為防止惡意冒領，審核人員根據公開官方管道（{source_note}）向此信箱發送二次確認信。"
            "若此申請確為您本人或您授權的團隊發起，請點擊下方按鈕確認；若非本人操作，請立即點擊拒絕攔截。"
        )
        rows = [
            ("應用名稱", app_name),
            ("應用包名", bundle_name),
            ("綁定倉庫", github_repo or "-"),
            ("申請人名稱", claimant_name),
            ("申請人信箱", claimant_email),
            ("核驗挑戰碼", challenge_token),
            ("信箱查證來源", source_note),
            ("審核附註", staff_note),
        ]
        notice = (
            '<div style="padding:12px 14px;border-radius:10px;background:#EFF6FF;border:1px solid #BFDBFE;'
            'font-size:13px;line-height:1.65;color:#1E3A8A;">'
            "此確認連結 <strong>72 小時內有效</strong>且僅能使用一次。點擊連結後您可選擇「確認授權」或「非本人操作，拒絕並攔截」。"
            "</div>"
        )
        cta = ("前往確認或拒絕認領", confirm_url)
        closing = f"若您有任何疑問，歡迎直接回覆此郵件或聯繫 {support_email}。"
        footer = f"此安全確認信由 Qmart ({base}) 發送至公開官方開發者信箱。"
    elif lang == "en-US":
        eyebrow = "QMART OFFICIAL OWNERSHIP CONFIRMATION"
        subject = f"[Action Required] Confirm developer ownership claim for \"{app_name}\" on Qmart"
        headline = f"Confirm ownership claim for \"{app_name}\""
        greeting = "Hello,"
        intro = (
            f"We received a developer ownership claim for \"{app_name}\" on Qmart. "
            f"To protect against impersonation, our review team independently located this official email ({source_note}) "
            "to request your out-of-band confirmation. Please review the details below and confirm or deny the request."
        )
        rows = [
            ("App Name", app_name),
            ("Bundle ID", bundle_name),
            ("GitHub Repo", github_repo or "-"),
            ("Claimant", claimant_name),
            ("Claimant Email", claimant_email),
            ("Challenge Token", challenge_token),
            ("Verified Source", source_note),
            ("Reviewer Note", staff_note),
        ]
        notice = (
            '<div style="padding:12px 14px;border-radius:10px;background:#EFF6FF;border:1px solid #BFDBFE;'
            'font-size:13px;line-height:1.65;color:#1E3A8A;">'
            "This single-use verification link expires in <strong>72 hours</strong>. "
            "On the page you can either authorize the claim or immediately deny and block it."
            "</div>"
        )
        cta = ("Review & Confirm or Deny", confirm_url)
        closing = f"Questions? Reply directly to this email or contact {support_email}."
        footer = f"Sent by Qmart ({base}) to an independently verified official developer contact address."
    else:
        eyebrow = "QMART 官方开发者权属核验"
        subject = f"【请确认】有人在 Qmart 申请认领您的应用「{app_name}」"
        headline = f"请确认「{app_name}」的开发者认领申请"
        greeting = "您好："
        intro = (
            f"我们在 Qmart 鸿蒙应用商店收到一笔针对「{app_name}」的开发者认领申请。"
            f"为防止冒领，审核人员依据公开官方渠道（{source_note}）向此邮箱发送独立二次确认信。"
            "如果该申请确为您本人或授权团队发起，请点击下方按钮确认；如果非本人操作，请立即点击拒绝拦截。"
        )
        rows = [
            ("应用名称", app_name),
            ("应用包名", bundle_name),
            ("绑定仓库", github_repo or "-"),
            ("申请人名称", claimant_name),
            ("申请人邮箱", claimant_email),
            ("核验挑战码", challenge_token),
            ("邮箱查证来源", source_note),
            ("审核附注", staff_note),
        ]
        notice = (
            '<div style="padding:12px 14px;border-radius:10px;background:#EFF6FF;border:1px solid #BFDBFE;'
            'font-size:13px;line-height:1.65;color:#1E3A8A;">'
            "此确认链接 <strong>72 小时内有效</strong>且仅可使用一次。进入页面后您可以选择「确认授权」或「非本人操作，拒绝并拦截」。"
            "</div>"
        )
        cta = ("前往确认或拒绝认领", confirm_url)
        closing = f"如有任何疑问，欢迎直接回复此邮件或联系 {support_email}。"
        footer = f"此安全确认信由 Qmart ({base}) 发送至独立查证的官方开发者联系邮箱。"

    html = _wrap_claim_email_html(
        lang=lang,
        eyebrow=eyebrow,
        headline=headline,
        greeting=greeting,
        intro=intro,
        rows=rows,
        notice_html=notice,
        cta_primary=cta,
        closing=closing,
        footer=footer,
    )
    text_lines = [
        headline,
        "",
        greeting,
        intro,
        "",
        *[f"- {k}: {v}" for k, v in rows if v],
        "",
        f"{cta[0]}: {confirm_url}",
        "",
        closing,
        footer,
    ]
    return RenderedEmail(
        locale=lang,
        subject=subject,
        preheader=intro[:120],
        html=html,
        text="\n".join(text_lines),
    )


def render_claim_status_email(
    *,
    locale: str,
    event: str,  # approved | needs_more_info | rejected | revoked
    claimant_name: str,
    app_name: str,
    app_slug: str,
    bundle_name: str,
    method: str,
    review_note: str,
    public_base_url: str,
    support_email: str,
) -> RenderedEmail:
    lang = _pick_claim_lang(locale)
    base = public_base_url.rstrip("/")
    app_url = f"{base}/apps/{app_slug}"
    claim_url = f"{app_url}#claim-section"
    console_url = f"{base}/developer"

    if lang == "en-US":
        greeting = f"Hi {claimant_name},"
        if event == "approved":
            eyebrow = "QMART DEVELOPER CLAIM APPROVED"
            subject = f"Approved: You now manage \"{app_name}\" on Qmart"
            headline = f"Ownership claim approved for \"{app_name}\""
            intro = (
                f"Your ownership claim for \"{app_name}\" has been approved. The verified developer badge is now live "
                "and you have full control over app metadata, releases, screenshots, and store links in the Developer Console."
            )
            accent = "#16A34A"
            cta1 = ("Open Developer Console", console_url)
            cta2 = ("View App Page", app_url)
            notice_txt = "If you added a temporary challenge token file or release note for verification, you may safely remove it now."
        elif event == "needs_more_info":
            eyebrow = "QMART CLAIM · MORE INFO NEEDED"
            subject = f"Action needed: Additional proof requested for \"{app_name}\""
            headline = f"Additional proof requested for \"{app_name}\""
            intro = (
                f"Our review team reviewed your claim for \"{app_name}\" and needs a bit more evidence before approving. "
                "Your claim deadline has been extended by 72 hours—please review the note below and submit updated proof."
            )
            accent = "#D97706"
            cta1 = ("Submit Updated Proof", claim_url)
            cta2 = None
            notice_txt = ""
        elif event == "revoked":
            eyebrow = "QMART CLAIM REVOKED"
            subject = f"Notice: Developer ownership claim for \"{app_name}\" was revoked"
            headline = f"Ownership claim revoked for \"{app_name}\""
            intro = (
                f"An administrator has revoked the previous ownership claim on \"{app_name}\" and restored its prior listing ownership. "
                "Please review the reason below and reply if you believe this was in error."
            )
            accent = "#DC2626"
            cta1 = ("View App Page", app_url)
            cta2 = None
            notice_txt = ""
        else:
            eyebrow = "QMART CLAIM UPDATE"
            subject = f"Update: Ownership claim for \"{app_name}\" was not approved"
            headline = f"Ownership claim for \"{app_name}\" was rejected"
            intro = (
                f"Your ownership claim for \"{app_name}\" could not be approved based on the current verification details. "
                "Please review the feedback below; you may submit a fresh claim with stronger proof at any time."
            )
            accent = "#DC2626"
            cta1 = ("Re-apply on App Page", claim_url)
            cta2 = None
            notice_txt = ""
        rows = [
            ("App Name", app_name),
            ("Bundle ID", bundle_name),
            ("Method", method),
            ("Review Note", review_note or "-"),
        ]
        closing = f"Need assistance? Reply directly to this email or contact {support_email}."
        footer = f"Sent by Qmart ({base}) regarding your developer ownership claim."
    elif lang == "zh-Hant":
        greeting = f"您好 {claimant_name}："
        if event == "approved":
            eyebrow = "QMART 開發者認領已通過"
            subject = f"恭喜！您對「{app_name}」的開發者認領已通過審核"
            headline = f"「{app_name}」認領已通過，已點亮官方認證徽章"
            intro = (
                f"您提交的「{app_name}」權屬認領申請已通過審核。您現在擁有該應用的完整管理權限，"
                "可在開發者控制台隨時更新介紹、截圖、版本與官方商店連結。"
            )
            accent = "#16A34A"
            cta1 = ("開啟開發者控制台", console_url)
            cta2 = ("查看應用詳情頁", app_url)
            notice_txt = "若您先前為自動核驗在倉庫或 Release 中新增了臨時挑戰碼，現在可以安全移除。"
        elif event == "needs_more_info":
            eyebrow = "QMART 認領待補充材料"
            subject = f"請補充材料：「{app_name}」開發者認領需要進一步證明"
            headline = f"「{app_name}」認領申請需要您補充權屬證明"
            intro = (
                f"審核人員已檢閱您對「{app_name}」的認領申請，需要補充更多權屬證明後方可放行。"
                "我們已自動為該認領單延長 72 小時效期，請依下方審核意見補充提交。"
            )
            accent = "#D97706"
            cta1 = ("前往補充證明材料", claim_url)
            cta2 = None
            notice_txt = ""
        elif event == "revoked":
            eyebrow = "QMART 認領權屬撤銷通知"
            subject = f"通知：「{app_name}」的開發者認領已被管理員撤銷"
            headline = f"「{app_name}」的認領狀態已被撤銷"
            intro = f"管理員已撤銷先前的「{app_name}」認領紀錄並恢復原歸屬。如有異議請直接回覆此信聯繫仲裁。"
            accent = "#DC2626"
            cta1 = ("查看應用頁", app_url)
            cta2 = None
            notice_txt = ""
        else:
            eyebrow = "QMART 認領審核結果"
            subject = f"「{app_name}」的開發者認領申請未通過審核"
            headline = f"「{app_name}」認領申請已被駁回"
            intro = (
                f"很遺憾，您提交的「{app_name}」認領申請因現有權屬證明不足暫未通過。"
                "請參考下方說明，隨時可改用 GitHub 檔案 / Release / DNS TXT 或備齊材料重新發起。"
            )
            accent = "#DC2626"
            cta1 = ("重新發起認領", claim_url)
            cta2 = None
            notice_txt = ""
        rows = [
            ("應用名稱", app_name),
            ("應用包名", bundle_name),
            ("驗證方式", method),
            ("審核說明", review_note or "-"),
        ]
        closing = f"如有任何疑問，直接回覆此郵件或聯繫 {support_email} 即可。"
        footer = f"此郵件由 Qmart ({base}) 發送給認領申請人。"
    else:
        greeting = f"您好 {claimant_name}："
        if event == "approved":
            eyebrow = "QMART 开发者认领已通过"
            subject = f"恭喜！您对「{app_name}」的开发者认领已通过审核"
            headline = f"「{app_name}」认领已通过，已点亮官方认证徽章"
            intro = (
                f"您提交的「{app_name}」权属认领申请已通过审核。您现已获得该应用的完整管理权限，"
                "可随时前往开发者控制台编辑应用介绍、多端截图、版本发布与官方渠道链接。"
            )
            accent = "#16A34A"
            cta1 = ("打开开发者控制台", console_url)
            cta2 = ("查看应用详情页", app_url)
            notice_txt = "如您此前为自动核验在仓库、README 或 Release 说明中添加了临时挑战码，现在可以安全删除。"
        elif event == "needs_more_info":
            eyebrow = "QMART 认领待补充材料"
            subject = f"请补充材料：「{app_name}」开发者认领需要进一步证明"
            headline = f"「{app_name}」认领申请需要您补充权属证明"
            intro = (
                f"审核人员已查阅您对「{app_name}」的认领申请，仍需补充更多权属证明材料后方可放行。"
                "系统已自动为您延长 72 小时有效期，请查看下方审核说明并前往应用页补充提交。"
            )
            accent = "#D97706"
            cta1 = ("前往补充证明材料", claim_url)
            cta2 = None
            notice_txt = ""
        elif event == "revoked":
            eyebrow = "QMART 认领权属撤销通知"
            subject = f"通知：「{app_name}」的开发者认领已被管理员撤销"
            headline = f"「{app_name}」的认领状态已被撤销"
            intro = f"管理员已撤销先前对「{app_name}」的认领记录并恢复原归属。如有异议，请直接回复此邮件联系管理员仲裁。"
            accent = "#DC2626"
            cta1 = ("查看应用详情页", app_url)
            cta2 = None
            notice_txt = ""
        else:
            eyebrow = "QMART 认领审核结果"
            subject = f"「{app_name}」的开发者认领申请未通过审核"
            headline = f"「{app_name}」认领申请已被驳回"
            intro = (
                f"很遗憾，您提交的「{app_name}」认领申请因现有权属证明不足或未通过核验已被驳回。"
                "请参考下方审核说明，您随时可改用 GitHub 文件 / Release / DNS TXT 或备齐证明后重新发起。"
            )
            accent = "#DC2626"
            cta1 = ("前往重新发起认领", claim_url)
            cta2 = None
            notice_txt = ""
        rows = [
            ("应用名称", app_name),
            ("应用包名", bundle_name),
            ("验证方式", method),
            ("审核说明", review_note or "-"),
        ]
        closing = f"如有任何疑问，直接回复此邮件或联系 {support_email} 即可。"
        footer = f"此邮件由 Qmart ({base}) 发送给认领申请人。"

    notice_html = (
        f'<div style="padding:12px 14px;border-radius:10px;background:#F0FDF4;border:1px solid #BBF7D0;'
        f'font-size:13px;line-height:1.65;color:#166534;">{escape(notice_txt)}</div>'
        if notice_txt
        else ""
    )
    html = _wrap_claim_email_html(
        lang=lang,
        eyebrow=eyebrow,
        headline=headline,
        greeting=greeting,
        intro=intro,
        rows=rows,
        notice_html=notice_html,
        cta_primary=cta1,
        cta_secondary=cta2,
        closing=closing,
        footer=footer,
        accent=accent,
    )
    text_lines = [
        headline,
        "",
        greeting,
        intro,
        "",
        *[f"- {k}: {v}" for k, v in rows if v],
        "",
        f"{cta1[0]}: {cta1[1]}",
        *([f"{cta2[0]}: {cta2[1]}"] if cta2 else []),
        "",
        closing,
        footer,
    ]
    return RenderedEmail(
        locale=lang,
        subject=subject,
        preheader=intro[:120],
        html=html,
        text="\n".join(text_lines),
    )

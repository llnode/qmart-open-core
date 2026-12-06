"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import StoreShell from "@/components/StoreShell";
import { AxIcon } from "@/components/UiControls";
import { useI18n } from "@/lib/i18n";

export type LegalEdition = "qmart" | "open_core";
export type LegalDocType = "terms" | "privacy";

const EFFECTIVE_DATE_ZH = "2026 年 12 月 6 日";
const EFFECTIVE_DATE_EN = "December 6, 2026";
const LEGAL_EMAIL = "legal@qabc.net";
const PRIVACY_EMAIL = "privacy@qabc.net";

export default function LegalDocumentsView({
  edition,
  docType,
}: {
  edition: LegalEdition;
  docType: LegalDocType;
}) {
  const { locale, t } = useI18n();
  const [langOverride, setLangOverride] = useState<"zh" | "en" | null>(null);

  useEffect(() => {
    setLangOverride(null);
  }, [locale]);

  const isZh = langOverride ? langOverride === "zh" : locale.startsWith("zh");
  const isOpenCore = edition === "open_core";
  const isTerms = docType === "terms";

  const title = isOpenCore
    ? isTerms
      ? isZh
        ? "Qmart Open Core 使用条款"
        : "Qmart Open Core Terms of Service"
      : isZh
        ? "Qmart Open Core 隐私政策"
        : "Qmart Open Core Privacy Policy"
    : isTerms
      ? isZh
        ? "Qmart 使用条款"
        : "Qmart Terms of Service"
      : isZh
        ? "Qmart 隐私政策"
        : "Qmart Privacy Policy";

  const lead = isOpenCore
    ? isZh
      ? "适用于面向全球用户（含中国大陆与海外地区）提供的 Apache-2.0 开源应用目录客户端 Qmart Open Core（org.qmart.opencore）及对应开放 API。本版本不含签名与侧载代码，商用鸿蒙端仅按用户 IP 区域匹配并跳转华为官方 AppGallery / AppTest，OpenHarmony / Oniro 端支持原生签名包安装。"
      : "Applies to Qmart Open Core (org.qmart.opencore) and its open catalog APIs, offered globally (including Mainland China and international regions) under Apache-2.0 governance. This edition contains zero signing or sideloading code: on commercial HarmonyOS it exclusively links to regionally available Huawei AppGallery / AppTest listings matched by IP region, and on OpenHarmony / Eclipse Oniro it supports natively signed releases."
    : isZh
      ? "适用于 Qmart 鸿蒙原生客户端（com.cex.qmart）、Qmart 网页目录（mart.qabc.net）及相关服务。重要声明：Qmart 明确不向中国大陆地区用户提供服务；中国大陆用户请使用面向全球合规的 Qmart Open Core 或华为官方应用市场。"
      : "Applies to the Qmart native client (com.cex.qmart), web catalog (mart.qabc.net), and related services. IMPORTANT NOTICE: Qmart does NOT provide services to users located in Mainland China (CN). Users in Mainland China should instead use Qmart Open Core or Huawei AppGallery.";

  return (
    <StoreShell activeNav={docType === "terms" ? "terms" : "privacy"}>
      <div className="privacy-page">
        {/* Top Hero Card */}
        <section className="panel privacy-hero">
          <div className="panel-body privacy-hero-body">
            <div className="privacy-hero-top">
              <Link href="/" className="icon-button" style={{ height: 32 }}>
                <AxIcon name="arrowLeft" size={14} />
                <span>{t("backToStore")}</span>
              </Link>

              <div className="segmented" role="group" aria-label="Document language">
                <button
                  type="button"
                  className={isZh ? "active" : ""}
                  onClick={() => setLangOverride("zh")}
                >
                  简体中文
                </button>
                <button
                  type="button"
                  className={!isZh ? "active" : ""}
                  onClick={() => setLangOverride("en")}
                >
                  English
                </button>
              </div>
            </div>

            {/* Edition & Document Switcher */}
            <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginTop: 4 }}>
              <Link
                href="/terms"
                className={`button ${!isOpenCore && isTerms ? "button-primary" : ""}`}
                style={{ height: 30, fontSize: 12 }}
              >
                {isZh ? "Qmart 使用条款" : "Qmart Terms"}
              </Link>
              <Link
                href="/privacy"
                className={`button ${!isOpenCore && !isTerms ? "button-primary" : ""}`}
                style={{ height: 30, fontSize: 12 }}
              >
                {isZh ? "Qmart 隐私政策" : "Qmart Privacy"}
              </Link>
              <Link
                href="/open-core/terms"
                className={`button ${isOpenCore && isTerms ? "button-primary" : ""}`}
                style={{ height: 30, fontSize: 12 }}
              >
                {isZh ? "Qmart Open Core 使用条款" : "Open Core Terms"}
              </Link>
              <Link
                href="/open-core/privacy"
                className={`button ${isOpenCore && !isTerms ? "button-primary" : ""}`}
                style={{ height: 30, fontSize: 12 }}
              >
                {isZh ? "Qmart Open Core 隐私政策" : "Open Core Privacy"}
              </Link>
              <Link href="/dmca" className="button" style={{ height: 30, fontSize: 12 }}>
                {isZh ? "DMCA / 侵权下架通道" : "DMCA / Takedown"}
              </Link>
            </div>

            <div className="privacy-hero-identity">
              <div className="squircle privacy-hero-logo has-img">
                <img src="/qmart-logo.png" alt="Qmart" />
              </div>
              <div style={{ minWidth: 0, flex: 1 }}>
                <div className="privacy-badge-row">
                  <span className="privacy-pill privacy-pill-blue">
                    <AxIcon name="shield" size={13} />
                    {isOpenCore
                      ? isZh
                        ? "全球合规开源版 · Apache-2.0"
                        : "Global Open Edition · Apache-2.0"
                      : isZh
                        ? "海外独立工具版 · 不向中国大陆提供服务"
                        : "International Edition · Not Available in Mainland China"}
                  </span>
                  <span className="privacy-pill">
                    {isZh ? `生效及更新日期：${EFFECTIVE_DATE_ZH}` : `Effective & Updated: ${EFFECTIVE_DATE_EN}`}
                  </span>
                </div>
                <h1 className="privacy-title">{title}</h1>
                <p className="privacy-lead">{lead}</p>
              </div>
            </div>

            {/* Jurisdictional / Service Scope Banner */}
            {!isOpenCore ? (
              <div
                style={{
                  padding: "12px 14px",
                  borderRadius: 12,
                  border: "1px solid rgba(220, 38, 38, 0.35)",
                  background: "rgba(220, 38, 38, 0.08)",
                  fontSize: 13,
                  lineHeight: 1.65,
                }}
              >
                <strong>
                  {isZh
                    ? "重要地域声明（中国大陆不适用）："
                    : "IMPORTANT TERRITORIAL EXCLUSION (MAINLAND CHINA): "}
                </strong>
                {isZh ? (
                  <>
                    Qmart（<code>com.cex.qmart</code>）<strong>明确不向中国大陆地区（CN）用户提供服务</strong>。如果您位于中国大陆，请立即停止使用 Qmart，并改用面向全球（含中国大陆）合规运营、仅跳转官方商店/邀测渠道的{" "}
                    <Link href="/open-core/terms" style={{ color: "var(--blue)", textDecoration: "underline" }}>
                      Qmart Open Core
                    </Link>{" "}
                    或华为官方应用市场（AppGallery）。
                  </>
                ) : (
                  <>
                    Qmart (<code>com.cex.qmart</code>) <strong>does NOT provide services to users located in Mainland China (CN)</strong>. If you are located in Mainland China, you must not access or use Qmart; please use{" "}
                    <Link href="/open-core/terms" style={{ color: "var(--blue)", textDecoration: "underline" }}>
                      Qmart Open Core
                    </Link>{" "}
                    (available globally with regional AppGallery / AppTest links only) or official Huawei AppGallery.
                  </>
                )}
              </div>
            ) : (
              <div
                style={{
                  padding: "12px 14px",
                  borderRadius: 12,
                  border: "1px solid rgba(10, 89, 247, 0.28)",
                  background: "rgba(10, 89, 247, 0.07)",
                  fontSize: 13,
                  lineHeight: 1.65,
                }}
              >
                <strong>
                  {isZh
                    ? "全球合规服务声明："
                    : "GLOBAL AVAILABILITY & REGIONAL COMPLIANCE: "}
                </strong>
                {isZh
                  ? "Qmart Open Core（org.qmart.opencore）面向全球用户（包括中国大陆及海外国家和地区）提供开源应用目录服务。系统基于实时 IP 区域自动匹配并仅加载用户所在国家/地区华为 AppGallery 或 AppTest 合法可用的应用，绝不包含任何个人调试证书签名或无线调试侧载代码。"
                  : "Qmart Open Core (org.qmart.opencore) serves global users, including Mainland China and international jurisdictions. Using real-time IP region resolution, commercial HarmonyOS clients only load apps whose Huawei AppGallery or AppTest channels are available in the user's region, and contain zero personal debug-certificate signing or wireless-debugging sideload code."}
              </div>
            )}

            {/* Key Guarantees Strip */}
            <div className="privacy-highlights">
              <div className="privacy-highlight-item">
                <strong>{isZh ? "7 天 IP 自动清理 + 匿名统计开关" : "7-Day IP Purge & Telemetry Switch"}</strong>
                <span>
                  {isZh
                    ? "遥测终端 IP 满 7 天自动脱敏清空，仅长期保留非个人化国家代码；App 设置页可随时关闭匿名统计并即时清除 IP。"
                    : "Telemetry IPs are automatically purged after 7 days (retaining only non-personal ISO country codes), and can be disabled anytime in Settings."}
                </span>
              </div>
              <div className="privacy-highlight-item">
                <strong>
                  {isOpenCore
                    ? isZh
                      ? "零签名代码 · 仅官方商店/原生开源"
                      : "Zero Signing Code · Official Channels Only"
                    : isZh
                      ? "本机优先 · 零凭证上传"
                      : "On-Device First · Zero Credential Upload"}
                </strong>
                <span>
                  {isOpenCore
                    ? isZh
                      ? "彻底移除签名引擎、AGC 登录与无线调试，仅跳转所在区域可用的 AppGallery / AppTest 或 OpenHarmony 原生签名包。"
                      : "No signing engine, no AGC login, no HDC debugging; only regionally matched AppGallery/AppTest redirects or native OpenHarmony signed packages."
                    : isZh
                      ? "浏览目录免登录；您的个人调试证书、私钥与无线调试端口严格停留在本机，绝不上传至 Qmart 服务器。"
                      : "No account required to browse; signing certificates, private keys, and wireless debug connections remain strictly on your device."}
                </span>
              </div>
              <div className="privacy-highlight-item">
                <strong>{isZh ? "众包版本检测 + DMCA/DSA 通道" : "Crowdsourced Checks & DMCA/DSA"}</strong>
                <span>
                  {isZh
                    ? "客户端开启时直接向公开 GitHub Release 探测版本标签，不托管盗版包；提供标准 DMCA/DSA 侵权投诉与快速下架通道。"
                    : "Clients probe public GitHub Releases on open without hosting pirated binaries; formal DMCA / EU DSA notice-and-takedown available at /dmca."}
                </span>
              </div>
            </div>
          </div>
        </section>

        {/* Document Body */}
        <article className="panel privacy-article">
          <div className="panel-body privacy-article-body">
            {edition === "qmart" && docType === "terms" && (isZh ? <QmartTermsZh /> : <QmartTermsEn />)}
            {edition === "qmart" && docType === "privacy" && (isZh ? <QmartPrivacyZh /> : <QmartPrivacyEn />)}
            {edition === "open_core" && docType === "terms" && (isZh ? <OpenCoreTermsZh /> : <OpenCoreTermsEn />)}
            {edition === "open_core" && docType === "privacy" && (isZh ? <OpenCorePrivacyZh /> : <OpenCorePrivacyEn />)}
          </div>
        </article>
      </div>
    </StoreShell>
  );
}

/* ============================================================================
 * 1. QMART TERMS OF SERVICE (ZH / EN) — EXCLUDES MAINLAND CHINA
 * ============================================================================ */

function QmartTermsZh() {
  return (
    <>
      <section className="privacy-section">
        <h2>1. 协议范围与接受</h2>
        <p>
          欢迎使用 Qmart（包名：<code>com.cex.qmart</code>）原生客户端、Qmart 网页目录（<code>mart.qabc.net</code>）、开发者控制台及配套 API（统称「本服务」）。您下载、安装、访问或使用本服务的任何部分，即表示您已阅读、理解并同意受本《使用条款》及{" "}
          <Link href="/privacy" style={{ color: "var(--blue)" }}>《Qmart 隐私政策》</Link>{" "}
          约束。如您不同意本条款的任何内容，请立即停止访问并卸载 Qmart。
        </p>
      </section>

      <section className="privacy-section">
        <h2>2. 地域限制：明确不向中国大陆地区提供服务</h2>
        <ul>
          <li>
            <strong>明确排除中国大陆（CN）：</strong>Qmart 明确<strong>不向中华人民共和国大陆地区（不包括香港特别行政区、澳门特别行政区及台湾地区）的个人或机构提供服务</strong>。
          </li>
          <li>
            <strong>合规声明与承诺：</strong>您确认并声明您当前不位于中国大陆境内，亦不会为中国大陆境内的大众分发目的使用 Qmart。若您位于中国大陆，请立即停止使用 Qmart，并改用面向全球合规运营的{" "}
            <Link href="/open-core/terms" style={{ color: "var(--blue)" }}>Qmart Open Core</Link>{" "}
            或华为官方应用市场（AppGallery）。
          </li>
          <li>
            <strong>技术与运营限制权：</strong>我们保留根据 IP 地理位置或其他合规信号拒绝、限制或终止来自受限地域访问的权利，且无需就此承担任何赔偿责任。
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>3. 服务性质与第三方独立性声明</h2>
        <ul>
          <li>
            <strong>开源索引与个人开发者工具：</strong>Qmart 是一个面向海外社区的开源应用索引与个人开发调试工具，用于检索开发者公开在 GitHub Releases 等代码托管平台发布的开源鸿蒙软件元数据，并在用户主动操作下辅助调用用户本机合法持有的开发者证书进行本地测试安装。
          </li>
          <li>
            <strong>非华为官方产品：</strong>Qmart 与华为技术有限公司（Huawei Technologies Co., Ltd.）、AppGallery 或 AppGallery Connect（AGC）不存在任何隶属、授权、赞助或合作关系。「HarmonyOS」「AppGallery」等商标归其各自权利人所有。
          </li>
          <li>
            <strong>用户自主合规责任：</strong>您使用本机签名或无线调试工具时，须确保仅使用您本人合法注册的开发者账号与设备，严格遵守华为 AGC 开发者协议、上游软件的开源许可证（如 Apache-2.0、MIT、GPL 等）及您所在司法辖区的全部法律法规。
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>4. 众包版本检测与目录收录规则</h2>
        <ul>
          <li>
            <strong>停止自动全网爬虫：</strong>Qmart 已移除自动发现新应用的网络爬虫。新应用仅通过开发者主动提交、GitHub Actions OIDC 仓库归属认证或社区志愿编辑审核进入目录。
          </li>
          <li>
            <strong>客户端轻量化版本探测：</strong>为减少服务端轮询开销，当您打开 Qmart 或进入应用详情页时，客户端可能直接向目标应用公开的 GitHub Release 订阅源发起单次只读请求，并在发现新版本标签时仅将版本号标签上报给 Qmart 服务端。服务端不会信任客户端提交的二进制链接，所有更新均由服务端向绑定仓库进行二次核验与安全审核。
          </li>
          <li>
            <strong>应用内容独立负责：</strong>目录中列出的所有第三方应用、源码、安装包（HAP/APP/HSP）、图标与更新说明均由对应开发者独立发布并承担全部法律责任。Qmart 不对第三方软件的可用性、安全性、兼容性或适销性作任何明示或默示担保。
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>5. 禁止行为与可接受使用政策（AUP）</h2>
        <p>您不得利用本服务从事以下任何行为：</p>
        <ul>
          <li>提交、链接、传播盗版、破解、去授权、篡改签名、冒充官方或侵犯第三方著作权、商标权、商业秘密的软件；</li>
          <li>上传或分发恶意软件、木马、勒索软件、间谍程序、未经授权的后台挖矿程序或侵犯隐私的追踪代码；</li>
          <li>利用个人调试证书绕过商业软件付费机制、向公众商业化兜售企业/调试签名分发服务，或规避所在司法辖区的强制监管要求；</li>
          <li>对本服务实施自动化高频抓取、DDoS 攻击、刷评分/刷评论、伪造开发者认领或绕过内容安全审核机制；</li>
          <li>在应用简介、截图、更新日志或用户评论中发布色情淫秽、极端暴力、仇恨骚扰、欺诈钓鱼或任何违法有害信息。</li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>6. 开发者认领、开源许可与知识产权保护（DMCA / EU DSA）</h2>
        <ul>
          <li>
            <strong>开发者认领与下架权：</strong>任何应用原作者均可通过 GitHub Actions OIDC、仓库文件挑战码、DNS TXT 或官方邮箱核验认领其应用页面，随时编辑、更新或请求下架其作品索引。
          </li>
          <li>
            <strong>侵权通知与移除通道：</strong>我们尊重全球知识产权，遵循美国《数字千年版权法》（DMCA, 17 U.S.C. § 512）及欧盟《数字服务法》（EU DSA）通知与行动机制。如您认为目录中某项内容侵犯您的著作权、商标权或其他合法权益，请通过{" "}
            <Link href="/dmca" style={{ color: "var(--blue)" }}>在线 DMCA / 侵权下架通道（/dmca）</Link>{" "}
            或发送邮件至 <code>{LEGAL_EMAIL}</code> 提交正式通知。我们将在核实后及时采取移除链接或下架措施，并保留向重复侵权账号终止服务的权利。
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>7. 免责声明与责任限制</h2>
        <ul>
          <li>
            本服务按「现状（AS IS）」与「现有可用（AS AVAILABLE）」基础提供，不提供任何形式的明示、默示或法定保证（包括但不限于适销性、特定用途适用性、不侵权及持续无中断运行的保证）。
          </li>
          <li>
            使用本机签名、无线调试（HDC）或安装第三方未上架软件可能存在设备兼容性、数据丢失或账号风控风险，您应自行备份重要数据并完全承担使用风险。
          </li>
          <li>
            在适用法律允许的最大范围内，Qmart 维护者、贡献者及运营主体在任何情况下均不对任何间接、附带、特殊、惩罚性或后果性损害（包括利润损失、数据丢失、业务中断或设备损坏）承担责任；即便承担直接责任，累计赔偿总额亦不超过您在争议发生前 12 个月内就本服务实际向我们支付的费用（对于免费服务，以 50 美元为上限）。
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>8. 条款变更、终止与法律适用</h2>
        <p>
          我们有权根据业务调整或法律合规要求修订本条款，并在网页端显著标注最新生效日期。修订后继续使用本服务即视为接受更新后的条款。如本条款任何条款被认定为无效或不可执行，不影响其余条款的完整效力。若您就本条款有任何疑问，请联系 <code>{LEGAL_EMAIL}</code>。
        </p>
      </section>
    </>
  );
}

function QmartTermsEn() {
  return (
    <>
      <section className="privacy-section">
        <h2>1. Scope &amp; Acceptance of Terms</h2>
        <p>
          These Terms of Service (&quot;Terms&quot;) govern your access to and use of the Qmart native client (<code>com.cex.qmart</code>), the Qmart web catalog (<code>mart.qabc.net</code>), the Developer Console, and associated APIs (collectively, the &quot;Service&quot;). By downloading, installing, accessing, or using any part of the Service, you agree to be bound by these Terms and the{" "}
          <Link href="/privacy" style={{ color: "var(--blue)" }}>Qmart Privacy Policy</Link>. If you do not agree, do not use the Service.
        </p>
      </section>

      <section className="privacy-section">
        <h2>2. Territorial Exclusion: Not Provided in Mainland China (CN)</h2>
        <ul>
          <li>
            <strong>Explicit Exclusion of Mainland China:</strong> Qmart is <strong>NOT offered, operated, or made available to individuals or entities located in Mainland China</strong> (the People&apos;s Republic of China, excluding Hong Kong SAR, Macao SAR, and Taiwan).
          </li>
          <li>
            <strong>User Representation:</strong> By using Qmart, you represent and warrant that you are not physically located in Mainland China and are not using Qmart to distribute software to end users in Mainland China. Users in Mainland China must discontinue use of Qmart immediately and instead use{" "}
            <Link href="/open-core/terms" style={{ color: "var(--blue)" }}>Qmart Open Core</Link>{" "}
            (available globally with regional AppGallery / AppTest redirects only) or official Huawei AppGallery.
          </li>
          <li>
            <strong>Right to Restrict Access:</strong> We reserve the right to block, restrict, or terminate access from excluded territories based on IP geolocation or other compliance signals without liability.
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>3. Nature of Service &amp; Non-Affiliation</h2>
        <ul>
          <li>
            <strong>Open Directory &amp; Personal Developer Utility:</strong> Qmart indexes publicly published open-source HarmonyOS software metadata (such as GitHub Releases) and provides on-device developer/testing utilities that operate strictly with the user&apos;s own legitimately obtained developer credentials.
          </li>
          <li>
            <strong>No Official Affiliation:</strong> Qmart is an independent community project and is NOT affiliated with, endorsed by, sponsored by, or authorized by Huawei Technologies Co., Ltd., Huawei AppGallery, or AppGallery Connect (AGC). All trademarks belong to their respective owners.
          </li>
          <li>
            <strong>User Compliance Responsibility:</strong> You are solely responsible for ensuring that your use of local signing or wireless debugging complies with your Huawei developer agreement, upstream open-source licenses, and all applicable laws in your jurisdiction.
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>4. Crowdsourced Release Checks &amp; Third-Party Listings</h2>
        <ul>
          <li>
            <strong>No Automated Discovery Crawling:</strong> Qmart has removed automated new-app discovery crawlers. Listings enter the catalog only through developer submissions, GitHub Actions OIDC verification, or volunteer editorial review.
          </li>
          <li>
            <strong>Client-Initiated Release Tag Probing:</strong> When opening Qmart or an app detail page, the client may perform a single read-only request directly to the app&apos;s public GitHub Release feed and report a newly observed tag name to Qmart. The server never trusts client-provided binary URLs and always verifies releases authoritatively against the bound repository.
          </li>
          <li>
            <strong>Third-Party Software Disclaimer:</strong> All third-party binaries, source repositories, icons, and release notes are published by their respective independent developers. Qmart makes no warranties regarding third-party software safety, compatibility, or legality.
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>5. Acceptable Use Policy (AUP)</h2>
        <p>You agree NOT to use the Service to:</p>
        <ul>
          <li>Submit, link, or distribute pirated, cracked, tampered, impersonating, or copyright/trademark-infringing software;</li>
          <li>Distribute malware, trojans, spyware, ransomware, cryptojackers, or deceptive tracking software;</li>
          <li>Resell or operate commercial signing/sideloading services using personal debugging certificates, or circumvent lawful regional controls;</li>
          <li>Scrape, DDoS, manipulate ratings/reviews, hijack developer claims, or bypass automated safety moderation;</li>
          <li>Post obscene, abusive, fraudulent, or illegal content in listings, media, release notes, or user reviews.</li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>6. Developer Ownership Claims &amp; DMCA / EU DSA Takedowns</h2>
        <p>
          Rightful developers may claim or request removal of their app listings at any time via GitHub Actions OIDC, repository challenge verification, or DNS TXT. For copyright, trademark, or unlawful content notices under the U.S. Digital Millennium Copyright Act (17 U.S.C. § 512) or EU Digital Services Act (DSA), please submit a notice via our{" "}
          <Link href="/dmca" style={{ color: "var(--blue)" }}>DMCA &amp; Takedown Portal (/dmca)</Link>{" "}
          or email <code>{LEGAL_EMAIL}</code>. We act expeditiously on valid notices and maintain a repeat-infringer termination policy.
        </p>
      </section>

      <section className="privacy-section">
        <h2>7. Disclaimers &amp; Limitation of Liability</h2>
        <p>
          THE SERVICE IS PROVIDED &quot;AS IS&quot; AND &quot;AS AVAILABLE&quot; WITHOUT WARRANTIES OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE, OR NON-INFRINGEMENT. TO THE MAXIMUM EXTENT PERMITTED BY LAW, QMART MAINTAINERS AND CONTRIBUTORS SHALL NOT BE LIABLE FOR ANY INDIRECT, INCIDENTAL, SPECIAL, CONSEQUENTIAL, OR PUNITIVE DAMAGES, OR LOSS OF DATA, PROFITS, OR DEVICE FUNCTIONALITY. TOTAL AGGREGATE LIABILITY SHALL NOT EXCEED THE GREATER OF FEES PAID BY YOU IN THE PRIOR 12 MONTHS OR USD $50.
        </p>
      </section>

      <section className="privacy-section">
        <h2>8. Amendments, Severability &amp; Contact</h2>
        <p>
          We may update these Terms from time to time by posting a revised effective date. Continued use constitutes acceptance. If any provision is held unenforceable, the remaining provisions remain in full force. Contact: <code>{LEGAL_EMAIL}</code>.
        </p>
      </section>
    </>
  );
}

/* ============================================================================
 * 2. QMART PRIVACY POLICY (ZH / EN) — EXCLUDES MAINLAND CHINA
 * ============================================================================ */

function QmartPrivacyZh() {
  return (
    <>
      <section className="privacy-section">
        <h2>1. 适用范围与地域说明</h2>
        <p>
          本《隐私政策》适用于 Qmart 原生客户端（<code>com.cex.qmart</code>）、Qmart 网页端（<code>mart.qabc.net</code>）及配套后端 API。<strong>请特别注意：Qmart 不向中国大陆地区（CN）用户提供服务</strong>；若您位于中国大陆，请改用面向全球合规运营的{" "}
          <Link href="/open-core/privacy" style={{ color: "var(--blue)" }}>Qmart Open Core（隐私政策）</Link>。
        </p>
      </section>

      <section className="privacy-section">
        <h2>2. 我们收集的信息及最小化原则</h2>
        <ul>
          <li>
            <strong>免登录浏览：</strong>浏览应用列表、查看详情、下载公开开源安装包均无需注册或登录 Qmart 账号。
          </li>
          <li>
            <strong>匿名运行统计（可在设置页随时关闭）：</strong>在开启「匿名统计」开关时，客户端会在启动时发送一次匿名心跳，仅包含随机生成的本地安装 ID（<code>client_id</code>）、设备形态（phone/tablet/pc_2in1）、应用版本号、系统版本、语言设置，以及网络请求经过网关时识别的<strong>终端 IP 地址</strong>与<strong>ISO-3166-1 两位国家/地区代码</strong>（<code>country_code</code>）。
          </li>
          <li>
            <strong>7 天 IP 自动脱敏清理策略：</strong>服务端对 <code>client_installs.last_ip</code> 实行严格的<strong>7 天滚动自动清理策略</strong>（系统每 6 小时及统计读取时自动执行清空），超过 7 天的原始终端 IP 将被永久清空置空，<strong>仅长期保留非个人化的国家/地区代码（country_code）</strong>用于统计全球各国家/地区的活跃分布与镜像调度。
          </li>
          <li>
            <strong>即时关闭与清除（Opt-Out）：</strong>您随时可在 Qmart App「设置 → 隐私与安全 → 匿名统计」中关闭开关。关闭后，客户端将立即停止后续所有统计上报，并向服务端发送 <code>POST /api/v1/telemetry/opt-out</code> 请求，<strong>即时清除您该设备已存储的终端 IP 记录</strong>。
          </li>
          <li>
            <strong>客户端众包版本探测：</strong>当您打开 App 或进入某开源应用详情页时，客户端可能直接向该应用公开的 GitHub <code>releases.atom</code> 发起单次只读请求以检测新版本标签。该请求由您的设备直接访问 GitHub（适用 GitHub 隐私政策），Qmart 仅接收公开版本号标签，不采集您的 GitHub 账号或凭证。
          </li>
          <li>
            <strong>绝不上传的本机敏感数据：</strong>华为开发者 AGC 登录会话、调试证书、私钥、HAP 签名产物及本机无线调试端口（HDC）均<strong>100% 在您设备本地完成</strong>，绝不上传至 Qmart 服务器。我们不收集 IMEI、序列号（SN）、OAID、通讯录、短信、精确 GPS 位置、相机或麦克风数据。
          </li>
          <li>
            <strong>开发者账号与社区评价：</strong>仅当您主动注册开发者账号、提交应用/认领、发表评分评论或提交 DMCA/DSA 下架通知时，我们才会收集您主动填写的邮箱、用户名、加密存储的密码哈希、提交内容及必要的审核日志。
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>3. 第三方基础设施与子处理者</h2>
        <ul>
          <li><strong>Cloudflare：</strong>提供 CDN、HTTPS 加密传输、DDoS 防护及边缘国家代码识别（<code>CF-IPCountry</code>）。</li>
          <li><strong>GitHub：</strong>托管上游开源应用源码与公开 Release 资产，下载及版本探测直接访问 GitHub 公共域名。</li>
          <li><strong>可选更新推送（MeoW / WebPush）：</strong>仅当您主动开启更新提醒并填写 MeoW 昵称或浏览器 Push 订阅时，服务端才会向您指定的推送通道发送新版本通知，随时可一键解绑删除。</li>
          <li><strong>零广告与零数据售卖：</strong>本服务不集成任何第三方广告、归因或跨应用追踪 SDK，亦绝不出售、出租或交易您的任何个人信息。</li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>4. 数据保存期限</h2>
        <ul>
          <li><strong>遥测终端 IP（last_ip）：</strong>最长保存 <strong>7 天</strong>，到期自动清空；关闭匿名统计时即时清空。</li>
          <li><strong>去标识化国家/地区聚合统计（country_code）：</strong>长期保留用于版本覆盖与基础设施优化。</li>
          <li><strong>开发者账号与公开目录/审核审计日志：</strong>在账号存续期间保留；您可随时申请注销账号并删除关联个人资料（法律法规要求留存的侵权/安全审计记录除外）。</li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>5. 您的隐私权利（GDPR / UK GDPR / CCPA-CPRA）</h2>
        <p>根据您所在司法辖区的适用数据保护法律（包括欧盟/英国 GDPR、美国加州 CCPA/CPRA 等），您享有以下权利：</p>
        <ul>
          <li>访问、获取副本、更正或要求删除我们持有的您的个人数据；</li>
          <li>随时撤回同意（包括在 App 内一键关闭匿名统计并即时清除 IP）；</li>
          <li>限制或反对基于合法利益的数据处理，以及数据可携带权；</li>
          <li>确认我们<strong>不出售（Do Not Sell）</strong>且<strong>不用于跨上下文行为广告共享（Do Not Share）</strong>您的个人信息；</li>
          <li>向您所在地区的数据保护监管机构提出申诉的权利。</li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>6. 未成年人保护、数据安全与联系我们</h2>
        <p>
          本服务不面向 13 周岁（欧盟部分地区为 16 周岁）以下儿童。我们采用全站 TLS/HTTPS 加密传输、强哈希密码存储与最小权限隔离措施保护数据安全。如需行使隐私权利或咨询任何隐私问题，请发邮件至 <code>{PRIVACY_EMAIL}</code>，我们将在 15 个工作日内响应。
        </p>
      </section>
    </>
  );
}

function QmartPrivacyEn() {
  return (
    <>
      <section className="privacy-section">
        <h2>1. Scope &amp; Territorial Notice</h2>
        <p>
          This Privacy Policy explains how Qmart (<code>com.cex.qmart</code>), the Qmart WebStore (<code>mart.qabc.net</code>), and its APIs handle data. <strong>Qmart does NOT provide services to users in Mainland China (CN).</strong> Users located in Mainland China should review and use{" "}
          <Link href="/open-core/privacy" style={{ color: "var(--blue)" }}>Qmart Open Core</Link> instead.
        </p>
      </section>

      <section className="privacy-section">
        <h2>2. Data Minimization &amp; What We Process</h2>
        <ul>
          <li>
            <strong>No Account Required to Browse:</strong> You can browse the catalog and download open-source packages without creating an account.
          </li>
          <li>
            <strong>Optional Anonymous Telemetry (Toggleable in Settings):</strong> When the in-app &quot;Anonymous Telemetry&quot; switch is enabled, the client sends a lightweight launch heartbeat containing a random install UUID (<code>client_id</code>), device form factor, app version, OS version, locale, and the transient <strong>client IP address</strong> + <strong>ISO-3166-1 alpha-2 country code</strong> (<code>country_code</code>).
          </li>
          <li>
            <strong>Strict 7-Day Automatic IP Purge:</strong> Stored terminal IP addresses (<code>last_ip</code>) are <strong>automatically anonymized and purged after 7 days</strong> by our background privacy maintenance job (and upon stats retrieval). Only the non-personal 2-letter <code>country_code</code> is retained long-term for regional distribution analytics.
          </li>
          <li>
            <strong>Instant Opt-Out &amp; Scrubbing:</strong> You may disable &quot;Anonymous Telemetry&quot; at any time in Qmart Settings. Disabling the switch stops future heartbeats and sends <code>POST /api/v1/telemetry/opt-out</code> to immediately erase any stored IP address for your install ID.
          </li>
          <li>
            <strong>Crowdsourced GitHub Release Tag Probing:</strong> On launch or app detail open, the client may issue a single read-only request directly to the app&apos;s public GitHub <code>releases.atom</code> feed and notify Qmart of newly observed tag names only. No GitHub credentials are accessed or transmitted.
          </li>
          <li>
            <strong>Strictly On-Device Data (Never Uploaded):</strong> Huawei AGC login sessions, signing certificates, private keys, signed packages, and local wireless debugging (HDC) ports remain <strong>100% on your device</strong>. We never collect IMEI, serial numbers, OAID, contacts, precise GPS location, camera, or microphone data.
          </li>
          <li>
            <strong>Developer Accounts, Reviews &amp; Takedown Notices:</strong> Only when you register an account, submit/claim an app, post a review, or submit a DMCA/DSA notice do we store the email, username, salted password hash, and submission records you provide.
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>3. Sub-Processors &amp; Zero Data Sales</h2>
        <ul>
          <li><strong>Cloudflare:</strong> CDN, TLS termination, DDoS protection, and edge country resolution (<code>CF-IPCountry</code>).</li>
          <li><strong>GitHub:</strong> Upstream open-source release hosting queried directly by clients and verified by the server.</li>
          <li><strong>Optional Push Channels (MeoW / WebPush):</strong> Used strictly when you opt in to update alerts and deletable with one click.</li>
          <li><strong>Zero Ads &amp; Zero Sale of Personal Data:</strong> We embed zero third-party ad/attribution SDKs and never sell or share personal information for cross-context behavioral advertising.</li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>4. Retention Schedule</h2>
        <ul>
          <li><strong>Telemetry IP (<code>last_ip</code>):</strong> Maximum <strong>7 days</strong> (auto-purged), or immediately upon opt-out.</li>
          <li><strong>Aggregated Country Code (<code>country_code</code>):</strong> Retained indefinitely as non-personal regional telemetry.</li>
          <li><strong>Developer Accounts &amp; Moderation/DMCA Records:</strong> Retained while the account is active or as required by legal compliance and abuse prevention.</li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>5. Your Rights (GDPR / UK GDPR / CCPA-CPRA)</h2>
        <p>
          Depending on your jurisdiction, you have the right to access, correct, delete, export, or restrict processing of your personal data, withdraw consent at any time (including via the in-app telemetry toggle), opt out of data sales/sharing (none occur), and lodge a complaint with your supervisory authority.
        </p>
      </section>

      <section className="privacy-section">
        <h2>6. Children&apos;s Privacy &amp; Contact</h2>
        <p>
          The Service is not directed to children under 13 (or 16 where required by EU law). For privacy requests or data erasure inquiries, email <code>{PRIVACY_EMAIL}</code>. We respond within 15 business days.
        </p>
      </section>
    </>
  );
}

/* ============================================================================
 * 3. QMART OPEN CORE TERMS OF SERVICE (ZH / EN) — GLOBAL (INCLUDES CN)
 * ============================================================================ */

function OpenCoreTermsZh() {
  return (
    <>
      <section className="privacy-section">
        <h2>1. 适用范围与全球合规服务定位</h2>
        <p>
          本《使用条款》适用于面向<strong>全球用户（包括中国大陆及海外国家和地区）</strong>提供的开源应用目录项目 <strong>Qmart Open Core</strong>（客户端包名：<code>org.qmart.opencore</code>、开源仓库 <code>llnode/qmart-open-core</code> 及对应 <code>edition=open_core</code> 开放目录 API，统称「Open Core 服务」）。使用本服务即表示您同意受本条款与{" "}
          <Link href="/open-core/privacy" style={{ color: "var(--blue)" }}>《Qmart Open Core 隐私政策》</Link>{" "}
          约束。
        </p>
      </section>

      <section className="privacy-section">
        <h2>2. 零侧载签名与官方渠道分发边界</h2>
        <ul>
          <li>
            <strong>彻底移除签名与侧载代码：</strong>Qmart Open Core 在架构与源码层面<strong>完全不包含</strong>个人调试证书申请、AGC 登录、HAP 重签名、包编辑器（AppGalleryGrab）及无线调试（HDC）功能或任何底层 C++/Rust 签名模块。
          </li>
          <li>
            <strong>商用鸿蒙（HarmonyOS）仅跳转官方渠道：</strong>在商用鸿蒙设备上，Open Core 仅作为开源应用发现与信息目录，所有获取操作均<strong>仅跳转至华为官方应用市场（AppGallery）或华为官方应用尝鲜/邀测页面（AppTest）</strong>，应用的审核、备案、签名与安装均由华为官方平台依法完成。
          </li>
          <li>
            <strong>OpenHarmony / Eclipse Oniro 原生开源生态：</strong>在开源鸿蒙（OpenHarmony）及 Eclipse Oniro 等开放操作系统上，Open Core 额外支持检索并安装开发者或社区依法原生签名的开源软件包。
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>3. 基于用户 IP 的区域合规加载机制</h2>
        <ul>
          <li>
            <strong>按区域精确匹配：</strong>为确保全球各法域（含中国大陆、欧盟、北美、亚太等）合规运营，Open Core 服务端会根据您访问时的网络 IP 实时识别所在国家/地区代码，<strong>仅加载并展示在您当前所在国家/地区华为 AppGallery 或 AppTest 可用的应用及对应官方链接</strong>。
          </li>
          <li>
            <strong>禁止规避区域策略：</strong>您不得通过伪造请求头或恶意代理干扰区域合规校验，也不得将 Open Core 目录用于向不适用地区分发受限制软件。
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>4. Apache-2.0 开源治理、DCO 与社区自治</h2>
        <ul>
          <li>
            <strong>Apache-2.0 许可：</strong>Qmart Open Core 源代码遵循 Apache License 2.0 公开发布，配齐 <code>LICENSE</code>、<code>NOTICE</code>、<code>GOVERNANCE.md</code>、<code>CONTRIBUTING.md</code> 与 <code>DCO.txt</code>。所有代码贡献须附带开发者原创性声明（<code>Signed-off-by</code>）。
          </li>
          <li>
            <strong>GitHub Actions OIDC 无密钥认领：</strong>开源应用维护者可通过 GitHub Actions OIDC 令牌零密钥证明仓库归属，自主维护应用介绍、AppGallery / AppTest 官方链接及可用国家/地区列表。
          </li>
          <li>
            <strong>社区志愿审核与透明审计：</strong>社区志愿者遵循公开审核准则审查目录元数据，所有审核及编辑操作均留存不可篡改审计日志，且不篡改原作者归属。
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>5. 众包版本提示与知识产权通知-删除机制（DMCA / EU DSA / 中国民法典）</h2>
        <ul>
          <li>
            <strong>零自动新应用爬虫：</strong>Open Core 不运行全网自动抓取新应用的爬虫。客户端打开应用或详情页时可单次直连公开 GitHub Release 探测最新版本号并上报标签提示，由服务端权威核验。
          </li>
          <li>
            <strong>全球通知-删除通道：</strong>我们严格遵循《中华人民共和国民法典》第 1195 条、美国 DMCA（17 U.S.C. § 512）及欧盟《数字服务法》（DSA）的通知与移除机制。任何权利人或公众如发现侵权、违法违规或安全风险链接，均可通过{" "}
            <Link href="/dmca" style={{ color: "var(--blue)" }}>/dmca 在线侵权与合规投诉通道</Link>{" "}
            或邮件 <code>{LEGAL_EMAIL}</code> 提交通知，我们将依法及时审核并下架相关条目。
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>6. 禁止行为、免责声明与责任限制</h2>
        <p>
          您不得利用 Open Core 提交违法违规、侵权、恶意软件、色情低俗或虚假冒充链接，不得恶意刷屏或攻击目录基础设施。本开源目录按「现状」提供，我们不对华为 AppGallery / AppTest 第三方页面可用性或第三方开源软件本身承担担保责任。在法律允许范围内，维护者与社区贡献者不对间接、附带或后果性损失承担责任。
        </p>
      </section>
    </>
  );
}

function OpenCoreTermsEn() {
  return (
    <>
      <section className="privacy-section">
        <h2>1. Global Scope &amp; Acceptance</h2>
        <p>
          These Terms of Service govern your use of <strong>Qmart Open Core</strong> (<code>org.qmart.opencore</code>, open-source repository <code>llnode/qmart-open-core</code>, and the <code>edition=open_core</code> catalog APIs). Qmart Open Core is provided <strong>globally, including users in Mainland China and international jurisdictions</strong>. By accessing or using Qmart Open Core, you agree to these Terms and the{" "}
          <Link href="/open-core/privacy" style={{ color: "var(--blue)" }}>Qmart Open Core Privacy Policy</Link>.
        </p>
      </section>

      <section className="privacy-section">
        <h2>2. Zero Signing / Official Store Redirect Architecture</h2>
        <ul>
          <li>
            <strong>No Signing or Sideloading Code:</strong> Qmart Open Core contains <strong>zero</strong> personal debug-certificate signing engines, AGC login flows, package-repacking editors, or HDC wireless debugging modules.
          </li>
          <li>
            <strong>Commercial HarmonyOS — AppGallery &amp; AppTest Only:</strong> On commercial HarmonyOS devices, Qmart Open Core acts purely as an open-source app discovery catalog redirecting users exclusively to official <strong>Huawei AppGallery</strong> or <strong>Huawei AppTest</strong> pages. Review, regulatory filing, signing, and delivery are performed solely by Huawei&apos;s official platform.
          </li>
          <li>
            <strong>OpenHarmony / Eclipse Oniro Native Packages:</strong> On OpenHarmony and Eclipse Oniro builds, Qmart Open Core additionally supports discovering and installing natively signed open-source packages published by developers or community signers.
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>3. IP-Based Regional Availability Filtering</h2>
        <p>
          To maintain compliance across global jurisdictions, Qmart Open Core resolves your country/region from your network IP in real time and <strong>loads only applications whose AppGallery or AppTest links are available in your detected region</strong>. You agree not to tamper with geolocation headers or attempt to bypass regional availability controls.
        </p>
      </section>

      <section className="privacy-section">
        <h2>4. Apache-2.0 Open Governance, DCO &amp; GitHub OIDC Claims</h2>
        <ul>
          <li>
            <strong>Apache-2.0 &amp; DCO:</strong> Source code is released under the Apache License, Version 2.0, accompanied by <code>NOTICE</code>, <code>GOVERNANCE.md</code>, <code>CONTRIBUTING.md</code>, and Developer Certificate of Origin (<code>DCO.txt</code>) enforcement.
          </li>
          <li>
            <strong>GitHub Actions OIDC Ownership Claims:</strong> Maintainers can verify repository ownership without long-lived secrets via GitHub OIDC JWTs to update metadata, AppGallery/AppTest links, and regional availability lists.
          </li>
          <li>
            <strong>Volunteer Moderation &amp; Auditability:</strong> Community volunteers review listings under published guidelines with immutable staff audit logs.
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>5. Notice-and-Takedown (DMCA, EU DSA &amp; PRC Civil Code)</h2>
        <p>
          We maintain a unified global Notice-and-Action channel aligned with the U.S. DMCA (17 U.S.C. § 512), EU Digital Services Act (DSA), and PRC Civil Code Art. 1195. Submit copyright, trademark, security, or unlawful content reports at{" "}
          <Link href="/dmca" style={{ color: "var(--blue)" }}>/dmca</Link> or <code>{LEGAL_EMAIL}</code>. Valid notices are processed expeditiously.
        </p>
      </section>

      <section className="privacy-section">
        <h2>6. Disclaimers &amp; Limitation of Liability</h2>
        <p>
          QMART OPEN CORE IS PROVIDED UNDER APACHE-2.0 ON AN &quot;AS IS&quot; BASIS WITHOUT WARRANTIES OF ANY KIND. MAINTAINERS AND VOLUNTEER CONTRIBUTORS ARE NOT RESPONSIBLE FOR THIRD-PARTY SOFTWARE OR EXTERNAL APP STORE AVAILABILITY AND SHALL NOT BE LIABLE FOR INDIRECT OR CONSEQUENTIAL DAMAGES TO THE MAXIMUM EXTENT PERMITTED BY LAW.
        </p>
      </section>
    </>
  );
}

/* ============================================================================
 * 4. QMART OPEN CORE PRIVACY POLICY (ZH / EN) — GLOBAL (PIPL + GDPR + CCPA)
 * ============================================================================ */

function OpenCorePrivacyZh() {
  return (
    <>
      <section className="privacy-section">
        <h2>1. 适用范围与全球合规承诺（PIPL / GDPR / CCPA）</h2>
        <p>
          本《隐私政策》适用于面向全球用户（含中华人民共和国大陆地区及海外国家和地区）提供的开源应用目录 <strong>Qmart Open Core</strong>（<code>org.qmart.opencore</code> 及 Open Core 目录 API）。我们严格遵循《中华人民共和国个人信息保护法》（PIPL）、欧盟/英国《通用数据保护条例》（GDPR）以及美国《加州消费者隐私法》（CCPA/CPRA）所确立的合法、正当、必要、诚信与数据最小化原则。
        </p>
      </section>

      <section className="privacy-section">
        <h2>2. 我们如何处理 IP 地址与个人信息</h2>
        <ul>
          <li>
            <strong>实时 IP 区域匹配（不长期存储原始 IP）：</strong>当您浏览 Open Core 目录时，服务端仅在内存中或通过边缘网关请求头（如 <code>CF-IPCountry</code>）实时识别您当前网络 IP 所属的 ISO-3166-1 两位国家/地区代码，用于<strong>仅加载您所在区域华为 AppGallery 或 AppTest 可用的应用</strong>。常规目录浏览请求不会将您的原始 IP 写入持久业务数据库。
          </li>
          <li>
            <strong>可选「匿名统计」与 7 天 IP 自动清理：</strong>若您在客户端设置中保持开启「匿名统计」开关，客户端启动时会发送随机生成的匿名安装 ID（<code>client_id</code>）、设备形态、版本号、系统版本、语言、终端 IP 及国家代码。<strong>终端 IP（last_ip）满 7 天将由系统自动脱敏清空</strong>，仅长期保留非个人化的国家/地区代码（<code>country_code</code>）用于全球版本分布统计。
          </li>
          <li>
            <strong>随时关闭并即时清除（Opt-Out）：</strong>您随时可在 App「设置 → 匿名统计」中关闭开关，关闭后客户端立即停止心跳上报并调用 <code>/api/v1/telemetry/opt-out</code> 即时清空您设备的 IP 记录。
          </li>
          <li>
            <strong>客户端众包版本提示：</strong>每次打开 App 或进入详情页时，客户端可单次直接向对应应用的公开 GitHub Release 源发起只读请求，并在发现新版本标签时仅上报公开版本号标签，不采集您的任何个人账号或私密数据。
          </li>
          <li>
            <strong>零敏感权限与零设备硬件标识符：</strong>Qmart Open Core 不申请位置、通讯录、相册、相机、麦克风、蓝牙、无线调试或后台保活权限，不采集 IMEI、OAID、UDID、MAC 地址或硬件序列号，亦不接触任何华为账号或签名密钥。
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>3. 第三方服务、外部跳转与跨境传输说明</h2>
        <ul>
          <li>
            <strong>跳转华为 AppGallery / AppTest：</strong>点击获取应用后，系统将跳转至华为官方应用市场或 AppTest 页面，后续页面及下载行为适用华为隐私声明。
          </li>
          <li>
            <strong>全球基础设施与跨境告知（PIPL 第 38–39 条 / GDPR 第五章）：</strong>作为面向全球开源社区的分布式目录服务，您的最小化匿名统计（或主动提交的开发者账号/DMCA 通知）可能经由 Cloudflare 边缘节点及托管于境外云服务器的 Open Core 目录接口处理。我们仅传输实现服务所必需的最小字段并采用全链路 TLS 加密；您可通过关闭「匿名统计」开关避免任何遥测数据上传。
          </li>
          <li>
            <strong>零广告与零商业画像：</strong>Open Core 为 Apache-2.0 公益开源目录，不含任何商业广告 SDK、第三方统计 SDK 或个性化推荐画像，绝不向第三方出售或共享个人数据。
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>4. 您的个人信息主体权利</h2>
        <p>依据 PIPL、GDPR 及 CCPA/CPRA，您有权：</p>
        <ul>
          <li>查阅、复制、更正、补充或删除您的个人信息；</li>
          <li>随时撤回授权同意（包括一键关闭「匿名统计」并即时清除已记录的 IP）；</li>
          <li>要求对本隐私政策规则进行解释说明，或注销您在目录网站主动创建的开发者账号；</li>
          <li>向主管网信/数据保护监管机构投诉或举报。</li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>5. 未成年人保护与联系方式</h2>
        <p>
          我们高度重视未成年人个人信息保护。若您为未满 14 周岁（中国大陆）或未满当地法定数字同意年龄（13–16 周岁）的未成年人，请在监护人同意和指导下使用本服务。如需行使隐私权利或联系数据保护负责人，请发邮件至 <code>{PRIVACY_EMAIL}</code>，我们将在 15 个工作日内完成核查并答复。
        </p>
      </section>
    </>
  );
}

function OpenCorePrivacyEn() {
  return (
    <>
      <section className="privacy-section">
        <h2>1. Global Compliance Commitment (PIPL, GDPR &amp; CCPA/CPRA)</h2>
        <p>
          This Privacy Policy governs <strong>Qmart Open Core</strong> (<code>org.qmart.opencore</code> and Open Core catalog APIs), provided globally to users in Mainland China and international jurisdictions. We adhere to strict lawfulness, transparency, purpose limitation, and data minimization aligned with the PRC Personal Information Protection Law (PIPL), EU/UK GDPR, and California CCPA/CPRA.
        </p>
      </section>

      <section className="privacy-section">
        <h2>2. How We Process IP Addresses &amp; Minimal Telemetry</h2>
        <ul>
          <li>
            <strong>Real-Time IP Regional Filtering (Ephemeral):</strong> When browsing Qmart Open Core, we resolve your 2-letter ISO country code in memory (via edge headers such as <code>CF-IPCountry</code> or transient lookup) solely to load applications whose Huawei AppGallery or AppTest links are lawfully available in your region. Standard catalog browsing does not persist raw client IP addresses in our application database.
          </li>
          <li>
            <strong>Optional Anonymous Telemetry &amp; 7-Day Automatic IP Purge:</strong> If &quot;Anonymous Telemetry&quot; is left enabled in Settings, the app sends a random install UUID (<code>client_id</code>), form factor, app version, OS version, locale, client IP, and country code on launch. <strong>Raw IP addresses (<code>last_ip</code>) are automatically purged after 7 days</strong>, preserving only the non-personal <code>country_code</code> for aggregate global analytics.
          </li>
          <li>
            <strong>In-App Toggle &amp; Immediate IP Scrubbing:</strong> You can disable &quot;Anonymous Telemetry&quot; anytime in Settings. Turning it off halts future heartbeats and calls <code>POST /api/v1/telemetry/opt-out</code> to scrub your stored IP immediately.
          </li>
          <li>
            <strong>Crowdsourced Release Tag Checks:</strong> On launch or detail open, the client may fetch the public GitHub <code>releases.atom</code> feed for one cataloged repo and report newly observed tag names only.
          </li>
          <li>
            <strong>Zero Sensitive Permissions or Hardware IDs:</strong> Qmart Open Core requests no location, contacts, camera, microphone, storage, or wireless-debugging permissions, collects no IMEI/OAID/UDID/MAC address, and never touches Huawei accounts or signing keys.
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>3. External Store Links, Sub-Processors &amp; Cross-Border Transfers</h2>
        <p>
          Selecting an app redirects you to official Huawei AppGallery or AppTest pages governed by Huawei&apos;s privacy notice. Minimal API traffic transits Cloudflare edge nodes and our Open Core catalog server under TLS encryption. In accordance with PIPL Art. 38–39 and GDPR Chapter V, cross-border transfer is limited strictly to necessary technical fields, and users can disable telemetry completely in Settings. Zero ad SDKs are included, and we never sell personal data.
        </p>
      </section>

      <section className="privacy-section">
        <h2>4. Your Data Subject Rights</h2>
        <p>
          Under PIPL, GDPR, and CCPA/CPRA, you have the right to access, copy, correct, delete, or restrict processing of your personal data, withdraw consent at any time (including disabling telemetry in Settings), request explanations of our rules, and lodge complaints with competent data protection authorities.
        </p>
      </section>

      <section className="privacy-section">
        <h2>5. Minors&apos; Protection &amp; Contact</h2>
        <p>
          Minors under 14 (in Mainland China) or under the applicable digital consent age (13–16 internationally) should use the Service only with guardian consent. Contact our privacy team at <code>{PRIVACY_EMAIL}</code>; we respond within 15 business days.
        </p>
      </section>
    </>
  );
}

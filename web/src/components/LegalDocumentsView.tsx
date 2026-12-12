"use client";

/**
 * Qmart Open Core — Bilingual Terms of Service & Privacy Policy View (`/open-core/terms`, `/open-core/privacy`).
 *
 * Legal-to-Code Parity Invariants:
 * - Mirrors repo-root `TERMS.md` and `PRIVACY.md` across both Simplified Chinese and English views.
 * - Documents all ownership claim methods (`github_oidc`, `github_file`, `github_release`, `dns_txt`,
 *   plus super-admin-reviewed `hap_cert` and `manual`), exact client probe endpoints (Native `releases.atom`
 *   vs Web `/releases/latest`), and exact browser storage keys (`localStorage` vs `sessionStorage`).
 * - Includes explicit self-hoster customization notices so independent Apache-2.0 operators replace
 *   controller identity, sub-processor flags, and contact emails before going live.
 */

import React, { useEffect, useState } from "react";
import Link from "next/link";
import StoreShell from "@/components/StoreShell";
import { AxIcon } from "@/components/UiControls";
import { useI18n } from "@/lib/i18n";

export type LegalEdition = "open_core";
export type LegalDocType = "terms" | "privacy";

const EFFECTIVE_DATE_ZH = "2026 年 12 月 6 日";
const EFFECTIVE_DATE_EN = "December 6, 2026";
const LEGAL_EMAIL = "legal@qabc.net";
const PRIVACY_EMAIL = "privacy@qabc.net";
const SECURITY_EMAIL = "security@qabc.net";

export default function LegalDocumentsView({
  edition = "open_core",
  docType,
}: {
  edition?: LegalEdition;
  docType: LegalDocType;
}) {
  void edition;
  const { locale, t } = useI18n();
  const [langOverride, setLangOverride] = useState<"zh" | "en" | null>(null);

  useEffect(() => {
    setLangOverride(null);
  }, [locale]);

  const isZh = langOverride ? langOverride === "zh" : locale.startsWith("zh");
  const isTerms = docType === "terms";

  const title = isTerms
    ? isZh
      ? "Qmart Open Core 使用条款"
      : "Qmart Open Core Terms of Service"
    : isZh
      ? "Qmart Open Core 隐私政策"
      : "Qmart Open Core Privacy Policy";

  const lead = isZh
    ? "适用于面向全球用户（含中国大陆及海外国家和地区）提供的 Apache-2.0 开源应用目录项目 Qmart Open Core（org.qmart.opencore）、网页目录及开放目录 API。在商用 HarmonyOS 设备上，本目录仅按用户当前 IP 所在国家/地区匹配并跳转华为官方 AppGallery 或 AppTest 页面；在 OpenHarmony / Eclipse Oniro 上，同时支持浏览并获取上游开源社区发行版。"
    : "Applies to Qmart Open Core (org.qmart.opencore), its web storefront, and its open catalog APIs, offered globally (including Mainland China and international jurisdictions) under the Apache License, Version 2.0. On commercial HarmonyOS devices it operates strictly as a read-only discovery directory linking to regionally available official Huawei AppGallery and Huawei AppTest listings, and on OpenHarmony / Eclipse Oniro it also supports official open-source community releases.";

  return (
    <StoreShell activeNav={isTerms ? "terms" : "privacy"}>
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

            {/* Open Core Document Switcher */}
            <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginTop: 4 }}>
              <Link
                href="/open-core/terms"
                className={`button ${isTerms ? "button-primary" : ""}`}
                style={{ height: 30, fontSize: 12 }}
              >
                {isZh ? "Qmart Open Core 使用条款" : "Open Core Terms"}
              </Link>
              <Link
                href="/open-core/privacy"
                className={`button ${!isTerms ? "button-primary" : ""}`}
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
                <img src="/qmart-logo.png" alt="Qmart Open Core" />
              </div>
              <div style={{ minWidth: 0, flex: 1 }}>
                <div className="privacy-badge-row">
                  <span className="privacy-pill privacy-pill-blue">
                    <AxIcon name="shield" size={13} />
                    {isZh ? "全球合规开源版 · Apache-2.0" : "Global Open Edition · Apache-2.0"}
                  </span>
                  <span className="privacy-pill">
                    {isZh ? `生效及更新日期：${EFFECTIVE_DATE_ZH}` : `Effective & Updated: ${EFFECTIVE_DATE_EN}`}
                  </span>
                </div>
                <h1 className="privacy-title">{title}</h1>
                <p className="privacy-lead">{lead}</p>
              </div>
            </div>

            {/* Global Compliance Banner */}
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
                {isZh ? "全球合规服务声明：" : "GLOBAL AVAILABILITY & REGIONAL COMPLIANCE: "}
              </strong>
              {isZh
                ? "Qmart Open Core（org.qmart.opencore）面向全球用户（包括中国大陆及海外国家和地区）提供开源应用目录服务。系统基于实时 IP 区域自动匹配并仅加载用户所在国家/地区华为官方 AppGallery 或 AppTest 可用的应用链接；在 OpenHarmony / Eclipse Oniro 上同时支持浏览官方开源社区发行版。"
                : "Qmart Open Core (org.qmart.opencore) serves global users, including Mainland China and international jurisdictions. Using real-time IP region resolution, commercial HarmonyOS clients only load applications whose official Huawei AppGallery or Huawei AppTest channels are available in the user's region, while OpenHarmony and Eclipse Oniro builds also support official open-source community releases."}
            </div>

            {/* Key Guarantees Strip */}
            <div className="privacy-highlights">
              <div className="privacy-highlight-item">
                <strong>{isZh ? "7 天 IP 自动清理 + 匿名统计开关" : "7-Day IP Purge & Telemetry Switch"}</strong>
                <span>
                  {isZh
                    ? "常规目录浏览不落盘原始 IP；可选匿名遥测终端 IP 满 7 天自动脱敏清空且不进入 R2 备份，设置页可随时关闭并即时清除。"
                    : "Standard catalog browsing does not persist raw IPs; optional telemetry IPs are automatically purged after 7 days, scrubbed from R2 backups, and removable anytime in Settings."}
                </span>
              </div>
              <div className="privacy-highlight-item">
                <strong>
                  {isZh ? "仅官方应用渠道 · 最小权限" : "Official Channels Only · Minimal Permissions"}
                </strong>
                <span>
                  {isZh
                    ? "商用 HarmonyOS 仅跳转区域匹配的华为官方 AppGallery / AppTest；客户端仅声明 2 项基础网络权限，不扫描已装应用，零广告追踪。"
                    : "Commercial HarmonyOS routes exclusively to regionally matched Huawei AppGallery / AppTest pages; the client declares only 2 network permissions with zero app-enumeration or ad SDKs."}
                </span>
              </div>
              <div className="privacy-highlight-item">
                <strong>{isZh ? "众包版本检测 + DMCA/DSA 通道" : "Crowdsourced Checks & DMCA/DSA"}</strong>
                <span>
                  {isZh
                    ? "客户端开启时可向公开 GitHub Releases 订阅源探测版本标签并由服务端核验；提供标准 DMCA / EU DSA / 中国民法典下架通道。"
                    : "Clients may probe public GitHub Releases feeds for authoritative server verification; formal DMCA, EU DSA, and statutory takedowns are handled at /dmca."}
                </span>
              </div>
            </div>
          </div>
        </section>

        {/* Document Body */}
        <article className="panel privacy-article">
          <div className="panel-body privacy-article-body">
            {isTerms
              ? isZh
                ? <OpenCoreTermsZh />
                : <OpenCoreTermsEn />
              : isZh
                ? <OpenCorePrivacyZh />
                : <OpenCorePrivacyEn />}
          </div>
        </article>
      </div>
    </StoreShell>
  );
}

/* ============================================================================
 * 1. QMART OPEN CORE TERMS OF SERVICE (ZH / EN) — GLOBAL (INCLUDES CN)
 * ============================================================================ */

function OpenCoreTermsZh() {
  return (
    <>
      <section className="privacy-section">
        <h2>1. 适用范围与全球合规服务定位</h2>
        <p>
          本《使用条款》适用于面向<strong>全球用户（包括中国大陆及海外国家和地区）</strong>提供的开源应用目录项目 <strong>Qmart Open Core</strong>（客户端包名：<code>org.qmart.opencore</code>、开源仓库 <code>llnode/qmart-open-core</code>、网页目录及对应 <code>edition=open_core</code> 开放目录 API，统称「Open Core 服务」）。访问或使用本服务即表示您同意受本条款与{" "}
          <Link href="/open-core/privacy" style={{ color: "var(--blue)" }}>《Qmart Open Core 隐私政策》</Link>{" "}
          约束。
        </p>
      </section>

      <section className="privacy-section">
        <h2>2. 官方渠道分发边界与独立性声明</h2>
        <ul>
          <li>
            <strong>商用鸿蒙（HarmonyOS）仅跳转官方渠道：</strong>在商用鸿蒙设备上，Qmart Open Core 严格作为只读开源应用发现与信息目录运行，所有获取操作均<strong>仅跳转至华为官方应用市场（AppGallery）或华为官方应用尝鲜/邀测页面（AppTest）</strong>。应用的审核、备案、分发与安装均由华为官方平台依法完成。
          </li>
          <li>
            <strong>OpenHarmony / Eclipse Oniro 开源生态：</strong>在 OpenHarmony 及 Eclipse Oniro 操作系统上，Qmart Open Core 同时支持浏览并获取开发者或社区公开发布的官方开源发行版本。
          </li>
          <li>
            <strong>第三方独立性声明：</strong>Qmart Open Core 是遵循 Apache License 2.0 协议的独立开源社区项目，与华为技术有限公司（Huawei Technologies Co., Ltd.）及任何第三方操作系统厂商不存在隶属、授权或赞助关系。所有商标均归其各自权利人所有（详见仓库 <code>NOTICE</code> 文件）。
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>3. 基于用户 IP 的区域合规加载机制</h2>
        <ul>
          <li>
            <strong>按区域精确匹配：</strong>为确保全球各法域（含中国大陆、欧盟、北美、亚太等）合规运营，Open Core 服务端会通过可信边缘请求头实时解析连接 IP 所属的 ISO-3166-1 两位国家/地区代码（常规浏览不落盘原始 IP），<strong>仅加载并展示在您当前所在国家/地区华为 AppGallery 或 AppTest 可用的应用及对应官方链接</strong>。
          </li>
          <li>
            <strong>禁止规避区域策略：</strong>您同意不伪造地域请求头，不干扰或规避区域可用性控制策略，亦不得将 Open Core 目录用于向不适用地区传播受限软件。
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>4. Apache-2.0 开源许可、DCO 与 GitHub Actions OIDC 认领</h2>
        <ul>
          <li>
            <strong>Apache-2.0 与 DCO：</strong>Qmart Open Core 源代码遵循 <strong>Apache License, Version 2.0</strong> 公开发布，仓库内包含 <code>LICENSE</code>、<code>NOTICE</code>、<code>GOVERNANCE.md</code>、<code>CONTRIBUTING.md</code> 与 <code>DCO.txt</code>。所有代码贡献须附带开发者原创性声明（<code>Signed-off-by</code>）。
          </li>
          <li>
            <strong>GitHub Actions OIDC 无密钥认领：</strong>开源应用维护者可通过无长期密钥的 GitHub Actions OIDC（<code>POST /api/v1/claims/oidc</code>）或支持的验证方式（<code>github_file</code>、<code>github_release</code>、<code>dns_txt</code>，以及由超级管理员终审的 <code>hap_cert</code> 签名证书指纹核验与 <code>manual</code> 人工权属申诉）证明仓库归属，自主维护应用元数据及分区域 AppGallery / AppTest 官方链接。
          </li>
          <li>
            <strong>众包版本提示与社区透明审核：</strong>Open Core 已禁用全网自动发现新应用爬虫。原生客户端在启动或进入应用详情页时可单次直连对应项目的公开 GitHub Release 订阅源（<code>releases.atom</code>），网页详情页可按会话冷却查询 GitHub 公开 <code>/releases/latest</code> 接口，并将新观察到的版本标签（<code>observed_tag</code>）上报服务端进行权威核验；所有社区志愿审核与编辑操作均留存审计日志。
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>5. 可接受使用与全球通知-删除机制（DMCA / EU DSA / 中国民法典）</h2>
        <p>
          严禁提交或链接恶意软件、盗版破解、冒充官方、高频抓取/DDoS 或任何违法有害内容。我们遵循《中华人民共和国民法典》第 1195 条、美国 DMCA（17 U.S.C. § 512）及欧盟《数字服务法》（EU DSA，含 <code>illegal_content</code>）通知与行动机制。如发现著作权、商标权、安全风险或违法违规条目，请通过{" "}
          <Link href="/dmca" style={{ color: "var(--blue)" }}>/dmca 在线侵权与合规投诉通道</Link>、
          <code>POST /api/v1/takedowns</code> 或发送邮件至 <code>{LEGAL_EMAIL}</code> 提交通知，我们将依法及时处理。
        </p>
      </section>

      <section className="privacy-section">
        <h2>6. 免责声明、责任限制、联系方式与自托管说明</h2>
        <p>
          本开源目录依据 Apache-2.0 按「现状（AS IS）」提供，不作任何明示或默示担保。项目维护者与社区志愿者不对第三方开源软件本身或外部官方应用商店的可用性承担担保责任，在适用法律允许的最大范围内不对任何间接、附带、特殊或后果性损失承担责任。
        </p>
        <ul>
          <li><strong>法律与条款咨询 / DMCA：</strong><code>{LEGAL_EMAIL}</code></li>
          <li><strong>隐私与数据主体请求：</strong><code>{PRIVACY_EMAIL}</code>（详见 <Link href="/open-core/privacy" style={{ color: "var(--blue)" }}>隐私政策</Link>）</li>
          <li><strong>安全漏洞报告：</strong><code>{SECURITY_EMAIL}</code></li>
        </ul>
        <div className="privacy-contact-box" style={{ marginTop: 10 }}>
          <p style={{ margin: 0, fontSize: 13 }}>
            <strong>自托管部署方须知：</strong>Qmart Open Core 为 Apache-2.0 开源软件。任何自行部署运营实例的个人或组织须独立承担该实例的法律与运营责任，并在面向终端用户提供服务前将本条款中的运营主体、适用法律与联系邮箱替换为自有信息。
          </p>
        </div>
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
          These Terms of Service govern your access to and use of <strong>Qmart Open Core</strong> (<code>org.qmart.opencore</code>, open-source repository <code>llnode/qmart-open-core</code>, web storefront, and <code>edition=open_core</code> catalog APIs). Qmart Open Core is provided <strong>globally to users worldwide, including Mainland China (CN) and international jurisdictions</strong>. By accessing or using Qmart Open Core, you agree to these Terms and the{" "}
          <Link href="/open-core/privacy" style={{ color: "var(--blue)" }}>Qmart Open Core Privacy Policy</Link>.
        </p>
      </section>

      <section className="privacy-section">
        <h2>2. Official Store Redirect Architecture &amp; Non-Affiliation</h2>
        <ul>
          <li>
            <strong>Commercial HarmonyOS — Official AppGallery &amp; AppTest Only:</strong> On commercial HarmonyOS devices, Qmart Open Core operates strictly as a read-only open-source application discovery catalog redirecting users <strong>exclusively</strong> to official <strong>Huawei AppGallery</strong> or <strong>Huawei AppTest</strong> pages. App review, regulatory filing, and delivery are handled solely by Huawei&apos;s official platform.
          </li>
          <li>
            <strong>OpenHarmony &amp; Eclipse Oniro Releases:</strong> On OpenHarmony and Eclipse Oniro operating systems, Qmart Open Core additionally supports discovering and obtaining official open-source community releases published by upstream maintainers.
          </li>
          <li>
            <strong>Non-Affiliation:</strong> Qmart Open Core is an independent Apache-2.0 community project and is not affiliated with, endorsed by, or sponsored by Huawei Technologies Co., Ltd. or any third-party OS vendor. All trademarks belong to their respective owners (see <code>NOTICE</code>).
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>3. IP-Based Regional Availability Filtering</h2>
        <p>
          To maintain compliance across global jurisdictions, Qmart Open Core resolves your ISO-3166-1 alpha-2 country code from the connection IP in real time (via trusted edge headers without persisting raw IPs on browse) and <strong>loads only applications whose official Huawei AppGallery or AppTest channels are available in your detected region</strong>. You agree not to forge regional headers or circumvent regional availability controls.
        </p>
      </section>

      <section className="privacy-section">
        <h2>4. Apache-2.0 License, DCO &amp; GitHub Actions OIDC Claims</h2>
        <ul>
          <li>
            <strong>Apache-2.0 &amp; DCO:</strong> Source code is licensed under the <strong>Apache License, Version 2.0</strong>, accompanied by <code>LICENSE</code>, <code>NOTICE</code>, <code>GOVERNANCE.md</code>, <code>CONTRIBUTING.md</code>, and Developer Certificate of Origin (<code>DCO.txt</code>) enforcement.
          </li>
          <li>
            <strong>GitHub Actions OIDC Ownership Claims:</strong> Maintainers verify repository ownership and sync release metadata and regional AppGallery/AppTest links via zero-secret <strong>GitHub Actions OIDC</strong> (<code>POST /api/v1/claims/oidc</code>) or supported challenge methods (<code>github_file</code>, <code>github_release</code>, <code>dns_txt</code>, plus super-admin-reviewed <code>hap_cert</code> certificate fingerprint and <code>manual</code> verification).
          </li>
          <li>
            <strong>Crowdsourced Release Checks &amp; Audited Moderation:</strong> Automated whole-web discovery crawlers are disabled. Native clients may probe one public GitHub Release Atom feed (<code>releases.atom</code>) per launch or detail view—and Web detail pages may check GitHub&apos;s public <code>/releases/latest</code> endpoint with a per-session throttle—reporting only newly observed tag names (<code>observed_tag</code>) for authoritative server-side verification. Community volunteer moderation actions are recorded in staff audit logs.
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>5. Acceptable Use &amp; Global Notice-and-Takedown (DMCA, EU DSA &amp; PRC Civil Code)</h2>
        <p>
          Submitting malware, pirated/cracked links, impersonation listings, abusive scraping/DDoS, or unlawful content is strictly prohibited. Copyright, trademark, malware, EU DSA (<code>illegal_content</code>), PRC Civil Code Art. 1195, and privacy notices are handled via{" "}
          <Link href="/dmca" style={{ color: "var(--blue)" }}>/dmca</Link>, <code>POST /api/v1/takedowns</code>, or <code>{LEGAL_EMAIL}</code>. Valid notices are processed expeditiously.
        </p>
      </section>

      <section className="privacy-section">
        <h2>6. Disclaimers, Limitation of Liability &amp; Contact</h2>
        <p>
          THE SERVICE IS PROVIDED &quot;AS IS&quot; AND &quot;AS AVAILABLE&quot; WITHOUT WARRANTIES OF ANY KIND UNDER APACHE-2.0. MAINTAINERS AND COMMUNITY VOLUNTEERS ARE NOT RESPONSIBLE FOR THIRD-PARTY SOFTWARE OR EXTERNAL STORE AVAILABILITY AND SHALL NOT BE LIABLE FOR INDIRECT, INCIDENTAL, SPECIAL, OR CONSEQUENTIAL DAMAGES TO THE MAXIMUM EXTENT PERMITTED BY LAW.
        </p>
        <ul>
          <li><strong>Legal &amp; Terms Inquiries / DMCA:</strong> <code>{LEGAL_EMAIL}</code></li>
          <li><strong>Privacy Inquiries:</strong> <code>{PRIVACY_EMAIL}</code> (see <Link href="/open-core/privacy" style={{ color: "var(--blue)" }}>Privacy Policy</Link>)</li>
          <li><strong>Security Vulnerability Reports:</strong> <code>{SECURITY_EMAIL}</code></li>
        </ul>
        <div className="privacy-contact-box" style={{ marginTop: 10 }}>
          <p style={{ margin: 0, fontSize: 13 }}>
            <strong>Self-Hoster Notice:</strong> Because Qmart Open Core is Apache-2.0 open-source software, third-party operators who self-host an instance are independently responsible for their deployment and must substitute their own operator identity, governing law, and contact emails.
          </p>
        </div>
      </section>
    </>
  );
}

/* ============================================================================
 * 2. QMART OPEN CORE PRIVACY POLICY (ZH / EN) — GLOBAL (PIPL + GDPR + CCPA)
 * ============================================================================ */

function OpenCorePrivacyZh() {
  return (
    <>
      <section className="privacy-section">
        <h2>1. 适用范围与全球合规承诺（PIPL / GDPR / CCPA-CPRA）</h2>
        <p>
          本《隐私政策》适用于面向全球用户（含中国大陆及海外国家和地区）提供的开源应用目录 <strong>Qmart Open Core</strong>（<code>org.qmart.opencore</code>、开源仓库 <code>llnode/qmart-open-core</code>、网页目录及 <code>edition=open_core</code> 目录 API）。我们遵循《中华人民共和国个人信息保护法》（PIPL）、欧盟/英国《通用数据保护条例》（GDPR）以及美国《加州消费者隐私法》（CCPA/CPRA）确立的合法、正当、必要、透明与数据最小化原则。
        </p>
      </section>

      <section className="privacy-section">
        <h2>2. 客户端最小权限清单（仅 2 项基础网络权限）</h2>
        <p>
          如 <code>native/entry/src/main/module.json5</code> 所声明，Qmart Open Core 鸿蒙 / OpenHarmony 客户端仅申请以下 <strong>2 项</strong>基础网络权限：
        </p>
        <ul>
          <li>
            <code>ohos.permission.INTERNET</code>：用于访问 Open Core 目录元数据、加载图标/截图、请求公开 GitHub Release 订阅源以及可选遥测/通知功能。
          </li>
          <li>
            <code>ohos.permission.GET_NETWORK_INFO</code>：用于在发起网络请求前检测设备当前网络连接状态。
          </li>
          <li>
            <strong>零敏感权限、零设备硬件标识与零广告追踪：</strong>不申请已安装应用列表扫描权限（无 <code>GET_BUNDLE_INFO</code>）、不申请后台持续运行权限（无 <code>KEEP_BACKGROUND_RUNNING</code>），不申请位置、通讯录、相机、麦克风或本地存储权限；不采集 IMEI、OAID、UDID、MAC 地址或硬件序列号，不访问任何华为账号，不含任何第三方广告或跨应用追踪 SDK，绝不出售或向第三方共享个人数据用于行为广告。
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>3. 数据处理范围、浏览器本地存储与保存期限</h2>
        <ul>
          <li>
            <strong>实时 IP 区域匹配（常规浏览不落盘原始 IP）：</strong>常规目录接口（<code>GET /api/v1/apps</code>、<code>GET /api/v1/store/*</code>、<code>GET /api/v1/explore/*</code>、<code>GET /api/v1/region</code>）仅在内存中依据可信反向代理边缘头（如 <code>CF-IPCountry</code> 或 <code>X-Vercel-IP-Country</code>）解析两位 ISO-3166-1 国家/地区代码，仅用于返回在您所在地区合法可用的官方 AppGallery / AppTest 链接，不会在应用数据库中持久化原始访客 IP。
          </li>
          <li>
            <strong>可选「匿名统计」（客户端设置页随时可关）：</strong>仅当设置中开启「匿名统计」时，客户端向 <code>POST /api/v1/telemetry/heartbeat</code> 上报 <code>client_installs</code> 记录，字段限于：本地随机生成的安装 UUID（<code>client_id</code>）、设备形态（<code>device_type</code>）、设备型号名称（<code>device_name</code>）、应用版本名与版本号（<code>app_version</code> / <code>version_code</code>）、系统版本（<code>os_version</code>）、界面语言（<code>locale</code>）、非个人化两位国家/地区代码（<code>country_code</code>）、启动计数（<code>launch_count</code>）、首末活跃时间（<code>first_seen_at</code> / <code>last_seen_at</code>）以及临时终端 IP（<code>last_ip</code> / <code>last_ip_recorded_at</code>）。<strong>临时终端 IP 默认满 7 天自动清理</strong>（<code>QMART_TELEMETRY_IP_RETENTION_DAYS=7</code>），且在 Cloudflare R2 数据库备份中予以脱敏清除。
          </li>
          <li>
            <strong>即时退出、清除与重新启用（Opt-Out / Opt-In）：</strong>在设置页关闭「匿名统计」后，客户端立即停止后续心跳，并调用 <code>POST /api/v1/telemetry/opt-out</code> 即时清空对应 <code>client_id</code> 的 <code>last_ip</code> / <code>last_ip_recorded_at</code> 并标记 <code>opted_out = true</code>，防止延迟重试重新写入 IP；如后续在设置页重新开启「匿名统计」，客户端会先显式调用 <code>POST /api/v1/telemetry/opt-in</code> 再恢复心跳上报。
          </li>
          <li>
            <strong>众包版本标签探测：</strong>原生客户端启动或打开详情页时（需开启「匿名统计」），可向目录中应用的公开 GitHub <code>releases.atom</code> 订阅源发起单次只读请求；网页详情页则按 5 分钟会话冷却向 GitHub 公开 <code>/releases/latest</code> API 发起只读检查，仅上报新发现的公开版本标签（<code>observed_tag</code>）供服务端权威核验，绝不访问或传输您的 GitHub 凭证。
          </li>
          <li>
            <strong>网页端浏览器存储披露（<code>localStorage</code> / <code>sessionStorage</code>）：</strong>公开浏览不写入任何第三方广告或跨站追踪 Cookie，仅按功能必要写入以下本地键值：
            <ul>
              <li><code>localStorage</code> — <code>qmart_theme</code>（浅色/深色/系统主题偏好）、<code>qmart_locale</code>（界面语言）、<code>qmart_webpush_client_id</code>（仅在主动开启 WebPush、绑定 MeoW 推送或点击「关注版本更新」调用 <code>POST /api/v1/push/watch</code> 时按需生成）、<code>qmart_watched_app_slugs</code>（您主动关注更新的应用 slug 列表，解绑推送时同步清除）、<code>qmart_dev_token</code> 与 <code>qmart_admin_token</code>（仅在主动登录开发者/志愿者/管理控制台时保存，退出即清）。</li>
              <li><code>sessionStorage</code> — <code>qmart_oc_hint_probe_&lt;slug&gt;</code>（单应用详情页会话级版本探测冷却时间戳，关闭标签页后自动清除）。</li>
            </ul>
          </li>
          <li>
            <strong>开发者账号、评论、推送订阅与侵权通知：</strong>仅在您主动注册账号、提交/认领应用、发表评论、订阅更新通知或提交下架通知时，我们才会存储您自愿提交的邮箱、用户名、加盐密码哈希、推送端点/MeoW 昵称、提交内容及审核/下架记录；您可一键删除推送订阅并随时申请注销账号（法律法规要求留存的审计记录除外）。
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>4. 第三方子处理者、可选集成与跨境传输说明</h2>
        <ul>
          <li>
            <strong>Cloudflare（参考部署启用）：</strong>提供 CDN、HTTPS/TLS 加密、DDoS 防护、边缘国家代码识别（<code>CF-IPCountry</code>）、可选加密 R2 数据库/媒体备份（已脱敏清除遥测 <code>last_ip</code>）以及可选 Cloudflare Email Sending 通知投递（<code>QMART_CF_EMAIL_*</code>）。
          </li>
          <li>
            <strong>GitHub：</strong>托管上游开源项目的公开 Releases（原生客户端探测 <code>releases.atom</code>、网页详情页探测 <code>api.github.com</code> <code>/releases/latest</code>）、仓库认领挑战文件与 GitHub Actions OIDC JWKS 公钥校验。
          </li>
          <li>
            <strong>可选 Google OAuth 中继（<code>QMART_QLY_IDENTITY_URL</code>）：</strong>自托管 Open Core 默认关闭；仅在部署方显式开启且用户主动点击登录控制台时，请求最小范围 <code>openid email profile</code>（不访问邮箱邮件内容）。
          </li>
          <li>
            <strong>可选更新推送通道（MeoW / 浏览器 WebPush）：</strong>仅在用户主动订阅时向所选 MeoW 接口或浏览器 Push 服务（RFC 8291 VAPID）发送版本更新提醒。
          </li>
          <li>
            <strong>Google Public DNS-over-HTTPS（<code>dns.google</code>）：</strong>仅在开发者主动发起 <code>dns_txt</code> 归属认领时由服务端查询 <code>_qmart-claim.&lt;domain&gt;</code> TXT 记录，不发送终端用户 IP 或个人数据。
          </li>
          <li>
            <strong>远程 GeoIP 查询（<code>api.country.is</code>）— 默认关闭：</strong>Open Core 默认设置 <code>QMART_DISABLE_REMOTE_GEOIP=1</code>，不向第三方 GeoIP 接口转发访客 IP，仅当自托管部署方在缺少可信代理头时显式覆写为 <code>0</code> 才会启用。
          </li>
          <li>
            <strong>跳转华为 AppGallery / AppTest：</strong>点击官方渠道链接将跳转至华为官方平台，后续页面与下载行为适用华为隐私声明。
          </li>
          <li>
            <strong>跨境传输告知（PIPL 第 38–39 条 / GDPR 第五章）：</strong>在 <code>mart.qabc.net</code> 等全球社区部署中，最小必要技术请求、可选匿名遥测或自愿提交内容可能经由 Cloudflare 边缘节点与境外服务器在 TLS 加密下处理；您可在设置页关闭「匿名统计」以完全避免遥测上报。
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>5. 您的隐私权利与未成年人保护</h2>
        <p>
          依据 PIPL、EU/UK GDPR 及 California CCPA/CPRA，您享有查阅、复制、更正、删除、限制处理个人信息、随时撤回同意（含在设置页关闭匿名统计并即时清除 IP）、要求说明处理规则及向主管数据保护监管机构投诉的权利。未满 14 周岁（中国大陆）或未满当地法定数字同意年龄（13–16 周岁）的未成年人应在监护人同意与指导下使用本服务。
        </p>
      </section>

      <section className="privacy-section">
        <h2>6. 数据控制者、联系方式与自托管声明</h2>
        <ul>
          <li><strong>参考社区部署（<code>https://mart.qabc.net</code>）：</strong>由 <strong>Qmart Open Core Project</strong>（<code>llnode/qmart-open-core</code> 社区维护者）运营。</li>
          <li><strong>隐私与数据主体请求（PIPL / GDPR / CCPA-CPRA）：</strong><code>{PRIVACY_EMAIL}</code>（15 个工作日内响应）</li>
          <li><strong>法律、条款与 DMCA / EU DSA 下架通道：</strong><code>{LEGAL_EMAIL}</code> 或 <Link href="/dmca" style={{ color: "var(--blue)" }}>/dmca</Link></li>
          <li><strong>安全漏洞报告：</strong><code>{SECURITY_EMAIL}</code></li>
        </ul>
        <div className="privacy-contact-box" style={{ marginTop: 10 }}>
          <p style={{ margin: 0, fontSize: 13 }}>
            <strong>自托管部署方自定义声明：</strong>Qmart Open Core 为 Apache-2.0 开源软件。任何自托管实例的运营个人或机构均为该实例的独立<strong>数据控制者 / 个人信息处理者</strong>，在面向用户开放前<strong>必须</strong>在本政策与网页界面中更新实际运营主体、联系地址、已启用的子处理者配置（如 <code>QMART_DISABLE_REMOTE_GEOIP</code>、<code>QMART_QLY_IDENTITY_URL</code>、<code>QMART_CF_EMAIL_*</code> 及 R2 备份）与联系邮箱。
          </p>
        </div>
      </section>
    </>
  );
}

function OpenCorePrivacyEn() {
  return (
    <>
      <section className="privacy-section">
        <h2>1. Global Compliance Commitment (PIPL / GDPR / CCPA-CPRA)</h2>
        <p>
          This Privacy Policy applies to <strong>Qmart Open Core</strong> (<code>org.qmart.opencore</code>, repository <code>llnode/qmart-open-core</code>, web storefront, and <code>edition=open_core</code> catalog APIs), provided globally including Mainland China and international jurisdictions in alignment with the PRC Personal Information Protection Law (PIPL), EU/UK GDPR, and California CCPA/CPRA.
        </p>
      </section>

      <section className="privacy-section">
        <h2>2. Native Client Permissions (Minimal Footprint)</h2>
        <p>
          As declared in <code>native/entry/src/main/module.json5</code>, the Qmart Open Core HarmonyOS / OpenHarmony client requests <strong>only two network permissions</strong>:
        </p>
        <ul>
          <li>
            <code>ohos.permission.INTERNET</code> — fetch catalog metadata, icons, public GitHub release feeds, and optional telemetry or notifications.
          </li>
          <li>
            <code>ohos.permission.GET_NETWORK_INFO</code> — detect connectivity status before issuing network requests.
          </li>
          <li>
            <strong>Zero Sensitive Permissions or Tracking SDKs:</strong> Qmart Open Core requests zero installed-app enumeration permissions (no <code>GET_BUNDLE_INFO</code>), zero background-running permissions (no <code>KEEP_BACKGROUND_RUNNING</code>), and zero location, contacts, camera, microphone, or storage permissions. It collects no IMEI, OAID, UDID, MAC address, or hardware serial numbers, touches zero Huawei accounts, embeds zero third-party advertising or cross-app tracking SDKs, and never sells or shares personal data for behavioral advertising.
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>3. Data We Process &amp; Retention</h2>
        <ul>
          <li>
            <strong>Real-Time Regional IP Matching (Not Persisted on Browse):</strong> Standard catalog requests (<code>GET /api/v1/apps</code>, <code>GET /api/v1/store/*</code>, <code>GET /api/v1/explore/*</code>, <code>GET /api/v1/region</code>) resolve your 2-letter ISO-3166-1 alpha-2 country code in memory from trusted reverse-proxy edge headers (such as <code>CF-IPCountry</code> or <code>X-Vercel-IP-Country</code>) solely to return applications whose official Huawei AppGallery or AppTest links are lawfully available in your region. Standard catalog browsing does not persist raw client IP addresses in the application database.
          </li>
          <li>
            <strong>Optional Anonymous Telemetry (Toggleable in Settings):</strong> When &quot;Anonymous Telemetry&quot; is enabled (<code>POST /api/v1/telemetry/heartbeat</code>), the server records strictly: random locally generated <code>client_id</code>, <code>device_type</code>, <code>device_name</code>, <code>app_version</code>, <code>version_code</code>, <code>os_version</code>, <code>locale</code>, non-personal 2-letter <code>country_code</code>, <code>launch_count</code>, <code>first_seen_at</code>, <code>last_seen_at</code>, and transient <code>last_ip</code> (tracked with <code>last_ip_recorded_at</code>). <strong>Transient <code>last_ip</code> values are automatically purged after 7 days</strong> by default (<code>QMART_TELEMETRY_IP_RETENTION_DAYS=7</code>) and scrubbed from Cloudflare R2 database backups.
          </li>
          <li>
            <strong>Immediate Opt-Out, Scrubbing &amp; Re-Opt-In:</strong> Disabling &quot;Anonymous Telemetry&quot; in Settings halts future heartbeats and immediately invokes <code>POST /api/v1/telemetry/opt-out</code>, clearing <code>last_ip</code> / <code>last_ip_recorded_at</code> and setting <code>opted_out = true</code> so delayed retries cannot re-store IP data. Re-enabling &quot;Anonymous Telemetry&quot; in Settings explicitly invokes <code>POST /api/v1/telemetry/opt-in</code> before resuming heartbeats.
          </li>
          <li>
            <strong>Crowdsourced Release Tag Checks:</strong> On app launch or detail view (when Anonymous Telemetry is enabled on Native, or per-session throttled on Web detail pages), the Native client may send a single direct read-only request to a cataloged app&apos;s public GitHub <code>releases.atom</code> feed—and the Web detail page may send a read-only check to GitHub&apos;s public <code>/releases/latest</code> API—reporting only a newly observed public tag name (<code>observed_tag</code>) for authoritative server-side verification. No user GitHub credentials are accessed or transmitted.
          </li>
          <li>
            <strong>Web Storefront Browser Storage Disclosure (<code>localStorage</code> / <code>sessionStorage</code>):</strong> Public browsing sets zero third-party advertising or cross-site tracking cookies and uses browser storage strictly for essential local state:
            <ul>
              <li><code>localStorage</code> — <code>qmart_theme</code> (theme preference), <code>qmart_locale</code> (interface language), <code>qmart_webpush_client_id</code> (lazily minted only when you explicitly opt in to WebPush, link MeoW push, or tap Watch Updates via <code>POST /api/v1/push/watch</code>), <code>qmart_watched_app_slugs</code> (app slugs you explicitly opted in to watch for release updates, cleared on unsubscribe), and <code>qmart_dev_token</code> / <code>qmart_admin_token</code> (stored only on explicit console sign-in and cleared on sign-out).</li>
              <li><code>sessionStorage</code> — <code>qmart_oc_hint_probe_&lt;slug&gt;</code> (per-session 5-minute cooldown timestamp throttling client-side GitHub <code>/releases/latest</code> tag checks per app detail page).</li>
            </ul>
          </li>
          <li>
            <strong>Developer Accounts, Reviews, Push Subscriptions &amp; Legal Notices:</strong> Stored solely when you explicitly register an account, submit or claim an app, post a review, opt in to update alerts, or file a takedown notice. You may delete push subscriptions with one click and request account deletion at any time, subject to statutory legal/audit obligations.
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>4. Sub-Processors, Optional Integrations &amp; Cross-Border Transfers</h2>
        <ul>
          <li><strong>Cloudflare (Active on reference deployment):</strong> CDN, HTTPS/TLS termination, DDoS protection, edge country resolution (<code>CF-IPCountry</code>), optional encrypted Cloudflare R2 database/media backups (with telemetry <code>last_ip</code> scrubbed), and optional Cloudflare Email Sending (<code>QMART_CF_EMAIL_*</code>) for developer/claim notifications.</li>
          <li><strong>GitHub:</strong> Public Releases (<code>releases.atom</code> on Native; <code>api.github.com</code> <code>/releases/latest</code> on Web), repository ownership claim files, and GitHub Actions OIDC JWKS verification.</li>
          <li><strong>Optional Google OAuth Relay (<code>QMART_QLY_IDENTITY_URL</code>):</strong> Disabled by default in self-hosted Open Core deployments. When explicitly enabled by an operator for console sign-in, requests only <code>openid email profile</code> scopes (no mailbox access).</li>
          <li><strong>Optional Update Push Endpoints (MeoW / WebPush):</strong> Opt-in only; delivers update alerts to the configured MeoW endpoint or your browser WebPush service (RFC 8291 VAPID).</li>
          <li><strong>Google Public DNS-over-HTTPS (<code>dns.google</code>):</strong> Queried server-side solely when a developer initiates a <code>dns_txt</code> ownership claim to look up <code>_qmart-claim.&lt;domain&gt;</code> TXT records; no end-user IP or personal data is sent.</li>
          <li><strong>Remote GeoIP Lookup (<code>api.country.is</code>) — Disabled by Default:</strong> Disabled by default in Qmart Open Core (<code>QMART_DISABLE_REMOTE_GEOIP=1</code>) and contacted only if a self-hosting operator explicitly overrides it to <code>0</code> when trusted proxy country headers are unavailable.</li>
          <li><strong>Huawei AppGallery / AppTest (External Redirects):</strong> Opening an AppGallery or AppTest link redirects to Huawei&apos;s official platform, governed by Huawei&apos;s own privacy notice.</li>
          <li><strong>Cross-Border Transfers (PIPL Art. 38–39 / GDPR Ch. V):</strong> On global deployments such as <code>mart.qabc.net</code>, minimal technical requests and optional telemetry or voluntary submissions may transit Cloudflare edge nodes and servers outside your country/region over TLS. You can avoid all telemetry transmission by disabling &quot;Anonymous Telemetry&quot; in Settings.</li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>5. Your Rights &amp; Minors&apos; Protection</h2>
        <p>
          Under PIPL, EU/UK GDPR, and California CCPA/CPRA, you have the right to access, copy, correct, delete, or restrict processing of your personal information, withdraw consent at any time (including disabling telemetry in Settings), request explanations of our processing rules, and lodge complaints with competent data protection authorities. Minors under 14 (in Mainland China) or under the applicable digital consent age (13–16 internationally) should use the Service only with guardian consent.
        </p>
      </section>

      <section className="privacy-section">
        <h2>6. Data Controller, Operator Contact &amp; Self-Hoster Notice</h2>
        <ul>
          <li><strong>Reference Community Deployment (<code>https://mart.qabc.net</code>):</strong> Operated by the <strong>Qmart Open Core Project</strong> (<code>llnode/qmart-open-core</code> community maintainers).</li>
          <li><strong>Privacy &amp; Data Subject Requests (PIPL / GDPR / CCPA-CPRA):</strong> <code>{PRIVACY_EMAIL}</code> (response within 15 business days)</li>
          <li><strong>Legal, Terms &amp; DMCA / EU DSA Takedowns:</strong> <code>{LEGAL_EMAIL}</code> or <Link href="/dmca" style={{ color: "var(--blue)" }}>/dmca</Link></li>
          <li><strong>Security Vulnerability Reports:</strong> <code>{SECURITY_EMAIL}</code></li>
        </ul>
        <div className="privacy-contact-box" style={{ marginTop: 10 }}>
          <p style={{ margin: 0, fontSize: 13 }}>
            <strong>Self-Hoster Customization Notice:</strong> Qmart Open Core is Apache-2.0 open-source software. Any individual or organization operating a self-hosted instance is the independent <strong>Data Controller / Personal Information Processor</strong> for that deployment and <strong>must</strong> update the operator identity, physical/legal address, enabled sub-processors (such as <code>QMART_DISABLE_REMOTE_GEOIP</code>, <code>QMART_QLY_IDENTITY_URL</code>, <code>QMART_CF_EMAIL_*</code>, or R2 backups), and contact emails before serving end users.
          </p>
        </div>
      </section>
    </>
  );
}

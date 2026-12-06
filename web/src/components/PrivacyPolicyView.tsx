"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import StoreShell from "@/components/StoreShell";
import { AxIcon } from "@/components/UiControls";
import { useI18n } from "@/lib/i18n";

const EFFECTIVE_DATE_ZH = "2026 年 12 月 5 日";
const EFFECTIVE_DATE_EN = "December 5, 2026";

export default function PrivacyPolicyView() {
  const { locale, t } = useI18n();
  const [langOverride, setLangOverride] = useState<"zh" | "en" | null>(null);

  useEffect(() => {
    setLangOverride(null);
  }, [locale]);

  const isZh = langOverride ? langOverride === "zh" : locale.startsWith("zh");

  return (
    <StoreShell activeNav="privacy">
      <div className="privacy-page">
        {/* Top Hero Card */}
        <section className="panel privacy-hero">
          <div className="panel-body privacy-hero-body">
            <div className="privacy-hero-top">
              <Link href="/" className="icon-button" style={{ height: 32 }}>
                <AxIcon name="arrowLeft" size={14} />
                <span>{t("backToStore")}</span>
              </Link>

              <div className="segmented" role="group" aria-label="Policy language">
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

            <div className="privacy-hero-identity">
              <div className="squircle privacy-hero-logo has-img">
                <img src="/qmart-logo.png" alt="Qmart" />
              </div>
              <div style={{ minWidth: 0, flex: 1 }}>
                <div className="privacy-badge-row">
                  <span className="privacy-pill privacy-pill-blue">
                    <AxIcon name="shield" size={13} />
                    {isZh ? "隐私与数据透明声明" : "Privacy & Data Transparency"}
                  </span>
                  <span className="privacy-pill">
                    {isZh ? `更新日期：${EFFECTIVE_DATE_ZH}` : `Last updated: ${EFFECTIVE_DATE_EN}`}
                  </span>
                </div>
                <h1 className="privacy-title">
                  {isZh ? "Qmart 隐私政策" : "Qmart Privacy Policy"}
                </h1>
                <p className="privacy-lead">
                  {isZh
                    ? "适用于 Qmart 鸿蒙原生客户端（com.cex.qmart）、Qmart 网页应用商店（mart.qabc.net）、开发者控制台及相关 API 服务。我们坚持数据最小化、本机优先处理、零广告 SDK 与零隐私售卖原则。"
                    : "Applies to the Qmart HarmonyOS native client (com.cex.qmart), Qmart WebStore (mart.qabc.net), Developer Console, and related API services. We follow strict data minimization, on-device-first processing, zero ad SDKs, and zero sale of personal data."}
                </p>
              </div>
            </div>

            {/* Key Guarantees Strip */}
            <div className="privacy-highlights">
              <div className="privacy-highlight-item">
                <strong>{isZh ? "免登录浏览与下载" : "No Account Required"}</strong>
                <span>
                  {isZh
                    ? "浏览目录、下载开源应用及本机签装均无需注册 Qmart 账号。"
                    : "Browsing apps, downloading packages, and local sideloading require no Qmart login."}
                </span>
              </div>
              <div className="privacy-highlight-item">
                <strong>{isZh ? "签名密钥绝不出设备" : "Keys Never Leave Your Device"}</strong>
                <span>
                  {isZh
                    ? "华为开发者登录态、调试证书、私钥与无线调试均仅在您本机处理。"
                    : "Huawei AGC sessions, signing certificates, private keys, and HDC debug links stay strictly local."}
                </span>
              </div>
              <div className="privacy-highlight-item">
                <strong>{isZh ? "零广告与跨应用追踪" : "Zero Ads & Tracking"}</strong>
                <span>
                  {isZh
                    ? "不集成任何第三方广告 SDK，不采集 IMEI/SN/通讯录/定位，不画像售卖。"
                    : "No ad SDKs, no IMEI/SN/contacts/location collection, and no behavioral profiling or data sales."}
                </span>
              </div>
            </div>
          </div>
        </section>

        {/* Policy Body */}
        <article className="panel privacy-article">
          <div className="panel-body privacy-article-body">
            {isZh ? <ChinesePolicyBody /> : <EnglishPolicyBody />}
          </div>
        </article>
      </div>
    </StoreShell>
  );
}

function ChinesePolicyBody() {
  return (
    <>
      <section className="privacy-section">
        <h2>1. 引言与适用范围</h2>
        <p>
          欢迎使用 <strong>Qmart</strong>（包括面向 HarmonyOS NEXT 手机、平板与 PC / 2in1 的原生客户端
          <code>com.cex.qmart</code>，以及部署于 <code>https://mart.qabc.net</code> 的网页端应用商店、开发者控制台和配套接口，以下统称“本服务”）。
        </p>
        <p>
          我们深知个人信息与设备安全的重要性。本隐私政策将透明、清晰地向您说明：我们在提供服务的过程中会收集哪些必要信息、哪些敏感数据严格保留在您的设备本地、我们申请的系统权限用途，以及您对自身数据享有的控制与删除权利。
        </p>
      </section>

      <section className="privacy-section">
        <h2>2. 我们收集和使用的信息</h2>
        <p>我们仅在实现对应产品功能的最小必要范围内收集信息，绝不收集与核心功能无关的个人敏感信息：</p>

        <div className="privacy-table-wrap">
          <table className="privacy-table">
            <thead>
              <tr>
                <th>业务场景</th>
                <th>收集或处理的信息</th>
                <th>使用目的</th>
                <th>是否必需</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>应用浏览与下载</strong></td>
                <td>常规 HTTP 访问日志（IP、请求路径、User-Agent、时间戳）</td>
                <td>提供目录查询、下载计数、防刷防滥用及故障排查</td>
                <td>基本功能必需</td>
              </tr>
              <tr>
                <td><strong>客户端匿名统计与自更新</strong></td>
                <td>随机生成的本地匿名 <code>client_id</code>、终端访问 IP 及解析后的国家/地区代码、设备类型（手机/平板/PC）、通用机型名、Qmart 版本号、系统版本、界面语言</td>
                <td>统计装机量、设备形态兼容性、国家/地区分布及检测 Qmart 客户端自身新版本（不绑定真实身份、手机号、IMEI 或设备序列号）</td>
                <td>基本功能必需</td>
              </tr>
              <tr>
                <td><strong>应用更新推送（MeoW / WebPush）</strong></td>
                <td>匿名 <code>client_id</code>、推送通道类型、您主动绑定并经一次性验证码验证的 MeoW 昵称（或浏览器 WebPush 订阅端点及 <code>p256dh</code>/<code>auth</code> 加密公钥）、已安装/监听的 Qmart 收录应用包名与版本号</td>
                <td>仅针对您设备上已安装或主动订阅的应用发送新版本更新通知</td>
                <td>可选（主动开启后生效，可随时关闭清除）</td>
              </tr>
              <tr>
                <td><strong>端侧众包版本探测</strong></td>
                <td>客户端访问公开 GitHub <code>releases.atom</code> 发现的新版本标签（<code>slug</code> 与公开 <code>tag_name</code>）</td>
                <td>触发服务端核验官方仓库新版本并及时同步给社区用户，不包含个人身份信息</td>
                <td>可选（仅上报公开版本标签）</td>
              </tr>
              <tr>
                <td><strong>开发者、评论与志愿者账号</strong></td>
                <td>电子邮箱、用户名、显示名称、头像链接、单向加密哈希密码（或 Google OAuth 唯一标识）、您主动提交的应用资料、认领证明与评分评论</td>
                <td>提供登录鉴权、应用上架与版本管理、开源仓库所有权认领、发表评分评论及社区志愿审核</td>
                <td>可选（仅注册/登录时收集）</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section className="privacy-section">
        <h2>3. 严格保留在您设备本地的数据（绝不上传 Qmart 服务器）</h2>
        <p>为最大程度保障您的账号与设备安全，以下高敏感操作<strong>完全在您的鸿蒙设备本机沙箱内执行</strong>，Qmart 服务器不会接收、中转或保存：</p>
        <ul>
          <li>
            <strong>华为开发者账号与端侧签名凭据</strong>：当您在客户端内登录华为开发者账号以申请个人调试证书、调试 Profile 或进行本机 HAP/APP 签名时，认证会话、证书、私钥及设备 UDID 仅在您的设备与华为官方 AppGallery Connect（AGC）接口之间直接通信。
          </li>
          <li>
            <strong>无线调试（HDC）与局域网安装</strong>：客户端对本机回环（<code>127.0.0.1</code>）或您主动连接的局域网设备执行的无线调试通信，仅在您的本机或局域网内部完成，仅在安装/提取任务期间按需建立并在空闲后自动断开。
          </li>
          <li>
            <strong>本地下载包与偏好设置</strong>：您下载的安装包缓存、深浅色外观、语言设置及已安装应用本地缓存均存储于应用本地沙箱目录中，卸载应用或清除应用数据即可彻底删除。
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>4. 鸿蒙客户端系统权限说明（<code>com.cex.qmart</code>）</h2>
        <p>Qmart 鸿蒙原生客户端严格遵循最小权限原则，仅声明以下 4 项系统权限：</p>
        <div className="privacy-table-wrap">
          <table className="privacy-table">
            <thead>
              <tr>
                <th>系统权限名称</th>
                <th>用途说明</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><code>ohos.permission.INTERNET</code></td>
                <td>访问 Qmart 商店目录与详情、从 GitHub 或镜像下载安装包、检查版本更新，以及在端侧签装时直连华为官方 AGC 服务。</td>
              </tr>
              <tr>
                <td><code>ohos.permission.GET_NETWORK_INFO</code></td>
                <td>读取当前网络与 Wi-Fi 连接可用状态，以优化下载重试策略及本地无线调试连接。</td>
              </tr>
              <tr>
                <td><code>ohos.permission.KEEP_BACKGROUND_RUNNING</code></td>
                <td>仅在您主动下载或安装安装包期间临时申请 <code>dataTransfer</code> 长时任务，防止切后台中断传输；任务完成、取消或失败后立即释放。</td>
              </tr>
              <tr>
                <td><code>ohos.permission.GET_BUNDLE_INFO</code></td>
                <td>在设备本地查询 Qmart 收录应用的已安装状态与版本号，以便准确展示「安装 / 更新 / 打开」状态，并确保更新推送仅提醒您已安装的应用。</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p className="privacy-note">
          Qmart 不申请位置信息、相机、麦克风、通讯录、短信、通话记录、相册读写或剪贴板后台监听等无关权限。
        </p>
      </section>

      <section className="privacy-section">
        <h2>5. 第三方服务与数据共享原则</h2>
        <p>
          <strong>我们绝不向任何第三方出售、出租或交易您的个人信息，也不接入任何第三方广告联盟或商业统计追踪 SDK。</strong>
          仅当您使用特定功能时，客户端或服务端会与以下必要基础设施交互：
        </p>
        <ul>
          <li>
            <strong>GitHub（github.com）</strong>：用于同步开源鸿蒙应用的公开 Release 元数据及直接下载开源安装包。
          </li>
          <li>
            <strong>MeoW 推送服务（api.chuckfang.com）</strong>：仅当您在「推送配置」中主动绑定 MeoW 昵称后，我们才会向该昵称推送应用更新标题、摘要及 <code>qmart://</code> 跳转链接。
          </li>
          <li>
            <strong>浏览器 WebPush 推送通道</strong>：仅当您在网页端主动授权开启浏览器推送通知时，通过标准 RFC 8291 VAPID 端到端加密协议向您的浏览器推送服务商投递更新通知。
          </li>
          <li>
            <strong>Google OAuth</strong>：仅当您主动选择“使用 Google 登录”开发者/评论账号时，用于验证您的 Google 身份并返回基本资料（邮箱、昵称、头像）。
          </li>
          <li>
            <strong>华为 AppGallery Connect（AGC）</strong>：仅当您在鸿蒙客户端内使用端侧签名功能时，由您的设备本机直接访问，不经过 Qmart 服务器。
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>6. 数据存储、安全保护与留存期限</h2>
        <ul>
          <li>全站接口与网页均强制采用 HTTPS/TLS 加密传输。</li>
          <li>账号密码采用高强度单向加盐哈希存储，认证令牌支持服务端版本吊销；MeoW 绑定验证码以哈希形式短暂存储并在 10 分钟后失效。</li>
          <li>我们仅在为您提供服务所必需的期限内保留相关数据：取消推送订阅后即停止推送并可清除绑定记录；注销账号后将删除或匿名化处理您的账户凭据。</li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>7. 您的权利与控制方式</h2>
        <ul>
          <li><strong>管理或关闭推送</strong>：您可随时在 Qmart 客户端「设置 → 推送配置」或网页端「更新推送」弹窗中关闭通知、解绑 MeoW 昵称或取消浏览器 WebPush 订阅。</li>
          <li><strong>清除本地数据</strong>：您可随时通过鸿蒙系统设置清除 Qmart 的本地存储与缓存，或直接卸载 Qmart。</li>
          <li><strong>查询、更正与删除账号</strong>：如您希望导出、更正或永久删除您的开发者/评论账号及关联数据，请通过下方联系方式与我们联系，我们将在核验身份后的 15 个工作日内完成处理。</li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>8. 未成年人保护与政策更新</h2>
        <p>
          本服务主要面向具备完全民事行为能力的鸿蒙用户及开发者。若您为未满 14 周岁的儿童或未成年人，请在监护人指导并同意下阅读本政策及使用本服务；如监护人发现未成年人在未获同意的情况下提供了个人信息，请联系我们及时删除。
        </p>
        <p>
          随着功能演进，我们可能适时更新本隐私政策，并在本页面顶部标明最新更新日期。若涉及核心数据处理规则的重大变更，我们将通过网站公告或客户端提示通知您。
        </p>
      </section>

      <section className="privacy-section privacy-contact-box">
        <h2>9. 联系我们</h2>
        <p>如您对本隐私政策有任何疑问、建议，或需要行使数据查询与删除权利，请通过以下方式联系 Qmart 团队：</p>
        <ul>
          <li>
            隐私与支持邮箱：
            <a href="mailto:admin@mart.qabc.net" className="privacy-link">
              admin@mart.qabc.net
            </a>
          </li>
          <li>
            开源项目与问题反馈：
            <a
              href="https://github.com/llnode/qmart/issues"
              target="_blank"
              rel="noreferrer"
              className="privacy-link"
            >
              https://github.com/llnode/qmart/issues
            </a>
          </li>
          <li>
            官方网站：
            <a href="https://mart.qabc.net" className="privacy-link">
              https://mart.qabc.net
            </a>
          </li>
        </ul>
      </section>
    </>
  );
}

function EnglishPolicyBody() {
  return (
    <>
      <section className="privacy-section">
        <h2>1. Introduction &amp; Scope</h2>
        <p>
          Welcome to <strong>Qmart</strong>, including the native HarmonyOS NEXT application (
          <code>com.cex.qmart</code> for Phone, Tablet, and PC / 2in1), the WebStore at{" "}
          <code>https://mart.qabc.net</code>, the Developer Console, and related API services (collectively, the
          &ldquo;Service&rdquo;).
        </p>
        <p>
          This Privacy Policy explains clearly what minimal information we collect, what sensitive credentials stay
          strictly on your device, why the HarmonyOS client declares each system permission, and how you can control or
          delete your data.
        </p>
      </section>

      <section className="privacy-section">
        <h2>2. Information We Collect &amp; Use</h2>
        <p>We collect only the minimum data strictly necessary to operate each feature you choose to use:</p>

        <div className="privacy-table-wrap">
          <table className="privacy-table">
            <thead>
              <tr>
                <th>Feature</th>
                <th>Data Processed</th>
                <th>Purpose</th>
                <th>Required?</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>Browsing &amp; Downloads</strong></td>
                <td>Standard web access logs (IP address, request path, User-Agent, timestamp)</td>
                <td>Serve app catalog, track download counts, prevent abuse, and diagnose service errors</td>
                <td>Essential</td>
              </tr>
              <tr>
                <td><strong>Anonymous Client Telemetry &amp; Self-Update</strong></td>
                <td>Random locally generated <code>client_id</code>, client IP address and resolved country/region code, device form factor (phone/tablet/pc_2in1), generic device model, Qmart version, HarmonyOS version, UI locale</td>
                <td>Aggregate install counts, regional distribution, compatibility statistics, and check for Qmart client updates (never tied to IMEI, serial number, phone number, or real identity)</td>
                <td>Essential</td>
              </tr>
              <tr>
                <td><strong>Update Notifications (MeoW / WebPush)</strong></td>
                <td>Anonymous <code>client_id</code>, push channel, verified MeoW nickname (confirmed via one-time 6-digit code) or browser VAPID WebPush endpoint &amp; encryption keys (<code>p256dh</code>/<code>auth</code>), plus watched/installed Qmart-listed bundle names and version codes</td>
                <td>Deliver update notifications strictly for apps installed on your device or explicitly watched</td>
                <td>Optional (opt-in; disable anytime)</td>
              </tr>
              <tr>
                <td><strong>Crowdsourced Release Checks</strong></td>
                <td>Public GitHub <code>releases.atom</code> release tag (<code>slug</code> and public <code>tag_name</code>)</td>
                <td>Trigger server-side verification of new upstream releases without attaching personal data</td>
                <td>Optional (public tags only)</td>
              </tr>
              <tr>
                <td><strong>Developer, Reviewer &amp; Volunteer Accounts</strong></td>
                <td>Email, username, display name, avatar URL, salted password hash (or Google OAuth subject ID), submitted app listings, ownership claim proofs, ratings and reviews</td>
                <td>Authentication, publishing/claiming apps, posting user reviews, and volunteer moderation</td>
                <td>Optional (only when you sign in)</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section className="privacy-section">
        <h2>3. Data Processed Strictly On-Device (Never Uploaded to Qmart Servers)</h2>
        <p>
          To protect your accounts and devices, the following sensitive operations run{" "}
          <strong>exclusively inside your HarmonyOS device sandbox</strong> and are never sent to or stored by Qmart
          servers:
        </p>
        <ul>
          <li>
            <strong>Huawei Developer Account &amp; Signing Credentials</strong>: When signing HAP/APP packages on your
            device, Huawei AppGallery Connect (AGC) authentication sessions, debug certificates, private keys, and
            device UDIDs communicate directly between your device and official Huawei AGC endpoints.
          </li>
          <li>
            <strong>Wireless Debugging (HDC) &amp; Local Installation</strong>: Loopback (<code>127.0.0.1</code>) or
            LAN wireless debugging sessions operate solely on your device/local network, connect only on demand during
            active install/grab tasks, and disconnect automatically when idle.
          </li>
          <li>
            <strong>Local Packages &amp; Preferences</strong>: Downloaded installation packages, theme/language settings,
            and local install-status caches remain in your local app sandbox and are completely removed when you clear
            app data or uninstall Qmart.
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>4. HarmonyOS Client System Permissions (<code>com.cex.qmart</code>)</h2>
        <p>Qmart follows least-privilege principles and declares only 4 system permissions:</p>
        <div className="privacy-table-wrap">
          <table className="privacy-table">
            <thead>
              <tr>
                <th>Permission</th>
                <th>Purpose</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><code>ohos.permission.INTERNET</code></td>
                <td>Load store catalog, download HAP/APP packages, check updates, and communicate directly with Huawei AGC for on-device signing.</td>
              </tr>
              <tr>
                <td><code>ohos.permission.GET_NETWORK_INFO</code></td>
                <td>Detect network/Wi-Fi availability for download scheduling and local wireless debugging.</td>
              </tr>
              <tr>
                <td><code>ohos.permission.KEEP_BACKGROUND_RUNNING</code></td>
                <td>Temporarily request a <code>dataTransfer</code> continuous task only while an active download/install is running, released immediately upon completion or cancellation.</td>
              </tr>
              <tr>
                <td><code>ohos.permission.GET_BUNDLE_INFO</code></td>
                <td>Locally check installed status and version codes of Qmart-listed packages to show accurate Install/Update/Open actions and filter update alerts to installed apps.</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p className="privacy-note">
          Qmart does not request location, camera, microphone, contacts, SMS, call logs, photo-library write access, or
          background clipboard monitoring.
        </p>
      </section>

      <section className="privacy-section">
        <h2>5. Third-Party Services &amp; Data Sharing</h2>
        <p>
          <strong>
            We never sell, rent, or trade your personal information, and we embed zero third-party advertising SDKs or
            cross-app tracking SDKs.
          </strong>{" "}
          External services are contacted only when you invoke the corresponding feature:
        </p>
        <ul>
          <li>
            <strong>GitHub (github.com)</strong>: Public open-source release metadata and package downloads.
          </li>
          <li>
            <strong>MeoW Push (api.chuckfang.com)</strong>: Only when you explicitly bind a MeoW nickname, used to deliver
            update notification titles and <code>qmart://</code> deep links.
          </li>
          <li>
            <strong>Browser WebPush Gateways</strong>: Only when you opt into WebPush in a browser, using RFC 8291 VAPID
            encrypted push payloads.
          </li>
          <li>
            <strong>Google OAuth</strong>: Only when you choose &ldquo;Sign in with Google&rdquo; for developer or
            reviewer accounts.
          </li>
          <li>
            <strong>Huawei AppGallery Connect (AGC)</strong>: Contacted directly from your device only if you use
            on-device debug signing.
          </li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>6. Security, Retention &amp; Your Rights</h2>
        <ul>
          <li>All traffic is encrypted over HTTPS/TLS; passwords are stored as salted one-way hashes; MeoW verification codes are hashed and expire after 10 minutes.</li>
          <li>You can disable push notifications or unbind your MeoW nickname anytime under <strong>Settings → Push Configuration</strong> (or the WebStore Push dialog).</li>
          <li>You can clear local caches/certificates or uninstall Qmart anytime in HarmonyOS Settings.</li>
          <li>You may request access, correction, or deletion of your developer/reviewer account and associated content by contacting us below (processed within 15 business days after verification).</li>
        </ul>
      </section>

      <section className="privacy-section">
        <h2>7. Children&apos;s Privacy &amp; Policy Updates</h2>
        <p>
          Qmart is intended for general HarmonyOS users and developers. Minors should use the Service with guardian
          guidance and consent. If we learn that personal data from a minor was submitted without consent, we will
          promptly remove it upon notice.
        </p>
        <p>
          We may update this Privacy Policy as features evolve and will update the effective date at the top of this
          page. Material changes will be highlighted via site or in-app notices.
        </p>
      </section>

      <section className="privacy-section privacy-contact-box">
        <h2>8. Contact Us</h2>
        <p>For privacy inquiries, data deletion requests, or feedback, please contact the Qmart team:</p>
        <ul>
          <li>
            Email:{" "}
            <a href="mailto:admin@mart.qabc.net" className="privacy-link">
              admin@mart.qabc.net
            </a>
          </li>
          <li>
            Issue Tracker:{" "}
            <a
              href="https://github.com/llnode/qmart/issues"
              target="_blank"
              rel="noreferrer"
              className="privacy-link"
            >
              https://github.com/llnode/qmart/issues
            </a>
          </li>
          <li>
            Website:{" "}
            <a href="https://mart.qabc.net" className="privacy-link">
              https://mart.qabc.net
            </a>
          </li>
        </ul>
      </section>
    </>
  );
}

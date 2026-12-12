# Qmart Open Core Privacy Policy / 隐私政策

**Effective Date / 生效日期:** December 6, 2026

## 1. Global Compliance (PIPL / GDPR / CCPA-CPRA) / 适用范围与全球合规承诺

This Privacy Policy applies to **Qmart Open Core** (`org.qmart.opencore`, repository `llnode/qmart-open-core`, web storefront, and `edition=open_core` catalog APIs) provided globally, including Mainland China and international jurisdictions, in alignment with the PRC Personal Information Protection Law (PIPL), EU/UK GDPR, and California CCPA/CPRA.

本隐私政策适用于面向全球（含中国大陆及海外国家和地区）提供的开源应用目录 **Qmart Open Core**（`org.qmart.opencore` 及 Open Core 目录 API），遵循合法、正当、必要、透明与数据最小化原则。

## 2. Native Client Permissions (Minimal Footprint) / 客户端最小权限清单

As declared in `native/entry/src/main/module.json5`, the Qmart Open Core HarmonyOS / OpenHarmony client requests **only two network permissions**:

- `ohos.permission.INTERNET` — fetch catalog metadata, icons, public GitHub release feeds, and optional telemetry/notifications.
- `ohos.permission.GET_NETWORK_INFO` — detect connectivity status before issuing network requests.

Qmart Open Core requests **zero** bundle-scanning or installed-app enumeration permissions (no `GET_BUNDLE_INFO`), **zero** background-running permissions (no `KEEP_BACKGROUND_RUNNING`), **zero** wireless-debugging / HDC or signing permissions, and **zero** location, contacts, camera, microphone, or storage permissions. It collects no IMEI, OAID, UDID, MAC address, or hardware serial numbers, touches zero Huawei accounts or signing keys, and contains **zero** third-party advertising or cross-app tracking SDKs. We never sell or share personal data for behavioral advertising.

## 3. Data We Process & Retention / 数据处理范围与保存期限

### 3.1 Real-Time Regional IP Matching (Not Persisted on Browse)
Standard catalog API requests (`GET /api/v1/apps`, `GET /api/v1/store/*`, `GET /api/v1/explore/*`, `GET /api/v1/region`) resolve the caller's 2-letter ISO-3166-1 alpha-2 country code in memory (from trusted reverse-proxy edge headers such as `CF-IPCountry` or `X-Vercel-IP-Country`) solely to return applications whose official Huawei AppGallery or AppTest links are lawfully available in the user's region. Standard catalog browsing does not persist raw client IP addresses in the application database.

### 3.2 Optional Anonymous Telemetry (Toggleable in Settings)
When **"Anonymous Telemetry"** is enabled in client Settings (`POST /api/v1/telemetry/heartbeat`), the server records the following fields in `client_installs`:

| Field | Description & Retention |
| --- | --- |
| `client_id` | Random locally generated install UUID (not linked to hardware IDs or user accounts) |
| `device_type` | Device form factor (`phone`, `tablet`, `pc_2in1`, or `unknown`) |
| `device_name` | Device model/name string reported by the client |
| `app_version` | Qmart Open Core semantic version string |
| `version_code` | Numeric client build/version code |
| `os_version` | Operating system version string |
| `locale` | Interface language/locale tag (e.g. `zh-Hans`, `en-US`) |
| `country_code` | Non-personal 2-letter ISO-3166-1 alpha-2 country/region code (retained for aggregate regional statistics) |
| `launch_count` | Cumulative client launch counter |
| `first_seen_at` | UTC timestamp of first recorded heartbeat |
| `last_seen_at` | UTC timestamp of most recent recorded heartbeat |
| `last_ip` *(transient)* | Transient client IP address (tracked with `last_ip_recorded_at`), **automatically purged after 7 days** by default (`QMART_TELEMETRY_IP_RETENTION_DAYS=7`) and **scrubbed from Cloudflare R2 database backups** |

- **Immediate Opt-Out, Scrubbing & Re-Opt-In:** Turning off "Anonymous Telemetry" in Settings stops all future telemetry heartbeats and immediately invokes `POST /api/v1/telemetry/opt-out`, which clears `last_ip` / `last_ip_recorded_at` for that `client_id` and sets `opted_out = true` so delayed retries cannot re-store IP data. Re-enabling "Anonymous Telemetry" in Settings explicitly invokes `POST /api/v1/telemetry/opt-in` before resuming heartbeats.

### 3.3 Crowdsourced Release Tag Checks
On app launch or app detail view (when Anonymous Telemetry is enabled on Native, or per-session throttled on Web detail pages), the Native client may send a single direct read-only request to a cataloged app's public GitHub `releases.atom` feed — and the Web detail page may send a read-only check to GitHub's public `/releases/latest` API — reporting only a newly observed public tag name (`observed_tag`) for authoritative server-side verification. No user GitHub credentials are accessed or transmitted.

### 3.4 Web Storefront Browser Storage (`localStorage / sessionStorage`)
Public browsing on the Web storefront sets **zero** third-party advertising or cross-site tracking cookies. The Web client uses browser `localStorage` and `sessionStorage` strictly for essential local state and user preferences:

- `qmart_theme` (`localStorage`) — selected light/dark/system theme preference.
- `qmart_locale` (`localStorage`) — selected interface language.
- `qmart_webpush_client_id` (`localStorage`) — random browser UUID generated only when you tap **"Watch Updates"** or configure WebPush / MeoW update alerts.
- `qmart_watched_app_slugs` (`localStorage`) — list of app slugs you explicitly opted in to watch for release updates.
- `qmart_dev_token` and `qmart_admin_token` (`localStorage`) — JWT session tokens stored only when you explicitly sign in to the Developer, Volunteer, or Admin consoles (cleared on sign-out).
- `qmart_oc_hint_probe_<slug>` (`sessionStorage`) — per-session cooldown timestamp throttling client-side GitHub release tag checks per app detail page.

### 3.5 Developer Accounts, Reviews, Push Subscriptions & Legal Notices
Only when you explicitly register an account, submit or claim an app, post a review, opt in to update alerts, or file a takedown notice do we store the data you voluntarily provide (such as email address, username, salted password hash, push subscription endpoint or MeoW nickname, submission metadata, and moderation/takedown records). You may delete push subscriptions with one click and request account deletion at any time, subject to statutory legal/audit retention obligations.

## 4. Sub-Processors, Optional Integrations & External Links / 第三方子处理者与跨境传输

Depending on how a deployment is configured, minimal traffic may interact with the following services under TLS encryption:

- **Cloudflare (Active on reference deployment):** CDN, HTTPS/TLS termination, DDoS protection, edge country resolution (`CF-IPCountry`), optional **Cloudflare R2** encrypted database/media backups (with telemetry `last_ip` scrubbed), and optional **Cloudflare Email Sending** (when configured via `QMART_CF_EMAIL_*` for developer/claim notifications).
- **GitHub (`github.com`, `api.github.com`, `raw.githubusercontent.com`, `token.actions.githubusercontent.com`):** Public Releases / `releases.atom` feeds, repository ownership claim files, and GitHub Actions OIDC JWKS verification.
- **Optional Google OAuth Relay (`QMART_QLY_IDENTITY_URL`):** **Disabled by default** in self-hosted Open Core deployments. When explicitly enabled by an operator for console login, requests only `openid email profile` scopes (no mailbox access).
- **Optional Update Push Endpoints (MeoW / WebPush):** **Opt-in only.** When a user subscribes to update alerts, notifications are sent to the configured MeoW API endpoint (`QMART_MEOW_API_BASE`, default `https://api.chuckfang.com`) or the user's browser WebPush service (RFC 8291 VAPID via `pywebpush`).
- **Google Public DNS-over-HTTPS (`dns.google`):** Queried server-side solely when a developer initiates a `dns_txt` ownership claim to look up `_qmart-claim.<domain>` TXT records; no end-user IP or personal data is sent.
- **Remote GeoIP Lookup (`api.country.is`) — Disabled by Default in Open Core:** Forwarding visitor IP addresses to third-party `api.country.is` is **disabled by default** in Qmart Open Core (`QMART_DISABLE_REMOTE_GEOIP=1`). It is only contacted if a self-hosting operator explicitly overrides `QMART_DISABLE_REMOTE_GEOIP=0` when trusted proxy country headers are unavailable.
- **Huawei AppGallery / AppTest (External Redirects):** Opening an AppGallery or AppTest link redirects to Huawei's official platform, governed by Huawei's own privacy notice.

**Cross-Border Transfers (PIPL Art. 38–39 / GDPR Chapter V):** On global deployments such as `mart.qabc.net`, minimal technical requests and optional telemetry or voluntary submissions may transit Cloudflare edge nodes and servers outside your country/region under TLS encryption. You can avoid all telemetry transmission by disabling "Anonymous Telemetry" in Settings.

## 5. Your Rights & Minors' Protection / 您的隐私权利与未成年人保护

Under PIPL, EU/UK GDPR, and California CCPA/CPRA, you have the right to access, copy, correct, delete, or restrict processing of your personal information, withdraw consent at any time (including disabling telemetry in Settings), request explanations of our processing rules, and lodge complaints with competent data protection authorities. Minors under 14 (in Mainland China) or under the applicable digital consent age (13–16 internationally) should use the Service only with guardian consent.

## 6. Data Controller, Operator Contact & Self-Hoster Notice / 数据控制者、联系方式与自托管声明

- **Reference Community Deployment (`https://mart.qabc.net`):** Operated by the **Qmart Open Core Project** (`llnode/qmart-open-core` community maintainers).
- **Consolidated Project Contacts:**
  - **Privacy & Data Subject Requests (PIPL / GDPR / CCPA-CPRA):** `privacy@qabc.net` (response within 15 business days)
  - **Legal, Terms & DMCA / EU DSA Takedowns:** `legal@qabc.net` or `https://mart.qabc.net/dmca` (see [DMCA.md](./DMCA.md))
  - **Security Vulnerability Reports:** `security@qabc.net` (see [SECURITY.md](./SECURITY.md))

> **Self-Hoster Customization Notice:** Qmart Open Core is Apache-2.0 open-source software. Any individual or organization operating a self-hosted instance is the independent **Data Controller / Personal Information Processor** for that deployment and **must** update the operator identity, physical/legal address, enabled sub-processors (e.g., whether `QMART_DISABLE_REMOTE_GEOIP`, `QMART_QLY_IDENTITY_URL`, `QMART_CF_EMAIL_*`, or R2 backups are enabled), and contact emails in this policy and the web UI before serving end users.

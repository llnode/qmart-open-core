# Qmart Open Core Privacy Policy / 隐私政策

**Effective Date / 生效日期:** December 6, 2026

## 1. Global Compliance (PIPL / GDPR / CCPA-CPRA)
This Privacy Policy applies to **Qmart Open Core** (`org.qmart.opencore`) provided globally, including Mainland China and international regions, in alignment with the PRC Personal Information Protection Law (PIPL), EU/UK GDPR, and California CCPA/CPRA.

## 2. Minimal Data & IP Address Handling
- **Real-Time Regional IP Matching (Not Persisted on Browse):** Standard catalog API requests resolve the caller's 2-letter ISO country code in memory (via edge `CF-IPCountry` header or ephemeral lookup) solely to return applications whose AppGallery / AppTest links are lawfully available in the user's region. Standard browsing requests do not store raw IP addresses in the application database.
- **Optional Anonymous Telemetry (Toggleable in Settings):** When "Anonymous Telemetry" is enabled in Settings, the client sends a random install UUID (`client_id`), device form factor, app version, OS version, locale, transient client IP, and country code.
- **Strict 7-Day Automatic IP Purge:** Stored telemetry IP addresses (`last_ip`) are **automatically purged after 7 days**, retaining only non-personal ISO-3166-1 alpha-2 country codes (`country_code`) for global regional statistics.
- **Immediate Opt-Out & Scrubbing:** Turning off "Anonymous Telemetry" in Settings stops all future telemetry and immediately calls `POST /api/v1/telemetry/opt-out` to erase any stored IP address for that device.
- **Crowdsourced Release Tag Checks:** Clients may send a single direct read-only request to a public GitHub `releases.atom` feed on open and report newly observed tag names only; no user credentials are accessed.
- **Zero Sensitive Permissions & Zero Ad SDKs:** Qmart Open Core requests only `ohos.permission.INTERNET`, collects no IMEI/OAID/UDID/contacts/GPS/camera/microphone data, touches zero Huawei accounts or signing keys, and contains zero third-party ad or tracking SDKs. We never sell personal data.

## 3. External Store Links & Cross-Border Notice
Opening an AppGallery or AppTest link redirects to Huawei's official platform, governed by Huawei's privacy notice. Minimal API traffic transits TLS-encrypted global infrastructure (including Cloudflare edge nodes); users may disable telemetry entirely in Settings.

## 4. User Rights & Contact
Under PIPL, GDPR, and CCPA/CPRA, you have the right to access, copy, correct, delete, withdraw consent (including disabling telemetry in Settings), and lodge complaints with supervisory authorities. Contact: `privacy@qabc.net` (response within 15 business days).

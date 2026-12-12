# Security Policy

## Reporting a Vulnerability

Please **do not** open a public GitHub issue for security vulnerabilities.
Instead, report security issues privately via:
- GitHub Security Advisories on `llnode/qmart-open-core`, or
- Email: `security@qabc.net`

Please include reproduction steps, affected component (`server/`, `web/`, `native/`, or `.github/workflows/`), and potential impact. We acknowledge reports within 48 hours and aim to release fixes promptly.

For non-security inquiries:
- Privacy & data erasure requests: `privacy@qabc.net` (see [PRIVACY.md](./PRIVACY.md))
- Copyright, trademark, malware listing, or EU DSA takedowns: `https://mart.qabc.net/dmca` or `legal@qabc.net` (see [DMCA.md](./DMCA.md))

## Supply-Chain & Verification Guarantees

- **Zero Signing Keys in Client/Server:** Qmart Open Core contains zero personal debug-certificate signing keys, zero AGC login tokens, zero local HDC wireless-debugging code, and zero native C++/Rust signing libraries.
- **Minimal Native Permissions:** The HarmonyOS / OpenHarmony client declares only `ohos.permission.INTERNET` and `ohos.permission.GET_NETWORK_INFO` (`native/entry/src/main/module.json5`).
- **GitHub Actions OIDC Verification:** Developer ownership claims verify short-lived RS256 OIDC JWTs directly against `https://token.actions.githubusercontent.com/.well-known/jwks` with strict `iss`, `aud`, `exp`, `nbf`, and `repository` checks. The reusable workflow (`.github/workflows/qmart-open-core-publish.yml`) enforces HTTPS-only `api_base`, URL-encodes `audience`, masks OIDC tokens immediately (`::add-mask::`), and pipes JSON over stdin so tokens never appear in CLI arguments.
- **Crowdsourced Update Safety:** Clients report only observed public tag names (`observed_tag`); the server never trusts client-supplied binary URLs and always re-verifies upstream releases authoritatively against the bound GitHub repository.
- **Privacy by Design & Anti-Spoofing:**
  - Reverse-proxy IP/country headers (`CF-Connecting-IP`, `CF-IPCountry`, `X-Forwarded-For`) are honored only from trusted proxy peers (`QMART_TRUST_PROXY_MODE` / `QMART_TRUSTED_PROXIES`).
  - Remote third-party GeoIP lookup (`api.country.is`) is disabled by default in Open Core (`QMART_DISABLE_REMOTE_GEOIP=1`).
  - Telemetry terminal IPs (`last_ip`) are automatically purged after 7 days (`QMART_TELEMETRY_IP_RETENTION_DAYS=7`), scrubbed from R2 database backups, and immediately cleared via `POST /api/v1/telemetry/opt-out`.

## Self-Hoster Production Hardening Checklist

Before exposing a self-hosted Qmart Open Core instance to the public internet, operators **must**:
1. Set `QMART_ENV=production` so startup fails fast if required secrets are missing or weak.
2. Generate and set a high-entropy random `QMART_SECRET_KEY` (at least 32 characters); never reuse placeholder values from `server/.env.example`.
3. Leave `QMART_ADMIN_PASSWORD` empty unless intentionally bootstrapping an initial admin account, and always use a strong unique password (or restrict admin promotion via `QMART_ADMIN_EMAILS`).
4. Keep `QMART_EDITION=open_core` and `QMART_ALLOW_EDITION_SWITCH=0` so clients cannot downgrade edition boundaries.
5. Keep `QMART_STATE_DIR` (default `./data/state`) strictly outside publicly served `QMART_STORAGE_DIR` (`/media`), and never commit `.env*`, keystores, certificates, or private keys (guarded by `.gitignore`).
6. Configure explicit `QMART_CORS_ORIGINS`, `QMART_PUBLIC_BASE_URL` (HTTPS), and `QMART_TRUST_PROXY_MODE` / `QMART_TRUSTED_PROXIES` matching your reverse-proxy topology.

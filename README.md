# Qmart Open Core

> **Global, Apache-2.0, community-governed open-source catalog for OpenHarmony, Eclipse Oniro, and HarmonyOS.**
> **面向全球（含中国大陆及海外）的 Apache-2.0 社区自治开源应用目录。**

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](./LICENSE)
[![DCO](https://img.shields.io/badge/DCO-Signed--off--by-green.svg)](./DCO.txt)

## Architectural Boundaries

**Qmart Open Core** focuses strictly on open-source application discovery and metadata stewardship, separated cleanly from signing and sideloading tools:

| Capability | Qmart Open Core (`org.qmart.opencore`) |
| --- | --- |
| License & Governance | **Apache-2.0**, `NOTICE`, `GOVERNANCE.md`, `CONTRIBUTING.md`, `DCO.txt`, `DMCA.md` |
| Service Territory | **Global (including Mainland China & international regions)** |
| Commercial HarmonyOS Install Path | **Huawei AppGallery & AppTest official redirect ONLY** |
| OpenHarmony / Eclipse Oniro Path | **Natively signed open-source community packages** |
| Regional IP Management | **Loads ONLY apps whose AppGallery / AppTest channel is available in the user's IP region** |
| Debug Cert Signing / AGC / HDC / Sideload | **Completely removed (0 lines of signing/HDC/C++/Rust code)** |
| Auto Discovery Crawler | **Removed** (catalog grows via developer submissions, OIDC claims & volunteer curation) |
| Release Freshness | **Client-side crowdsourced GitHub Release probe** (1 read-only request on app open + detail view, verified authoritatively server-side) |
| Telemetry Privacy | **7-day automatic IP purge** (retains only ISO `country_code`, scrubbed from R2 backups) + in-app **Anonymous Telemetry toggle** & instant opt-out |

## Repository Structure

- `server/` — FastAPI + SQLAlchemy Open Core catalog backend (`QMART_EDITION=open_core` locked by default, trusted-proxy IP regional filter with remote GeoIP disabled by default, pure-Python RS256 GitHub Actions OIDC claim endpoint `/api/v1/claims/oidc`, DMCA/EU DSA takedown workflow `/api/v1/takedowns`, 7-day telemetry IP auto-purge).
- `web/` — Next.js storefront, bilingual Open Core Terms (`/open-core/terms`), Privacy (`/open-core/privacy`), and DMCA / EU DSA notice portal (`/dmca`).
- `native/` — Pure-ArkTS HarmonyOS / OpenHarmony client (`org.qmart.opencore`) sharing the full 4-tab storefront UI (`Explore`, `Apps`, `Developer`, `Me`, Liquid Glass floating tab bar, 24 languages, 32 selectable Liquid Glass icons, responsive Phone/Tablet/2-in-1 layouts), requesting only `ohos.permission.INTERNET` and `ohos.permission.GET_NETWORK_INFO`, zero native `.so` or signing libraries, IP-filtered AppGallery/AppTest redirection, crowdsourced release checks, and privacy controls.
- `.github/workflows/qmart-open-core-publish.yml` — Reusable zero-secret HTTPS GitHub Actions OIDC workflow for open-source maintainers to claim their app and sync regional AppGallery/AppTest metadata.
- `.github/workflows/dco.yml` — Least-privilege PR workflow enforcing genuine Git `Signed-off-by` DCO 1.1 trailers on all commits.

## Zero-Secret Developer Claim & Sync via GitHub Actions OIDC

Add this reusable workflow to your app's GitHub repository (pinning to a release tag or commit SHA is recommended in production):

```yaml
name: Sync Qmart Open Core
on:
  release:
    types: [published]
permissions:
  id-token: write
  contents: read
jobs:
  publish:
    uses: llnode/qmart-open-core/.github/workflows/qmart-open-core-publish.yml@main
    with:
      app_slug: your-app-slug
      # Optional: provide your real Huawei AppGallery / AppTest URL once published
      # appgallery_url: "<your-appgallery-detail-url>"
      # appgallery_regions: "GLOBAL"
```

Notes:
- The calling workflow **must** grant `permissions: id-token: write` (and `contents: read`).
- `api_base` must use `https://`; the workflow masks the short-lived OIDC JWT immediately and streams the request payload over stdin so the JWT never appears in process arguments.
- `tag_name` defaults to `github.ref_name` only on tag/release refs (`github.ref_type == 'tag'`); branch-triggered `workflow_dispatch` runs omit `tag_name` unless explicitly supplied.

## Self-Hosting & Configuration (`QMART_*`)

Backend configuration is driven by `QMART_*` environment variables (see `server/qmart/config.py` and `server/.env.example`):

| Variable | Default | Notes for Self-Hosters |
| --- | --- | --- |
| `QMART_ENV` | `development` | Set to `production` in live deployments so missing/weak secrets fail fast at startup. |
| `QMART_SECRET_KEY` | *(ephemeral per-process)* | **Required (≥32 chars) in production.** Signs JWT sessions; leaving it unset in dev generates an ephemeral secret that invalidates tokens on restart. Never reuse `.env.example` placeholders. |
| `QMART_ADMIN_EMAIL` / `QMART_ADMIN_PASSWORD` | `admin@qmart.local` / *(empty)* | Optional initial bootstrap admin. Leave `QMART_ADMIN_PASSWORD` empty to skip auto-creating an admin account; set a strong unique password when bootstrapping. |
| `QMART_ADMIN_EMAILS` | *(empty)* | Optional comma-separated email allowlist auto-promoted to admin upon verified OAuth login. |
| `QMART_EDITION` | `open_core` | Keep `open_core` (locked by default; clients cannot downgrade unless `QMART_ALLOW_EDITION_SWITCH=1`). |
| `QMART_DISABLE_REMOTE_GEOIP` | `1` *(in `open_core`)* | Disables forwarding visitor IPs to third-party `api.country.is`. Keep `1` unless explicitly opting in. |
| `QMART_TRUST_PROXY_MODE` / `QMART_TRUSTED_PROXIES` | `cloudflare` / *(empty)* | Controls trusted reverse-proxy IP/country header parsing (`cloudflare`, `vercel`, `xff`, or `none`) and optional proxy CIDR allowlist. |
| `QMART_TELEMETRY_IP_RETENTION_DAYS` | `7` | Automatic rolling purge window (days) for telemetry `last_ip` (preserving ISO `country_code`). |
| `QMART_DATABASE_URL` / `QMART_STORAGE_DIR` / `QMART_STATE_DIR` | `./data/qmart.db`, `./data/uploads`, `./data/state` | Keep `QMART_STATE_DIR` strictly outside publicly mounted `QMART_STORAGE_DIR` (`/media`). |
| `QMART_PUBLIC_BASE_URL` / `QMART_CORS_ORIGINS` | `http://localhost:3000` | Set to your production HTTPS origin(s). |
| `QMART_GITHUB_OIDC_AUDIENCE` | `qmart-open-core` | Must match the `audience` input passed to `qmart-open-core-publish.yml`. |
| `QMART_QLY_IDENTITY_URL` | *(empty / disabled)* | Optional external Google OAuth relay (`openid email profile` only); disabled by default. |
| `QMART_EXTRA_BLOCKLIST_PATH` | `./data/moderation_blocklist.json` | Optional operator-managed external moderation blocklist file. |

Self-hosting operators are independent legal operators and Data Controllers for their deployments and should customize operator details and contact emails in [PRIVACY.md](./PRIVACY.md), [DMCA.md](./DMCA.md), and [TERMS.md](./TERMS.md).

## Legal, Governance & Contacts

- [Apache License 2.0](./LICENSE) & [Third-Party Attributions (NOTICE)](./NOTICE)
- [Governance Charter](./GOVERNANCE.md)
- [Contributing & DCO](./CONTRIBUTING.md) · [DCO 1.1](./DCO.txt)
- [DMCA / EU DSA Notice-and-Action](./DMCA.md) (`legal@qabc.net` · `/dmca`)
- [Terms of Service](./TERMS.md) · [Privacy Policy](./PRIVACY.md) (`privacy@qabc.net`)
- [Security Policy](./SECURITY.md) (`security@qabc.net`)

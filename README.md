# Qmart Open Core

> **Global, Apache-2.0, community-governed open-source catalog for OpenHarmony, Eclipse Oniro, and HarmonyOS.**
> **面向全球（含中国大陆及海外）的 Apache-2.0 社区自治开源应用目录。**

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](./LICENSE)
[![DCO](https://img.shields.io/badge/DCO-Signed--off--by-green.svg)](./DCO.txt)

## Architectural Boundaries

**Qmart Open Core** focuses strictly on open-source application discovery and metadata stewardship, separated cleanly from signing and sideloading tools:

| Capability | Qmart Open Core (`org.qmart.opencore`) |
| --- | --- |
| License & Governance | **Apache-2.0**, `NOTICE`, `GOVERNANCE.md`, `DCO.txt`, `DMCA.md` |
| Service Territory | **Global (including Mainland China & international regions)** |
| Commercial HarmonyOS Install Path | **Huawei AppGallery & AppTest official redirect ONLY** |
| OpenHarmony / Eclipse Oniro Path | **Natively signed open-source community packages** |
| Regional IP Management | **Loads ONLY apps whose AppGallery / AppTest channel is available in the user's IP region** |
| Debug Cert Signing / AGC / HDC / Sideload | **Completely removed (0 lines of signing/HDC/C++/Rust code)** |
| Auto Discovery Crawler | **Removed** (catalog grows via developer submissions, OIDC claims & volunteer curation) |
| Release Freshness | **Client-side crowdsourced GitHub Release probe** (1 request on app open + detail view) |
| Telemetry Privacy | **7-day automatic IP purge** (retains only ISO `country_code`) + in-app **Anonymous Telemetry toggle** |

## Repository Structure

- `server/` — FastAPI + SQLAlchemy Open Core catalog backend (`QMART_EDITION=open_core`, IP regional filter, pure-Python RS256 GitHub Actions OIDC claim endpoint `/api/v1/claims/oidc`, DMCA/EU DSA takedown workflow `/api/v1/takedowns`, 7-day telemetry IP auto-purge).
- `web/` — Next.js storefront, bilingual Open Core Terms (`/open-core/terms`), Privacy (`/open-core/privacy`), and DMCA portal (`/dmca`).
- `native/` — Pure-ArkTS HarmonyOS / OpenHarmony client (`org.qmart.opencore`) sharing the full 4-tab storefront UI (`Explore`, `Apps`, `Developer`, `Me`, Liquid Glass floating tab bar, 24 languages, 24 selectable icons, responsive Phone/Tablet/2-in-1 layouts), using only `ohos.permission.INTERNET` and `ohos.permission.GET_NETWORK_INFO`, zero native `.so` or signing libraries, IP-filtered AppGallery/AppTest redirection, crowdsourced release checks, and privacy controls.
- `.github/workflows/qmart-open-core-publish.yml` — Reusable zero-secret GitHub Actions OIDC workflow for open-source maintainers to claim their app and sync regional AppGallery/AppTest metadata.

## Zero-Secret Developer Claim & Sync via GitHub Actions OIDC

Add this reusable workflow to your app's GitHub repository:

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

## Legal & Governance

- [Apache License 2.0](./LICENSE) & [NOTICE](./NOTICE)
- [Governance Charter](./GOVERNANCE.md)
- [Contributing & DCO](./CONTRIBUTING.md) · [DCO 1.1](./DCO.txt)
- [DMCA / EU DSA Notice-and-Action](./DMCA.md)
- [Terms of Service](./TERMS.md) · [Privacy Policy](./PRIVACY.md)
- [Security Policy](./SECURITY.md)

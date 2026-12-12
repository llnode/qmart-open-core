# Contributing to Qmart Open Core

Thank you for contributing to **Qmart Open Core**!

## 1. License, Third-Party Attributions & DCO Requirement (`Signed-off-by`)

All contributions are licensed under the **Apache License, Version 2.0** ([LICENSE](./LICENSE)).
Every commit in a Pull Request **must** include a genuine Git Developer Certificate of Origin sign-off trailer ([DCO.txt](./DCO.txt)):

```bash
git commit -s -m "feat(region): add SG regional badge"
```

This appends a Git trailer at the end of your commit message:

```text
Signed-off-by: Your Legal Name <you@example.com>
```

Our automated CI workflow (`.github/workflows/dco.yml`) verifies genuine Git `Signed-off-by` trailers on all PR commits (mid-body text does not qualify).

If your PR introduces any third-party source code, icons, graphics, or notable runtime dependencies, you **must** update [NOTICE](./NOTICE) and include the verbatim upstream license text (for bundled native assets, under `native/entry/src/main/resources/rawfile/licenses/`).

## 2. Hard Architectural Boundaries (Non-Negotiable)

Pull requests that introduce any of the following will be rejected to preserve global compliance:
- Personal debug-certificate signing, AGC authentication, private key storage, package editing, or HAP re-signing code.
- Wireless debugging / HDC bridges or unsigned sideload installation flows for commercial HarmonyOS.
- Automated bulk scraping / discovery crawlers for unsubmitted third-party repositories.
- Hardcoded political censorship lists in upstream open-source code (self-hosting operators may configure optional external blocklists via `QMART_EXTRA_BLOCKLIST_PATH`).
- Additional sensitive native permissions beyond `ohos.permission.INTERNET` and `ohos.permission.GET_NETWORK_INFO` without an approved governance RFC, or any third-party advertising / cross-app tracking SDKs.

## 3. Local Development

### Backend (`server/`)
```bash
cd server
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# Optional: copy .env.example to .env and set your own QMART_SECRET_KEY & QMART_ADMIN_PASSWORD
# (never reuse .env.example placeholder secrets in production!)
QMART_EDITION=open_core pytest -q
```

### Web Storefront (`web/`)
```bash
cd web
npm ci
NEXT_PUBLIC_QMART_EDITION=open_core npm run dev
```

### HarmonyOS / OpenHarmony Client (`native/`)
Open `native/` in DevEco Studio (or build via `hvigorw assembleHap --mode module -p product=default -p buildMode=release --no-daemon`). The Open Core client (`org.qmart.opencore`) is **100% pure ArkTS** with zero C++/Rust native signing dependencies. Never commit `local.properties`, built `.hap`/`.app`/`.hsp` artifacts, or signing certificates/keystores (guarded by `.gitignore`).

## 4. Reporting Security, Privacy, or IP Issues

- Security vulnerabilities: see [SECURITY.md](./SECURITY.md) (`security@qabc.net`).
- Privacy & data rights inquiries: see [PRIVACY.md](./PRIVACY.md) (`privacy@qabc.net`).
- Copyright, trademark, malware, EU DSA (`illegal_content`), or privacy takedowns: see [DMCA.md](./DMCA.md) (`https://mart.qabc.net/dmca` or `legal@qabc.net`).

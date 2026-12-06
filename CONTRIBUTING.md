# Contributing to Qmart Open Core

Thank you for contributing to **Qmart Open Core**!

## 1. License & DCO Requirement (`Signed-off-by`)

All contributions are licensed under the **Apache License, Version 2.0** (`LICENSE`).
Every commit in a Pull Request **must** include a Developer Certificate of Origin sign-off line (`DCO.txt`):

```bash
git commit -s -m "feat(region): add SG regional badge"
```

This appends:

```text
Signed-off-by: Your Legal Name <you@example.com>
```

Our automated CI workflow (`.github/workflows/dco.yml`) verifies DCO sign-off on all PR commits.

## 2. Hard Architectural Boundaries (Non-Negotiable)

Pull requests that introduce any of the following will be rejected to protect global compliance:
- Debug-certificate signing, AGC authentication, private key storage, or HAP re-signing code.
- Wireless debugging / HDC bridges or unsigned sideload installation flows for commercial HarmonyOS.
- Automated bulk scraping / discovery crawlers for unsubmitted third-party repositories.
- Hardcoded political censorship lists in upstream open-source code (operators may configure optional external blocklists via `QMART_EXTRA_BLOCKLIST_PATH`).
- Third-party advertising or cross-app tracking SDKs.

## 3. Local Development

### Backend (`server/`)
```bash
cd server
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
QMART_EDITION=open_core pytest -q
```

### Web Storefront (`web/`)
```bash
cd web
npm ci
NEXT_PUBLIC_QMART_EDITION=open_core npm run dev
```

### HarmonyOS / OpenHarmony Client (`native/`)
Open `native/` in DevEco Studio (or build via `hvigorw assembleHap --mode module -p product=default -p buildMode=release --no-daemon`). The Open Core client is **100% pure ArkTS** with zero C++/Rust native signing dependencies.

## 4. Reporting Security or IP Issues

- Security vulnerabilities: see [SECURITY.md](./SECURITY.md).
- Copyright, trademark, or illegal-content takedowns: see [DMCA.md](./DMCA.md).

# Qmart Open Core Terms of Service / 使用条款

**Effective Date / 生效日期:** December 6, 2026

## 1. Global Scope & Acceptance / 全球服务范围与条款接受

Qmart Open Core (`org.qmart.opencore`, open-source repository `llnode/qmart-open-core`, web storefront, and `edition=open_core` catalog APIs) is provided **globally to users worldwide, including Mainland China (CN) and international jurisdictions**. By accessing or using Qmart Open Core, you agree to these Terms and the [Privacy Policy](./PRIVACY.md).

Qmart Open Core 面向**全球用户（含中国大陆及海外国家和地区）**提供合规开源应用目录服务。使用本服务即表示您同意受本条款与[隐私政策](./PRIVACY.md)约束。

## 2. Zero Signing / Official Store Redirect Only / 零签名侧载与官方渠道跳转

- **Zero Sideloading or Signing Code:** Qmart Open Core contains **zero** personal debug-certificate signing engines, AGC account login, HAP re-signing, package-editing, or wireless-debugging (HDC) functionality, and ships **zero** native C++/Rust signing libraries.
- **Commercial HarmonyOS Devices:** On commercial **HarmonyOS** devices, Qmart Open Core operates strictly as a read-only open-source application discovery directory redirecting users **exclusively** to official **Huawei AppGallery** or **Huawei AppTest** pages. App review, regulatory filing, signing, and delivery are handled solely by Huawei's official platform.
- **OpenHarmony & Eclipse Oniro:** On **OpenHarmony** and **Eclipse Oniro** operating systems, Qmart Open Core additionally supports discovering and installing natively signed open-source community packages.
- **Non-Affiliation:** Qmart Open Core is an independent Apache-2.0 community project and is not affiliated with, endorsed by, or sponsored by Huawei Technologies Co., Ltd., the OpenAtom Foundation, or the Eclipse Foundation. All trademarks belong to their respective owners (see [NOTICE](./NOTICE)).

## 3. IP-Based Regional Compliance Filtering / 基于 IP 的区域合规加载

Qmart Open Core resolves the user's ISO-3166-1 alpha-2 country code from the connection IP in real time (via trusted edge headers without persisting raw IPs on browse) and **loads only applications whose official Huawei AppGallery or AppTest channels are available in the user's detected region**. Users agree not to forge regional headers or circumvent regional availability controls.

## 4. Open Governance, DCO & GitHub Actions OIDC / 开源治理、DCO 与 OIDC 认领

- Source code is licensed under **Apache License, Version 2.0** ([LICENSE](./LICENSE), [NOTICE](./NOTICE), [GOVERNANCE.md](./GOVERNANCE.md), [CONTRIBUTING.md](./CONTRIBUTING.md), [DCO.txt](./DCO.txt)).
- Maintainers verify repository ownership and sync release metadata and regional AppGallery/AppTest links via zero-secret **GitHub Actions OIDC** (`POST /api/v1/claims/oidc`) or supported challenge methods (`github_file`, `github_release`, `dns_txt`, plus super-admin-reviewed `hap_cert` certificate fingerprint and `manual` verification).
- Automated whole-web discovery crawlers are disabled; Native clients may probe one public GitHub Release Atom feed (`releases.atom`) per launch/detail view (and Web detail pages may check GitHub's public `/releases/latest` endpoint) and report only observed tag names (`observed_tag`) for authoritative server-side verification.

## 5. Acceptable Use & DMCA / EU DSA Takedowns / 可接受使用与下架通道

Submitting malware, pirated/cracked links, impersonation listings, abusive scraping/DDoS, or unlawful content is strictly prohibited. Copyright, trademark, malware, EU DSA (`illegal_content`), and privacy notices are handled via `https://mart.qabc.net/dmca`, `POST /api/v1/takedowns`, or `legal@qabc.net` (see [DMCA.md](./DMCA.md)).

## 6. Disclaimers & Limitation of Liability / 免责声明与责任限制

THE SERVICE IS PROVIDED "AS IS" AND "AS AVAILABLE" WITHOUT WARRANTIES OF ANY KIND UNDER APACHE-2.0. MAINTAINERS AND COMMUNITY VOLUNTEERS ARE NOT RESPONSIBLE FOR THIRD-PARTY SOFTWARE OR EXTERNAL STORE AVAILABILITY AND SHALL NOT BE LIABLE FOR INDIRECT, INCIDENTAL, SPECIAL, OR CONSEQUENTIAL DAMAGES TO THE MAXIMUM EXTENT PERMITTED BY LAW.

## 7. Contact & Self-Hoster Notice / 联系方式与自托管说明

- **Legal & Terms Inquiries:** `legal@qabc.net`
- **Privacy Inquiries:** `privacy@qabc.net` (see [PRIVACY.md](./PRIVACY.md))
- **Security Vulnerability Reports:** `security@qabc.net` (see [SECURITY.md](./SECURITY.md))

> **Self-Hoster Notice:** Because Qmart Open Core is Apache-2.0 open-source software, third-party operators who self-host an instance are independently responsible for their deployment and must substitute their own operator identity, governing law, and contact emails.

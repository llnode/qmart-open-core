# Qmart Open Core Terms of Service / 使用条款

**Effective Date / 生效日期:** December 6, 2026

## 1. Global Scope / 全球服务范围
Qmart Open Core (`org.qmart.opencore`, repository `llnode/qmart-open-core`, and `edition=open_core` catalog APIs) is provided **globally to users worldwide, including Mainland China (CN) and international jurisdictions**.

Qmart Open Core 面向**全球用户（含中国大陆及海外国家和地区）**提供开源应用目录服务。

## 2. Zero Signing / Official Store Redirect Only / 零签名侧载与官方渠道跳转
- Qmart Open Core contains **zero** debug-certificate signing, AGC login, package-editing, or HDC wireless-debugging functionality.
- On commercial **HarmonyOS** devices, Qmart Open Core operates solely as a read-only open-source application directory redirecting users exclusively to official **Huawei AppGallery** or **Huawei AppTest** pages.
- On **OpenHarmony** and **Eclipse Oniro** operating systems, Qmart Open Core additionally supports discovering and installing natively signed open-source community packages.

## 3. IP-Based Regional Compliance Filtering / 基于 IP 的区域合规加载
Qmart Open Core resolves the user's ISO-3166-1 alpha-2 country code from the connection IP in real time and **loads only applications whose Huawei AppGallery or AppTest channels are available in the user's detected region**. Users agree not to forge regional headers or circumvent regional availability filters.

## 4. Open Governance, DCO & GitHub Actions OIDC / 开源治理与 OIDC 认领
- Source code is licensed under **Apache License 2.0** (`LICENSE`, `NOTICE`, `GOVERNANCE.md`, `DCO.txt`).
- Maintainers verify ownership and sync release metadata / regional store links via zero-secret **GitHub Actions OIDC** (`POST /api/v1/claims/oidc`).
- Automated discovery crawlers are disabled; clients may probe one public GitHub Release Atom feed per launch/detail view and report observed tag names for server-side verification.

## 5. Acceptable Use & DMCA / EU DSA Takedowns / 可接受使用与下架通道
Submitting malware, pirated/cracked links, impersonation listings, or unlawful content is strictly prohibited. Intellectual property and unlawful-content notices are handled via `https://mart.qabc.net/dmca` or `legal@qabc.net` (see `DMCA.md`).

## 6. Disclaimers & Limitation of Liability / 免责声明与责任限制
THE SERVICE IS PROVIDED "AS IS" WITHOUT WARRANTIES OF ANY KIND UNDER APACHE-2.0. MAINTAINERS AND VOLUNTEERS ARE NOT RESPONSIBLE FOR THIRD-PARTY SOFTWARE OR EXTERNAL STORE AVAILABILITY AND SHALL NOT BE LIABLE FOR INDIRECT OR CONSEQUENTIAL DAMAGES TO THE MAXIMUM EXTENT PERMITTED BY LAW.

# Qmart Open Core Governance

## 1. Mission & Scope

**Qmart Open Core** is a neutral, community-governed, Apache-2.0 open-source application catalog and metadata hub for the **OpenHarmony / Eclipse Oniro** and **HarmonyOS** developer ecosystems.

To preserve global regulatory compliance and ecosystem neutrality, Qmart Open Core strictly limits its scope to:
1. Open-source application metadata indexing, curation, and transparent review.
2. Zero-secret developer ownership claims and release metadata sync via **GitHub Actions OIDC**.
3. Native community-signed package installation on **OpenHarmony** and **Eclipse Oniro** operating systems.
4. On commercial **HarmonyOS** devices, **read-only discovery and official redirection exclusively to Huawei AppGallery or Huawei AppTest listings available in the user's IP-detected region**.

Qmart Open Core explicitly **excludes** personal debug-certificate signing engines, AGC account login, package repackaging tools, automated whole-web app crawlers, and wireless-debugging (HDC) sideloading components.

## 2. Project Roles

### Contributors
Anyone who submits pull requests, issues, documentation, translations, or bug reports with a valid Developer Certificate of Origin (`Signed-off-by`) sign-off.

### Community Volunteers (Moderators & Curators)
Trusted community members granted review access to:
- Review developer-submitted listings and update metadata.
- Verify regional AppGallery / AppTest availability tags (`CN`, `OVERSEAS`, `GLOBAL`, ISO-3166-1 alpha-2 codes).
- Triage safety alerts and DMCA / EU DSA notices (subject to immutable audit logging).
- Volunteers cannot alter verified developer ownership of claimed listings.

### Maintainers
Active technical contributors with merge authority across `server/`, `web/`, and `native/`. New Maintainers are nominated by an existing Maintainer and approved by lazy consensus (no sustained objection within 7 calendar days) or a 2/3 majority vote.

### Technical Steering Committee (TSC)
As the community grows beyond 3 independent organizations, governance transitions from initial project stewardship to a 3–7 member TSC with the following diversity rule:
- No single employer or affiliated corporate group may hold more than 40% of TSC seats.
- TSC decisions use lazy consensus (72 hours for routine changes, 7 days for RFCs and policy changes).

## 3. Decision-Making & RFC Process

Significant architectural, privacy, regional-filtering, or governance changes require an RFC issue or pull request documenting:
- Motivation and compliance impact (PIPL / GDPR / CCPA / EU DSA / DMCA).
- Backward-compatibility and security implications.
- Open community comment window of at least 7 calendar days.

## 4. Open Foundation Alignment

This governance model, Apache-2.0 licensing, DCO enforcement, and neutral moderation architecture are intentionally structured to support future contribution to or collaboration with vendor-neutral open-source foundations such as the **Eclipse Foundation (Oniro Working Group)** or the **OpenAtom Foundation**.

## 5. Code of Conduct & Transparency

All maintainers and volunteers must act in good faith, avoid conflicts of interest, document moderation decisions in the immutable audit log, and uphold a welcoming, harassment-free environment.

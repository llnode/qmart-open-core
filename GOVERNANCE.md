# Qmart Open Core Governance

## 1. Mission & Scope

**Qmart Open Core** is a neutral, community-governed, Apache-2.0 open-source application catalog and metadata hub for the **OpenHarmony / Eclipse Oniro** and **HarmonyOS** developer ecosystems, offered globally (including Mainland China and international regions).

To preserve global regulatory compliance and ecosystem neutrality, Qmart Open Core strictly limits its scope to:
1. Open-source application metadata indexing, curation, and transparent review.
2. Zero-secret developer ownership claims and release metadata sync via **GitHub Actions OIDC** (`POST /api/v1/claims/oidc`) and verifiable challenge methods (`github_file`, `github_release`, `dns_txt`, plus super-admin-reviewed `hap_cert` and `manual` claims).
3. Native community-signed package installation on **OpenHarmony** and **Eclipse Oniro** operating systems.
4. On commercial **HarmonyOS** devices, **read-only discovery and official redirection exclusively to Huawei AppGallery or Huawei AppTest listings available in the user's IP-detected region**.

Qmart Open Core explicitly **excludes** personal debug-certificate signing engines, AGC account login, package-repackaging/re-signing tools, automated whole-web app discovery crawlers, wireless-debugging (HDC) sideloading components, and third-party ad/tracking SDKs.

## 2. Project Roles

### Contributors
Anyone who submits pull requests, issues, documentation, translations, or bug reports with a valid Developer Certificate of Origin (`Signed-off-by`) trailer under [DCO.txt](./DCO.txt) and [CONTRIBUTING.md](./CONTRIBUTING.md).

### Community Volunteers (Moderators & Curators)
Trusted community members granted review access to:
- Review developer-submitted listings and update metadata.
- Verify regional AppGallery / AppTest availability tags (`GLOBAL`, `ALL`, `CN`, `OVERSEAS`, and ISO-3166-1 alpha-2 country codes).
- Triage safety alerts and DMCA / EU DSA notices (`dmca`, `trademark`, `malware`, `illegal_content`, `privacy`), subject to immutable staff audit logging.
- Volunteers cannot alter verified developer ownership of claimed listings.

### Maintainers
Active technical contributors with merge authority across `server/`, `web/`, and `native/`. New Maintainers are nominated by an existing Maintainer and approved by lazy consensus (no sustained objection within 7 calendar days) or a 2/3 majority vote.

### Technical Steering Committee (TSC)
As the community grows beyond 3 independent organizations, governance transitions from initial project stewardship to a 3–7 member TSC with the following diversity rule:
- No single employer or affiliated corporate group may hold more than 40% of TSC seats.
- TSC decisions use lazy consensus (72 hours for routine changes, 7 days for RFCs and policy changes).

## 3. Decision-Making & RFC Process

Significant architectural, native-permission, privacy, regional-filtering, or governance changes require an RFC issue or pull request documenting:
- Motivation and compliance impact (PIPL / GDPR / CCPA-CPRA / EU DSA / DMCA).
- Backward-compatibility, privacy, and security implications.
- Open community comment window of at least 7 calendar days.

## 4. Code of Conduct, Transparency & Contacts

All maintainers and volunteers must act in good faith, avoid conflicts of interest, document moderation and takedown decisions in the immutable audit log, and uphold a welcoming, harassment-free environment.

- **Security disclosures:** `security@qabc.net` ([SECURITY.md](./SECURITY.md))
- **Legal, Terms & DMCA / EU DSA notices:** `legal@qabc.net` or `/dmca` ([DMCA.md](./DMCA.md), [TERMS.md](./TERMS.md))
- **Privacy inquiries:** `privacy@qabc.net` ([PRIVACY.md](./PRIVACY.md))

Third-party deployments self-hosting Qmart Open Core under Apache-2.0 operate independently under their own governance and legal responsibility.

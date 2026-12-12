# DMCA, EU DSA & Legal Notice-and-Action Policy

**Qmart Open Core** respects intellectual property rights and complies with applicable notice-and-takedown frameworks worldwide, including:
- **United States:** Digital Millennium Copyright Act (DMCA, 17 U.S.C. § 512)
- **European Union:** Digital Services Act (EU DSA, Regulation (EU) 2022/2065)
- **People's Republic of China:** PRC Civil Code Art. 1195 & E-Commerce Law Notice-and-Takedown rules

## Designated Agent / Legal Operator Contact

For the reference community deployment at `https://mart.qabc.net`:

- **Legal Operator / Compliance Desk:** Qmart Open Core Compliance & Legal Desk (`llnode/qmart-open-core`)
- **Designated Copyright Agent & EU DSA Point of Contact Email:** `legal@qabc.net`
- **Online Notice-and-Action Portal:** `https://mart.qabc.net/dmca`
- **Public API Endpoint:** `POST /api/v1/takedowns` (status lookup: `GET /api/v1/takedowns/{reference_id}`)
- **Related Contacts:** Privacy / personal-data erasure inquiries may also be sent to `privacy@qabc.net` (see [PRIVACY.md](./PRIVACY.md)); security vulnerabilities should be reported privately to `security@qabc.net` (see [SECURITY.md](./SECURITY.md)).

> **Self-Hoster & Production Operator Customization Notice:** Qmart Open Core is distributed under Apache-2.0. Operators running their own live deployment must replace the contact information above with their own legal entity name, Designated Copyright Agent details (including physical mailing address, telephone number, and U.S. Copyright Office DMCA Designated Agent Directory registration under 17 U.S.C. § 512(c)(2) where U.S. safe harbor is claimed), and EU DSA Point of Contact information in both this document and the `/dmca` web portal.

## How to Submit a Takedown Notice (`/dmca` Workflow)

1. **Online Takedown Portal (Recommended):**
   Submit a structured notice via the Web portal (`https://mart.qabc.net/dmca`) or `POST /api/v1/takedowns` to receive an immediate tracking reference ID (`TD-XXXXXXXX`, initial status `submitted`) with masked contact-email confirmation:
   - Web Portal: `https://mart.qabc.net/dmca`
   - Public Submission API: `POST /api/v1/takedowns`
   - Public Status Lookup: `GET /api/v1/takedowns/{reference_id}`
2. **Written Email Notice:**
   Send written notices to `legal@qabc.net` with subject `[DMCA / Legal Takedown] <App Name or Slug>`.

### Supported `report_type` Values

Both the `/dmca` web portal and `POST /api/v1/takedowns` accept the following structured notice categories (`report_type`):

| `report_type` | Scope | Required Legal Attestation |
| --- | --- | --- |
| `dmca` | U.S. DMCA / Copyright infringement | `statement_good_faith`, `statement_accuracy`, and `signature` required |
| `trademark` | Trademark infringement / brand impersonation | `statement_good_faith`, `statement_accuracy`, and `signature` required |
| `malware` | Malware, trojans, or active security threat | Detailed factual evidence (`description`) |
| `illegal_content` | **EU DSA (Regulation (EU) 2022/2065)** / unlawful or prohibited content | Detailed legal basis and factual explanation (`description`) |
| `privacy` | Privacy violation / personal data erasure request | Detailed factual explanation (`description`) |

## Required Information for Copyright / Trademark Notices

To ensure expeditious review, copyright (`dmca`) and trademark (`trademark`) notices must include:
1. Full legal name (`reporter_name`), contact email (`reporter_email`), and organization (`reporter_org`, if applicable) of the rightsholder or authorized agent.
2. Identification of the copyrighted work or registered trademark claimed to have been infringed (`copyrighted_work`).
3. Exact Qmart Open Core URL(s) (`infringing_url`) and/or app `slug` (`app_slug`) identifying the disputed listing.
4. A clear statement of facts explaining the infringement or illegality (`description`).
5. A **good-faith statement** (`statement_good_faith: true`) that the disputed use is not authorized by the rightsholder, its agent, or the law.
6. An **accuracy statement** (`statement_accuracy: true`) under penalty of perjury that the notice is accurate and the submitter is authorized to act on behalf of the rightsholder.
7. An electronic or physical signature (`signature`) of the rightsholder or authorized agent.

Please note that material misrepresentations in a takedown notice may carry statutory liability, including under 17 U.S.C. § 512(f).

## Processing, Status Tracking & Counter-Notice

- **Tracking & Statuses:** Notices progress through `submitted` → `under_review` → `taken_down`, `rejected`, or `counter_notice`, observable via `GET /api/v1/takedowns/{reference_id}` or the `/dmca` status lookup form.
- **Expeditious Removal & Auditability:** Valid notices resolved as `taken_down` automatically unpublish the linked catalog listing (`status = "unpublished"`) and record an immutable entry in the staff audit log (`takedown_taken_down`).
- **Counter-Notification:** Affected maintainers receive notice of removal and may submit a formal counter-notification with supporting legal documentation to `legal@qabc.net`.
- **Repeat Infringer Policy:** Accounts or repositories determined to be repeat infringers are permanently barred from submitting or maintaining catalog listings.

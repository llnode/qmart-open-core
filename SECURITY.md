# Security Policy

## Reporting a Vulnerability

Please **do not** open a public GitHub issue for security vulnerabilities.
Instead, report security issues privately via:
- GitHub Security Advisories on `llnode/qmart-open-core`, or
- Email: `security@qabc.net`

Please include reproduction steps, affected component (`server/`, `web/`, or `native/`), and potential impact. We acknowledge reports within 48 hours and aim to release fixes promptly.

## Supply-Chain & Verification Guarantees

- **Zero Signing Keys in Client/Server:** Qmart Open Core contains zero signing keys, zero AGC tokens, and zero local HDC debugging code.
- **GitHub Actions OIDC Verification:** Developer ownership claims verify short-lived RS256 OIDC JWTs directly against `https://token.actions.githubusercontent.com/.well-known/jwks` with strict `iss`, `aud`, `exp`, and `repository` checks.
- **Crowdsourced Update Safety:** Clients only report observed tag names (`observed_tag`); the server never trusts client-supplied binary URLs and always re-verifies upstream releases authoritatively.
- **Privacy by Design:** Telemetry terminal IPs (`last_ip`) are automatically purged after 7 days, and users can disable telemetry and scrub their stored IP at any time via `POST /api/v1/telemetry/opt-out`.

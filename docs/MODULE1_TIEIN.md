# Module 1 — CIA triad and attack surface

Based on the original bootcamp teaching notes, updated for the hardened local training app.

| Principle | Demonstration |
|---|---|
| Confidentiality | Scrypt password hashes, per-process random signing secret, signed HttpOnly and SameSite cookies, account-scoped balances and history. HTTP is loopback-only; no encryption-at-rest or TLS deployment is claimed. |
| Integrity | CSRF tokens, authenticated sender, validation of integer pennies and atomic debit, credit and ledger entry. Failed transfers leave balances unchanged. |
| Availability | `/health` is a liveness endpoint; the local container includes a health check. This does not establish service-level availability or database readiness. |

| Endpoint | Method | Authentication | Purpose |
|---|---|---|---|
| `/` | GET | None | Landing |
| `/login` | GET/POST | None; POST requires CSRF | Sign in |
| `/logout` | POST | Session cleared; CSRF required | Sign out |
| `/dashboard` | GET/POST | Session; POST requires CSRF | Own balance, own recent transfers, fictional transfer |
| `/health` | GET | None | Liveness only |

Use the [security design](SECURITY_DESIGN.md) to trace assets, trust boundaries, mitigations and verification. The original course context is retained; the portfolio iteration does not add vulnerable variants, live attack exercises or production systems.

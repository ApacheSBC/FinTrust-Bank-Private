# Security design and verification

## Scope and provenance

This is a fictional local teaching app adapted from the original Cyber Agoge Bootcamp starter. The existing app, styles, teaching purpose, three demo accounts and local SQLite architecture are retained. The security-hardening iteration corrects identified shortcomings rather than claiming a real customer engagement.

Assets are the password hashes, session signing material, synthetic balances and transfer ledger. The browser-to-application boundary is authenticated via Flask's signed session; the application-to-database boundary is local. No browser field can choose the debit account. No external service is contacted by the app.

## Threats and controls

| Threat | Control | Verification |
|---|---|---|
| Spoofed login or forged session | Explicit unique demo passwords, scrypt; no static fallback key; clear session on login/logout | Login success/failure, cookie flags, hashed and unseeded account tests |
| Forged form submission / logout | Random session CSRF token checked with constant-time comparison; POST-only logout | Missing/tampered token, logout-method and token rotation tests |
| Cross-account data access | Account identity read from authenticated session, parameterised SQL, own-account history | Unauthenticated dashboard, sender override, history isolation, injection-like username tests |
| Incorrect or duplicated accounting | Parse decimal input into integer pennies; reject malformed/overflow/self/overdraw; debit/credit/ledger in one transaction; redirect after POST | Exact penny transfer, invalid values, insufficient funds, concurrent transfer and injected rollback tests |
| Browser data leakage | No external fonts/scripts; CSP, frame denial, no sniff/referrer, no-store for dynamic pages | Header and external-font tests |
| Insecure defaults / supply chain | Non-root container, read-only Compose filesystem, localhost publication, pinned runtime dependencies, read-only CI permissions | Dependency audit, Bandit static analysis, Gitleaks candidate-tree scan, local-container smoke test |
| Data loss during schema change | Reject old REAL-based database rather than silently converting or resetting it | Legacy database byte-for-byte unchanged test |

The automatically generated signing key is process-local. Compose uses a single Gunicorn worker; multiple processes would need an explicitly managed shared key. No default account password is exposed in the landing page, code or setup documents. This iteration removes historical hardcoded **demo** secrets from the candidate tree; prior Git commits and old database copies are not erased.

## Evidence and known limitations

- The tests create and clean up their own temporary SQLite databases. The injected ledger failure and concurrency tests run only on those disposable files.
- CI tests the application, scans Python source (Bandit medium/high severity and confidence), checks pinned dependencies against known advisories, scans the current tracked tree for secrets, and starts a container without external connectivity. Results and artifacts are tied to the specific workflow run. Scanner success is not proof of total security.
- TLS termination, real identity/MFA, server-side session revocation, per-account rate limits, transaction idempotency, external audit retention, backups, database encryption and regulatory controls are outside this small local exercise. POST-redirect-GET reduces browser refresh resubmission but is not transaction deduplication. Login error text is generic; timing differences remain possible. Do not expose the demo to a shared or public network.
- The synthetic data has no relation to any bank or real customer. No compliance, exploitation or production-deployment claims are made.
- The original teaching materials identify the upstream bootcamp source. No explicit licence was present in the starting repository; this iteration does not add one or claim rights over upstream material. Confirm applicable permissions before advertising or redistributing it.

## Security logging

The app records minimal login and transfer event types through Flask logging, with no passwords, session values or account balances. These logs are not an audit trail or monitored production service.

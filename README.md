# FinTrust Bank — secure banking training lab

[![FinTrust security checks](https://github.com/ApacheSBC/FinTrust-Bank-Private/actions/workflows/security.yml/badge.svg)](https://github.com/ApacheSBC/FinTrust-Bank-Private/actions/workflows/security.yml)

A local-only fictional banking application adapted from the **Cyber Agoge Bootcamp Module 1** starter exercise. This portfolio iteration focuses on application security, exact transfer accounting and automated DevSecOps validation. It does not process real funds, customer information or payments.

The original teaching project credited [CharlieAgoge/FinTrust_Bank](https://github.com/CharlieAgoge/FinTrust_Bank). This repository retains its teaching scope and credits that baseline; the security changes are documented separately. No licence grant or independent authorship of the original starter is claimed.

## Application and trust boundaries

```mermaid
flowchart LR
  B["Local browser"] -->|"Login, session cookie, CSRF token"| F["Flask routes"]
  F -->|"Authenticated account"| S["SQLite store"]
  S -->|"Single transaction"| D[("Fictional users, balances and ledger")]
  F -->|"Rendered account view"| B
  subgraph Local demo
    F
    S
    D
  end
```

| Control | Implementation |
|---|---|
| Authentication | Explicit local account seeding with distinct passwords; scrypt hashes; no shared default password |
| Session security | Per-process random signing key by default; HttpOnly and SameSite cookies; 30-minute inactivity lifetime; session renewed after login |
| Browser request integrity | CSRF token on all POST forms; POST-only logout; security headers; no external font or script requests |
| Account isolation | Server-side session identifies the sender; dashboard and recent transfers scoped to that user |
| Transfer integrity | Integer pennies, positive amounts with at most two decimal places, sufficient funds, no self-transfer, one atomic debit/credit/ledger transaction |
| Container baseline | Non-root user, loopback-only Compose port, read-only filesystem with writable demo volume, dropped capabilities |
| Validation | Security regression tests, static analysis, dependency audit, candidate-tree secret scan and isolated container smoke test in GitHub Actions |

## Run locally

Use Python 3.12. Clone this repository and run from its root:

```bash
git clone https://github.com/ApacheSBC/FinTrust-Bank-Private.git
cd FinTrust-Bank-Private
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/seed_demo_accounts.py
python -m flask --app app.app:create_app run --host 127.0.0.1
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. The seed script asks for a unique demo-only password (minimum 16 characters, not a real account password). It provisions fictional `student`, `alice` and `bob` accounts with £1,000, £500 and £250 respectively; only the student accepts the entered password. Recipient passwords are independently generated and not printed.

Open http://127.0.0.1:5000, log in as `student`, and transfer a small fictional amount to `alice` or `bob`. The dashboard displays the signed-in account’s balance and up to 20 recent transfers.

The app never seeds automatically and never overwrites existing accounts. The default database is `instance/fintrust.sqlite` (ignored by Git). If upgrading from the old float-based schema, the application refuses to reinterpret it: set `FINTRUST_DB_DIR` to a new directory and seed there. The old database remains untouched.

### Container demonstration

```bash
docker compose build
docker compose run --rm fintrust-web python scripts/seed_demo_accounts.py
docker compose up
```

Browse the same loopback address. Run the provisioning command interactively; the named volume retains fictional accounts between runs. `docker compose down` stops the demo while retaining that data. No cloud deployment is required.

For this single-process local demo, a fresh signing key is generated at startup unless a unique 32+ character `SECRET_KEY` is set in the environment. Restarting invalidates old sessions with the default. Do not put keys in Git. For a separately configured HTTPS environment, `HTTPS=1` sets the Secure cookie flag; it does not itself configure TLS.

## Verify the controls

```bash
python -m unittest discover -s tests -v
```

Tests use temporary databases and random test credentials, with no external targets. The workflow's test output and redacted scanner results provide reproducible evidence for each run. See [security design and limitations](docs/SECURITY_DESIGN.md), [Lesson 1](docs/LESSON1.md) and [CIA triad mapping](docs/MODULE1_TIEIN.md).

**Scope:** local learning only. No real banking integration, production readiness, compliance certification, penetration-test claim, or internet-facing deployment. Historical demo secrets in Git are not valid for freshly seeded accounts; older commits and any old local databases may still contain or recognise them.

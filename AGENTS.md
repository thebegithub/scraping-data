# AGENTS.md — Retropick Growth Intelligence V2

This file is the root instruction file for coding agents working on this repository.

## Mission

Build a compliant, production-grade Retropick creator intelligence system that upgrades the current TikTok Pilot from CSV scripts into a Rust/Postgres/queue/API/dashboard architecture.

## Non-negotiable safety boundaries

Agents must not implement or suggest:

- captcha solving;
- anti-bot bypass;
- private API abuse;
- credential stuffing;
- account farms;
- hidden contact extraction;
- scraping private profiles;
- token grabbing;
- unsolicited mass DM automation;
- importing leaked datasets;
- bypassing robots/TOS controls.

Agents may implement:

- public metadata ingestion;
- CSV import from current pilot outputs;
- normalized creator profile/post storage;
- consent-safe contact storage only when publicly published;
- do-not-contact management;
- human review workflows;
- lead scoring;
- campaign attribution;
- referral partner pipeline integration;
- queue scheduling with rate limits and backoff.

## Architecture rule

Every new feature must state which layer it belongs to:

- `source-adapter`
- `ingestion-worker`
- `normalizer`
- `dedupe`
- `scorer`
- `api`
- `dashboard`
- `compliance`
- `observability`
- `integration`
- `devops`

## Coding standards

Use Rust for new backend services.

Preferred stack:

```text
tokio
axum
sqlx
serde
reqwest
tracing
uuid
chrono
csv
regex
```

Use TypeScript/Next.js only for dashboard work if added to the Retropick frontend stack.

## Database rule

Raw source data must be immutable.

Do not overwrite evidence. Write raw payloads to `raw_snapshots`, then create derived rows in normalized tables.

## Contact data rule

Only store contact details when:

1. the contact is clearly published by the creator or brand;
2. `source_url` is stored;
3. `discovered_at` is stored;
4. `consent_basis` is set;
5. `do_not_contact` is checked before export.

## PR completion checklist

Before marking a task done:

- `cargo fmt` passes.
- `cargo clippy --all-targets --all-features -- -D warnings` passes.
- `cargo test` passes.
- SQL migrations are reversible or documented.
- New API routes have tests.
- New worker jobs have idempotency tests.
- Compliance checks are not bypassed.
- Docs are updated.

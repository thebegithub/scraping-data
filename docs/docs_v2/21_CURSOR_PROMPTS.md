# Cursor / Codex Prompts

## Prompt 1 — Create Rust workspace

```text
Read AGENTS.md and docs/04_REPO_STRUCTURE.md. Create the Rust workspace for retropick-growth-intel with crates:
growth-common, growth-api, growth-worker, growth-scheduler, growth-normalizer, growth-scorer, growth-compliance, growth-cli.

Do not implement source scraping yet. Add minimal compileable crates, shared config, error type, and health endpoint skeleton. Run cargo fmt and cargo test.
```

## Prompt 2 — Add migrations

```text
Read docs/07_DATABASE_SCHEMA.md. Add SQL migrations for the core tables. Add a migration runner in growth-cli. Add integration tests that apply migrations to a test database. Do not add scraping code.
```

## Prompt 3 — CSV importer

```text
Read docs/11_NORMALIZATION_DEDUPE.md and docs/17_MIGRATION_PLAN.md. Implement growth-cli import-csv for the current master_leads.csv schema. Each CSV row should create a raw_snapshot and normalized creator profile/post. Contact fields must only be stored when source URL exists and consent_basis is set. Add idempotency tests.
```

## Prompt 4 — Lead scoring

```text
Read docs/12_SCORING_SEGMENTATION.md. Implement deterministic scoring in growth-scorer. Add keyword/hashtag matching, tier mapping, score_reason_json, and tests.
```

## Prompt 5 — API

```text
Read docs/08_API_SPEC.md. Implement growth-api using axum and sqlx. Add GET /health, GET /leads, GET /leads/:id, POST /leads/:id/review, POST /leads/:id/do-not-contact. Add tests.
```

## Prompt 6 — Compliance-gated export

```text
Read docs/13_COMPLIANCE_SAFETY.md. Implement campaign export that refuses to export unreviewed, DNC, or missing-consent contacts. Write audit_events for all export attempts.
```

## Prompt 7 — Dashboard

```text
Read docs/15_DASHBOARD_SPEC.md. Build the first dashboard screens: overview, lead review queue, creator detail, and compliance center. Use the API only; do not read DB directly.
```

## Prompt 8 — Worker queue

```text
Read docs/10_QUEUE_AND_JOBS.md and docs/09_WORKER_ARCHITECTURE.md. Implement a Postgres-backed job claim loop with FOR UPDATE SKIP LOCKED, retry/backoff, tracing spans, and idempotency keys.
```

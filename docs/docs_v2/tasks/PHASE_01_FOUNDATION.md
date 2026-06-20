# Phase 01 — Foundation

## Context

V2 needs a Rust workspace, config, database migrations, and a minimal API before any source worker is added.

## Goal

Create the compileable skeleton for `retropick-growth-intel`.

## Files to create or modify

- `Cargo.toml`
- `crates/growth-common/*`
- `crates/growth-api/*`
- `crates/growth-cli/*`
- `migrations/0001_init.sql`
- `docker-compose.yml`
- `.env.example`

## Constraints

- Follow `AGENTS.md`.
- Do not implement unsafe scraping or outreach automation.
- Keep the task small and testable.
- Update docs if implementation changes architecture.

## Implementation steps

1. Create Cargo workspace.
2. Create common config/error/telemetry modules.
3. Create initial database migration.
4. Create Axum health endpoint.
5. Create CLI placeholder.
6. Add Docker Compose with Postgres.

## Tests

- `cargo fmt --check`
- `cargo test --all`
- API health endpoint returns `ok`.
- Migrations apply to local Postgres.

## Acceptance criteria

- Repo compiles.
- Local Postgres starts.
- Migration applies.
- `/health` works.
- Docs mention how to run local dev.

## Non-goals

- No TikTok worker.
- No scraping.
- No dashboard.
- No campaign export.

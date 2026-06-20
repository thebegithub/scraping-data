# Phase 02 — CSV Import

## Context

The current pilot already outputs `master_leads.csv`. V2 should import it before building new workers.

## Goal

Implement idempotent import from current pilot CSV into raw snapshots and normalized tables.

## Files to create or modify

- `crates/growth-cli/src/import_csv.rs`
- `crates/growth-normalizer/*`
- `crates/growth-common/src/models.rs`
- `tests/fixtures/sample_master_leads.csv`

## Constraints

- Follow `AGENTS.md`.
- Do not implement unsafe scraping or outreach automation.
- Keep the task small and testable.
- Update docs if implementation changes architecture.

## Implementation steps

1. Define CSV row struct.
2. Parse current schema.
3. Insert raw snapshot per row.
4. Upsert creator profile.
5. Upsert creator post if `Post_URL` exists.
6. Store contact only if source URL and consent basis pass.
7. Convert `Relevance_Status` into lead review when present.

## Tests

- Import sample CSV.
- Re-import same CSV.
- Assert no duplicates.
- Assert contact compliance rules.
- Assert bad rows go to quarantine or fail with clear error.

## Acceptance criteria

- `growth-cli import-csv --path tests/fixtures/sample_master_leads.csv` works.
- Raw snapshots created.
- Profiles/posts created.
- Duplicate import is idempotent.

## Non-goals

- No source fetching.
- No browser automation.

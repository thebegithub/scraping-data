# Phase 05 — Workers

## Context

After CSV import, scoring, and review work, add queue-backed workers.

## Goal

Implement Postgres-backed job queue and worker execution loop.

## Files to create or modify

- `crates/growth-worker/*`
- `crates/growth-scheduler/*`
- `migrations/0002_jobs.sql`

## Constraints

- Follow `AGENTS.md`.
- Do not implement unsafe scraping or outreach automation.
- Keep the task small and testable.
- Update docs if implementation changes architecture.

## Implementation steps

1. Add job claim query.
2. Add retry/backoff.
3. Add worker loop.
4. Add CSV import job.
5. Add normalize job.
6. Add score job.
7. Add metrics/logging.

## Tests

- Concurrent claim test.
- Retry test.
- Dead job test.
- Idempotency test.

## Acceptance criteria

- Multiple workers can run safely.
- Jobs are not double-claimed.
- Failed jobs retry with backoff.

## Non-goals

- No platform bypass.
- No mass messaging.

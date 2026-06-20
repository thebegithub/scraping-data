# Phase 04 — Dashboard

## Context

Human review is required before outreach.

## Goal

Create dashboard pages for lead review and creator details.

## Files to create or modify

- `dashboard/*` or `apps/ops/src/app/growth/*`
- `crates/growth-api/src/routes/leads.rs`
- `crates/growth-api/src/routes/reviews.rs`

## Constraints

- Follow `AGENTS.md`.
- Do not implement unsafe scraping or outreach automation.
- Keep the task small and testable.
- Update docs if implementation changes architecture.

## Implementation steps

1. Implement lead list API.
2. Implement creator detail API.
3. Implement review API.
4. Build review queue UI.
5. Build creator detail UI.
6. Build compliance badge components.

## Tests

- API route tests.
- Dashboard smoke test.
- Review action updates DB.

## Acceptance criteria

- Reviewer can approve/reject/DNC.
- Score breakdown visible.
- Contact source visible.
- Compliance state visible.

## Non-goals

- No automated outreach sending.

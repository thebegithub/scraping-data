# Acceptance Checklist

## Foundation complete

- [ ] Rust workspace compiles.
- [ ] All crates have clear boundaries.
- [ ] Postgres migrations apply.
- [ ] Health endpoint works.
- [ ] Config loads from environment.
- [ ] Structured logging works.

## CSV import complete

- [ ] Current CSV schema imports.
- [ ] Raw snapshots are immutable.
- [ ] Profiles upsert idempotently.
- [ ] Posts upsert idempotently.
- [ ] Contacts require source and consent basis.
- [ ] Duplicate imports do not duplicate records.

## Scoring complete

- [ ] Deterministic score computed.
- [ ] Tier assigned.
- [ ] Score reason JSON stored.
- [ ] Negative signals handled.
- [ ] Tests cover score boundaries.

## Review complete

- [ ] Leads list endpoint works.
- [ ] Lead detail endpoint works.
- [ ] Review endpoint writes status.
- [ ] DNC endpoint blocks export.
- [ ] Audit events are written.

## Campaign export complete

- [ ] Export only approved targets.
- [ ] Export blocks DNC.
- [ ] Export blocks missing compliance basis.
- [ ] Export writes audit event.
- [ ] Export produces campaign-scoped file or API response.

## Production readiness

- [ ] Metrics available.
- [ ] Worker retry/backoff works.
- [ ] Backups documented.
- [ ] Secrets not committed.
- [ ] Docs updated.

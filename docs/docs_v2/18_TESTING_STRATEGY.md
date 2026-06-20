# Testing Strategy

## Test pyramid

```text
unit tests
  -> integration tests
  -> worker idempotency tests
  -> API tests
  -> dashboard smoke tests
  -> load tests
```

## Unit tests

Test:

- username normalization;
- URL normalization;
- email/phone extraction rules;
- contact consent validation;
- score calculation;
- tier mapping;
- DNC export block.

## Integration tests

Use a test Postgres database.

Test:

- migrations apply;
- CSV import creates raw snapshots;
- normalization creates profiles/posts;
- duplicate imports are idempotent;
- review status updates;
- export is blocked when DNC exists.

## Worker tests

Test:

- job claim with `FOR UPDATE SKIP LOCKED`;
- retry behavior;
- idempotency keys;
- downstream job creation;
- failure handling.

## API tests

Test:

- `GET /leads`;
- `POST /leads/:id/review`;
- `POST /leads/:id/do-not-contact`;
- `POST /campaigns/:id/export-approved`.

## Compliance tests

Required:

```text
export fails without human review
export fails with DNC
export fails without consent_basis
export writes audit event
```

## Load tests

MVP target:

```text
10k creators imported
100k posts imported
1k scores/minute
dashboard loads lead queue under 500ms p95
```

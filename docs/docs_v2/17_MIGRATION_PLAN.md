# Migration Plan

## Migration principle

Do not throw away the current pipeline. Wrap it.

## Phase 0 — Freeze current pilot output

Save a known-good sample:

```text
outputs/master_leads.csv
raw_leads/tiktok_public_leads.csv
raw_leads/alberto_dataset.csv
```

Add these to test fixtures with fake/sanitized data.

## Phase 1 — Create database

Deliverables:

- Postgres container.
- Migrations.
- `sources` seeded with `current_csv`.
- `raw_snapshots` table.
- `creator_profiles`, `creator_posts`, `creator_contacts`.

## Phase 2 — Import CSV

Implement:

```text
growth-cli import-csv --path outputs/master_leads.csv
```

Expected behavior:

- Each row creates a raw snapshot.
- Each row normalizes into creator profile.
- Post URL creates creator post if present.
- Email/phone becomes contact only if source URL exists and consent basis is set.
- Relevance status becomes lead review.

## Phase 3 — Dedupe

Implement deterministic dedupe:

```text
platform + username
profile_url
contact hash
```

## Phase 4 — Scoring

Score every imported creator.

## Phase 5 — Dashboard/API

Expose leads and review actions.

## Phase 6 — Campaign export

Export only approved, non-DNC targets.

## Phase 7 — Source workers

Add Rust-native workers only after the system can ingest current outputs.

## Rollback

Because raw snapshots are immutable, rollback means:

- disable new source;
- delete derived rows created by a failed job batch;
- preserve raw snapshots for audit unless sensitive data policy requires deletion.

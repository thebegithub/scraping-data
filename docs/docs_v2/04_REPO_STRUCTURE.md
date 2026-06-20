# Best Repo Structure

## Recommended: separate repository first

Use a separate repo first:

```text
retropick-growth-intel/
  README.md
  AGENTS.md
  Cargo.toml
  Cargo.lock
  docker-compose.yml
  .env.example
  .gitignore

  crates/
    growth-common/
    growth-api/
    growth-scheduler/
    growth-worker/
    growth-normalizer/
    growth-scorer/
    growth-compliance/
    growth-cli/

  migrations/
    0001_init.sql
    0002_jobs.sql
    0003_scores.sql
    0004_reviews_campaigns.sql

  dashboard/
    app/
    components/
    lib/

  docs/
    00_INDEX.md
    ...
    adr/
    tasks/
    specs/
    templates/

  tests/
    fixtures/
      sample_master_leads.csv
      sample_raw_snapshot.json
    integration/

  scripts/
    dev.sh
    migrate.sh
    import-current-csv.sh
    seed-demo-data.sh
```

## Why separate first

- Avoids breaking protocol production.
- Allows faster iteration.
- Lets the growth system change independently.
- Keeps scraping/compliance concerns away from on-chain/market-critical code.
- Makes it easier to sunset or rewrite source adapters.

## Later monorepo integration

After MVP:

```text
apps/
  growth-api/
  growth-worker/
  growth-dashboard/

packages/
  growth-types/
  growth-scoring/
  growth-compliance/
```

## Rust workspace

Use a Cargo workspace:

```toml
[workspace]
resolver = "3"
members = [
  "crates/growth-common",
  "crates/growth-api",
  "crates/growth-scheduler",
  "crates/growth-worker",
  "crates/growth-normalizer",
  "crates/growth-scorer",
  "crates/growth-compliance",
  "crates/growth-cli"
]
```

## Crate boundaries

### `growth-common`

Shared types, errors, config, telemetry.

### `growth-api`

Axum REST API.

### `growth-worker`

Source adapters and job execution.

### `growth-scheduler`

Seed planning, refresh plans, rate limits, job creation.

### `growth-normalizer`

Raw snapshot normalization.

### `growth-scorer`

Feature extraction, lead scoring, segmentation.

### `growth-compliance`

Consent checks, DNC, retention rules, export gating.

### `growth-cli`

Local commands:

```text
growth import-csv
growth score-all
growth create-campaign
growth export-approved
growth audit-contact
```

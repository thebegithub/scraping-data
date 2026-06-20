# Retropick Growth Intelligence V2

Agentic development documentation pack for upgrading the current Retropick TikTok Pilot into a production-grade **creator discovery, lead scoring, review, and referral acquisition system**.

This pack intentionally focuses on:

- public metadata collection;
- CSV-to-database migration;
- normalized creator profiles and posts;
- lead scoring and segmentation;
- human review before outreach;
- consent-safe contact handling;
- Retropick waitlist/referral integration;
- Rust worker/API architecture;
- agent-friendly implementation tasks.

This pack intentionally excludes:

- bot evasion;
- captcha solving;
- private data extraction;
- hidden contact harvesting;
- account-fleet automation;
- unsolicited mass DM automation;
- bypassing platform access controls.

## Why V2 exists

The current pilot is a useful local-first CSV pipeline, but it is not yet a production system. V2 turns the pipeline into an auditable system of record:

```text
public source snapshot
  -> raw_snapshots
  -> normalized creator_profiles / creator_posts
  -> dedupe
  -> lead_scores
  -> human review
  -> approved campaign/referral pipeline
```

## Start here

Read these in order:

1. [`docs/00_INDEX.md`](docs/00_INDEX.md)
2. [`docs/01_EXECUTIVE_BRIEF.md`](docs/01_EXECUTIVE_BRIEF.md)
3. [`docs/03_TARGET_ARCHITECTURE.md`](docs/03_TARGET_ARCHITECTURE.md)
4. [`docs/05_AGENTIC_DEVELOPMENT_PROTOCOL.md`](docs/05_AGENTIC_DEVELOPMENT_PROTOCOL.md)
5. [`docs/17_MIGRATION_PLAN.md`](docs/17_MIGRATION_PLAN.md)
6. [`docs/tasks/PHASE_01_FOUNDATION.md`](docs/tasks/PHASE_01_FOUNDATION.md)

## Recommended implementation stance

Do **not** start with a full scraper rewrite. Start with:

1. Postgres schema.
2. CSV importer for existing outputs.
3. Normalizer and dedupe engine.
4. Scoring engine.
5. Review dashboard.
6. Integration with waitlist/referral attribution.
7. Only then add Rust-native source workers where allowed and stable.

## Repo name

Suggested repository:

```text
retropick-growth-intel
```

## Generated

Date: 2026-06-15

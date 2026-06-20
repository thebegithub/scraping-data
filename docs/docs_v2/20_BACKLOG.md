# Engineering Backlog

## P0 — Foundation

- Create Rust workspace.
- Add Postgres migrations.
- Add config loader.
- Add telemetry/logging.
- Add health endpoint.
- Add CSV import CLI.
- Add raw snapshot insert.
- Add normalized profile/post upsert.

## P1 — Lead intelligence

- Add dedupe.
- Add scoring.
- Add tier mapping.
- Add score reason JSON.
- Add lead review API.
- Add DNC API.
- Add campaign tables.

## P2 — Dashboard

- Add lead review queue.
- Add creator detail page.
- Add score breakdown.
- Add campaign builder.
- Add compliance center.

## P3 — Workers

- Add Postgres job queue.
- Add scheduler.
- Add CSV import worker.
- Add public profile worker.
- Add refresh worker.
- Add scoring worker.

## P4 — Retropick integration

- Add waitlist attribution fields.
- Add referral code mapping.
- Add campaign exports.
- Add conversion tracking.

## P5 — Scale

- Add Redis/Valkey queue if needed.
- Add Prometheus metrics.
- Add object storage.
- Add multi-worker deployment.
- Add load tests.

# ADR 0004: Use Queue-Backed Workers

## Status

Accepted.

## Context

Scraping/import/scoring tasks need retries, scheduling, and concurrency.

## Decision

Use queue-backed workers. Start with Postgres job queue; upgrade to Redis/Valkey/RabbitMQ only if required.

## Consequences

Pros:

- Reliable and auditable MVP.
- Simple deployment.
- Easy idempotency.

Cons:

- Postgres queue may become bottleneck at high scale.
- Requires careful indexes and SKIP LOCKED queries.

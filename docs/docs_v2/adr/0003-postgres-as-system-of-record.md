# ADR 0003: Use Postgres as System of Record

## Status

Accepted.

## Context

The current system is CSV-based. V2 needs durable state, auditability, dedupe, review, and campaign attribution.

## Decision

Use Postgres as canonical data store.

## Consequences

Pros:

- Strong consistency.
- SQL analytics.
- Easy migrations.
- Good fit for Retropick’s existing architecture.
- Can support job queue in MVP.

Cons:

- Requires migrations and backups.
- Needs query/index discipline.

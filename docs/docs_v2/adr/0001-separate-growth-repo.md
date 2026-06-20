# ADR 0001: Keep Growth Intel as Separate Repo First

## Status

Accepted.

## Context

Retropick core is protocol-critical. Growth Intel will iterate quickly and may use source adapters, CSV imports, scoring experiments, and compliance workflows.

## Decision

Build `retropick-growth-intel` as a separate repository first.

## Consequences

Pros:

- Less risk to production protocol.
- Faster iteration.
- Clear boundary between growth data and trading system.
- Easier compliance review.

Cons:

- Requires later integration work.
- Shared types may be duplicated initially.

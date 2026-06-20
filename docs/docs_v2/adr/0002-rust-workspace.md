# ADR 0002: Use Rust Workspace

## Status

Accepted.

## Context

V2 needs multiple backend binaries and shared domain logic.

## Decision

Use Cargo workspace with separate crates for API, workers, scheduler, scoring, normalization, compliance, CLI, and common types.

## Consequences

Pros:

- Clear crate boundaries.
- Shared Cargo.lock.
- Easier agentic task decomposition.
- Better compile/test isolation.

Cons:

- More upfront structure.
- Requires maintaining internal APIs.

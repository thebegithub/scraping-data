# ADR 0005: Compliance-First Ingestion

## Status

Accepted.

## Context

Retropick must avoid brand/legal risks from unsafe scraping or outreach.

## Decision

Every source adapter must declare a compliance mode. Every contact must include source URL and consent basis. Every campaign export must check review status and DNC.

## Consequences

Pros:

- Safer operations.
- Easier audit.
- Better investor/partner posture.
- Better deliverability.

Cons:

- Slower than unrestricted data harvesting.
- Requires human review.

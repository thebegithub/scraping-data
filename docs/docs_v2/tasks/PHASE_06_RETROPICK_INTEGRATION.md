# Phase 06 — Retropick Integration

## Context

Growth Intel becomes valuable when connected to waitlist/referral attribution.

## Goal

Connect approved creators to campaign/referral attribution.

## Files to create or modify

- `crates/growth-api/src/routes/campaigns.rs`
- `crates/growth-compliance/*`
- Retropick waitlist/referral integration adapter

## Constraints

- Follow `AGENTS.md`.
- Do not implement unsafe scraping or outreach automation.
- Keep the task small and testable.
- Update docs if implementation changes architecture.

## Implementation steps

1. Add campaign target approval flow.
2. Add compliance-gated export.
3. Add referral code mapping.
4. Add waitlist attribution fields.
5. Add audit events for exports.
6. Add conversion tracking adapter.

## Tests

- Export blocked without approval.
- Export blocked by DNC.
- Referral code assigned once.
- Attribution event stored.

## Acceptance criteria

- Approved creator can receive referral code.
- Waitlist signup can be attributed to campaign/creator.
- Export is auditable.

## Non-goals

- No automatic unsolicited messaging.

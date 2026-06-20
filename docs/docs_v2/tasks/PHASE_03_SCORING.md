# Phase 03 — Scoring

## Context

Imported creators need prioritization before review.

## Goal

Implement deterministic scoring and tier assignment.

## Files to create or modify

- `crates/growth-scorer/*`
- `crates/growth-common/src/scoring.rs`
- `docs/12_SCORING_SEGMENTATION.md`

## Constraints

- Follow `AGENTS.md`.
- Do not implement unsafe scraping or outreach automation.
- Keep the task small and testable.
- Update docs if implementation changes architecture.

## Implementation steps

1. Define scoring input struct.
2. Add keyword and hashtag dictionaries.
3. Compute component scores.
4. Compute final score.
5. Assign tier.
6. Store score reason JSON.
7. Add recompute command.

## Tests

- Unit tests for each component score.
- Boundary tests for A/B/C/D tiers.
- Negative signal tests.

## Acceptance criteria

- Every creator can be scored.
- Score reason is explainable.
- Tier distribution can be queried.

## Non-goals

- No LLM scoring.
- No ML model.

# Agentic Development Protocol

This document defines how AI coding agents should build V2.

## Operating mode

Agents should work in small, verifiable slices.

Each task must include:

- goal;
- target files;
- constraints;
- implementation steps;
- tests;
- acceptance criteria;
- non-goals.

## Agent loop

```text
1. Read AGENTS.md
2. Read relevant docs/task file
3. Inspect current tree
4. Create or modify the smallest set of files
5. Run format/lint/test
6. Update docs
7. Return summary + changed files + test results
```

## Safety-first rules

Agents must not implement features that evade platform controls or automate unsolicited messaging.

Allowed:

```text
CSV import
public metadata storage
normalization
dedupe
scoring
review queue
DNC
approved export
referral attribution
```

Not allowed:

```text
captcha solving
session abuse
fake-account rotation
hidden contact extraction
mass DM automation
private data scraping
```

## Task format for agents

Use this template:

```markdown
# Task: <name>

## Context
<what exists>

## Goal
<what to build>

## Files to create/modify
- ...

## Constraints
- ...

## Implementation steps
1. ...
2. ...

## Tests
- ...

## Acceptance criteria
- ...

## Non-goals
- ...
```

## Coding guardrails

- Keep modules small.
- Prefer explicit types over dynamic JSON except raw snapshots.
- Use migrations for schema changes.
- Do not mix API handlers with DB SQL logic.
- Do not mix source adapter parsing with normalization.
- Do not write code that exports contacts without compliance checks.
- All worker jobs must be idempotent.

## Commit sequence

Suggested sequence:

```text
feat(schema): add core growth database schema
feat(import): import current pilot CSV into raw snapshots
feat(normalize): derive creator profiles and posts
feat(score): add lead scoring engine
feat(api): expose leads and reviews API
feat(dashboard): add lead review queue
feat(compliance): enforce DNC before export
```

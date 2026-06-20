# Documentation Index

## Core strategy

| File | Purpose |
|---|---|
| `01_EXECUTIVE_BRIEF.md` | Business and product rationale |
| `02_CURRENT_STATE_AUDIT.md` | Audit of current TikTok Pilot |
| `03_TARGET_ARCHITECTURE.md` | V2 system architecture |
| `04_REPO_STRUCTURE.md` | Best repo/folder structure |
| `05_AGENTIC_DEVELOPMENT_PROTOCOL.md` | How agents should build safely |
| `06_DOMAIN_MODEL.md` | Core entities and definitions |

## Technical specs

| File | Purpose |
|---|---|
| `07_DATABASE_SCHEMA.md` | Postgres schema and migration plan |
| `08_API_SPEC.md` | REST API design |
| `09_WORKER_ARCHITECTURE.md` | Rust worker design |
| `10_QUEUE_AND_JOBS.md` | Queue/job model |
| `11_NORMALIZATION_DEDUPE.md` | Normalization and dedupe logic |
| `12_SCORING_SEGMENTATION.md` | Lead scoring and segmentation |
| `13_COMPLIANCE_SAFETY.md` | Safety, consent, DNC, retention |
| `14_OBSERVABILITY.md` | Metrics, logs, traces, dashboards |
| `15_DASHBOARD_SPEC.md` | Growth dashboard UX |
| `16_INTEGRATION_RETROPICK.md` | Retropick stack integration |
| `19_DEVOPS_DEPLOYMENT.md` | Docker, env, CI/CD, deploy |

## Execution

| File | Purpose |
|---|---|
| `17_MIGRATION_PLAN.md` | V1 CSV to V2 database migration |
| `18_TESTING_STRATEGY.md` | Unit/integration/e2e/load testing |
| `20_BACKLOG.md` | Prioritized engineering backlog |
| `21_CURSOR_PROMPTS.md` | Ready-to-paste prompts for Cursor/Codex |
| `22_ACCEPTANCE_CHECKLIST.md` | Definition of done |
| `23_RISK_REGISTER.md` | Technical, legal, product risks |
| `24_OPEN_SOURCE_INTEGRATION.md` | How to use current OSS projects safely |
| `25_MVP_SCAFFOLDING.md` | Initial files to create |

## ADRs

| File | Decision |
|---|---|
| `adr/0001-separate-growth-repo.md` | Keep V2 growth stack separate first |
| `adr/0002-rust-workspace.md` | Use Rust workspace for backend services |
| `adr/0003-postgres-as-system-of-record.md` | Use Postgres as canonical data store |
| `adr/0004-queue-backed-workers.md` | Use queue-backed workers |
| `adr/0005-compliance-first-ingestion.md` | Compliance-first source ingestion |

## Tasks

| File | Phase |
|---|---|
| `tasks/PHASE_01_FOUNDATION.md` | Repo + schema + API skeleton |
| `tasks/PHASE_02_CSV_IMPORT.md` | Import current pipeline outputs |
| `tasks/PHASE_03_SCORING.md` | Lead scoring engine |
| `tasks/PHASE_04_DASHBOARD.md` | Review dashboard |
| `tasks/PHASE_05_WORKERS.md` | Rust worker architecture |
| `tasks/PHASE_06_RETROPICK_INTEGRATION.md` | Waitlist/referral integration |

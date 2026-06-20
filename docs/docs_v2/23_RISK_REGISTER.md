# Risk Register

## Technical risks

| Risk | Impact | Mitigation |
|---|---|---|
| Source formats change | Ingestion breaks | Keep raw snapshots and adapter-specific parsers |
| Duplicate creators | Bad outreach quality | Deterministic dedupe + manual merge |
| CSV import dirty data | Bad profiles/contacts | Validation + quarantine failed rows |
| Queue grows too fast | Worker lag | Rate limits, backoff, queue metrics |
| API/dashboard slow | Ops friction | Indexes, pagination, p95 metrics |

## Compliance risks

| Risk | Impact | Mitigation |
|---|---|---|
| Contact stored without basis | Legal/brand risk | Enforce consent_basis and source_url |
| DNC ignored | Serious compliance issue | Export hard-block + tests |
| Hidden/private data imported | Legal/brand risk | Source allowlist + manual review |
| Mass outreach without review | Spam/brand damage | Review gate and campaign approval |
| Leaked export file | Data exposure | Minimal fields, encryption, access control |

## Product risks

| Risk | Impact | Mitigation |
|---|---|---|
| Many low-quality leads | Low conversion | Score, review, segment |
| No attribution | Cannot prove ROI | Campaign/referral tracking |
| Overfocus on scraping | Delays growth loop | Build CSV import/scoring/dashboard first |
| Creator messaging too generic | Low reply rate | Segment by niche and campaign |

## Engineering risks

| Risk | Impact | Mitigation |
|---|---|---|
| Rust rewrite too slow | Delays MVP | Keep current Python scraper as adapter |
| Agent makes unsafe feature | Policy/compliance risk | AGENTS.md + task non-goals |
| Scope creep | No MVP | P0/P1 backlog discipline |

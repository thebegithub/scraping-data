# Current State Audit

## Current pipeline

The current Retropick TikTok Pilot is a local-first workflow:

```text
Alberto TikTok/IG scraper
  -> raw_leads/alberto_dataset.csv
  -> normalize_alberto_export.py
  -> raw_leads/tiktok_public_leads.csv
  -> merge_leads.py
  -> outputs/master_leads.csv
  -> manual review
```

## Strengths

- Clear pilot scope.
- Public metadata focus.
- Existing CSV normalization.
- Existing dedupe logic.
- Human review status exists.
- Current output schema is simple and useful.
- The current runbook already recommends small pilot batches before scaling.

## Weaknesses

- File-based state.
- No durable database.
- No job queue.
- No API.
- No dashboard.
- No audit trail per source.
- No raw immutable snapshot table.
- No scoring engine.
- No campaign attribution.
- No integration with waitlist/referral.
- No metrics or observability.
- No agent-friendly implementation specs.

## Main architectural gap

The current system treats the CSV as the product. V2 should treat the CSV as just one input adapter.

## Recommended migration stance

Keep the current scraper as a source adapter in Phase 1.

Do not rewrite scraping first. Build the data platform first.

```text
current CSV output
  -> CSV importer
  -> raw_snapshots
  -> normalized profiles/posts
  -> lead scoring
  -> review
  -> campaign/referral integration
```

## Deprecation plan

| Current item | V2 replacement |
|---|---|
| `outputs/master_leads.csv` | `creator_profiles`, `creator_posts`, `creator_contacts` |
| Manual review in spreadsheet | `lead_reviews` + dashboard |
| Ad-hoc relevance | `lead_scores` + score reasons |
| File merge dedupe | deterministic dedupe engine |
| No audit trail | `raw_snapshots` + `audit_events` |

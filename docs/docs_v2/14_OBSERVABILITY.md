# Observability

## Goals

The system must show whether growth data is useful and whether workers are healthy.

## Logs

Use structured logs with fields:

```text
request_id
job_id
source_id
creator_id
platform
job_type
status
duration_ms
error_code
```

## Tracing

Use spans around:

- API requests;
- job claims;
- source fetch;
- snapshot insert;
- normalization;
- scoring;
- export.

## Metrics

### Worker metrics

```text
jobs_claimed_total
jobs_completed_total
jobs_failed_total
jobs_retried_total
job_duration_ms
source_fetch_duration_ms
snapshot_insert_total
```

### Data quality metrics

```text
profiles_collected_total
posts_collected_total
contacts_found_total
duplicate_rate
normalization_error_rate
score_distribution
tier_distribution
review_approval_rate
```

### Campaign metrics

```text
campaign_targets_total
campaign_exports_total
creator_replies_total
waitlist_conversions_total
referral_conversions_total
```

## Dashboard panels

1. Worker health.
2. Queue depth.
3. Source success/error rate.
4. New creators per day.
5. Tier distribution.
6. Review queue age.
7. Export and conversion metrics.
8. Compliance blocks.

## Alert examples

```text
queue_depth > 10_000 for 30 minutes
job_failure_rate > 20% for 15 minutes
normalization_error_rate > 5%
export attempted with DNC blocked
no new profiles collected in 24h
```

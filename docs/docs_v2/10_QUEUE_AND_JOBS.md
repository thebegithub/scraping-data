# Queue and Jobs

## MVP queue choice

Use Postgres-backed jobs first.

Why:

- Simpler deployment.
- Same source of truth.
- Enough for MVP.
- Easy audit trail.

Upgrade to Redis/Valkey or RabbitMQ only when Postgres job polling becomes a bottleneck.

## Claiming query

```sql
WITH next_job AS (
  SELECT id
  FROM discovery_jobs
  WHERE status = 'queued'
    AND scheduled_at <= now()
  ORDER BY priority ASC, scheduled_at ASC
  FOR UPDATE SKIP LOCKED
  LIMIT 1
)
UPDATE discovery_jobs
SET status = 'running',
    started_at = now(),
    attempts = attempts + 1
WHERE id IN (SELECT id FROM next_job)
RETURNING *;
```

## Job payload examples

### Import CSV

```json
{
  "path": "raw_leads/master_leads.csv",
  "source": "current_tiktok_pilot"
}
```

### Normalize snapshot

```json
{
  "raw_snapshot_id": "uuid"
}
```

### Score creator

```json
{
  "creator_id": "uuid",
  "reason": "new_or_updated_profile"
}
```

### Refresh profile

```json
{
  "platform": "tiktok",
  "username": "example_creator",
  "max_posts": 30
}
```

## Statuses

```text
queued
running
done
retryable_failed
dead
cancelled
blocked_by_compliance
```

## Backoff

```text
attempt 1: now + 1 minute
attempt 2: now + 5 minutes
attempt 3: now + 30 minutes
dead after max_attempts
```

## Rate-limit model

```text
source_type
source_account_id
job_type
window_start
window_seconds
max_jobs
used_jobs
```

## Job creation rules

- Scheduler creates jobs.
- Workers may create downstream jobs.
- API may create import jobs.
- No job should bypass compliance settings.

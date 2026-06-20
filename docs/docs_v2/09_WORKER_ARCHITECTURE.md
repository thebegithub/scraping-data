# Worker Architecture

## Worker goals

Workers execute jobs safely, idempotently, and observably.

## Worker types

| Worker | Purpose |
|---|---|
| `csv_import` | Import current pilot CSV outputs |
| `public_profile_fetch` | Fetch allowed public profile metadata |
| `public_posts_fetch` | Fetch allowed public post metadata |
| `normalize_snapshot` | Normalize raw snapshot |
| `dedupe_profile` | Merge duplicate profile candidates |
| `score_profile` | Compute score |
| `refresh_profile` | Refresh stale public profile metadata |
| `campaign_export` | Export approved leads after compliance checks |

## Worker lifecycle

```mermaid
flowchart TD
  POLL[Poll queued jobs] --> CLAIM[Claim job atomically]
  CLAIM --> VALIDATE[Validate payload]
  VALIDATE --> LIMIT[Check quota/rate limit]
  LIMIT --> EXEC[Execute job]
  EXEC --> SNAP[Write raw snapshot if applicable]
  SNAP --> NEXT[Create downstream jobs]
  EXEC --> DONE[Mark done]
  EXEC --> FAIL[Mark retryable or failed]
  DONE --> AUDIT[Write audit event]
  FAIL --> AUDIT
```

## Idempotency

Workers must be safe to retry.

Rules:

- Use `idempotency_key`.
- Use unique constraints.
- Use upsert for normalized rows.
- Do not duplicate posts.
- Do not duplicate contacts.
- Do not overwrite raw snapshots.

## Rust worker skeleton

```rust
pub async fn run_worker(ctx: WorkerContext) -> anyhow::Result<()> {
    loop {
        let job = ctx.jobs.claim_next().await?;

        match job {
            Some(job) => {
                let span = tracing::info_span!(
                    "job",
                    job_id = %job.id,
                    job_type = %job.job_type
                );

                async {
                    ctx.executor.execute(job).await
                }
                .instrument(span)
                .await?;
            }
            None => {
                tokio::time::sleep(ctx.config.idle_sleep).await;
            }
        }
    }
}
```

## Multi-session meaning

For V2, “multi-session” means:

- multiple independent workers;
- isolated job contexts;
- separate allowed source credentials if using approved APIs;
- rate limits per source and source account;
- no fake account fleet;
- no anti-bot circumvention.

## Browser fallback

Browser fallback is a last resort for public rendered pages. It must not bypass access controls.

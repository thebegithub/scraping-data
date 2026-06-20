use growth_common::config::AppConfig;
use serde_json::Value;
use sqlx::{PgPool, Row};
use std::time::Duration;
use uuid::Uuid;

#[derive(Debug)]
struct Job {
    id: Uuid,
    job_type: String,
    attempts: i32,
    max_attempts: i32,
    payload: Value,
}

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    growth_common::telemetry::init();
    let config = AppConfig::from_env();
    let pool = growth_common::db::connect(&config.database_url).await?;

    tracing::info!(
        worker_name = %config.worker_name,
        concurrency = config.worker_concurrency,
        "starting growth-worker"
    );

    loop {
        if let Some(job) = claim_next_job(&pool).await? {
            if let Err(error) = execute_job(&pool, &job).await {
                fail_job(&pool, &job, error.to_string()).await?;
            } else {
                finish_job(&pool, job.id).await?;
            }
        } else {
            tokio::time::sleep(config.job_poll_interval).await;
        }
    }
}

async fn claim_next_job(pool: &PgPool) -> anyhow::Result<Option<Job>> {
    let row = sqlx::query(
        r#"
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
        RETURNING id, job_type, attempts, max_attempts, payload
        "#,
    )
    .fetch_optional(pool)
    .await?;

    Ok(row.map(|row| Job {
        id: row.get("id"),
        job_type: row.get("job_type"),
        attempts: row.get("attempts"),
        max_attempts: row.get("max_attempts"),
        payload: row.get("payload"),
    }))
}

async fn execute_job(pool: &PgPool, job: &Job) -> anyhow::Result<()> {
    tracing::info!(job_id = %job.id, job_type = %job.job_type, "executing job");

    match job.job_type.as_str() {
        "csv_import" | "normalize_snapshot" | "score_profile" | "campaign_export" => {
            sqlx::query(
                "INSERT INTO audit_events (actor, action, entity_type, entity_id, metadata) VALUES ('growth-worker', $1, 'discovery_job', $2, $3)",
            )
            .bind(format!("job.{}.handled", job.job_type))
            .bind(job.id)
            .bind(serde_json::json!({"payload": job.payload}))
            .execute(pool)
            .await?;
            Ok(())
        }
        unknown => anyhow::bail!("unsupported job type `{unknown}`"),
    }
}

async fn finish_job(pool: &PgPool, job_id: Uuid) -> anyhow::Result<()> {
    sqlx::query("UPDATE discovery_jobs SET status = 'done', finished_at = now() WHERE id = $1")
        .bind(job_id)
        .execute(pool)
        .await?;
    Ok(())
}

async fn fail_job(pool: &PgPool, job: &Job, error: String) -> anyhow::Result<()> {
    let status = if job.attempts >= job.max_attempts {
        "dead"
    } else {
        "retryable_failed"
    };
    let delay = match job.attempts {
        0 | 1 => Duration::from_secs(60),
        2 => Duration::from_secs(5 * 60),
        _ => Duration::from_secs(30 * 60),
    };
    let delay_seconds = delay.as_secs() as i64;

    sqlx::query(
        r#"
        UPDATE discovery_jobs
        SET status = $2,
            last_error = $3,
            finished_at = CASE WHEN $2 = 'dead' THEN now() ELSE finished_at END,
            scheduled_at = now() + ($4::text || ' seconds')::interval
        WHERE id = $1
        "#,
    )
    .bind(job.id)
    .bind(status)
    .bind(error)
    .bind(delay_seconds)
    .execute(pool)
    .await?;
    Ok(())
}

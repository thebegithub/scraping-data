use growth_common::config::AppConfig;

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    growth_common::telemetry::init();
    let config = AppConfig::from_env();
    let pool = growth_common::db::connect(&config.database_url).await?;

    let idempotency_key = format!("csv_import:current_csv:{}", chrono_like_date());
    sqlx::query(
        r#"
        INSERT INTO discovery_jobs (job_type, payload, idempotency_key)
        VALUES ('csv_import', $1, $2)
        ON CONFLICT (idempotency_key) DO NOTHING
        "#,
    )
    .bind(serde_json::json!({
        "source": "current_csv",
        "note": "Scheduler seed only. Run growth-cli import-csv for actual CSV import in MVP."
    }))
    .bind(idempotency_key)
    .execute(&pool)
    .await?;

    tracing::info!("scheduled safe CSV import seed job");
    Ok(())
}

fn chrono_like_date() -> String {
    // Avoid adding a full time dependency here; the scheduler only needs a stable daily bucket.
    std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map(|duration| duration.as_secs() / 86_400)
        .unwrap_or_default()
        .to_string()
}

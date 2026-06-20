use std::env;
use std::time::Duration;

#[derive(Debug, Clone)]
pub struct AppConfig {
    pub database_url: String,
    pub growth_api_bind: String,
    pub worker_name: String,
    pub worker_concurrency: usize,
    pub job_poll_interval: Duration,
    pub export_dir: String,
}

impl AppConfig {
    pub fn from_env() -> Self {
        Self {
            database_url: env::var("DATABASE_URL").unwrap_or_else(|_| {
                "postgres://retropick:retropick@localhost:5434/growth_intel".to_string()
            }),
            growth_api_bind: env::var("GROWTH_API_BIND")
                .unwrap_or_else(|_| "127.0.0.1:8090".to_string()),
            worker_name: env::var("WORKER_NAME").unwrap_or_else(|_| "local-worker".to_string()),
            worker_concurrency: env::var("WORKER_CONCURRENCY")
                .ok()
                .and_then(|value| value.parse().ok())
                .unwrap_or(1),
            job_poll_interval: Duration::from_millis(
                env::var("JOB_POLL_INTERVAL_MS")
                    .ok()
                    .and_then(|value| value.parse().ok())
                    .unwrap_or(1_000),
            ),
            export_dir: env::var("EXPORT_DIR").unwrap_or_else(|_| "exports".to_string()),
        }
    }
}

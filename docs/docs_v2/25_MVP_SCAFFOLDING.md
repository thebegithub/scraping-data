# MVP Scaffolding

## Initial files to create

```text
Cargo.toml
crates/growth-common/Cargo.toml
crates/growth-common/src/lib.rs
crates/growth-api/Cargo.toml
crates/growth-api/src/main.rs
crates/growth-cli/Cargo.toml
crates/growth-cli/src/main.rs
migrations/0001_init.sql
docker-compose.yml
.env.example
```

## Root Cargo.toml

```toml
[workspace]
resolver = "3"
members = [
  "crates/growth-common",
  "crates/growth-api",
  "crates/growth-cli"
]

[workspace.dependencies]
anyhow = "1"
axum = "0.8"
chrono = { version = "0.4", features = ["serde"] }
csv = "1"
regex = "1"
serde = { version = "1", features = ["derive"] }
serde_json = "1"
sqlx = { version = "0.8", features = ["runtime-tokio", "tls-rustls", "postgres", "uuid", "chrono", "json"] }
tokio = { version = "1", features = ["full"] }
tracing = "0.1"
tracing-subscriber = "0.3"
uuid = { version = "1", features = ["serde", "v4"] }
```

## `growth-common` modules

```text
config.rs
error.rs
models.rs
telemetry.rs
```

## API skeleton

```rust
use axum::{routing::get, Router};

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    tracing_subscriber::fmt::init();

    let app = Router::new()
        .route("/health", get(|| async { "ok" }));

    let listener = tokio::net::TcpListener::bind("0.0.0.0:8090").await?;
    axum::serve(listener, app).await?;
    Ok(())
}
```

## First command to implement

```text
growth-cli import-csv --path ./fixtures/master_leads.csv
```

## MVP done when

- CSV import works.
- Lead list API works.
- Review API works.
- Scoring works.
- Export is compliance-gated.

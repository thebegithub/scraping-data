# DevOps and Deployment

## Local stack

```yaml
services:
  postgres:
    image: postgres:16
    ports:
      - "5434:5432"
    environment:
      POSTGRES_USER: retropick
      POSTGRES_PASSWORD: retropick
      POSTGRES_DB: growth_intel

  growth-api:
    build: .
    command: cargo run -p growth-api
    environment:
      DATABASE_URL: postgres://retropick:retropick@postgres:5432/growth_intel
    depends_on:
      - postgres

  growth-worker:
    build: .
    command: cargo run -p growth-worker
    environment:
      DATABASE_URL: postgres://retropick:retropick@postgres:5432/growth_intel
    depends_on:
      - postgres
```

## Environment variables

```text
DATABASE_URL
RUST_LOG
GROWTH_API_BIND
WORKER_NAME
WORKER_CONCURRENCY
JOB_POLL_INTERVAL_MS
CONTACT_ENCRYPTION_KEY
EXPORT_DIR
```

## CI

Required jobs:

```text
cargo fmt --check
cargo clippy --all-targets --all-features -- -D warnings
cargo test --all
sql migration check
dashboard typecheck
```

## Deployment stages

### Local

Docker Compose.

### Staging

One VPS or container platform.

Services:

```text
postgres
growth-api
growth-worker
growth-dashboard
```

### Production

Add:

```text
metrics
alerts
backup
object storage
queue service if needed
```

## Backup

Back up:

- Postgres daily;
- encrypted contact data;
- audit events;
- migration files.

## Secrets

Never commit:

- `.env`;
- cookies;
- API tokens;
- encryption keys;
- exported contact lists.

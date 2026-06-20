# Open Source Integration

## Current scraper role

The current Alberto-based Python scraper should remain an adapter in Phase 1.

V2 should not depend on it as the system of record. It should consume its CSV output and store normalized data in Postgres.

## Integration pattern

```text
OSS scraper output
  -> raw CSV file
  -> growth-cli import-csv
  -> raw_snapshots
  -> normalized profiles/posts
```

## License note

If using GPL code directly inside V2, check license obligations. The safer MVP path is to treat the current scraper as an external tool that outputs CSV, not copy its internals into the Rust codebase.

## Rust-native future

Only build Rust-native source adapters after:

- database is stable;
- import is stable;
- scoring is stable;
- review workflow is stable;
- compliance gates are implemented.

## Browser automation note

If browser automation is added:

- use it only for public rendered pages;
- do not bypass access controls;
- do not solve captchas;
- do not automate fake accounts;
- implement strict rate limits and backoff;
- log every source URL.

## Recommended abstraction

```rust
#[async_trait::async_trait]
pub trait SourceAdapter {
    async fn fetch(&self, job: SourceJob) -> anyhow::Result<RawSnapshot>;
    fn source_type(&self) -> &'static str;
    fn compliance_mode(&self) -> ComplianceMode;
}
```

## Source adapter statuses

```text
disabled
manual_csv_only
public_metadata_allowed
approved_api_allowed
blocked
```

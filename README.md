# Retropick TikTok Pilot

Local-first TikTok discovery pilot for Retropick.

This project is intentionally scoped to public metadata collection, CSV normalization, and lead-quality validation. It does not include bot evasion, hidden contact extraction, account-fleet automation, or unsolicited mass messaging.

## RetroPick Growth Intelligence V2

V2 upgrades this pilot into deterministic event-risk infrastructure for crypto/macro analytics, paper trading/testnet-first growth intelligence, source cards, immutable evidence snapshots, an API/data layer, and compliance-first creator review.

V2 is not a betting app and must not support real-money launch flows without a legal path. The legacy Python scraper scripts remain CSV adapters; the Rust/Postgres system of record is built around immutable `raw_snapshots` and derived normalized tables.

### Phase 01 Foundation

Phase 01 adds a Rust workspace, Postgres migration, local Docker Compose database, a minimal Axum API, and a CLI shell.

```powershell
docker compose up -d postgres
cargo +stable-x86_64-pc-windows-gnu fmt --check
cargo +stable-x86_64-pc-windows-gnu test --all
cargo +stable-x86_64-pc-windows-gnu run -p growth-cli -- migrate
cargo +stable-x86_64-pc-windows-gnu run -p growth-cli -- import-csv --path .\tests\fixtures\sample_master_leads.csv
cargo +stable-x86_64-pc-windows-gnu run -p growth-api
```

Health endpoints:

```text
GET /health
GET /readyz
GET /api/growth/v1/health
GET /api/growth/v1/readyz
```

### V2 MVP Capabilities

- `growth-cli migrate` applies SQL migrations.
- `growth-cli import-csv --path <csv>` imports the current CSV schema into immutable `raw_snapshots`, derived creator tables, reviews, contacts, audit events, and deterministic scores.
- `growth-cli score-all` recomputes deterministic scores.
- `growth-api` exposes leads, reviews, DNC, jobs, imports, campaigns, campaign targets, and compliance-gated export endpoints under `/api/growth/v1`.
- `growth-worker` provides the Postgres-backed job loop skeleton with retry/backoff.
- `growth-scheduler` seeds safe CSV import jobs only; public source workers remain intentionally out of scope until the data/compliance system is stable.
- `dashboard/index.html` is a static review dashboard that reads the local API.

### Compliance Boundaries

V2 must not implement captcha bypass, bot evasion, fake account automation, private profile scraping, hidden email extraction, unsolicited mass DM automation, Discord user-token automation, leaked data scraping, or platform bypass. Every export must pass human review, DNC, contact-basis, campaign-target, and audit checks.

## Goal

Validate whether TikTok public creators in crypto, Web3 gaming, prediction markets, and investing niches are a good source of Retropick waitlist leads.

Pilot success means:

- 500-2,000 public posts/profiles collected.
- Clean CSV generated locally.
- Relevance score can be reviewed manually.
- Public profile links can be enriched later through consent-safe channels.

## Folder Layout

```text
retropick-tiktok-pilot/
  README.md
  RUNBOOK.md
  config/
    accounts.template.json
    seed_profiles.csv
    topics.txt
  raw_leads/
    .gitkeep
  outputs/
    .gitkeep
  scripts/
    merge_leads.py
    normalize_alberto_export.py
    setup_alberto_scraper.ps1
```

## Recommended Scraper

Use this repo as the scraping engine:

https://github.com/AlbertoQuian/instagram-tiktok-scraper

Why this one:

- Runs locally.
- Supports TikTok and Instagram.
- Exports consolidated CSV.
- Has local GUI.
- Uses public profile/content data.
- Better fit for a careful pilot than older hashtag-only scripts.

## Quick Start

From this folder:

```powershell
.\scripts\setup_alberto_scraper.ps1
```

Then configure the scraper with TikTok handles from:

```text
config/seed_profiles.csv
```

After scraping, copy the scraper CSV export into:

```text
raw_leads\alberto_dataset.csv
```

Normalize it:

```powershell
python .\scripts\normalize_alberto_export.py --input .\raw_leads\alberto_dataset.csv --output .\raw_leads\tiktok_public_leads.csv
```

Merge all raw CSVs into one master file:

```powershell
python .\scripts\merge_leads.py --input-dir .\raw_leads --output .\outputs\master_leads.csv
```

## Final Master Schema

```csv
Username,Email,Phone_WhatsApp,Bio,Platform_Source,Profile_URL,Post_URL,Source_Topic,Relevance_Status
```

`Email` and `Phone_WhatsApp` should only be populated when they are clearly published by the creator in public profile text or other consent-safe public surfaces.


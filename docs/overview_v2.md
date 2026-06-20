Di bawah ini arsitektur **Retropick Growth Intelligence / TikTok Discovery v2** yang cocok untuk upgrade dari pilot sekarang ke sistem produksi. Saya sengaja desain sebagai **creator discovery + lead-quality engine**, bukan mass-DM/bot-evasion system. Scraper kamu sekarang sudah benar arahnya: local-first, public metadata, CSV normalization, lead-quality validation, dan eksplisit tidak mencakup bot evasion, hidden contact extraction, account-fleet automation, atau unsolicited mass messaging. 

## 1. Diagnosis Current System

Current pipeline kamu:

```text
Alberto TikTok/IG scraper
        ↓
raw_leads/alberto_dataset.csv
        ↓
normalize_alberto_export.py
        ↓
raw_leads/tiktok_public_leads.csv
        ↓
merge_leads.py
        ↓
outputs/master_leads.csv
        ↓
manual review: relevant / maybe / irrelevant / do_not_contact
```

Ini bagus untuk **pilot**, karena sudah punya prinsip data publik, schema final, dedupe, dan review manual. Tapi belum cocok untuk skala besar karena masih:

1. File-based CSV, belum event-driven.
2. Belum ada queue/job orchestration.
3. Belum ada database lead graph.
4. Belum ada scoring otomatis.
5. Belum ada audit trail per data source.
6. Belum ada observability: success rate, error rate, duplicate rate, relevance rate.
7. Belum terhubung langsung ke Retropick backend, waitlist, referral, Discord/Telegram, atau campaign CRM.

Retropick core architecture kamu sudah memakai pola yang lebih matang: Go backend, Postgres projections, durable realtime events, Postgres `NOTIFY`, WebSocket fanout, ops dashboard, dan worker processes.  Jadi V2 growth stack sebaiknya mengikuti pola yang sama: **worker + Postgres + queue + API + dashboard**.

---

## 2. Target Architecture V2

Nama sistem yang saya sarankan:

```text
retropick-growth-intel
```

Tujuan utamanya:

> Mengumpulkan public creator metadata secara aman, menormalisasi data, menghitung lead score, mendeteksi creator yang cocok untuk RetroPick, lalu mengirim hanya lead yang lolos review ke outreach/referral workflow.

### High-Level Architecture

```mermaid
flowchart TB
  subgraph Sources["Public / Consent-Safe Sources"]
    TIKTOK[TikTok public profiles/posts]
    IG[Instagram public profiles]
    YT[YouTube public channels]
    X[X / Twitter public profiles]
    WAITLIST[Retropick waitlist]
    FORM[Creator referral form]
    MANUAL[Manual seed CSV]
  end

  subgraph Ingestion["Rust Ingestion Layer"]
    SCHED[Job Scheduler]
    QUEUE[Task Queue]
    TTW[TikTok Workers]
    IGW[Instagram Workers]
    YTW[YouTube Workers]
    XW[X Workers]
    CSVW[CSV Import Worker]
  end

  subgraph Data["Data Layer"]
    PG[(Postgres)]
    OBJ[(Object Storage)]
    RAW[raw_snapshots]
    LEADS[creator_profiles]
    POSTS[creator_posts]
    EDGES[creator_edges]
    CONSENT[contact_permissions]
  end

  subgraph Intelligence["Scoring & Enrichment"]
    NORMALIZE[Normalizer]
    DEDUPE[Dedupe Engine]
    SCORE[Lead Scoring Engine]
    SEGMENT[Segmentation Engine]
    REVIEW[Human Review Queue]
  end

  subgraph Retropick["RetroPick Integration"]
    GAPI[Growth API]
    OPS[Growth Ops Dashboard]
    CRM[Outreach CRM]
    REF[Referral Program]
    WAIT[Waitlist Attribution]
  end

  Sources --> SCHED
  SCHED --> QUEUE
  QUEUE --> TTW
  QUEUE --> IGW
  QUEUE --> YTW
  QUEUE --> XW
  QUEUE --> CSVW

  TTW --> RAW
  IGW --> RAW
  YTW --> RAW
  XW --> RAW
  CSVW --> RAW

  RAW --> NORMALIZE
  NORMALIZE --> LEADS
  NORMALIZE --> POSTS
  LEADS --> DEDUPE
  POSTS --> SCORE
  DEDUPE --> SCORE
  SCORE --> SEGMENT
  SEGMENT --> REVIEW

  REVIEW --> GAPI
  GAPI --> OPS
  GAPI --> CRM
  GAPI --> REF
  GAPI --> WAIT

  RAW --> PG
  LEADS --> PG
  POSTS --> PG
  EDGES --> PG
  CONSENT --> PG
  OBJ --> PG
```

---

## 3. Key Decision: Jangan Rewrite Semua ke Rust Sekaligus

Rekomendasi senior-engineering saya:

**V2 bukan langsung “TikTok scraper Rust full rewrite”.** Yang paling aman dan cepat adalah:

```text
Phase 1:
Rust orchestration + database + queue + scoring
Current Python/Alberto scraper tetap jadi adapter

Phase 2:
Rust-native public metadata fetcher untuk source yang stabil

Phase 3:
Rust workers + official/approved APIs + dashboard + CRM integration
```

Kenapa? Karena bottleneck kamu sekarang bukan hanya bahasa Python. Bottleneck utamanya adalah **architecture**. Kalau langsung rewrite scraper ke Rust tapi tetap output CSV manual, hasilnya tetap rapuh.

---

## 4. Recommended Service Breakdown

### A. `growth-api`

Rust API service untuk dashboard dan integrasi Retropick.

Tech:

```text
Rust
Axum
SQLx
Postgres
JWT / internal admin auth
OpenAPI
```

Responsibilities:

```text
GET /leads
GET /leads/:id
GET /campaigns
POST /leads/:id/review
POST /leads/:id/mark-do-not-contact
POST /segments
POST /imports/csv
GET /metrics
```

Ini mirip dengan API Retropick sekarang yang melayani frontend dari Postgres projections. Retropick sudah punya pola API + Postgres + WebSocket yang bisa kamu tiru. 

---

### B. `growth-scheduler`

Service untuk membuat job scraping/discovery.

```mermaid
flowchart LR
  SEED[Seed topics/profiles] --> PLAN[Discovery Plan]
  PLAN --> JOBS[Create Jobs]
  JOBS --> QUEUE[Queue]
  QUEUE --> WORKERS[Workers]
```

Job types:

```text
discover_by_seed_profile
discover_by_keyword
refresh_profile
refresh_recent_posts
import_csv
score_profile
dedupe_profile
review_batch
```

Important guardrails:

```text
max_jobs_per_source_per_hour
max_posts_per_profile
max_refresh_frequency
robots/TOS compliance flag
source_allowed flag
```

---

### C. `growth-worker-tiktok`

Rust worker khusus TikTok.

Tugas aman:

```text
- Fetch public profile metadata
- Fetch public post metadata when allowed
- Parse username, display name, bio, follower count if public
- Parse captions, hashtags, engagement metrics if public
- Store raw snapshot
- Normalize into creator_profiles and creator_posts
```

Tidak saya sarankan:

```text
- account farming
- captcha solving
- anti-bot bypass
- hidden email extraction
- private API abuse
- unsolicited mass DM automation
```

Multi-session di sini sebaiknya berarti:

```text
multiple worker sessions for allowed sources,
not multiple fake accounts to bypass platform limits.
```

---

### D. `growth-normalizer`

Mengubah data mentah ke schema standar.

Current schema kamu sudah punya:

```csv
Username,Email,Phone_WhatsApp,Bio,Platform_Source,Profile_URL,Post_URL,Source_Topic,Relevance_Status
```

Dan catatan pentingnya: email/phone hanya diisi bila jelas dipublikasikan oleh creator di public profile atau consent-safe surface. 

V2 schema yang lebih kuat:

```sql
creator_profiles
- id
- platform
- platform_user_id
- username
- display_name
- bio
- profile_url
- avatar_url
- follower_count
- following_count
- post_count
- country_hint
- language_hint
- source_topic
- first_seen_at
- last_seen_at
- raw_snapshot_id
- data_source
- compliance_status

creator_posts
- id
- creator_id
- platform
- post_url
- caption
- hashtags
- published_at
- likes
- comments
- shares
- views
- format
- language
- raw_snapshot_id

creator_contacts
- id
- creator_id
- contact_type
- contact_value_hash
- contact_value_encrypted
- discovered_from
- consent_basis
- confidence
- verified_at
- do_not_contact

lead_scores
- creator_id
- relevance_score
- audience_score
- crypto_score
- prediction_market_score
- creator_quality_score
- outreach_priority
- score_reason_json

lead_reviews
- creator_id
- reviewer
- status
- notes
- reviewed_at

campaign_targets
- campaign_id
- creator_id
- status
- assigned_channel
- first_contacted_at
- last_contacted_at
- opt_out_at
```

---

### E. `growth-scorer`

Ini yang akan membuat data kamu valuable.

Scoring formula:

```text
Final Lead Score =
  30% niche relevance
+ 20% audience fit
+ 15% engagement quality
+ 15% creator credibility
+ 10% public contact availability
+ 10% Retropick campaign fit
```

Example scoring features:

```text
niche relevance:
- contains: crypto, bitcoin, web3, trading, investing, prediction, football, sports analysis
- hashtag match: #crypto, #web3, #trading, #bitcoin, #worldcup, #footballanalysis

audience fit:
- creator talks to traders / fans / builders / degens / sports audience
- language: English, Indonesian, Korean, Spanish, etc.

engagement quality:
- views per follower
- comments per view
- recent posting frequency
- non-spam caption pattern

Retropick fit:
- prediction market content
- trading education
- sports/World Cup content
- crypto-native audience
- has business/collab contact
```

Output:

```text
A-tier: direct partnership / referral program
B-tier: waitlist campaign
C-tier: nurture list
D-tier: ignore
DNC: do not contact
```

---

## 5. Data Flow V2

```mermaid
sequenceDiagram
  participant Admin as Growth Admin
  participant API as growth-api
  participant DB as Postgres
  participant S as scheduler
  participant Q as queue
  participant W as Rust TikTok Worker
  participant N as normalizer
  participant SC as scorer
  participant R as review dashboard
  participant CRM as Outreach CRM

  Admin->>API: Upload seed_profiles.csv / choose topics
  API->>DB: Store seed batch
  S->>DB: Read seeds + limits
  S->>Q: Enqueue discovery jobs
  W->>Q: Claim job
  W->>W: Fetch allowed public metadata
  W->>DB: Store raw snapshot
  N->>DB: Normalize profile/posts
  SC->>DB: Compute lead score
  R->>DB: Show A/B/C-tier leads
  Admin->>R: Approve relevant leads
  R->>CRM: Send approved, consent-safe leads only
```

---

## 6. Integration with Existing RetroPick Stack

RetroPick current backend already has a strong event-driven architecture: indexer writes projections to Postgres, API serves indexed state, and realtime updates use durable `realtime_events` + Postgres `NOTIFY` + WebSocket. 

Growth V2 should copy that pattern:

```text
Retropick Core:
on-chain events → indexer → Postgres → API → WS → frontend

Growth Intel:
public source events → workers → Postgres → API → WS → ops dashboard
```

Suggested monorepo placement:

```text
apps/
  backend/                 existing Go backend
  fe-v1/                   existing trading app
  ops/                     existing protocol ops
  retropick-landing/       existing waitlist
  growth-api/              new Rust API
  growth-worker/           new Rust workers
  growth-dashboard/        new dashboard, or add to ops

packages/
  growth-types/            shared TS/Rust schema definitions
  growth-scoring/          scoring config
  growth-compliance/       consent/DNC rules
```

Alternative: keep it outside core monorepo first:

```text
retropick-growth-intel/
  crates/
    growth-api/
    growth-worker/
    growth-scheduler/
    growth-scorer/
    growth-normalizer/
    growth-common/
  migrations/
  docker-compose.yml
```

Saya lebih suka **separate repo dulu** agar tidak mengganggu protocol production.

---

## 7. Rust Internal Architecture

```text
crates/
  growth-common/
    config.rs
    errors.rs
    models.rs
    telemetry.rs

  growth-api/
    main.rs
    routes/
      leads.rs
      campaigns.rs
      imports.rs
      metrics.rs
      reviews.rs

  growth-scheduler/
    main.rs
    planner.rs
    quotas.rs

  growth-worker/
    main.rs
    tiktok/
      client.rs
      parser.rs
      models.rs
      worker.rs
    instagram/
    youtube/
    x/
    csv_import.rs

  growth-normalizer/
    main.rs
    normalize.rs
    dedupe.rs

  growth-scorer/
    main.rs
    features.rs
    scoring.rs
    segments.rs

  growth-compliance/
    consent.rs
    dnc.rs
    retention.rs
    audit.rs
```

Recommended crates:

```text
tokio          async runtime
axum           API server
reqwest        HTTP client
sqlx           Postgres
serde          JSON models
csv            CSV import/export
tracing        logs
opentelemetry  metrics/tracing
chrono         timestamps
uuid           IDs
regex          public bio parsing
tantivy        optional local search index
```

For browser fallback:

```text
chromiumoxide
```

Tapi browser fallback harus dibatasi untuk public rendered pages, bukan bypass.

---

## 8. Database Architecture

Minimum tables:

```sql
sources
source_accounts
discovery_jobs
raw_snapshots
creator_profiles
creator_posts
creator_contacts
lead_scores
lead_reviews
segments
campaigns
campaign_targets
do_not_contact
audit_events
system_metrics
```

### Core principle

Raw data jangan langsung overwrite normalized data.

```text
raw_snapshots = immutable evidence
creator_profiles = latest normalized profile
creator_posts = normalized content history
lead_scores = derived ranking
lead_reviews = human decision
campaign_targets = outreach state
```

Ini mirip dengan Retropick core yang memisahkan canonical event/projection/read model. Di Retropick, chain logs masuk ke `chain_events`, lalu projection tables dan `realtime_events` dipakai untuk UI.  Di Growth V2, raw public snapshots adalah “chain_events”-nya.

---

## 9. Dashboard Architecture

Growth dashboard views:

```text
1. Discovery Overview
   - total profiles found
   - new profiles today
   - duplicate rate
   - source breakdown

2. Lead Review Queue
   - A-tier / B-tier / C-tier
   - approve / reject / do_not_contact
   - score reason

3. Creator Detail
   - profile
   - recent posts
   - hashtags
   - public contact source
   - score breakdown
   - audit history

4. Campaign Builder
   - World Cup 2026 campaign
   - crypto traders campaign
   - prediction market creators campaign
   - Indonesia crypto community campaign

5. Referral Partner Pipeline
   - invited
   - replied
   - onboarded
   - referral code generated
   - first deposits / volume attribution

6. Compliance Center
   - DNC list
   - opt-out status
   - consent basis
   - data retention
```

---

## 10. Production Topology

```mermaid
flowchart TB
  subgraph App["Retropick Growth Intel"]
    API[growth-api :8090]
    SCH[growth-scheduler]
    W1[growth-worker-tiktok-1]
    W2[growth-worker-tiktok-2]
    W3[growth-worker-import]
    SCORE[growth-scorer]
    DASH[growth-dashboard]
  end

  subgraph Infra["Infrastructure"]
    PG[(Postgres)]
    REDIS[(Redis / Queue)]
    S3[(Object Storage)]
    PROM[Prometheus]
    GRAF[Grafana]
  end

  subgraph Existing["Existing Retropick"]
    LAND[Landing Waitlist]
    OPS[Ops Dashboard]
    COREAPI[Core API]
    REF[Referral System]
  end

  API --> PG
  SCH --> REDIS
  W1 --> REDIS
  W2 --> REDIS
  W3 --> REDIS
  W1 --> PG
  W2 --> PG
  W3 --> PG
  SCORE --> PG
  API --> DASH
  API --> LAND
  API --> OPS
  API --> REF
  API --> PROM
  PROM --> GRAF
  S3 --> PG
```

Use:

```text
Postgres: system of record
Redis: queue + rate limit counters
S3/R2: raw snapshots, optional screenshots/media references
Prometheus/Grafana: metrics
Docker Compose: local dev
Coolify/Fly.io/Render/VPS: early production
```

---

## 11. Rate Limit and Safety Design

Set limits by system, not by “how to bypass”.

```yaml
limits:
  tiktok:
    max_profiles_per_hour: 100
    max_posts_per_profile: 30
    min_refresh_interval_hours: 168
    allow_media_download: false
    allow_screenshots: false
  email_contact:
    only_public_creator_published: true
    require_human_review: true
    require_opt_out_tracking: true
```

Rules:

```text
- No hidden contact extraction.
- No private profile scraping.
- No account-fleet automation.
- No DM automation from fake accounts.
- No captcha solving.
- No anti-bot evasion.
- No importing leaked datasets.
- Every contact must have source_url + discovered_at + consent_basis.
- Outreach target must pass human review.
```

This keeps Retropick safer as a company, especially if later you raise funding or work with partners.

---

## 12. V2 Roadmap

### Week 1 — Foundation

```text
- Create retropick-growth-intel repo
- Add Rust workspace
- Add Postgres migrations
- Add CSV importer for current master_leads.csv
- Add creator_profiles, creator_posts, lead_scores
- Add simple growth-api
```

### Week 2 — Current Pipeline Integration

```text
- Keep existing Alberto scraper
- Build importer that watches raw_leads/
- Convert CSV into database rows
- Add dedupe engine
- Add manual review statuses
```

### Week 3 — Scoring

```text
- Add scoring engine
- Add topic taxonomy:
  crypto
  web3
  prediction_market
  trading
  football
  worldcup
  sports_analysis
  creator_economy
- Add A/B/C/D lead tiers
```

### Week 4 — Dashboard

```text
- Build review dashboard
- Add lead detail page
- Add approve / reject / do_not_contact
- Add export approved leads
```

### Week 5 — Rust Workers

```text
- Add public metadata worker
- Add job scheduler
- Add queue
- Add retry/backoff
- Add raw snapshots
```

### Week 6 — Retropick Integration

```text
- Connect approved creators to waitlist/referral pipeline
- Add campaign attribution
- Generate referral partner records
- Add source tracking: TikTok → waitlist → referral → volume
```

---

## 13. What I Would Build First

Build this first, not the scraper rewrite:

```text
1. Postgres schema
2. CSV importer
3. Normalizer
4. Dedupe
5. Lead scorer
6. Review dashboard
7. Export approved leads
```

Because your current scraper already collects pilot data. The biggest value jump is turning messy scraping output into a **repeatable growth intelligence system**.

---

## 14. Final Recommended Architecture

```text
Retropick Growth Intel V2

Source Layer
- TikTok public profiles/posts
- Instagram public profiles
- YouTube channels
- X profiles
- waitlist/referral forms
- manual seed CSV

Ingestion Layer
- Rust scheduler
- Redis queue
- Rust workers
- CSV adapter for current Python outputs

Storage Layer
- Postgres normalized tables
- raw_snapshots
- creator_profiles
- creator_posts
- lead_scores
- lead_reviews
- campaign_targets
- do_not_contact

Intelligence Layer
- dedupe
- enrichment
- language detection
- niche classification
- lead scoring
- segmentation

Ops Layer
- dashboard
- review queue
- campaign builder
- compliance center
- metrics

Retropick Integration
- waitlist attribution
- referral partner pipeline
- creator campaign tracking
- future revenue-share dashboard
```

My strongest recommendation: **do not make V2 a “faster mass scraper.” Make it a “creator intelligence and referral acquisition system.”** That is much more defensible, easier to scale, safer for Retropick’s brand, and more useful for converting creators into long-term referral partners.

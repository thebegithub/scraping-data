# Target Architecture

## System name

```text
retropick-growth-intel
```

## System pattern

Follow Retropick Core’s event/projection thinking:

```text
Retropick Core:
on-chain logs -> chain_events -> projections -> API -> frontend

Growth Intel:
public source snapshots -> raw_snapshots -> normalized projections -> API -> dashboard
```

## High-level architecture

```mermaid
flowchart TB
  subgraph Sources["Public / Consent-Safe Sources"]
    CSV[Current CSV exports]
    TT[TikTok public metadata]
    IG[Instagram public metadata]
    YT[YouTube public channel metadata]
    X[X public profile metadata]
    WAIT[Retropick waitlist]
    FORM[Creator referral form]
  end

  subgraph Ingestion["Ingestion"]
    SCHED[growth-scheduler]
    Q[Queue]
    WCSV[CSV import worker]
    WTT[TikTok worker]
    WIG[Instagram worker]
    WYT[YouTube worker]
    WX[X worker]
  end

  subgraph Data["System of Record"]
    PG[(Postgres)]
    RAW[raw_snapshots]
    PROF[creator_profiles]
    POST[creator_posts]
    CONTACT[creator_contacts]
    REVIEW[lead_reviews]
    SCORE[lead_scores]
    CAMP[campaign_targets]
    AUDIT[audit_events]
  end

  subgraph Intelligence["Intelligence"]
    NORM[Normalizer]
    DEDUPE[Dedupe]
    SCORER[Scorer]
    SEGMENT[Segments]
    COMPLY[Compliance checks]
  end

  subgraph Experience["Experience"]
    API[growth-api]
    DASH[growth-dashboard]
    EXPORT[Approved exports]
    REF[Referral pipeline]
    ATTR[Waitlist attribution]
  end

  Sources --> SCHED
  SCHED --> Q
  Q --> WCSV
  Q --> WTT
  Q --> WIG
  Q --> WYT
  Q --> WX

  WCSV --> RAW
  WTT --> RAW
  WIG --> RAW
  WYT --> RAW
  WX --> RAW

  RAW --> NORM
  NORM --> PROF
  NORM --> POST
  PROF --> DEDUPE
  POST --> SCORER
  DEDUPE --> SCORER
  SCORER --> SCORE
  SCORE --> SEGMENT
  SEGMENT --> REVIEW
  REVIEW --> COMPLY

  PG --> API
  API --> DASH
  API --> EXPORT
  API --> REF
  API --> ATTR

  RAW --> PG
  PROF --> PG
  POST --> PG
  CONTACT --> PG
  REVIEW --> PG
  SCORE --> PG
  CAMP --> PG
  AUDIT --> PG
```

## Core services

| Service | Language | Role |
|---|---|---|
| `growth-api` | Rust | REST API for dashboard and integration |
| `growth-scheduler` | Rust | Creates jobs from seeds/campaigns |
| `growth-worker` | Rust | Executes source jobs |
| `growth-normalizer` | Rust | Converts raw snapshots to normalized rows |
| `growth-scorer` | Rust | Computes score and tier |
| `growth-dashboard` | Next.js or existing ops app | Review and campaign UI |

## Source of truth

| Data | Canonical table |
|---|---|
| Raw source payload | `raw_snapshots` |
| Current normalized profile | `creator_profiles` |
| Creator posts | `creator_posts` |
| Contacts | `creator_contacts` |
| Lead score | `lead_scores` |
| Human decision | `lead_reviews` |
| Outreach state | `campaign_targets` |
| DNC / opt-out | `do_not_contact` |
| System audit | `audit_events` |

## Design principles

1. Raw snapshots are immutable.
2. Normalized rows are derived.
3. Contact data requires source and consent basis.
4. Every export must pass DNC and review checks.
5. No worker bypasses compliance.
6. Scoring must be explainable.
7. Jobs must be idempotent.
8. Manual review remains required before outreach.

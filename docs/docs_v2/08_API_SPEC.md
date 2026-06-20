# API Spec

## Base URL

```text
/api/growth/v1
```

## Health

```http
GET /health
GET /readyz
```

## Leads

```http
GET /leads?tier=A&status=unreviewed&platform=tiktok&limit=50
GET /leads/:id
GET /leads/:id/posts
GET /leads/:id/audit
```

## Reviews

```http
POST /leads/:id/review
```

Body:

```json
{
  "status": "relevant",
  "notes": "Good football + crypto creator",
  "reviewer": "asyam"
}
```

## DNC

```http
POST /leads/:id/do-not-contact
```

Body:

```json
{
  "reason": "Opted out / irrelevant / manual block",
  "source": "manual_review"
}
```

## Imports

```http
POST /imports/csv
GET /imports/:id
```

## Jobs

```http
POST /jobs
GET /jobs
GET /jobs/:id
POST /jobs/:id/retry
POST /jobs/:id/cancel
```

## Scores

```http
POST /leads/:id/score
POST /scores/recompute
GET /segments
POST /segments
```

## Campaigns

```http
GET /campaigns
POST /campaigns
GET /campaigns/:id
POST /campaigns/:id/targets
POST /campaigns/:id/export-approved
```

## Compliance-gated export

```http
POST /campaigns/:id/export-approved
```

Must check:

- creator has approved review;
- creator is not DNC;
- contact exists only if public/consent-safe;
- campaign status is approved;
- export audit event is written.

## API response shape

```json
{
  "data": {},
  "meta": {
    "request_id": "...",
    "generated_at": "..."
  }
}
```

## Error response shape

```json
{
  "error": {
    "code": "COMPLIANCE_BLOCKED",
    "message": "Creator is marked do-not-contact",
    "details": {}
  }
}
```

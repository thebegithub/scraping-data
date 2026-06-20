# Normalization and Dedupe

## Normalization pipeline

```text
raw_snapshot
  -> source-specific parser
  -> canonical creator/profile/post structs
  -> validation
  -> upsert normalized tables
```

## Current CSV mapping

| Current field | V2 target |
|---|---|
| `Username` | `creator_profiles.username` |
| `Bio` | `creator_profiles.bio` |
| `Platform_Source` | `creator_profiles.platform` |
| `Profile_URL` | `creator_profiles.profile_url` |
| `Post_URL` | `creator_posts.post_url` |
| `Source_Topic` | `creator_profiles.source_topic` |
| `Relevance_Status` | `lead_reviews.status` |
| `Email` | `creator_contacts` if public/consent-safe |
| `Phone_WhatsApp` | `creator_contacts` if public/consent-safe |

## Normalized username

```text
lowercase
trim
remove @ prefix
strip tracking params from profile_url
```

## Contact handling

Contact values must be encrypted and hashed.

Store:

```text
contact_value_encrypted
contact_value_hash
discovered_from_url
consent_basis
confidence
```

Do not store unverified contact details without a source URL.

## Dedupe order

1. Exact contact hash.
2. Exact platform + username.
3. Exact profile URL.
4. High-confidence alias match.
5. Manual merge.

## Merge policy

Never delete records during MVP.

Use:

```text
primary_creator_id
merged_creator_id
merge_reason
merged_by
merged_at
```

Optional future table:

```sql
creator_merges (
  id UUID PRIMARY KEY,
  primary_creator_id UUID NOT NULL,
  merged_creator_id UUID NOT NULL,
  merge_reason TEXT NOT NULL,
  merged_by TEXT NOT NULL,
  merged_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

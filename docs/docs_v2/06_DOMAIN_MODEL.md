# Domain Model

## Concepts

### Source

A place where public or consent-safe data originates.

Examples:

- `current_csv`
- `tiktok_public_profile`
- `instagram_public_profile`
- `youtube_public_channel`
- `x_public_profile`
- `retropick_waitlist`
- `creator_referral_form`

### Raw snapshot

Immutable raw payload collected from a source.

### Creator profile

Normalized current representation of a creator or media account.

### Creator post

Normalized content item connected to a creator.

### Creator contact

A contact method only when public/consent-safe.

### Lead score

Explainable score that ranks Retropick fit.

### Lead review

Human decision over a creator.

### Campaign target

A creator selected for a campaign after review.

### DNC

Do-not-contact record.

## Entity relationship

```mermaid
erDiagram
  sources ||--o{ discovery_jobs : creates
  discovery_jobs ||--o{ raw_snapshots : produces
  raw_snapshots ||--o{ creator_profiles : normalizes_to
  creator_profiles ||--o{ creator_posts : has
  creator_profiles ||--o{ creator_contacts : has
  creator_profiles ||--o{ lead_scores : scored_by
  creator_profiles ||--o{ lead_reviews : reviewed_by
  campaigns ||--o{ campaign_targets : includes
  creator_profiles ||--o{ campaign_targets : targeted_as
  creator_profiles ||--o{ do_not_contact : may_have
  creator_profiles ||--o{ audit_events : audited_by
```

## Lead review statuses

```text
unreviewed
relevant
maybe
irrelevant
do_not_contact
approved_for_campaign
exported
converted
```

## Campaign target statuses

```text
candidate
approved
exported
contacted
replied
onboarded
referral_created
converted_waitlist
converted_deposit
converted_volume
opted_out
rejected
```

## Compliance statuses

```text
public_metadata_only
public_contact_found
consent_form_submitted
manual_contact_added
do_not_contact
needs_review
blocked
```

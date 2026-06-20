# Internal Events

Growth Intel can emit internal events for integration.

## Events

```text
raw_snapshot.created
creator_profile.upserted
creator_post.upserted
lead_score.updated
lead_review.created
creator.marked_dnc
campaign.created
campaign_target.approved
campaign_target.exported
referral_code.assigned
waitlist_signup.attributed
```

## Event envelope

```json
{
  "event_id": "uuid",
  "event_type": "lead_score.updated",
  "entity_type": "creator_profile",
  "entity_id": "uuid",
  "payload": {},
  "created_at": "2026-06-15T00:00:00Z"
}
```

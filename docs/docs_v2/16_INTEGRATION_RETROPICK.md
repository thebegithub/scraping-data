# Retropick Integration

## Integration goals

Growth Intel V2 should connect creator discovery to Retropick’s growth loops:

- waitlist attribution;
- referral partner onboarding;
- creator campaign tracking;
- future revenue-share attribution.

## Existing Retropick pattern to copy

Retropick Core uses:

```text
workers/indexer
Postgres projections
API
frontend/dashboard
audit trail
```

Growth Intel should use the same thinking:

```text
public source snapshots
Postgres normalized projections
growth API
growth dashboard
audit trail
```

## Integration points

### Landing waitlist

Add optional attribution fields:

```text
source_creator_id
source_campaign_id
referral_code
utm_source
utm_campaign
utm_content
```

### Referral program

When creator is approved:

```text
creator -> campaign_target -> referral_code
```

### Core API

Do not couple tightly to the trading backend in MVP.

Use integration events or explicit API calls later:

```text
creator_approved
referral_created
waitlist_signup_attributed
deposit_attributed
volume_attributed
```

### Ops dashboard

Option A:

- separate `growth-dashboard`.

Option B:

- add `/growth` section to existing ops dashboard.

Recommended MVP: separate dashboard. Integrate later.

## Attribution model

```mermaid
flowchart LR
  Creator[Creator] --> Campaign[Campaign Target]
  Campaign --> Referral[Referral Code]
  Campaign --> Link[UTM Link]
  Link --> Waitlist[Waitlist Signup]
  Referral --> User[User]
  User --> Deposit[Deposit]
  Deposit --> Volume[Trading Volume]
  Volume --> Fees[Protocol Fees]
```

## Future revenue-share data

```text
creator_id
referral_code
referred_user_wallet
first_signup_at
first_deposit_at
volume_30d
fees_generated_30d
rev_share_due
payout_status
```

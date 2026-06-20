# Executive Brief

## Product goal

Retropick Growth Intelligence V2 is the internal system for discovering, scoring, reviewing, and converting relevant creators into Retropick waitlist users, launch partners, and referral affiliates.

The current TikTok Pilot proves that public creator discovery can produce useful leads, but it is still a local CSV workflow. V2 makes it production-grade.

## V2 positioning

V2 is not a “mass scraper” and not a “mass DM bot.”

V2 is a **creator intelligence system**:

```text
discover public creators
  -> normalize their public metadata
  -> score their Retropick fit
  -> human-review the best leads
  -> invite selected creators through compliant channels
  -> attribute waitlist/referral/volume results
```

## Why this matters for Retropick

Retropick needs a repeatable growth system before the FIFA World Cup 2026 launch. Creator-led distribution is especially valuable because prediction markets need trust, education, and social proof.

## Strategic outcomes

V2 should support:

- World Cup 2026 creator partner discovery;
- crypto/Web3 trader creator discovery;
- sports analysis and football content creator discovery;
- prediction market / forecasting community discovery;
- referral partner onboarding;
- campaign attribution from creator source to waitlist signup;
- later attribution from creator source to trading volume and fees.

## What success looks like

MVP success:

- Existing CSV outputs imported into Postgres.
- 500–2,000 pilot creators normalized.
- Lead scoring produces reviewable A/B/C tiers.
- Human reviewers can approve/reject/DNC creators.
- Approved leads can be exported or pushed into a CRM/referral pipeline.
- Every contact has a source URL and compliance status.

Production success:

- Multiple source adapters run through a queue.
- Review and scoring workflow is auditable.
- Growth dashboard shows source quality and conversion.
- Attribution connects creator source to waitlist, referral, deposit, and volume.

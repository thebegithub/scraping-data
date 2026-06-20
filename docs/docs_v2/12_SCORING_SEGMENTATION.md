# Lead Scoring and Segmentation

## Score objective

Rank creators by Retropick fit and outreach priority.

## Final score

```text
final_score =
  0.30 * niche_relevance
+ 0.20 * audience_fit
+ 0.15 * engagement_quality
+ 0.15 * creator_credibility
+ 0.10 * contact_availability
+ 0.10 * retropick_campaign_fit
```

## Tier mapping

```text
A: 80-100 direct partner / referral priority
B: 60-79 waitlist + nurture campaign
C: 40-59 low-priority nurture
D: 0-39 ignore
DNC: do not contact
```

## Feature groups

### Niche relevance

Signals:

- crypto
- bitcoin
- eth
- web3
- trading
- investing
- prediction market
- forecasting
- football
- world cup
- sports analysis

### Audience fit

Signals:

- audience likely traders;
- audience likely football fans;
- audience likely crypto-native users;
- language supported by campaign;
- region relevant to campaign.

### Engagement quality

Signals:

- views/follower ratio;
- comments/views ratio;
- recent posting frequency;
- non-spam post variety;
- consistent content niche.

### Creator credibility

Signals:

- verified profile;
- stable handle;
- repeated niche content;
- external website/media kit;
- non-scam keywords.

### Contact availability

Signals:

- public business email;
- official website form;
- public media kit;
- referral form submission.

### Retropick campaign fit

Signals:

- World Cup relevance;
- prediction/forecasting relevance;
- crypto trading relevance;
- community influence.

## Score reason JSON

```json
{
  "matched_keywords": ["bitcoin", "football", "prediction"],
  "matched_hashtags": ["#crypto", "#worldcup"],
  "negative_signals": ["giveaway spam"],
  "explanation": "Creator has crypto trading and football content with public business contact."
}
```

## Negative signals

Subtract score for:

- scam/spam/giveaway-only content;
- fake engagement pattern;
- unrelated niche;
- no recent activity;
- high-risk promotion content;
- no public/consent-safe contact;
- DNC or opt-out.

## MVP scoring implementation

Start deterministic. Do not use an LLM initially.

Use:

- keyword lists;
- hashtag rules;
- simple engagement ratios;
- manual review feedback.

Add ML/LLM later only for explanation or classification assistance.

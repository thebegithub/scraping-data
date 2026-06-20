# Growth Dashboard Spec

## Goal

Give Retropick operators a safe way to review, approve, and track creators.

## Pages

### 1. Overview

Cards:

- total creators;
- new creators today;
- A-tier count;
- pending review count;
- approved campaign targets;
- DNC count.

Charts:

- creators by source;
- tier distribution;
- review outcomes;
- campaign conversion funnel.

### 2. Lead Review Queue

Filters:

- platform;
- tier;
- source topic;
- language;
- status;
- contact availability;
- campaign fit.

Actions:

- mark relevant;
- mark maybe;
- mark irrelevant;
- mark do-not-contact;
- approve for campaign;
- add note.

### 3. Creator Detail

Sections:

- profile summary;
- score breakdown;
- recent posts;
- matched keywords/hashtags;
- public contact source;
- review history;
- campaign history;
- audit events.

### 4. Campaign Builder

Actions:

- create campaign;
- select segment;
- add approved targets;
- export approved;
- assign referral code;
- track status.

### 5. Compliance Center

Views:

- do-not-contact records;
- contact sources;
- export audit logs;
- retention status.

## UX rule

The dashboard must make compliance state visible before campaign export.

## MVP navigation

```text
/dashboard
/dashboard/leads
/dashboard/leads/:id
/dashboard/campaigns
/dashboard/campaigns/:id
/dashboard/compliance
/dashboard/metrics
```

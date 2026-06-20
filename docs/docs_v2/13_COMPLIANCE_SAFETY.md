# Compliance and Safety

## Principle

Growth Intelligence V2 must protect Retropick’s brand, legal posture, and deliverability.

## Allowed data

Allowed:

- public profile metadata;
- public post metadata;
- public business contact clearly published by creator/brand;
- submitted waitlist/referral form data;
- manual notes from internal review.

Not allowed:

- private profile data;
- hidden contact extraction;
- leaked datasets;
- scraped private member lists;
- access-control bypass;
- captcha solving;
- automated unsolicited mass DMs;
- fake account fleets.

## Contact requirements

Every contact row must include:

```text
creator_id
contact_type
contact_value_hash
contact_value_encrypted
discovered_from_url
consent_basis
confidence
created_at
```

Allowed consent basis examples:

```text
public_business_contact
creator_submitted_form
existing_business_relationship
manual_verified_public_source
```

## DNC rules

Before any export:

```text
lead_review.status must be approved_for_campaign
creator must not be in do_not_contact
contact must not be do_not_contact
campaign_target.status must be approved
audit event must be written
```

## Retention

Suggested MVP retention:

| Data | Retention |
|---|---|
| Raw snapshots | 90 days |
| Normalized public metadata | 12 months |
| Contact data | until opt-out or 12 months |
| DNC records | indefinite or legal policy |
| Audit events | indefinite |

## Export policy

Exports should include only:

- approved creators;
- minimal required fields;
- source URL;
- campaign ID;
- compliance status.

Never export raw unreviewed data for outreach.

## Safety checklist

- Is the data public or submitted?
- Is source URL recorded?
- Is contact basis recorded?
- Is DNC checked?
- Has a human approved?
- Is there an opt-out path?
- Is there an audit event?

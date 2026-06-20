CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE sources (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT NOT NULL UNIQUE,
  source_type TEXT NOT NULL,
  base_url TEXT,
  is_enabled BOOLEAN NOT NULL DEFAULT TRUE,
  compliance_notes TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE discovery_jobs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  source_id UUID REFERENCES sources(id),
  job_type TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'queued',
  priority INT NOT NULL DEFAULT 100,
  payload JSONB NOT NULL,
  attempts INT NOT NULL DEFAULT 0,
  max_attempts INT NOT NULL DEFAULT 3,
  scheduled_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  started_at TIMESTAMPTZ,
  finished_at TIMESTAMPTZ,
  last_error TEXT,
  idempotency_key TEXT UNIQUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE raw_snapshots (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  source_id UUID REFERENCES sources(id),
  job_id UUID REFERENCES discovery_jobs(id),
  snapshot_type TEXT NOT NULL,
  source_url TEXT,
  source_file TEXT,
  external_id TEXT,
  raw_payload JSONB NOT NULL,
  payload_hash TEXT NOT NULL,
  discovered_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  compliance_status TEXT NOT NULL DEFAULT 'public_metadata_only',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK (source_url IS NOT NULL OR source_file IS NOT NULL),
  UNIQUE (source_id, payload_hash)
);

CREATE TABLE creator_profiles (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  platform TEXT NOT NULL,
  platform_user_id TEXT,
  username TEXT NOT NULL,
  display_name TEXT,
  bio TEXT,
  profile_url TEXT NOT NULL,
  avatar_url TEXT,
  follower_count BIGINT,
  following_count BIGINT,
  post_count BIGINT,
  country_hint TEXT,
  language_hint TEXT,
  source_topic TEXT,
  compliance_status TEXT NOT NULL DEFAULT 'public_metadata_only',
  first_seen_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  last_seen_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  raw_snapshot_id UUID NOT NULL REFERENCES raw_snapshots(id),
  UNIQUE (platform, username)
);

CREATE TABLE creator_posts (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  creator_id UUID NOT NULL REFERENCES creator_profiles(id) ON DELETE CASCADE,
  platform TEXT NOT NULL,
  platform_post_id TEXT,
  post_url TEXT NOT NULL,
  caption TEXT,
  hashtags TEXT[] NOT NULL DEFAULT '{}',
  published_at TIMESTAMPTZ,
  likes BIGINT,
  comments BIGINT,
  shares BIGINT,
  views BIGINT,
  format TEXT,
  language TEXT,
  compliance_status TEXT NOT NULL DEFAULT 'public_metadata_only',
  raw_snapshot_id UUID NOT NULL REFERENCES raw_snapshots(id),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (platform, post_url)
);

CREATE TABLE creator_contacts (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  creator_id UUID NOT NULL REFERENCES creator_profiles(id) ON DELETE CASCADE,
  contact_type TEXT NOT NULL,
  contact_value_encrypted BYTEA NOT NULL,
  contact_value_hash TEXT NOT NULL,
  discovered_from_url TEXT,
  discovered_from_file TEXT,
  discovered_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  consent_basis TEXT NOT NULL,
  confidence NUMERIC(5,2) NOT NULL DEFAULT 0,
  compliance_status TEXT NOT NULL DEFAULT 'public_contact_found',
  verified_at TIMESTAMPTZ,
  do_not_contact BOOLEAN NOT NULL DEFAULT FALSE,
  raw_snapshot_id UUID NOT NULL REFERENCES raw_snapshots(id),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK (discovered_from_url IS NOT NULL OR discovered_from_file IS NOT NULL),
  UNIQUE (creator_id, contact_type, contact_value_hash)
);

CREATE TABLE lead_scores (
  creator_id UUID PRIMARY KEY REFERENCES creator_profiles(id) ON DELETE CASCADE,
  relevance_score NUMERIC(5,2) NOT NULL DEFAULT 0,
  audience_score NUMERIC(5,2) NOT NULL DEFAULT 0,
  crypto_score NUMERIC(5,2) NOT NULL DEFAULT 0,
  prediction_market_score NUMERIC(5,2) NOT NULL DEFAULT 0,
  creator_quality_score NUMERIC(5,2) NOT NULL DEFAULT 0,
  contact_score NUMERIC(5,2) NOT NULL DEFAULT 0,
  retropick_fit_score NUMERIC(5,2) NOT NULL DEFAULT 0,
  final_score NUMERIC(5,2) NOT NULL DEFAULT 0,
  tier TEXT NOT NULL DEFAULT 'D',
  score_reason_json JSONB NOT NULL DEFAULT '{}',
  scored_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE lead_reviews (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  creator_id UUID NOT NULL REFERENCES creator_profiles(id) ON DELETE CASCADE,
  reviewer TEXT NOT NULL,
  status TEXT NOT NULL,
  notes TEXT,
  reviewed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE campaigns (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT NOT NULL,
  slug TEXT NOT NULL UNIQUE,
  description TEXT,
  campaign_type TEXT NOT NULL,
  starts_at TIMESTAMPTZ,
  ends_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE campaign_targets (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  campaign_id UUID NOT NULL REFERENCES campaigns(id) ON DELETE CASCADE,
  creator_id UUID NOT NULL REFERENCES creator_profiles(id) ON DELETE CASCADE,
  status TEXT NOT NULL DEFAULT 'candidate',
  assigned_channel TEXT,
  referral_code TEXT,
  first_contacted_at TIMESTAMPTZ,
  last_contacted_at TIMESTAMPTZ,
  opt_out_at TIMESTAMPTZ,
  metadata JSONB NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (campaign_id, creator_id)
);

CREATE TABLE do_not_contact (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  creator_id UUID REFERENCES creator_profiles(id) ON DELETE CASCADE,
  contact_value_hash TEXT,
  reason TEXT NOT NULL,
  source TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE audit_events (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  actor TEXT NOT NULL,
  action TEXT NOT NULL,
  entity_type TEXT NOT NULL,
  entity_id UUID,
  metadata JSONB NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE OR REPLACE FUNCTION prevent_raw_snapshot_mutation()
RETURNS trigger AS $$
BEGIN
  RAISE EXCEPTION 'raw_snapshots are immutable';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER raw_snapshots_no_update
BEFORE UPDATE ON raw_snapshots
FOR EACH ROW EXECUTE FUNCTION prevent_raw_snapshot_mutation();

CREATE TRIGGER raw_snapshots_no_delete
BEFORE DELETE ON raw_snapshots
FOR EACH ROW EXECUTE FUNCTION prevent_raw_snapshot_mutation();

CREATE INDEX idx_raw_snapshots_discovered ON raw_snapshots(discovered_at DESC);
CREATE INDEX idx_raw_snapshots_compliance ON raw_snapshots(compliance_status);
CREATE INDEX idx_creator_profiles_platform_username ON creator_profiles(platform, username);
CREATE INDEX idx_creator_profiles_profile_url ON creator_profiles(profile_url);
CREATE INDEX idx_creator_profiles_last_seen ON creator_profiles(last_seen_at DESC);
CREATE INDEX idx_creator_profiles_compliance ON creator_profiles(compliance_status);
CREATE INDEX idx_creator_posts_creator ON creator_posts(creator_id);
CREATE INDEX idx_creator_posts_published ON creator_posts(published_at DESC);
CREATE INDEX idx_creator_contacts_hash ON creator_contacts(contact_value_hash);
CREATE INDEX idx_lead_scores_final ON lead_scores(final_score DESC);
CREATE INDEX idx_lead_scores_tier ON lead_scores(tier);
CREATE INDEX idx_jobs_status_scheduled ON discovery_jobs(status, scheduled_at);
CREATE INDEX idx_campaign_targets_status ON campaign_targets(campaign_id, status);
CREATE INDEX idx_do_not_contact_creator ON do_not_contact(creator_id);
CREATE INDEX idx_audit_events_entity ON audit_events(entity_type, entity_id, created_at DESC);

INSERT INTO sources (name, source_type, base_url, compliance_notes)
VALUES (
  'current_csv',
  'current_csv',
  NULL,
  'Legacy RetroPick pilot CSV imports. Public or consent-safe data only.'
)
ON CONFLICT (name) DO NOTHING;

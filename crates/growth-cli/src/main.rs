use std::path::PathBuf;

use chrono::Utc;
use growth_common::config::AppConfig;
use growth_common::models::{CsvLeadRow, NormalizedLead};
use growth_normalizer::{contact_hash, normalize_csv_row, payload_hash, snapshot_payload};
use sqlx::{PgPool, Row};

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    let mut args = std::env::args().skip(1);
    let command = args.next().unwrap_or_else(|| "help".to_string());

    match command.as_str() {
        "help" | "--help" | "-h" => {
            println!("RetroPick Growth Intelligence CLI");
            println!();
            println!("Available commands:");
            println!("  help                    Show this message");
            println!("  migrate                 Apply SQL migrations from ./migrations");
            println!("  import-csv --path PATH  Import current pilot CSV into V2 tables");
            println!("  score-all               Recompute deterministic scores for all creators");
            println!();
            println!(
                "Safety: CSV import only accepts public/consent-safe data with source evidence."
            );
        }
        "migrate" => {
            let pool = connect().await?;
            migrate(&pool).await?;
        }
        "import-csv" => {
            let path = expect_path_arg(args.collect())?;
            let pool = connect().await?;
            import_csv(&pool, path).await?;
        }
        "score-all" => {
            let pool = connect().await?;
            score_all(&pool).await?;
        }
        unknown => {
            anyhow::bail!("unknown command `{unknown}`. Run `growth-cli help`.");
        }
    }

    Ok(())
}

async fn connect() -> anyhow::Result<PgPool> {
    let config = AppConfig::from_env();
    growth_common::db::connect(&config.database_url).await
}

fn expect_path_arg(args: Vec<String>) -> anyhow::Result<PathBuf> {
    let mut iter = args.into_iter();
    while let Some(arg) = iter.next() {
        if arg == "--path" {
            if let Some(path) = iter.next() {
                return Ok(PathBuf::from(path));
            }
        }
    }

    anyhow::bail!("missing required --path PATH")
}

async fn migrate(pool: &PgPool) -> anyhow::Result<()> {
    let root = std::env::current_dir()?;
    let migrations = root.join("migrations");
    let mut files = std::fs::read_dir(&migrations)?
        .filter_map(Result::ok)
        .map(|entry| entry.path())
        .filter(|path| path.extension().and_then(|value| value.to_str()) == Some("sql"))
        .collect::<Vec<_>>();
    files.sort();

    for path in files {
        let sql = std::fs::read_to_string(&path)?;
        sqlx::raw_sql(&sql).execute(pool).await?;
        println!("applied {}", path.display());
    }

    Ok(())
}

async fn import_csv(pool: &PgPool, path: PathBuf) -> anyhow::Result<()> {
    let source_file = path.to_string_lossy().to_string();
    let mut reader = csv::Reader::from_path(&path)?;
    let mut imported = 0usize;
    let mut skipped = 0usize;

    for record in reader.deserialize::<CsvLeadRow>() {
        let row = record?;
        let lead = normalize_csv_row(row, source_file.clone(), Utc::now())?;
        import_lead(pool, &lead).await?;
        imported += 1;
    }

    if imported == 0 {
        skipped += 1;
    }

    println!("imported {imported} row(s) from {}", path.display());
    if skipped > 0 {
        println!("skipped {skipped} empty file(s)");
    }

    Ok(())
}

async fn import_lead(pool: &PgPool, lead: &NormalizedLead) -> anyhow::Result<()> {
    let source_id: uuid::Uuid =
        sqlx::query_scalar("SELECT id FROM sources WHERE name = 'current_csv'")
            .fetch_one(pool)
            .await?;
    let payload = snapshot_payload(lead);
    let hash = payload_hash(&payload);

    let raw_snapshot_id =
        insert_or_get_raw_snapshot(pool, source_id, lead, &payload, &hash).await?;

    let creator_id: uuid::Uuid = sqlx::query_scalar(
        r#"
        INSERT INTO creator_profiles (
          platform, username, bio, profile_url, source_topic,
          compliance_status, raw_snapshot_id, last_seen_at
        )
        VALUES ($1, $2, $3, $4, $5, $6, $7, now())
        ON CONFLICT (platform, username) DO UPDATE
        SET bio = COALESCE(EXCLUDED.bio, creator_profiles.bio),
            profile_url = EXCLUDED.profile_url,
            source_topic = COALESCE(EXCLUDED.source_topic, creator_profiles.source_topic),
            compliance_status = EXCLUDED.compliance_status,
            raw_snapshot_id = EXCLUDED.raw_snapshot_id,
            last_seen_at = now()
        RETURNING id
        "#,
    )
    .bind(&lead.platform)
    .bind(&lead.username)
    .bind(&lead.bio)
    .bind(&lead.profile_url)
    .bind(&lead.source_topic)
    .bind(&lead.compliance_status)
    .bind(raw_snapshot_id)
    .fetch_one(pool)
    .await?;

    if let Some(post_url) = &lead.post_url {
        sqlx::query(
            r#"
            INSERT INTO creator_posts (
              creator_id, platform, post_url, caption, raw_snapshot_id, compliance_status
            )
            VALUES ($1, $2, $3, $4, $5, $6)
            ON CONFLICT (platform, post_url) DO UPDATE
            SET caption = COALESCE(EXCLUDED.caption, creator_posts.caption),
                raw_snapshot_id = EXCLUDED.raw_snapshot_id,
                compliance_status = EXCLUDED.compliance_status
            "#,
        )
        .bind(creator_id)
        .bind(&lead.platform)
        .bind(post_url)
        .bind(&lead.bio)
        .bind(raw_snapshot_id)
        .bind(&lead.compliance_status)
        .execute(pool)
        .await?;
    }

    if let Some(email) = &lead.email {
        insert_contact(pool, creator_id, "email", email, lead, raw_snapshot_id).await?;
    }

    if let Some(phone) = &lead.phone_whatsapp {
        insert_contact(
            pool,
            creator_id,
            "phone_whatsapp",
            phone,
            lead,
            raw_snapshot_id,
        )
        .await?;
    }

    sqlx::query(
        r#"
        INSERT INTO lead_reviews (creator_id, reviewer, status, notes)
        VALUES ($1, 'csv_import', $2, 'Imported from current CSV pipeline')
        "#,
    )
    .bind(creator_id)
    .bind(&lead.relevance_status)
    .execute(pool)
    .await?;

    score_creator(pool, creator_id, lead).await?;

    sqlx::query(
        r#"
        INSERT INTO audit_events (actor, action, entity_type, entity_id, metadata)
        VALUES ('growth-cli', 'csv_row.imported', 'creator_profile', $1, $2)
        "#,
    )
    .bind(creator_id)
    .bind(serde_json::json!({
        "source_file": lead.source_file,
        "raw_snapshot_id": raw_snapshot_id,
        "compliance_status": lead.compliance_status
    }))
    .execute(pool)
    .await?;

    Ok(())
}

async fn insert_or_get_raw_snapshot(
    pool: &PgPool,
    source_id: uuid::Uuid,
    lead: &NormalizedLead,
    payload: &serde_json::Value,
    hash: &str,
) -> anyhow::Result<uuid::Uuid> {
    let inserted: Option<uuid::Uuid> = sqlx::query_scalar(
        r#"
        INSERT INTO raw_snapshots (
          source_id, snapshot_type, source_url, source_file, external_id,
          raw_payload, payload_hash, discovered_at, compliance_status
        )
        VALUES ($1, 'csv_row', $2, $3, $4, $5, $6, $7, $8)
        ON CONFLICT (source_id, payload_hash) DO NOTHING
        RETURNING id
        "#,
    )
    .bind(source_id)
    .bind(&lead.profile_url)
    .bind(&lead.source_file)
    .bind(&lead.username)
    .bind(payload)
    .bind(hash)
    .bind(lead.discovered_at)
    .bind(&lead.compliance_status)
    .fetch_optional(pool)
    .await?;

    if let Some(id) = inserted {
        return Ok(id);
    }

    Ok(sqlx::query_scalar(
        "SELECT id FROM raw_snapshots WHERE source_id = $1 AND payload_hash = $2",
    )
    .bind(source_id)
    .bind(hash)
    .fetch_one(pool)
    .await?)
}

async fn insert_contact(
    pool: &PgPool,
    creator_id: uuid::Uuid,
    contact_type: &str,
    contact_value: &str,
    lead: &NormalizedLead,
    raw_snapshot_id: uuid::Uuid,
) -> anyhow::Result<()> {
    let hash = contact_hash(contact_value);
    let redacted_value = format!("redacted:{hash}").into_bytes();

    sqlx::query(
        r#"
        INSERT INTO creator_contacts (
          creator_id, contact_type, contact_value_encrypted, contact_value_hash,
          discovered_from_url, discovered_from_file, discovered_at, consent_basis,
          confidence, compliance_status, raw_snapshot_id
        )
        VALUES ($1, $2, $3, $4, $5, $6, $7, 'public_business_contact', 0.80, 'public_contact_found', $8)
        ON CONFLICT (creator_id, contact_type, contact_value_hash) DO NOTHING
        "#,
    )
    .bind(creator_id)
    .bind(contact_type)
    .bind(redacted_value)
    .bind(hash)
    .bind(&lead.profile_url)
    .bind(&lead.source_file)
    .bind(lead.discovered_at)
    .bind(raw_snapshot_id)
    .execute(pool)
    .await?;

    Ok(())
}

async fn score_all(pool: &PgPool) -> anyhow::Result<()> {
    let rows = sqlx::query(
        r#"
        SELECT id, username, platform, profile_url, bio, source_topic, compliance_status
        FROM creator_profiles
        "#,
    )
    .fetch_all(pool)
    .await?;

    let row_count = rows.len();
    for row in rows {
        let creator_id: uuid::Uuid = row.try_get("id")?;
        let lead = NormalizedLead {
            username: row.try_get("username")?,
            platform: row.try_get("platform")?,
            email: None,
            phone_whatsapp: None,
            bio: row.try_get("bio")?,
            profile_url: row.try_get("profile_url")?,
            post_url: None,
            source_topic: row.try_get("source_topic")?,
            relevance_status: "unreviewed".into(),
            source_file: "database".into(),
            discovered_at: Utc::now(),
            compliance_status: row.try_get("compliance_status")?,
        };
        score_creator(pool, creator_id, &lead).await?;
    }

    println!("scored {row_count} creator(s)");
    Ok(())
}

async fn score_creator(
    pool: &PgPool,
    creator_id: uuid::Uuid,
    lead: &NormalizedLead,
) -> anyhow::Result<()> {
    let score = growth_scorer::score_lead(lead);
    sqlx::query(
        r#"
        INSERT INTO lead_scores (
          creator_id, relevance_score, audience_score, crypto_score,
          prediction_market_score, creator_quality_score, contact_score,
          retropick_fit_score, final_score, tier, score_reason_json, scored_at
        )
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, now())
        ON CONFLICT (creator_id) DO UPDATE
        SET relevance_score = EXCLUDED.relevance_score,
            audience_score = EXCLUDED.audience_score,
            crypto_score = EXCLUDED.crypto_score,
            prediction_market_score = EXCLUDED.prediction_market_score,
            creator_quality_score = EXCLUDED.creator_quality_score,
            contact_score = EXCLUDED.contact_score,
            retropick_fit_score = EXCLUDED.retropick_fit_score,
            final_score = EXCLUDED.final_score,
            tier = EXCLUDED.tier,
            score_reason_json = EXCLUDED.score_reason_json,
            scored_at = now()
        "#,
    )
    .bind(creator_id)
    .bind(score.relevance_score)
    .bind(score.audience_score)
    .bind(score.crypto_score)
    .bind(score.prediction_market_score)
    .bind(score.creator_quality_score)
    .bind(score.contact_score)
    .bind(score.retropick_fit_score)
    .bind(score.final_score)
    .bind(&score.tier)
    .bind(score.score_reason_json)
    .execute(pool)
    .await?;

    Ok(())
}

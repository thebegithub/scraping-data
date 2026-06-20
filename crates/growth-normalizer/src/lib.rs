use chrono::{DateTime, Utc};
use growth_common::models::{CsvLeadRow, NormalizedLead};
use regex::Regex;
use serde_json::{json, Value};
use sha2::{Digest, Sha256};

pub fn normalize_csv_row(
    row: CsvLeadRow,
    source_file: impl Into<String>,
    discovered_at: DateTime<Utc>,
) -> anyhow::Result<NormalizedLead> {
    let source_file = source_file.into();
    let username = normalize_username(&row.username);
    let platform = normalize_platform(&row.platform_source);
    let profile_url = normalize_url(&row.profile_url);
    let post_url = normalize_optional_url(&row.post_url);
    let email = normalize_email(&row.email);
    let phone_whatsapp = normalize_phone(&row.phone_whatsapp);

    if username.is_empty() && profile_url.is_empty() {
        anyhow::bail!("row must include Username or Profile_URL");
    }

    if profile_url.is_empty() {
        anyhow::bail!("row must include Profile_URL for source evidence");
    }

    Ok(NormalizedLead {
        username,
        platform,
        email,
        phone_whatsapp,
        bio: optional_trim(row.bio),
        profile_url,
        post_url,
        source_topic: optional_trim(row.source_topic),
        relevance_status: normalize_review_status(&row.relevance_status),
        source_file,
        discovered_at,
        compliance_status: if row.email.trim().is_empty() && row.phone_whatsapp.trim().is_empty() {
            "public_metadata_only".to_string()
        } else {
            "public_contact_found".to_string()
        },
    })
}

pub fn snapshot_payload(lead: &NormalizedLead) -> Value {
    json!({
        "schema": "retropick_growth_csv_v1",
        "username": lead.username,
        "platform": lead.platform,
        "email_present": lead.email.is_some(),
        "phone_present": lead.phone_whatsapp.is_some(),
        "bio": lead.bio,
        "profile_url": lead.profile_url,
        "post_url": lead.post_url,
        "source_topic": lead.source_topic,
        "relevance_status": lead.relevance_status,
        "source_file": lead.source_file,
        "discovered_at": lead.discovered_at,
        "compliance_status": lead.compliance_status
    })
}

pub fn payload_hash(payload: &Value) -> String {
    let canonical = serde_json::to_vec(payload).expect("json payload should serialize");
    let digest = Sha256::digest(canonical);
    hex::encode(digest)
}

pub fn contact_hash(value: &str) -> String {
    let normalized = value.trim().to_lowercase();
    let digest = Sha256::digest(normalized.as_bytes());
    hex::encode(digest)
}

pub fn normalize_username(value: &str) -> String {
    value.trim().trim_start_matches('@').to_lowercase()
}

pub fn normalize_platform(value: &str) -> String {
    let value = value.trim().to_lowercase();
    if value.is_empty() {
        "tiktok".to_string()
    } else {
        value
    }
}

pub fn normalize_url(value: &str) -> String {
    let value = value.trim();
    if value.is_empty() {
        return String::new();
    }

    let base = value.split('#').next().unwrap_or(value);
    let base = base.split('?').next().unwrap_or(base);
    base.trim_end_matches('/').to_string()
}

fn normalize_optional_url(value: &str) -> Option<String> {
    let value = normalize_url(value);
    (!value.is_empty()).then_some(value)
}

fn normalize_email(value: &str) -> Option<String> {
    let email = value.trim().to_lowercase();
    if email.is_empty() {
        return None;
    }

    let email_re = Regex::new(r"(?i)^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$").unwrap();
    email_re.is_match(&email).then_some(email)
}

fn normalize_phone(value: &str) -> Option<String> {
    let digits: String = value.chars().filter(|c| c.is_ascii_digit()).collect();
    if digits.is_empty() {
        return None;
    }

    if digits.starts_with("62") {
        Some(format!("+{digits}"))
    } else if let Some(stripped) = digits.strip_prefix('0') {
        Some(format!("+62{stripped}"))
    } else if value.trim().starts_with('+') {
        Some(format!("+{digits}"))
    } else {
        Some(digits)
    }
}

fn normalize_review_status(value: &str) -> String {
    let value = value.trim().to_lowercase();
    if value.is_empty() {
        "unreviewed".to_string()
    } else {
        value
    }
}

fn optional_trim(value: String) -> Option<String> {
    let value = value.trim().to_string();
    (!value.is_empty()).then_some(value)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn normalizes_identity_and_urls() {
        assert_eq!(normalize_username("@CryptoCreator "), "cryptocreator");
        assert_eq!(
            normalize_url("https://www.tiktok.com/@abc?lang=en#bio/"),
            "https://www.tiktok.com/@abc"
        );
    }

    #[test]
    fn hashes_are_stable() {
        assert_eq!(contact_hash("A@B.COM"), contact_hash("a@b.com"));
    }

    #[test]
    fn normalizes_csv_row_with_required_evidence() {
        let lead = normalize_csv_row(
            CsvLeadRow {
                username: "@Alpha".into(),
                email: "alpha@example.com".into(),
                phone_whatsapp: "".into(),
                bio: "bitcoin macro".into(),
                platform_source: "TikTok".into(),
                profile_url: "https://www.tiktok.com/@alpha?x=1".into(),
                post_url: "".into(),
                source_topic: "crypto".into(),
                relevance_status: "".into(),
            },
            "fixtures/sample.csv",
            Utc::now(),
        )
        .unwrap();

        assert_eq!(lead.username, "alpha");
        assert_eq!(lead.platform, "tiktok");
        assert_eq!(lead.email.as_deref(), Some("alpha@example.com"));
        assert_eq!(lead.compliance_status, "public_contact_found");
    }
}

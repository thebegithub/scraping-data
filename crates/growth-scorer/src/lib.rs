use growth_common::models::NormalizedLead;
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct LeadScore {
    pub relevance_score: f64,
    pub audience_score: f64,
    pub crypto_score: f64,
    pub prediction_market_score: f64,
    pub creator_quality_score: f64,
    pub contact_score: f64,
    pub retropick_fit_score: f64,
    pub final_score: f64,
    pub tier: String,
    pub score_reason_json: Value,
}

pub fn score_lead(lead: &NormalizedLead) -> LeadScore {
    let text = format!(
        "{} {} {}",
        lead.bio.as_deref().unwrap_or(""),
        lead.source_topic.as_deref().unwrap_or(""),
        lead.username
    )
    .to_lowercase();

    let matched_keywords = matched(
        &text,
        &[
            "crypto",
            "bitcoin",
            "btc",
            "ethereum",
            "eth",
            "web3",
            "trading",
            "macro",
            "investing",
            "prediction",
            "forecast",
            "world cup",
            "football",
        ],
    );
    let negative_signals = matched(
        &text,
        &["giveaway", "airdrop spam", "casino", "guaranteed profit"],
    );

    let crypto_score = keyword_score(
        &matched_keywords,
        &["crypto", "bitcoin", "btc", "ethereum", "eth", "web3"],
    );
    let prediction_market_score = keyword_score(
        &matched_keywords,
        &["prediction", "forecast", "world cup", "football"],
    );
    let relevance_score = (crypto_score * 0.55 + prediction_market_score * 0.45).min(100.0);
    let audience_score =
        if text.contains("trading") || text.contains("macro") || text.contains("investing") {
            75.0
        } else if relevance_score > 0.0 {
            55.0
        } else {
            20.0
        };
    let creator_quality_score =
        if lead.profile_url.contains("tiktok.com/@") || lead.profile_url.contains("youtube.com") {
            65.0
        } else {
            45.0
        };
    let contact_score = if lead.email.is_some() || lead.phone_whatsapp.is_some() {
        80.0
    } else {
        25.0
    };
    let retropick_fit_score = if text.contains("prediction") || text.contains("forecast") {
        85.0
    } else if crypto_score > 0.0 {
        65.0
    } else {
        25.0
    };

    let mut final_score = 0.30 * relevance_score
        + 0.20 * audience_score
        + 0.15 * crypto_score
        + 0.15 * creator_quality_score
        + 0.10 * contact_score
        + 0.10 * retropick_fit_score;

    if !negative_signals.is_empty() {
        final_score -= 25.0;
    }

    final_score = final_score.clamp(0.0, 100.0);
    let tier = tier_for_score(final_score);

    LeadScore {
        relevance_score,
        audience_score,
        crypto_score,
        prediction_market_score,
        creator_quality_score,
        contact_score,
        retropick_fit_score,
        final_score,
        tier,
        score_reason_json: json!({
            "matched_keywords": matched_keywords,
            "negative_signals": negative_signals,
            "explanation": "Deterministic keyword/contact/source scoring for RetroPick Growth Intelligence V2."
        }),
    }
}

pub fn tier_for_score(score: f64) -> String {
    if score >= 80.0 {
        "A"
    } else if score >= 60.0 {
        "B"
    } else if score >= 40.0 {
        "C"
    } else {
        "D"
    }
    .to_string()
}

fn matched(text: &str, terms: &[&str]) -> Vec<String> {
    terms
        .iter()
        .filter(|term| text.contains(**term))
        .map(|term| (*term).to_string())
        .collect()
}

fn keyword_score(matched: &[String], group: &[&str]) -> f64 {
    let count = group
        .iter()
        .filter(|term| matched.iter().any(|value| value == **term))
        .count();
    (count as f64 * 22.0).min(100.0)
}

#[cfg(test)]
mod tests {
    use super::*;
    use chrono::Utc;

    #[test]
    fn maps_boundaries_to_tiers() {
        assert_eq!(tier_for_score(80.0), "A");
        assert_eq!(tier_for_score(60.0), "B");
        assert_eq!(tier_for_score(40.0), "C");
        assert_eq!(tier_for_score(39.9), "D");
    }

    #[test]
    fn scores_crypto_prediction_creator() {
        let lead = NormalizedLead {
            username: "macrobtc".into(),
            platform: "tiktok".into(),
            email: Some("creator@example.com".into()),
            phone_whatsapp: None,
            bio: Some("bitcoin macro prediction football forecast".into()),
            profile_url: "https://www.tiktok.com/@macrobtc".into(),
            post_url: None,
            source_topic: Some("crypto prediction".into()),
            relevance_status: "unreviewed".into(),
            source_file: "sample.csv".into(),
            discovered_at: Utc::now(),
            compliance_status: "public_contact_found".into(),
        };

        let score = score_lead(&lead);
        assert!(score.final_score >= 60.0);
        assert!(score.score_reason_json["matched_keywords"].is_array());
    }
}

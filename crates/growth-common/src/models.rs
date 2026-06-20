use chrono::{DateTime, Utc};
use serde::{Deserialize, Serialize};
use serde_json::Value;
use uuid::Uuid;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ApiMeta {
    pub request_id: Uuid,
    pub generated_at: DateTime<Utc>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ApiResponse<T> {
    pub data: T,
    pub meta: ApiMeta,
}

impl<T> ApiResponse<T> {
    pub fn new(data: T) -> Self {
        Self {
            data,
            meta: ApiMeta {
                request_id: Uuid::new_v4(),
                generated_at: Utc::now(),
            },
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct HealthResponse {
    pub status: String,
    pub service: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ErrorBody {
    pub code: String,
    pub message: String,
    pub details: Value,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ErrorResponse {
    pub error: ErrorBody,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CsvLeadRow {
    #[serde(rename = "Username")]
    pub username: String,
    #[serde(rename = "Email")]
    pub email: String,
    #[serde(rename = "Phone_WhatsApp")]
    pub phone_whatsapp: String,
    #[serde(rename = "Bio")]
    pub bio: String,
    #[serde(rename = "Platform_Source")]
    pub platform_source: String,
    #[serde(rename = "Profile_URL")]
    pub profile_url: String,
    #[serde(rename = "Post_URL")]
    pub post_url: String,
    #[serde(rename = "Source_Topic")]
    pub source_topic: String,
    #[serde(rename = "Relevance_Status")]
    pub relevance_status: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct NormalizedLead {
    pub username: String,
    pub platform: String,
    pub email: Option<String>,
    pub phone_whatsapp: Option<String>,
    pub bio: Option<String>,
    pub profile_url: String,
    pub post_url: Option<String>,
    pub source_topic: Option<String>,
    pub relevance_status: String,
    pub source_file: String,
    pub discovered_at: DateTime<Utc>,
    pub compliance_status: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct LeadListItem {
    pub id: Uuid,
    pub username: String,
    pub platform: String,
    pub profile_url: String,
    pub source_topic: Option<String>,
    pub compliance_status: String,
    pub final_score: Option<f64>,
    pub tier: Option<String>,
    pub review_status: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct LeadDetail {
    pub id: Uuid,
    pub username: String,
    pub platform: String,
    pub profile_url: String,
    pub bio: Option<String>,
    pub source_topic: Option<String>,
    pub compliance_status: String,
    pub raw_snapshot_id: Uuid,
    pub final_score: Option<f64>,
    pub tier: Option<String>,
    pub score_reason_json: Option<Value>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ReviewRequest {
    pub status: String,
    pub notes: Option<String>,
    pub reviewer: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DncRequest {
    pub reason: String,
    pub source: String,
}

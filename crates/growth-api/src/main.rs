use std::net::SocketAddr;

use axum::extract::{Path, Query, State};
use axum::http::StatusCode;
use axum::routing::{get, post};
use axum::{Json, Router};
use growth_common::config::AppConfig;
use growth_common::models::{
    ApiResponse, DncRequest, HealthResponse, LeadDetail, LeadListItem, ReviewRequest,
};
use serde::Deserialize;
use serde_json::{json, Value};
use sqlx::{PgPool, Row};
use tower_http::cors::CorsLayer;
use uuid::Uuid;

#[derive(Clone)]
struct AppState {
    pool: PgPool,
}

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    growth_common::telemetry::init();

    let config = AppConfig::from_env();
    let bind: SocketAddr = config.growth_api_bind.parse()?;
    let pool = growth_common::db::connect_lazy(&config.database_url)?;
    let app = app(pool);

    tracing::info!(%bind, "starting growth-api");
    let listener = tokio::net::TcpListener::bind(bind).await?;
    axum::serve(listener, app).await?;

    Ok(())
}

fn app(pool: PgPool) -> Router {
    let state = AppState { pool };
    let v1 = Router::new()
        .route("/health", get(health))
        .route("/readyz", get(readyz))
        .route("/leads", get(list_leads))
        .route("/leads/{id}", get(get_lead))
        .route("/leads/{id}/posts", get(get_posts))
        .route("/leads/{id}/audit", get(get_audit))
        .route("/leads/{id}/review", post(review_lead))
        .route("/leads/{id}/do-not-contact", post(mark_dnc))
        .route("/leads/{id}/score", post(queue_score_job))
        .route("/scores/recompute", post(queue_score_all_job))
        .route("/imports/csv", post(queue_csv_import))
        .route("/imports/{id}", get(get_job))
        .route("/jobs", get(list_jobs).post(create_job))
        .route("/jobs/{id}", get(get_job))
        .route("/jobs/{id}/retry", post(retry_job))
        .route("/jobs/{id}/cancel", post(cancel_job))
        .route("/campaigns", get(list_campaigns).post(create_campaign))
        .route("/campaigns/{id}/targets", post(add_campaign_target))
        .route("/campaigns/{id}/export-approved", post(export_approved))
        .with_state(state);

    Router::new()
        .route("/health", get(health))
        .route("/readyz", get(readyz_root))
        .nest("/api/growth/v1", v1)
        .layer(CorsLayer::permissive())
}

async fn health() -> Json<ApiResponse<HealthResponse>> {
    Json(ApiResponse::new(HealthResponse {
        status: "ok".to_string(),
        service: "growth-api".to_string(),
    }))
}

async fn readyz_root() -> Json<ApiResponse<HealthResponse>> {
    Json(ApiResponse::new(HealthResponse {
        status: "ready".to_string(),
        service: "growth-api".to_string(),
    }))
}

async fn readyz(
    State(state): State<AppState>,
) -> Result<Json<ApiResponse<HealthResponse>>, StatusCode> {
    sqlx::query("SELECT 1")
        .execute(&state.pool)
        .await
        .map_err(|_| StatusCode::SERVICE_UNAVAILABLE)?;

    Ok(Json(ApiResponse::new(HealthResponse {
        status: "ready".to_string(),
        service: "growth-api".to_string(),
    })))
}

#[derive(Debug, Deserialize)]
struct LeadQuery {
    tier: Option<String>,
    status: Option<String>,
    platform: Option<String>,
    limit: Option<i64>,
}

async fn list_leads(
    State(state): State<AppState>,
    Query(query): Query<LeadQuery>,
) -> Result<Json<ApiResponse<Vec<LeadListItem>>>, StatusCode> {
    let limit = query.limit.unwrap_or(50).clamp(1, 250);
    let rows = sqlx::query(
        r#"
        SELECT cp.id, cp.username, cp.platform, cp.profile_url, cp.source_topic,
               cp.compliance_status, ls.final_score::float8 AS final_score, ls.tier,
               latest_review.status AS review_status
        FROM creator_profiles cp
        LEFT JOIN lead_scores ls ON ls.creator_id = cp.id
        LEFT JOIN LATERAL (
          SELECT status FROM lead_reviews lr
          WHERE lr.creator_id = cp.id
          ORDER BY reviewed_at DESC
          LIMIT 1
        ) latest_review ON true
        WHERE ($1::text IS NULL OR ls.tier = $1)
          AND ($2::text IS NULL OR latest_review.status = $2)
          AND ($3::text IS NULL OR cp.platform = $3)
        ORDER BY ls.final_score DESC NULLS LAST, cp.last_seen_at DESC
        LIMIT $4
        "#,
    )
    .bind(query.tier)
    .bind(query.status)
    .bind(query.platform)
    .bind(limit)
    .fetch_all(&state.pool)
    .await
    .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;

    let leads = rows
        .into_iter()
        .map(|row| LeadListItem {
            id: row.get("id"),
            username: row.get("username"),
            platform: row.get("platform"),
            profile_url: row.get("profile_url"),
            source_topic: row.get("source_topic"),
            compliance_status: row.get("compliance_status"),
            final_score: row.get("final_score"),
            tier: row.get("tier"),
            review_status: row.get("review_status"),
        })
        .collect();

    Ok(Json(ApiResponse::new(leads)))
}

async fn get_lead(
    State(state): State<AppState>,
    Path(id): Path<Uuid>,
) -> Result<Json<ApiResponse<LeadDetail>>, StatusCode> {
    let row = sqlx::query(
        r#"
        SELECT cp.id, cp.username, cp.platform, cp.profile_url, cp.bio, cp.source_topic,
               cp.compliance_status, cp.raw_snapshot_id, ls.final_score::float8 AS final_score,
               ls.tier, ls.score_reason_json
        FROM creator_profiles cp
        LEFT JOIN lead_scores ls ON ls.creator_id = cp.id
        WHERE cp.id = $1
        "#,
    )
    .bind(id)
    .fetch_optional(&state.pool)
    .await
    .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?
    .ok_or(StatusCode::NOT_FOUND)?;

    Ok(Json(ApiResponse::new(LeadDetail {
        id: row.get("id"),
        username: row.get("username"),
        platform: row.get("platform"),
        profile_url: row.get("profile_url"),
        bio: row.get("bio"),
        source_topic: row.get("source_topic"),
        compliance_status: row.get("compliance_status"),
        raw_snapshot_id: row.get("raw_snapshot_id"),
        final_score: row.get("final_score"),
        tier: row.get("tier"),
        score_reason_json: row.get("score_reason_json"),
    })))
}

async fn get_posts(
    State(state): State<AppState>,
    Path(id): Path<Uuid>,
) -> Result<Json<ApiResponse<Vec<Value>>>, StatusCode> {
    let rows = sqlx::query(
        r#"
        SELECT id, post_url, caption, hashtags, published_at, views, likes, comments, shares
        FROM creator_posts
        WHERE creator_id = $1
        ORDER BY created_at DESC
        LIMIT 100
        "#,
    )
    .bind(id)
    .fetch_all(&state.pool)
    .await
    .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;

    Ok(Json(ApiResponse::new(
        rows.into_iter()
            .map(|row| {
                json!({
                    "id": row.get::<Uuid, _>("id"),
                    "post_url": row.get::<String, _>("post_url"),
                    "caption": row.get::<Option<String>, _>("caption"),
                    "hashtags": row.get::<Vec<String>, _>("hashtags"),
                    "published_at": row.get::<Option<chrono::DateTime<chrono::Utc>>, _>("published_at"),
                    "views": row.get::<Option<i64>, _>("views"),
                    "likes": row.get::<Option<i64>, _>("likes"),
                    "comments": row.get::<Option<i64>, _>("comments"),
                    "shares": row.get::<Option<i64>, _>("shares")
                })
            })
            .collect(),
    )))
}

async fn get_audit(
    State(state): State<AppState>,
    Path(id): Path<Uuid>,
) -> Result<Json<ApiResponse<Vec<Value>>>, StatusCode> {
    let rows = sqlx::query(
        r#"
        SELECT actor, action, entity_type, entity_id, metadata, created_at
        FROM audit_events
        WHERE entity_id = $1
        ORDER BY created_at DESC
        LIMIT 100
        "#,
    )
    .bind(id)
    .fetch_all(&state.pool)
    .await
    .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;

    Ok(Json(ApiResponse::new(
        rows.into_iter()
            .map(|row| {
                json!({
                    "actor": row.get::<String, _>("actor"),
                    "action": row.get::<String, _>("action"),
                    "entity_type": row.get::<String, _>("entity_type"),
                    "entity_id": row.get::<Option<Uuid>, _>("entity_id"),
                    "metadata": row.get::<Value, _>("metadata"),
                    "created_at": row.get::<chrono::DateTime<chrono::Utc>, _>("created_at")
                })
            })
            .collect(),
    )))
}

async fn review_lead(
    State(state): State<AppState>,
    Path(id): Path<Uuid>,
    Json(body): Json<ReviewRequest>,
) -> Result<Json<ApiResponse<Value>>, StatusCode> {
    sqlx::query(
        "INSERT INTO lead_reviews (creator_id, reviewer, status, notes) VALUES ($1, $2, $3, $4)",
    )
    .bind(id)
    .bind(&body.reviewer)
    .bind(&body.status)
    .bind(&body.notes)
    .execute(&state.pool)
    .await
    .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;

    write_audit(
        &state.pool,
        &body.reviewer,
        "lead_review.created",
        "creator_profile",
        id,
        json!({"status": body.status}),
    )
    .await?;
    Ok(Json(ApiResponse::new(json!({"status": "ok"}))))
}

async fn mark_dnc(
    State(state): State<AppState>,
    Path(id): Path<Uuid>,
    Json(body): Json<DncRequest>,
) -> Result<Json<ApiResponse<Value>>, StatusCode> {
    sqlx::query("INSERT INTO do_not_contact (creator_id, reason, source) VALUES ($1, $2, $3)")
        .bind(id)
        .bind(&body.reason)
        .bind(&body.source)
        .execute(&state.pool)
        .await
        .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;

    sqlx::query("INSERT INTO lead_reviews (creator_id, reviewer, status, notes) VALUES ($1, $2, 'do_not_contact', $3)")
        .bind(id)
        .bind(&body.source)
        .bind(&body.reason)
        .execute(&state.pool)
        .await
        .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;

    write_audit(
        &state.pool,
        &body.source,
        "creator.marked_dnc",
        "creator_profile",
        id,
        json!({"reason": body.reason}),
    )
    .await?;
    Ok(Json(ApiResponse::new(json!({"status": "dnc"}))))
}

async fn list_jobs(
    State(state): State<AppState>,
) -> Result<Json<ApiResponse<Vec<Value>>>, StatusCode> {
    let rows = sqlx::query(
        "SELECT id, job_type, status, priority, attempts, scheduled_at, last_error FROM discovery_jobs ORDER BY scheduled_at DESC LIMIT 100",
    )
    .fetch_all(&state.pool)
    .await
    .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;

    Ok(Json(ApiResponse::new(
        rows.into_iter().map(job_json).collect(),
    )))
}

async fn get_job(
    State(state): State<AppState>,
    Path(id): Path<Uuid>,
) -> Result<Json<ApiResponse<Value>>, StatusCode> {
    let row = sqlx::query(
        "SELECT id, job_type, status, priority, attempts, scheduled_at, last_error FROM discovery_jobs WHERE id = $1",
    )
    .bind(id)
    .fetch_optional(&state.pool)
    .await
    .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?
    .ok_or(StatusCode::NOT_FOUND)?;

    Ok(Json(ApiResponse::new(job_json(row))))
}

async fn create_job(
    State(state): State<AppState>,
    Json(body): Json<Value>,
) -> Result<Json<ApiResponse<Value>>, StatusCode> {
    let job_type = body
        .get("job_type")
        .and_then(Value::as_str)
        .unwrap_or("manual")
        .to_string();
    let id: Uuid = sqlx::query_scalar(
        "INSERT INTO discovery_jobs (job_type, payload) VALUES ($1, $2) RETURNING id",
    )
    .bind(job_type)
    .bind(body)
    .fetch_one(&state.pool)
    .await
    .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;
    Ok(Json(ApiResponse::new(json!({ "id": id }))))
}

async fn queue_csv_import(
    State(state): State<AppState>,
    Json(body): Json<Value>,
) -> Result<Json<ApiResponse<Value>>, StatusCode> {
    let path = body
        .get("path")
        .and_then(Value::as_str)
        .ok_or(StatusCode::BAD_REQUEST)?;
    let id: Uuid = sqlx::query_scalar(
        "INSERT INTO discovery_jobs (job_type, payload, idempotency_key) VALUES ('csv_import', $1, $2) ON CONFLICT (idempotency_key) DO UPDATE SET payload = EXCLUDED.payload RETURNING id",
    )
    .bind(json!({"path": path, "source": "current_csv"}))
    .bind(format!("csv_import:{path}"))
    .fetch_one(&state.pool)
    .await
    .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;
    Ok(Json(ApiResponse::new(json!({ "id": id }))))
}

async fn queue_score_job(
    State(state): State<AppState>,
    Path(id): Path<Uuid>,
) -> Result<Json<ApiResponse<Value>>, StatusCode> {
    let job_id: Uuid = sqlx::query_scalar(
        "INSERT INTO discovery_jobs (job_type, payload, idempotency_key) VALUES ('score_profile', $1, $2) ON CONFLICT (idempotency_key) DO UPDATE SET status = 'queued', scheduled_at = now() RETURNING id",
    )
    .bind(json!({"creator_id": id}))
    .bind(format!("score_profile:{id}"))
    .fetch_one(&state.pool)
    .await
    .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;
    Ok(Json(ApiResponse::new(json!({ "id": job_id }))))
}

async fn queue_score_all_job(
    State(state): State<AppState>,
) -> Result<Json<ApiResponse<Value>>, StatusCode> {
    let job_id: Uuid = sqlx::query_scalar(
        "INSERT INTO discovery_jobs (job_type, payload) VALUES ('score_all', $1) RETURNING id",
    )
    .bind(json!({"reason": "api_recompute"}))
    .fetch_one(&state.pool)
    .await
    .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;
    Ok(Json(ApiResponse::new(json!({ "id": job_id }))))
}

async fn retry_job(
    State(state): State<AppState>,
    Path(id): Path<Uuid>,
) -> Result<Json<ApiResponse<Value>>, StatusCode> {
    sqlx::query("UPDATE discovery_jobs SET status = 'queued', last_error = NULL, scheduled_at = now() WHERE id = $1")
        .bind(id)
        .execute(&state.pool)
        .await
        .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;
    Ok(Json(ApiResponse::new(json!({"status": "queued"}))))
}

async fn cancel_job(
    State(state): State<AppState>,
    Path(id): Path<Uuid>,
) -> Result<Json<ApiResponse<Value>>, StatusCode> {
    sqlx::query(
        "UPDATE discovery_jobs SET status = 'cancelled', finished_at = now() WHERE id = $1",
    )
    .bind(id)
    .execute(&state.pool)
    .await
    .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;
    Ok(Json(ApiResponse::new(json!({"status": "cancelled"}))))
}

async fn list_campaigns(
    State(state): State<AppState>,
) -> Result<Json<ApiResponse<Vec<Value>>>, StatusCode> {
    let rows = sqlx::query("SELECT id, name, slug, campaign_type, starts_at, ends_at FROM campaigns ORDER BY created_at DESC")
        .fetch_all(&state.pool)
        .await
        .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;
    Ok(Json(ApiResponse::new(
        rows.into_iter().map(campaign_json).collect(),
    )))
}

async fn create_campaign(
    State(state): State<AppState>,
    Json(body): Json<Value>,
) -> Result<Json<ApiResponse<Value>>, StatusCode> {
    let name = body
        .get("name")
        .and_then(Value::as_str)
        .ok_or(StatusCode::BAD_REQUEST)?;
    let slug = body
        .get("slug")
        .and_then(Value::as_str)
        .ok_or(StatusCode::BAD_REQUEST)?;
    let campaign_type = body
        .get("campaign_type")
        .and_then(Value::as_str)
        .unwrap_or("creator_referral");
    let description = body.get("description").and_then(Value::as_str);
    let id: Uuid = sqlx::query_scalar(
        "INSERT INTO campaigns (name, slug, campaign_type, description) VALUES ($1, $2, $3, $4) RETURNING id",
    )
    .bind(name)
    .bind(slug)
    .bind(campaign_type)
    .bind(description)
    .fetch_one(&state.pool)
    .await
    .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;
    Ok(Json(ApiResponse::new(json!({ "id": id }))))
}

async fn add_campaign_target(
    State(state): State<AppState>,
    Path(campaign_id): Path<Uuid>,
    Json(body): Json<Value>,
) -> Result<Json<ApiResponse<Value>>, StatusCode> {
    let creator_id = body
        .get("creator_id")
        .and_then(Value::as_str)
        .and_then(|value| Uuid::parse_str(value).ok())
        .ok_or(StatusCode::BAD_REQUEST)?;
    let status = body
        .get("status")
        .and_then(Value::as_str)
        .unwrap_or("candidate");
    let assigned_channel = body.get("assigned_channel").and_then(Value::as_str);
    let referral_code = body.get("referral_code").and_then(Value::as_str);

    let id: Uuid = sqlx::query_scalar(
        r#"
        INSERT INTO campaign_targets (
          campaign_id, creator_id, status, assigned_channel, referral_code, metadata
        )
        VALUES ($1, $2, $3, $4, $5, $6)
        ON CONFLICT (campaign_id, creator_id) DO UPDATE
        SET status = EXCLUDED.status,
            assigned_channel = EXCLUDED.assigned_channel,
            referral_code = EXCLUDED.referral_code,
            metadata = EXCLUDED.metadata
        RETURNING id
        "#,
    )
    .bind(campaign_id)
    .bind(creator_id)
    .bind(status)
    .bind(assigned_channel)
    .bind(referral_code)
    .bind(json!({"source": "api"}))
    .fetch_one(&state.pool)
    .await
    .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;

    write_audit(
        &state.pool,
        "growth-api",
        "campaign_target.approved",
        "creator_profile",
        creator_id,
        json!({"campaign_id": campaign_id, "status": status}),
    )
    .await?;

    Ok(Json(ApiResponse::new(json!({ "id": id }))))
}

async fn export_approved(
    State(state): State<AppState>,
    Path(campaign_id): Path<Uuid>,
) -> Result<Json<ApiResponse<Value>>, StatusCode> {
    let rows = sqlx::query(
        r#"
        SELECT ct.id AS target_id, cp.id AS creator_id, cp.username, cp.platform, cp.profile_url,
               ct.status AS campaign_status,
               latest_review.status AS review_status,
               EXISTS (SELECT 1 FROM do_not_contact d WHERE d.creator_id = cp.id) AS creator_dnc,
               EXISTS (
                 SELECT 1 FROM creator_contacts cc
                 WHERE cc.creator_id = cp.id AND cc.do_not_contact = true
               ) AS contact_dnc,
               EXISTS (
                 SELECT 1 FROM creator_contacts cc
                 WHERE cc.creator_id = cp.id AND cc.consent_basis IS NOT NULL
               ) AS has_contact_basis
        FROM campaign_targets ct
        JOIN creator_profiles cp ON cp.id = ct.creator_id
        LEFT JOIN LATERAL (
          SELECT status FROM lead_reviews lr
          WHERE lr.creator_id = cp.id
          ORDER BY reviewed_at DESC
          LIMIT 1
        ) latest_review ON true
        WHERE ct.campaign_id = $1
        "#,
    )
    .bind(campaign_id)
    .fetch_all(&state.pool)
    .await
    .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;

    let mut exported = Vec::new();
    let mut blocked = Vec::new();
    for row in rows {
        let input = growth_compliance::ExportGateInput {
            review_status: row.get("review_status"),
            creator_dnc: row.get("creator_dnc"),
            contact_dnc: row.get("contact_dnc"),
            has_contact_basis: row.get("has_contact_basis"),
            campaign_target_status: row.get("campaign_status"),
        };

        let creator_id: Uuid = row.get("creator_id");
        match growth_compliance::can_export(&input) {
            Ok(()) => exported.push(json!({
                "creator_id": creator_id,
                "username": row.get::<String, _>("username"),
                "platform": row.get::<String, _>("platform"),
                "profile_url": row.get::<String, _>("profile_url")
            })),
            Err(code) => blocked.push(json!({"creator_id": creator_id, "code": code})),
        }
    }

    write_audit(
        &state.pool,
        "growth-api",
        "campaign_target.exported",
        "campaign",
        campaign_id,
        json!({"exported_count": exported.len(), "blocked_count": blocked.len()}),
    )
    .await?;

    Ok(Json(ApiResponse::new(
        json!({ "exported": exported, "blocked": blocked }),
    )))
}

fn job_json(row: sqlx::postgres::PgRow) -> Value {
    json!({
        "id": row.get::<Uuid, _>("id"),
        "job_type": row.get::<String, _>("job_type"),
        "status": row.get::<String, _>("status"),
        "priority": row.get::<i32, _>("priority"),
        "attempts": row.get::<i32, _>("attempts"),
        "scheduled_at": row.get::<chrono::DateTime<chrono::Utc>, _>("scheduled_at"),
        "last_error": row.get::<Option<String>, _>("last_error")
    })
}

fn campaign_json(row: sqlx::postgres::PgRow) -> Value {
    json!({
        "id": row.get::<Uuid, _>("id"),
        "name": row.get::<String, _>("name"),
        "slug": row.get::<String, _>("slug"),
        "campaign_type": row.get::<String, _>("campaign_type"),
        "starts_at": row.get::<Option<chrono::DateTime<chrono::Utc>>, _>("starts_at"),
        "ends_at": row.get::<Option<chrono::DateTime<chrono::Utc>>, _>("ends_at")
    })
}

async fn write_audit(
    pool: &PgPool,
    actor: &str,
    action: &str,
    entity_type: &str,
    entity_id: Uuid,
    metadata: Value,
) -> Result<(), StatusCode> {
    sqlx::query(
        "INSERT INTO audit_events (actor, action, entity_type, entity_id, metadata) VALUES ($1, $2, $3, $4, $5)",
    )
    .bind(actor)
    .bind(action)
    .bind(entity_type)
    .bind(entity_id)
    .bind(metadata)
    .execute(pool)
    .await
    .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;
    Ok(())
}

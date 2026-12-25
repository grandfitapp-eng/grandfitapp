use axum::Json;
use axum::extract::State;
use axum::http::{HeaderMap, StatusCode};
use axum::response::{IntoResponse, Response};
use chrono::NaiveDate;
use serde::{Deserialize, Serialize};
use uuid::Uuid;

use crate::error::{AppError, AppResult};
use crate::idempotency::{self, ClaimOutcome};
use crate::modules::auth::AuthUser;
use crate::state::AppState;

#[derive(Debug, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AddWaterInput {
    pub id: Option<Uuid>,
    pub log_date: NaiveDate,
    pub amount_ml: i32,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct WaterResponse {
    pub id: Uuid,
    pub log_date: NaiveDate,
    pub total_ml: i32,
}

pub async fn add_water_core(
    state: &AppState,
    user_id: Uuid,
    input: &AddWaterInput,
) -> AppResult<WaterResponse> {
    if input.amount_ml == 0 || !(-5000..=5000).contains(&input.amount_ml) {
        return Err(AppError::validation(
            "Quantidade de água deve estar entre -5000 e 5000 ml.",
            Some("amountMl"),
        ));
    }

    let id = input.id.unwrap_or_else(Uuid::now_v7);
    sqlx::query(
        r#"
        INSERT INTO water_logs (id, user_id, log_date, amount_ml)
        VALUES ($1, $2, $3, $4)
        ON CONFLICT (id) DO NOTHING
        "#,
    )
    .bind(id)
    .bind(user_id)
    .bind(input.log_date)
    .bind(input.amount_ml)
    .execute(&state.pool)
    .await?;

    let (sum,): (i64,) = sqlx::query_as(
        "SELECT COALESCE(SUM(amount_ml), 0) FROM water_logs WHERE user_id = $1 AND log_date = $2",
    )
    .bind(user_id)
    .bind(input.log_date)
    .fetch_one(&state.pool)
    .await?;

    Ok(WaterResponse {
        id,
        log_date: input.log_date,
        total_ml: i32::try_from(sum.max(0)).unwrap_or(0),
    })
}

pub async fn add_water(
    State(state): State<AppState>,
    auth: AuthUser,
    headers: HeaderMap,
    Json(input): Json<AddWaterInput>,
) -> AppResult<Response> {
    let idem_key = idempotency::extract_idempotency_key(&headers)?;
    if let Some(ref key) = idem_key {
        let req_hash = idempotency::hash_payload(&input)?;
        if let ClaimOutcome::Replay { status, body } =
            idempotency::claim_key(&state.pool, auth.user_id, key, &req_hash).await?
        {
            return Ok((status, Json(body)).into_response());
        }
    }

    match add_water_core(&state, auth.user_id, &input).await {
        Ok(res) => {
            if let Some(ref key) = idem_key {
                if let Ok(val) = serde_json::to_value(&res) {
                    let _ = idempotency::complete_key(
                        &state.pool,
                        auth.user_id,
                        key,
                        StatusCode::CREATED,
                        &val,
                    )
                    .await;
                }
            }
            Ok((StatusCode::CREATED, Json(res)).into_response())
        }
        Err(err) => {
            if let Some(ref key) = idem_key {
                idempotency::release_key_on_error(&state.pool, auth.user_id, key).await;
            }
            Err(err)
        }
    }
}

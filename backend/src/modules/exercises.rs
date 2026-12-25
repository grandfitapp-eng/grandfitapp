use axum::Json;
use axum::extract::{Path, State};
use axum::http::{HeaderMap, StatusCode};
use axum::response::{IntoResponse, Response};
use chrono::NaiveDate;
use rust_decimal::Decimal;
use serde::{Deserialize, Serialize};
use uuid::Uuid;

use crate::error::{AppError, AppResult};
use crate::idempotency::{self, ClaimOutcome};
use crate::modules::auth::AuthUser;
use crate::state::AppState;

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct ExerciseCatalogDto {
    pub id: Uuid,
    pub slug: String,
    pub name: String,
    pub category: String,
    pub met_value: f64,
}

#[derive(Debug, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct LogExerciseInput {
    pub id: Option<Uuid>,
    pub log_date: NaiveDate,
    pub activity_name: String,
    pub met_value: Option<f64>,
    pub duration_min: Option<i16>,
    pub kcal_burned: Option<i32>,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct ExerciseLogDto {
    pub id: Uuid,
    pub log_date: NaiveDate,
    pub activity_name: String,
    pub met_value: Option<f64>,
    pub duration_min: Option<i16>,
    pub kcal_burned: i32,
    pub source: String,
}

pub async fn list_catalog(State(state): State<AppState>) -> AppResult<Json<Vec<ExerciseCatalogDto>>> {
    let rows: Vec<(Uuid, String, String, String, Decimal)> = sqlx::query_as(
        "SELECT id, slug, name, category, met_value FROM exercise_catalog ORDER BY category ASC, name ASC",
    )
    .fetch_all(&state.pool)
    .await?;

    Ok(Json(
        rows.into_iter()
            .map(|(id, slug, name, category, met)| ExerciseCatalogDto {
                id,
                slug,
                name,
                category,
                met_value: met.try_into().unwrap_or(5.0),
            })
            .collect(),
    ))
}

pub async fn log_exercise_core(
    state: &AppState,
    user_id: Uuid,
    input: &LogExerciseInput,
) -> AppResult<ExerciseLogDto> {
    let name = input.activity_name.trim().to_string();
    if name.is_empty() || name.chars().count() > 80 {
        return Err(AppError::validation(
            "Informe o nome do exercício (até 80 caracteres).",
            Some("activityName"),
        ));
    }

    let (kcal_burned, source) = if let Some(manual_kcal) = input.kcal_burned {
        if !(1..=6000).contains(&manual_kcal) {
            return Err(AppError::validation(
                "Calorias gastas devem ficar entre 1 e 6.000 kcal.",
                Some("kcalBurned"),
            ));
        }
        (manual_kcal, "manual".to_string())
    } else if let (Some(met), Some(mins)) = (input.met_value, input.duration_min) {
        if !(0.5..=25.0).contains(&met) || !(1..=1440).contains(&mins) {
            return Err(AppError::validation(
                "Informe duração válida entre 1 e 1440 minutos.",
                Some("durationMin"),
            ));
        }
        let weight_row: Option<(Decimal,)> = sqlx::query_as(
            "SELECT current_weight_kg FROM user_profiles WHERE user_id = $1",
        )
        .bind(user_id)
        .fetch_optional(&state.pool)
        .await?;
        let weight_kg: f64 = weight_row
            .and_then(|(w,)| w.try_into().ok())
            .unwrap_or(75.0);
        // Standard MET energy formula: MET * weight_kg * (minutes / 60)
        let kcal = ((met * weight_kg * (f64::from(mins) / 60.0)).round() as i32).clamp(1, 6000);
        (kcal, "met".to_string())
    } else {
        return Err(AppError::validation(
            "Informe as calorias gastas ou selecione exercício + duração.",
            None,
        ));
    };

    let id = input.id.unwrap_or_else(Uuid::now_v7);
    sqlx::query(
        r#"
        INSERT INTO exercise_logs (id, user_id, log_date, activity_name, met_value, duration_min, kcal_burned, source)
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
        ON CONFLICT (id) DO NOTHING
        "#,
    )
    .bind(id)
    .bind(user_id)
    .bind(input.log_date)
    .bind(&name)
    .bind(input.met_value.and_then(|v| Decimal::try_from(v).ok()))
    .bind(input.duration_min)
    .bind(kcal_burned)
    .bind(&source)
    .execute(&state.pool)
    .await?;

    Ok(ExerciseLogDto {
        id,
        log_date: input.log_date,
        activity_name: name,
        met_value: input.met_value,
        duration_min: input.duration_min,
        kcal_burned,
        source,
    })
}

pub async fn log_exercise(
    State(state): State<AppState>,
    auth: AuthUser,
    headers: HeaderMap,
    Json(input): Json<LogExerciseInput>,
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

    match log_exercise_core(&state, auth.user_id, &input).await {
        Ok(dto) => {
            if let Some(ref key) = idem_key {
                if let Ok(val) = serde_json::to_value(&dto) {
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
            Ok((StatusCode::CREATED, Json(dto)).into_response())
        }
        Err(err) => {
            if let Some(ref key) = idem_key {
                idempotency::release_key_on_error(&state.pool, auth.user_id, key).await;
            }
            Err(err)
        }
    }
}

pub async fn delete_exercise(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(exercise_id): Path<Uuid>,
) -> AppResult<StatusCode> {
    sqlx::query(
        "UPDATE exercise_logs SET deleted_at = now() WHERE id = $1 AND user_id = $2 AND deleted_at IS NULL",
    )
    .bind(exercise_id)
    .bind(auth.user_id)
    .execute(&state.pool)
    .await?;
    Ok(StatusCode::NO_CONTENT)
}

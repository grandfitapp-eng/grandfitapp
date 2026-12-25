use axum::Json;
use axum::extract::{Path, Query, State};
use chrono::{Duration, NaiveDate, Utc};
use rust_decimal::Decimal;
use serde::{Deserialize, Serialize};
use sqlx::FromRow;
use uuid::Uuid;

use crate::error::{AppError, AppResult};
use crate::modules::auth::AuthUser;
use crate::state::AppState;

#[derive(Debug, Deserialize)]
pub struct WeightsQuery {
    pub days: Option<i64>,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct WeightLogPoint {
    pub id: Uuid,
    pub log_date: NaiveDate,
    pub weight_kg: f64,
    pub moving_avg_7d: f64,
    pub waist_cm: Option<f64>,
    pub hip_cm: Option<f64>,
    pub arm_cm: Option<f64>,
    pub body_fat_pct: Option<f64>,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct WeightsResponse {
    pub current_weight_kg: f64,
    pub target_weight_kg: Option<f64>,
    pub bmi: f64,
    pub bmi_label: &'static str,
    pub delta_kg: f64,
    pub weekly_pace_kg: f64,
    pub points: Vec<WeightLogPoint>,
}

#[derive(Debug, FromRow)]
struct WeightRow {
    id: Uuid,
    log_date: NaiveDate,
    weight_kg: Decimal,
    waist_cm: Option<Decimal>,
    hip_cm: Option<Decimal>,
    arm_cm: Option<Decimal>,
    body_fat_pct: Option<Decimal>,
}

pub fn bmi_category(bmi: f64) -> &'static str {
    if bmi < 18.5 {
        "Abaixo do peso"
    } else if bmi < 25.0 {
        "Normal"
    } else if bmi < 30.0 {
        "Sobrepeso"
    } else {
        "Obesidade"
    }
}

pub async fn list_weights(
    State(state): State<AppState>,
    auth: AuthUser,
    Query(query): Query<WeightsQuery>,
) -> AppResult<Json<WeightsResponse>> {
    let days = query.days.unwrap_or(30).clamp(7, 365);
    let since = Utc::now().date_naive() - Duration::days(days);

    let profile: (Decimal, Decimal, Option<Decimal>) = sqlx::query_as(
        "SELECT height_cm, current_weight_kg, target_weight_kg FROM user_profiles WHERE user_id = $1",
    )
    .bind(auth.user_id)
    .fetch_optional(&state.pool)
    .await?
    .ok_or_else(|| AppError::unauthorized("Conta não encontrada."))?;

    let height_m = f64::try_from(profile.0).unwrap_or(175.0) / 100.0;
    let fallback_weight: f64 = profile.1.try_into().unwrap_or(75.0);
    let target_weight_kg = profile.2.and_then(|d| d.try_into().ok());

    let rows: Vec<WeightRow> = sqlx::query_as(
        r#"
        SELECT id, log_date, weight_kg, waist_cm, hip_cm, arm_cm, body_fat_pct
        FROM weight_logs
        WHERE user_id = $1 AND log_date >= $2
        ORDER BY log_date ASC
        "#,
    )
    .bind(auth.user_id)
    .bind(since)
    .fetch_all(&state.pool)
    .await?;

    let weights_f: Vec<f64> = rows
        .iter()
        .map(|r| f64::try_from(r.weight_kg).unwrap_or(fallback_weight))
        .collect();

    let mut points = Vec::with_capacity(rows.len());
    for (idx, r) in rows.into_iter().enumerate() {
        let start = idx.saturating_sub(6);
        let slice = &weights_f[start..=idx];
        let avg = slice.iter().sum::<f64>() / (slice.len().max(1) as f64);
        points.push(WeightLogPoint {
            id: r.id,
            log_date: r.log_date,
            weight_kg: weights_f[idx],
            moving_avg_7d: (avg * 100.0).round() / 100.0,
            waist_cm: r.waist_cm.and_then(|d| d.try_into().ok()),
            hip_cm: r.hip_cm.and_then(|d| d.try_into().ok()),
            arm_cm: r.arm_cm.and_then(|d| d.try_into().ok()),
            body_fat_pct: r.body_fat_pct.and_then(|d| d.try_into().ok()),
        });
    }

    let current_weight_kg = points
        .last()
        .map(|p| p.weight_kg)
        .unwrap_or(fallback_weight);
    let first_weight = points
        .first()
        .map(|p| p.weight_kg)
        .unwrap_or(current_weight_kg);
    let delta_kg = ((current_weight_kg - first_weight) * 10.0).round() / 10.0;

    let weeks = match (points.first(), points.last()) {
        (Some(f), Some(l)) if l.log_date > f.log_date => {
            ((l.log_date - f.log_date).num_days() as f64 / 7.0).max(1.0)
        }
        _ => 1.0,
    };
    let weekly_pace_kg = ((delta_kg / weeks) * 100.0).round() / 100.0;
    let bmi = ((current_weight_kg / (height_m * height_m)) * 10.0).round() / 10.0;

    Ok(Json(WeightsResponse {
        current_weight_kg,
        target_weight_kg,
        bmi,
        bmi_label: bmi_category(bmi),
        delta_kg,
        weekly_pace_kg,
        points,
    }))
}

#[derive(Debug, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct UpsertWeightInput {
    pub weight_kg: f64,
    pub waist_cm: Option<f64>,
    pub hip_cm: Option<f64>,
    pub arm_cm: Option<f64>,
    pub body_fat_pct: Option<f64>,
}

pub async fn upsert_weight_core(
    state: &AppState,
    user_id: Uuid,
    log_date: NaiveDate,
    input: &UpsertWeightInput,
) -> AppResult<WeightLogPoint> {
    if !input.weight_kg.is_finite() || !(25.0..=350.0).contains(&input.weight_kg) {
        return Err(AppError::validation(
            "Informe um peso válido entre 25 e 350 kg.",
            Some("weightKg"),
        ));
    }

    let id = Uuid::now_v7();
    let (stored_id,): (Uuid,) = sqlx::query_as(
        r#"
        INSERT INTO weight_logs (id, user_id, log_date, weight_kg, waist_cm, hip_cm, arm_cm, body_fat_pct)
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
        ON CONFLICT (user_id, log_date)
        DO UPDATE SET
            weight_kg = EXCLUDED.weight_kg,
            waist_cm = COALESCE(EXCLUDED.waist_cm, weight_logs.waist_cm),
            hip_cm = COALESCE(EXCLUDED.hip_cm, weight_logs.hip_cm),
            arm_cm = COALESCE(EXCLUDED.arm_cm, weight_logs.arm_cm),
            body_fat_pct = COALESCE(EXCLUDED.body_fat_pct, weight_logs.body_fat_pct),
            updated_at = now()
        RETURNING id
        "#,
    )
    .bind(id)
    .bind(user_id)
    .bind(log_date)
    .bind(Decimal::try_from((input.weight_kg * 100.0).round() / 100.0).unwrap_or(Decimal::from(75)))
    .bind(input.waist_cm.and_then(|v| Decimal::try_from(v).ok()))
    .bind(input.hip_cm.and_then(|v| Decimal::try_from(v).ok()))
    .bind(input.arm_cm.and_then(|v| Decimal::try_from(v).ok()))
    .bind(input.body_fat_pct.and_then(|v| Decimal::try_from(v).ok()))
    .fetch_one(&state.pool)
    .await?;

    // Sync latest weight into user_profiles
    let _ = sqlx::query(
        r#"
        UPDATE user_profiles
        SET current_weight_kg = (
            SELECT weight_kg FROM weight_logs WHERE user_id = $1 ORDER BY log_date DESC LIMIT 1
        ),
        updated_at = now()
        WHERE user_id = $1
        "#,
    )
    .bind(user_id)
    .execute(&state.pool)
    .await;

    Ok(WeightLogPoint {
        id: stored_id,
        log_date,
        weight_kg: input.weight_kg,
        moving_avg_7d: input.weight_kg,
        waist_cm: input.waist_cm,
        hip_cm: input.hip_cm,
        arm_cm: input.arm_cm,
        body_fat_pct: input.body_fat_pct,
    })
}

pub async fn upsert_weight(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(log_date): Path<NaiveDate>,
    Json(input): Json<UpsertWeightInput>,
) -> AppResult<Json<WeightLogPoint>> {
    Ok(Json(
        upsert_weight_core(&state, auth.user_id, log_date, &input).await?,
    ))
}

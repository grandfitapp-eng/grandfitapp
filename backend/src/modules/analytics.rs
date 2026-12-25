use axum::Json;
use axum::extract::{Query, State};
use chrono::{Datelike, Duration, NaiveDate, Utc};
use rust_decimal::Decimal;
use serde::{Deserialize, Serialize};

use crate::error::{AppError, AppResult};
use crate::modules::auth::AuthUser;
use crate::modules::diary::compute_streak_days;
use crate::modules::weights::{WeightsQuery, bmi_category, list_weights};
use crate::state::AppState;

#[derive(Debug, Deserialize)]
pub struct AnalyticsQuery {
    pub range: Option<String>,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct DailyCaloriePoint {
    pub date: NaiveDate,
    pub label: String,
    pub kcal: f64,
    pub over_target: bool,
    pub is_today: bool,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct MacroDistribution {
    pub avg_protein_g: f64,
    pub avg_carbs_g: f64,
    pub avg_fat_g: f64,
    pub protein_pct: i32,
    pub carbs_pct: i32,
    pub fat_pct: i32,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct MealCalorieShare {
    pub slug: String,
    pub name: String,
    pub kcal: i32,
    pub pct: i32,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct TopFoodRank {
    pub name: String,
    pub count: i64,
    pub total_kcal: i32,
    pub avg_kcal: i32,
    pub share_pct: i32,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct NutrientSummary {
    pub key: &'static str,
    pub label: &'static str,
    pub unit: &'static str,
    pub avg_value: i32,
    pub target_value: i32,
    pub pct: i32,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct AnalyticsSummaryResponse {
    pub range: String,
    pub daily_kcal_target: i32,
    pub avg_kcal: i32,
    pub days_on_target: i32,
    pub total_days_tracked: i32,
    pub streak_days: i32,
    pub initial_weight_kg: f64,
    pub current_weight_kg: f64,
    pub target_weight_kg: Option<f64>,
    pub lost_weight_kg: f64,
    pub remaining_weight_kg: Option<f64>,
    pub bmi: f64,
    pub bmi_label: &'static str,
    pub weight_delta_kg: f64,
    pub weekly_pace_kg: f64,
    pub weight_series: Vec<crate::modules::weights::WeightLogPoint>,
    pub calorie_series: Vec<DailyCaloriePoint>,
    pub macros: MacroDistribution,
    pub meal_breakdown: Vec<MealCalorieShare>,
    pub top_foods: Vec<TopFoodRank>,
    pub nutrients: Vec<NutrientSummary>,
}

fn pt_day_abbr(wd: chrono::Weekday) -> &'static str {
    match wd {
        chrono::Weekday::Mon => "Seg",
        chrono::Weekday::Tue => "Ter",
        chrono::Weekday::Wed => "Qua",
        chrono::Weekday::Thu => "Qui",
        chrono::Weekday::Fri => "Sex",
        chrono::Weekday::Sat => "Sáb",
        chrono::Weekday::Sun => "Dom",
    }
}

pub async fn get_summary(
    State(state): State<AppState>,
    auth: AuthUser,
    Query(query): Query<AnalyticsQuery>,
) -> AppResult<Json<AnalyticsSummaryResponse>> {
    let range_str = query.range.unwrap_or_else(|| "30d".to_string()).to_lowercase();
    let days: i64 = match range_str.as_str() {
        "7d" => 7,
        "90d" => 90,
        _ => 30,
    };
    let canonical_range = format!("{days}d");

    let today = Utc::now().date_naive();
    let cal_start = today - Duration::days(6);
    let range_start = today - Duration::days(days - 1);

    let (daily_kcal_target, prot_target_dec, carbs_target_dec, fat_target_dec): (
        i32,
        Decimal,
        Decimal,
        Decimal,
    ) = sqlx::query_as(
        "SELECT daily_kcal_target, protein_g_target, carbs_g_target, fat_g_target FROM user_profiles WHERE user_id = $1",
    )
    .bind(auth.user_id)
    .fetch_optional(&state.pool)
    .await?
    .ok_or_else(|| AppError::unauthorized("Conta não encontrada."))?;

    let protein_target: f64 = prot_target_dec.try_into().unwrap_or(140.0);
    let carbs_target: f64 = carbs_target_dec.try_into().unwrap_or(210.0);
    let fat_target: f64 = fat_target_dec.try_into().unwrap_or(62.0);

    let rows: Vec<(NaiveDate, Decimal, Decimal, Decimal, Decimal)> = sqlx::query_as(
        r#"
        SELECT log_date,
               COALESCE(SUM(kcal), 0),
               COALESCE(SUM(protein_g), 0),
               COALESCE(SUM(carbs_g), 0),
               COALESCE(SUM(fat_g), 0)
        FROM diary_entries
        WHERE user_id = $1 AND deleted_at IS NULL AND log_date BETWEEN $2 AND $3
        GROUP BY log_date
        ORDER BY log_date ASC
        "#,
    )
    .bind(auth.user_id)
    .bind(cal_start)
    .bind(today)
    .fetch_all(&state.pool)
    .await?;

    let mut calorie_series = Vec::with_capacity(7);
    let mut on_target = 0i32;

    for i in 0..7 {
        let d = cal_start + Duration::days(i);
        let found = rows.iter().find(|r| r.0 == d);
        let kcal: f64 = found.and_then(|r| r.1.try_into().ok()).unwrap_or(0.0);

        if kcal > 0.0 && kcal <= f64::from(daily_kcal_target) * 1.05 {
            on_target += 1;
        }

        let is_today = d == today;
        calorie_series.push(DailyCaloriePoint {
            date: d,
            label: if is_today {
                "Hoje".to_string()
            } else {
                pt_day_abbr(d.weekday()).to_string()
            },
            kcal: kcal.round(),
            over_target: kcal > f64::from(daily_kcal_target) * 1.05,
            is_today,
        });
    }

    // Aggregate full range totals for macros, nutrients, meal share & top foods
    let range_days_rows: Vec<(NaiveDate, Decimal, Decimal, Decimal, Decimal, Decimal, Decimal)> =
        sqlx::query_as(
            r#"
            SELECT log_date,
                   COALESCE(SUM(kcal), 0),
                   COALESCE(SUM(protein_g), 0),
                   COALESCE(SUM(carbs_g), 0),
                   COALESCE(SUM(fat_g), 0),
                   COALESCE(SUM(fiber_g), 0),
                   COALESCE(SUM(sodium_mg), 0)
            FROM diary_entries
            WHERE user_id = $1 AND deleted_at IS NULL AND log_date BETWEEN $2 AND $3
            GROUP BY log_date
            "#,
        )
        .bind(auth.user_id)
        .bind(range_start)
        .bind(today)
        .fetch_all(&state.pool)
        .await?;

    let tracked_days = range_days_rows.len() as i32;
    let mut sum_kcal = 0.0;
    let mut sum_p = 0.0;
    let mut sum_c = 0.0;
    let mut sum_f = 0.0;
    let mut sum_fiber = 0.0;
    let mut sum_sodium = 0.0;
    for r in &range_days_rows {
        sum_kcal += f64::try_from(r.1).unwrap_or(0.0);
        sum_p += f64::try_from(r.2).unwrap_or(0.0);
        sum_c += f64::try_from(r.3).unwrap_or(0.0);
        sum_f += f64::try_from(r.4).unwrap_or(0.0);
        sum_fiber += f64::try_from(r.5).unwrap_or(0.0);
        sum_sodium += f64::try_from(r.6).unwrap_or(0.0);
    }

    let div = f64::from(tracked_days.max(1));
    let avg_kcal = (sum_kcal / div).round() as i32;
    let avg_p = (sum_p / div).round();
    let avg_c = (sum_c / div).round();
    let avg_f = (sum_f / div).round();
    let avg_fiber = (sum_fiber / div).round();
    let avg_sodium = (sum_sodium / div).round();

    let macro_kcal = (avg_p * 4.0 + avg_c * 4.0 + avg_f * 9.0).max(1.0);
    let protein_pct = ((avg_p * 4.0 / macro_kcal) * 100.0).round() as i32;
    let fat_pct = ((avg_f * 9.0 / macro_kcal) * 100.0).round() as i32;
    let carbs_pct = (100 - protein_pct - fat_pct).max(0);

    // Meal calorie share across selected period
    let meal_rows: Vec<(String, String, Decimal)> = sqlx::query_as(
        r#"
        SELECT s.slug, s.name, COALESCE(SUM(e.kcal), 0) AS total_kcal
        FROM diary_entries e
        JOIN user_meal_slots s ON s.id = e.meal_slot_id
        WHERE e.user_id = $1 AND e.deleted_at IS NULL AND e.log_date BETWEEN $2 AND $3
        GROUP BY s.id, s.slug, s.name
        ORDER BY total_kcal DESC
        "#,
    )
    .bind(auth.user_id)
    .bind(range_start)
    .bind(today)
    .fetch_all(&state.pool)
    .await?;

    let total_period_kcal: f64 = meal_rows
        .iter()
        .map(|r| f64::try_from(r.2).unwrap_or(0.0))
        .sum();

    let meal_breakdown: Vec<MealCalorieShare> = meal_rows
        .into_iter()
        .map(|(slug, name, k)| {
            let kf = f64::try_from(k).unwrap_or(0.0);
            let pct = if total_period_kcal > 0.0 {
                ((kf / total_period_kcal) * 100.0).round() as i32
            } else {
                0
            };
            MealCalorieShare {
                slug,
                name,
                kcal: kf.round() as i32,
                pct,
            }
        })
        .collect();

    // Top calorie-contributing foods ranking (Bloco C)
    let top_rows: Vec<(String, i64, Decimal)> = sqlx::query_as(
        r#"
        SELECT food_name_snap, COUNT(*) AS hits, COALESCE(SUM(kcal), 0) AS total_kcal
        FROM diary_entries
        WHERE user_id = $1 AND deleted_at IS NULL AND log_date BETWEEN $2 AND $3
        GROUP BY food_name_snap
        ORDER BY total_kcal DESC
        LIMIT 8
        "#,
    )
    .bind(auth.user_id)
    .bind(range_start)
    .bind(today)
    .fetch_all(&state.pool)
    .await?;

    let top_foods: Vec<TopFoodRank> = top_rows
        .into_iter()
        .map(|(name, count, total_dec)| {
            let total_f = f64::try_from(total_dec).unwrap_or(0.0);
            let avg_kcal = if count > 0 {
                (total_f / (count as f64)).round() as i32
            } else {
                0
            };
            let share_pct = if total_period_kcal > 0.0 {
                ((total_f / total_period_kcal) * 100.0).round() as i32
            } else {
                0
            };
            TopFoodRank {
                name,
                count,
                total_kcal: total_f.round() as i32,
                avg_kcal,
                share_pct,
            }
        })
        .collect();

    let pct_of = |val: f64, target: f64| -> i32 {
        if target > 0.0 {
            ((val / target) * 100.0).round() as i32
        } else {
            0
        }
    };

    let nutrients = vec![
        NutrientSummary {
            key: "protein",
            label: "Proteína",
            unit: "g",
            avg_value: avg_p as i32,
            target_value: protein_target.round() as i32,
            pct: pct_of(avg_p, protein_target),
        },
        NutrientSummary {
            key: "carbs",
            label: "Carboidratos",
            unit: "g",
            avg_value: avg_c as i32,
            target_value: carbs_target.round() as i32,
            pct: pct_of(avg_c, carbs_target),
        },
        NutrientSummary {
            key: "fat",
            label: "Gorduras",
            unit: "g",
            avg_value: avg_f as i32,
            target_value: fat_target.round() as i32,
            pct: pct_of(avg_f, fat_target),
        },
        NutrientSummary {
            key: "fiber",
            label: "Fibras",
            unit: "g",
            avg_value: avg_fiber as i32,
            target_value: 28,
            pct: pct_of(avg_fiber, 28.0),
        },
        NutrientSummary {
            key: "sodium",
            label: "Sódio",
            unit: "mg",
            avg_value: avg_sodium as i32,
            target_value: 2300,
            pct: pct_of(avg_sodium, 2300.0),
        },
    ];

    let Json(weights) = list_weights(
        State(state.clone()),
        auth.clone(),
        Query(WeightsQuery { days: Some(days) }),
    )
    .await?;

    let earliest_weight: Option<(Decimal,)> = sqlx::query_as(
        "SELECT weight_kg FROM weight_logs WHERE user_id = $1 ORDER BY log_date ASC LIMIT 1",
    )
    .bind(auth.user_id)
    .fetch_optional(&state.pool)
    .await?;

    let initial_weight_kg: f64 = earliest_weight
        .and_then(|(w,)| w.try_into().ok())
        .unwrap_or(weights.current_weight_kg);
    let lost_weight_kg = ((initial_weight_kg - weights.current_weight_kg) * 10.0).round() / 10.0;
    let remaining_weight_kg = weights
        .target_weight_kg
        .map(|tw| ((weights.current_weight_kg - tw).abs() * 10.0).round() / 10.0);

    let streak_days = compute_streak_days(&state, auth.user_id, today).await?;

    Ok(Json(AnalyticsSummaryResponse {
        range: canonical_range,
        daily_kcal_target,
        avg_kcal,
        days_on_target: on_target,
        total_days_tracked: tracked_days,
        streak_days,
        initial_weight_kg,
        current_weight_kg: weights.current_weight_kg,
        target_weight_kg: weights.target_weight_kg,
        lost_weight_kg,
        remaining_weight_kg,
        bmi: weights.bmi,
        bmi_label: bmi_category(weights.bmi),
        weight_delta_kg: weights.delta_kg,
        weekly_pace_kg: weights.weekly_pace_kg,
        weight_series: weights.points,
        calorie_series,
        macros: MacroDistribution {
            avg_protein_g: avg_p,
            avg_carbs_g: avg_c,
            avg_fat_g: avg_f,
            protein_pct,
            carbs_pct,
            fat_pct,
        },
        meal_breakdown,
        top_foods,
        nutrients,
    }))
}

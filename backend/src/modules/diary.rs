use axum::Json;
use axum::extract::{Path, Query, State};
use axum::http::{HeaderMap, StatusCode};
use axum::response::{IntoResponse, Response};
use chrono::{Datelike, Duration, NaiveDate, Utc};
use rust_decimal::Decimal;
use serde::{Deserialize, Serialize};
use sqlx::FromRow;
use uuid::Uuid;

use crate::error::{AppError, AppResult};
use crate::idempotency::{self, ClaimOutcome};
use crate::modules::auth::AuthUser;
use crate::state::AppState;

#[derive(Debug, Deserialize)]
pub struct DiaryQuery {
    pub date: Option<NaiveDate>,
}

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct DiaryEntryDto {
    pub id: Uuid,
    pub meal_slot_id: Uuid,
    pub food_id: Option<Uuid>,
    pub food_name: String,
    pub serving_label: String,
    pub quantity: f64,
    pub grams_total: f64,
    pub kcal: f64,
    pub protein_g: f64,
    pub carbs_g: f64,
    pub fat_g: f64,
    pub fiber_g: f64,
    pub sodium_mg: f64,
}

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct MealSlotDto {
    pub id: Uuid,
    pub slug: String,
    pub name: String,
    pub sort_order: i16,
    /// Apagada pela pessoa: o app só mostra nos dias que ainda têm alimentos nela.
    pub is_archived: bool,
    pub total_kcal: f64,
    pub total_protein_g: f64,
    pub total_carbs_g: f64,
    pub total_fat_g: f64,
    pub entries: Vec<DiaryEntryDto>,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct ExerciseItemDto {
    pub id: Uuid,
    pub activity_name: String,
    pub duration_min: Option<i16>,
    pub kcal_burned: i32,
    pub source: String,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct WeekDayDot {
    pub date: NaiveDate,
    pub day_label: &'static str,
    pub day_num: u32,
    pub has_logs: bool,
    pub on_target: bool,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct DiaryDayResponse {
    pub date: NaiveDate,
    pub daily_kcal_target: i32,
    pub effective_kcal_target: i32,
    pub consumed_kcal: f64,
    pub exercise_kcal: i32,
    pub remaining_kcal: f64,
    pub add_exercise_to_goal: bool,
    pub protein_g: f64,
    pub protein_target_g: f64,
    pub carbs_g: f64,
    pub carbs_target_g: f64,
    pub fat_g: f64,
    pub fat_target_g: f64,
    pub fiber_g: f64,
    pub sodium_mg: f64,
    pub water_ml: i32,
    pub water_target_ml: i32,
    pub streak_days: i32,
    pub insight: Option<String>,
    pub week_days: Vec<WeekDayDot>,
    pub meals: Vec<MealSlotDto>,
    pub exercises: Vec<ExerciseItemDto>,
}

#[derive(Debug, FromRow)]
struct EntryRow {
    id: Uuid,
    meal_slot_id: Uuid,
    food_id: Option<Uuid>,
    food_name_snap: String,
    serving_label: String,
    quantity: Decimal,
    grams_total: Decimal,
    kcal: Decimal,
    protein_g: Decimal,
    carbs_g: Decimal,
    fat_g: Decimal,
    fiber_g: Decimal,
    sodium_mg: Decimal,
}

pub async fn compute_streak_days(state: &AppState, user_id: Uuid, ref_date: NaiveDate) -> AppResult<i32> {
    let dates: Vec<(NaiveDate,)> = sqlx::query_as(
        r#"
        SELECT DISTINCT log_date
        FROM diary_entries
        WHERE user_id = $1 AND deleted_at IS NULL AND log_date <= $2
        ORDER BY log_date DESC
        LIMIT 365
        "#,
    )
    .bind(user_id)
    .bind(ref_date)
    .fetch_all(&state.pool)
    .await?;

    let mut streak = 0i32;
    let mut expected = ref_date;
    for (idx, (d,)) in dates.into_iter().enumerate() {
        if idx == 0 && d == ref_date - Duration::days(1) {
            expected = d;
        }
        if d == expected {
            streak += 1;
            expected -= Duration::days(1);
        } else {
            break;
        }
    }
    Ok(streak)
}

fn pt_weekday_short(wd: chrono::Weekday) -> &'static str {
    match wd {
        chrono::Weekday::Mon => "S",
        chrono::Weekday::Tue => "T",
        chrono::Weekday::Wed => "Q",
        chrono::Weekday::Thu => "Q",
        chrono::Weekday::Fri => "S",
        chrono::Weekday::Sat => "S",
        chrono::Weekday::Sun => "D",
    }
}

#[derive(Debug, Deserialize)]
pub struct MonthDaysQuery {
    pub year: i32,
    pub month: u32,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct MonthDaysResponse {
    pub year: i32,
    pub month: u32,
    pub logged_dates: Vec<NaiveDate>,
}

pub async fn get_month_days(
    State(state): State<AppState>,
    auth: AuthUser,
    Query(query): Query<MonthDaysQuery>,
) -> AppResult<Json<MonthDaysResponse>> {
    let year = query.year.clamp(2020, 2100);
    let month = query.month.clamp(1, 12);
    let start = NaiveDate::from_ymd_opt(year, month, 1)
        .ok_or_else(|| AppError::validation("Mês inválido.", Some("month")))?;
    let next_month = if month == 12 {
        NaiveDate::from_ymd_opt(year + 1, 1, 1)
    } else {
        NaiveDate::from_ymd_opt(year, month + 1, 1)
    }
    .ok_or_else(|| AppError::validation("Mês inválido.", Some("month")))?;

    let rows: Vec<(NaiveDate,)> = sqlx::query_as(
        r#"
        SELECT DISTINCT log_date
        FROM diary_entries
        WHERE user_id = $1 AND deleted_at IS NULL AND log_date >= $2 AND log_date < $3
        ORDER BY log_date ASC
        "#,
    )
    .bind(auth.user_id)
    .bind(start)
    .bind(next_month)
    .fetch_all(&state.pool)
    .await?;

    Ok(Json(MonthDaysResponse {
        year,
        month,
        logged_dates: rows.into_iter().map(|(d,)| d).collect(),
    }))
}

pub async fn get_diary_day(
    State(state): State<AppState>,
    auth: AuthUser,
    Query(query): Query<DiaryQuery>,
) -> AppResult<Json<DiaryDayResponse>> {
    let date = query.date.unwrap_or_else(|| Utc::now().date_naive());

    let profile: (i32, Option<i32>, Decimal, Decimal, Decimal, i32, bool) = sqlx::query_as(
        r#"
        SELECT daily_kcal_target, weekend_kcal_target, protein_g_target, carbs_g_target, fat_g_target,
               water_ml_target, add_exercise_to_goal
        FROM user_profiles
        WHERE user_id = $1
        "#,
    )
    .bind(auth.user_id)
    .fetch_optional(&state.pool)
    .await?
    .ok_or_else(|| AppError::unauthorized("Conta não encontrada."))?;

    let (base_kcal_target, weekend_kcal_target, prot_t, carb_t, fat_t, water_target_ml, add_exercise_to_goal) =
        profile;
    let is_weekend = matches!(date.weekday(), chrono::Weekday::Sat | chrono::Weekday::Sun);
    let daily_kcal_target = if is_weekend {
        weekend_kcal_target.unwrap_or(base_kcal_target)
    } else {
        base_kcal_target
    };
    let protein_target_g: f64 = prot_t.try_into().unwrap_or(140.0);
    let carbs_target_g: f64 = carb_t.try_into().unwrap_or(210.0);
    let fat_target_g: f64 = fat_t.try_into().unwrap_or(62.0);

    let slots: Vec<(Uuid, String, String, i16, bool)> = sqlx::query_as(
        r#"
        SELECT id, slug, name, sort_order, is_archived
        FROM user_meal_slots
        WHERE user_id = $1
        ORDER BY sort_order ASC, name ASC
        "#,
    )
    .bind(auth.user_id)
    .fetch_all(&state.pool)
    .await?;

    let entry_rows: Vec<EntryRow> = sqlx::query_as(
        r#"
        SELECT id, meal_slot_id, food_id, food_name_snap, serving_label,
               quantity, grams_total, kcal, protein_g, carbs_g, fat_g, fiber_g, sodium_mg
        FROM diary_entries
        WHERE user_id = $1 AND log_date = $2 AND deleted_at IS NULL
        ORDER BY created_at ASC
        "#,
    )
    .bind(auth.user_id)
    .bind(date)
    .fetch_all(&state.pool)
    .await?;

    let (water_ml,): (i64,) = sqlx::query_as(
        "SELECT COALESCE(SUM(amount_ml), 0) FROM water_logs WHERE user_id = $1 AND log_date = $2",
    )
    .bind(auth.user_id)
    .bind(date)
    .fetch_one(&state.pool)
    .await?;

    let ex_rows: Vec<(Uuid, String, Option<i16>, i32, String)> = sqlx::query_as(
        r#"
        SELECT id, activity_name, duration_min, kcal_burned, source
        FROM exercise_logs
        WHERE user_id = $1 AND log_date = $2 AND deleted_at IS NULL
        ORDER BY created_at ASC
        "#,
    )
    .bind(auth.user_id)
    .bind(date)
    .fetch_all(&state.pool)
    .await?;

    let exercise_kcal: i32 = ex_rows.iter().map(|r| r.3).sum();
    let exercises: Vec<ExerciseItemDto> = ex_rows
        .into_iter()
        .map(|(id, activity_name, duration_min, kcal_burned, source)| ExerciseItemDto {
            id,
            activity_name,
            duration_min,
            kcal_burned,
            source,
        })
        .collect();

    let mut meals: Vec<MealSlotDto> = slots
        .into_iter()
        .map(|(id, slug, name, sort_order, is_archived)| MealSlotDto {
            id,
            slug,
            name,
            sort_order,
            is_archived,
            total_kcal: 0.0,
            total_protein_g: 0.0,
            total_carbs_g: 0.0,
            total_fat_g: 0.0,
            entries: Vec::new(),
        })
        .collect();

    let mut consumed_kcal = 0.0;
    let mut protein_g = 0.0;
    let mut carbs_g = 0.0;
    let mut fat_g = 0.0;
    let mut fiber_g = 0.0;
    let mut sodium_mg = 0.0;

    for row in entry_rows {
        let kcal: f64 = row.kcal.try_into().unwrap_or(0.0);
        let p: f64 = row.protein_g.try_into().unwrap_or(0.0);
        let c: f64 = row.carbs_g.try_into().unwrap_or(0.0);
        let f: f64 = row.fat_g.try_into().unwrap_or(0.0);
        let fib: f64 = row.fiber_g.try_into().unwrap_or(0.0);
        let sod: f64 = row.sodium_mg.try_into().unwrap_or(0.0);

        consumed_kcal += kcal;
        protein_g += p;
        carbs_g += c;
        fat_g += f;
        fiber_g += fib;
        sodium_mg += sod;

        let dto = DiaryEntryDto {
            id: row.id,
            meal_slot_id: row.meal_slot_id,
            food_id: row.food_id,
            food_name: row.food_name_snap,
            serving_label: row.serving_label,
            quantity: row.quantity.try_into().unwrap_or(1.0),
            grams_total: row.grams_total.try_into().unwrap_or(100.0),
            kcal,
            protein_g: p,
            carbs_g: c,
            fat_g: f,
            fiber_g: fib,
            sodium_mg: sod,
        };

        if let Some(slot) = meals.iter_mut().find(|m| m.id == row.meal_slot_id) {
            slot.total_kcal += kcal;
            slot.total_protein_g += p;
            slot.total_carbs_g += c;
            slot.total_fat_g += f;
            slot.entries.push(dto);
        }
    }

    let effective_kcal_target = if add_exercise_to_goal {
        daily_kcal_target + exercise_kcal
    } else {
        daily_kcal_target
    };
    let remaining_kcal = (f64::from(effective_kcal_target) - consumed_kcal).round();

    // Weekly strip centered on Monday..Sunday of selected date's week
    let days_from_mon = i64::from(date.weekday().num_days_from_monday());
    let monday = date - Duration::days(days_from_mon);
    let sunday = monday + Duration::days(6);

    let week_totals: Vec<(NaiveDate, Decimal)> = sqlx::query_as(
        r#"
        SELECT log_date, COALESCE(SUM(kcal), 0)
        FROM diary_entries
        WHERE user_id = $1 AND deleted_at IS NULL AND log_date BETWEEN $2 AND $3
        GROUP BY log_date
        "#,
    )
    .bind(auth.user_id)
    .bind(monday)
    .bind(sunday)
    .fetch_all(&state.pool)
    .await?;

    let mut week_days = Vec::with_capacity(7);
    for i in 0..7 {
        let d = monday + Duration::days(i);
        let day_kcal: f64 = week_totals
            .iter()
            .find(|(dt, _)| *dt == d)
            .and_then(|(_, k)| (*k).try_into().ok())
            .unwrap_or(0.0);
        week_days.push(WeekDayDot {
            date: d,
            day_label: pt_weekday_short(d.weekday()),
            day_num: d.day(),
            has_logs: day_kcal > 0.0,
            on_target: day_kcal > 0.0 && day_kcal <= f64::from(daily_kcal_target) * 1.05,
        });
    }

    let streak_days = compute_streak_days(&state, auth.user_id, date).await?;

    // F31 — Insight prático e sem julgamento
    let insight = if consumed_kcal > 0.0 {
        let prot_missing = (protein_target_g - protein_g).round();
        if prot_missing >= 15.0 && remaining_kcal > 100.0 {
            Some(format!(
                "Faltam {prot_missing:.0} g de proteína para sua meta de hoje."
            ))
        } else if remaining_kcal < 0.0 {
            Some(format!(
                "Você passou {:.0} kcal da meta hoje — tudo certo, amanhã segue no ritmo.",
                remaining_kcal.abs()
            ))
        } else {
            None
        }
    } else {
        None
    };

    Ok(Json(DiaryDayResponse {
        date,
        daily_kcal_target,
        effective_kcal_target,
        consumed_kcal: consumed_kcal.round(),
        exercise_kcal,
        remaining_kcal,
        add_exercise_to_goal,
        protein_g: (protein_g * 10.0).round() / 10.0,
        protein_target_g,
        carbs_g: (carbs_g * 10.0).round() / 10.0,
        carbs_target_g,
        fat_g: (fat_g * 10.0).round() / 10.0,
        fat_target_g,
        fiber_g: (fiber_g * 10.0).round() / 10.0,
        sodium_mg: sodium_mg.round(),
        water_ml: i32::try_from(water_ml.max(0)).unwrap_or(0),
        water_target_ml,
        streak_days,
        insight,
        week_days,
        meals,
        exercises,
    }))
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CreateDiaryEntryInput {
    pub id: Option<Uuid>,
    pub log_date: NaiveDate,
    /// Sem conta, o app usa refeições padrão com identificador próprio (`slot-lunch`): nesse caso
    /// vale o `meal_slug`.
    #[serde(default, deserialize_with = "uuid_or_none")]
    pub meal_slot_id: Option<Uuid>,
    pub meal_slug: Option<String>,
    pub food_id: Option<Uuid>,
    pub food_name: Option<String>,
    pub serving_label: String,
    pub quantity: f64,
    pub grams_total: f64,
    pub kcal: Option<f64>,
    pub protein_g: Option<f64>,
    pub carbs_g: Option<f64>,
    pub fat_g: Option<f64>,
    pub fiber_g: Option<f64>,
    pub sodium_mg: Option<f64>,
}

fn uuid_or_none<'de, D: serde::Deserializer<'de>>(deserializer: D) -> Result<Option<Uuid>, D::Error> {
    let raw: Option<String> = Option::deserialize(deserializer)?;
    Ok(raw.and_then(|value| Uuid::parse_str(&value).ok()))
}

type EntryValues = (String, f64, f64, f64, f64, f64, f64);

/// Nome e nutrientes enviados pelo aparelho, para itens sem alimento cadastrado.
fn snapshot_values(input: &CreateDiaryEntryInput) -> AppResult<EntryValues> {
    let name = input
        .food_name
        .as_deref()
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .ok_or_else(|| {
            AppError::validation("Informe o alimento ou nome do item.", Some("foodName"))
        })?
        .chars()
        .take(160)
        .collect();
    let value = |v: Option<f64>| v.unwrap_or(0.0).max(0.0);
    Ok((
        name,
        value(input.kcal),
        value(input.protein_g),
        value(input.carbs_g),
        value(input.fat_g),
        value(input.fiber_g),
        value(input.sodium_mg),
    ))
}

async fn find_meal_slot(
    state: &AppState,
    user_id: Uuid,
    id: Option<Uuid>,
    slug: Option<&str>,
) -> AppResult<Uuid> {
    sqlx::query_scalar(
        r#"
        SELECT id FROM user_meal_slots
        WHERE user_id = $1 AND (id = $2 OR (slug = $3 AND slug <> 'custom'))
        ORDER BY (id = $2) IS TRUE DESC
        LIMIT 1
        "#,
    )
    .bind(user_id)
    .bind(id)
    .bind(slug)
    .fetch_optional(&state.pool)
    .await?
    .ok_or_else(|| AppError::not_found("MEAL_SLOT_NOT_FOUND", "Refeição não encontrada."))
}

fn valid_meal_name(raw: &str) -> AppResult<String> {
    let name = raw.trim();
    if name.is_empty() || name.chars().count() > 40 {
        return Err(AppError::validation(
            "Informe o nome da refeição (até 40 caracteres).",
            Some("name"),
        ));
    }
    Ok(name.to_string())
}

pub async fn insert_diary_entry_core(
    state: &AppState,
    user_id: Uuid,
    input: &CreateDiaryEntryInput,
) -> AppResult<DiaryEntryDto> {
    if !input.grams_total.is_finite() || input.grams_total <= 0.0 || input.grams_total > 10_000.0 {
        return Err(AppError::validation(
            "Informe uma quantidade válida maior que zero.",
            Some("gramsTotal"),
        ));
    }
    if !input.quantity.is_finite() || input.quantity <= 0.0 || input.quantity > 1000.0 {
        return Err(AppError::validation(
            "Informe uma porção válida maior que zero.",
            Some("quantity"),
        ));
    }

    let meal_slot_id =
        find_meal_slot(state, user_id, input.meal_slot_id, input.meal_slug.as_deref()).await?;

    let has_snapshot = input.kcal.is_some()
        && input.food_name.as_deref().is_some_and(|name| !name.trim().is_empty());
    let mut food_id = input.food_id;
    let (food_name, kcal, protein_g, carbs_g, fat_g, fiber_g, sodium_mg) = 'values: {
        if let Some(fid) = food_id {
            let food: Option<(String, Decimal, Decimal, Decimal, Decimal, Decimal, Decimal)> =
                sqlx::query_as(
                    r#"
                    SELECT name, kcal_per_100, protein_per_100, carbs_per_100,
                           fat_per_100, fiber_per_100, sodium_mg_per_100
                    FROM foods
                    WHERE id = $1 AND (source <> 'private' OR created_by = $2)
                    "#,
                )
                .bind(fid)
                .bind(user_id)
                .fetch_optional(&state.pool)
                .await?;

            if food.is_none() && !has_snapshot {
                return Err(AppError::not_found(
                    "FOOD_NOT_FOUND",
                    "Alimento não encontrado.",
                ));
            }
            // O alimento pode não existir mais no servidor. Os valores vieram junto: melhor
            // registrar a refeição sem o vínculo do que perdê-la.
            let Some((name, k100, p100, c100, f100, fib100, sod100)) = food else {
                food_id = None;
                break 'values snapshot_values(input)?;
            };
            let ratio = input.grams_total / 100.0;
            let k: f64 = k100.try_into().unwrap_or(0.0);
            let p: f64 = p100.try_into().unwrap_or(0.0);
            let c: f64 = c100.try_into().unwrap_or(0.0);
            let f: f64 = f100.try_into().unwrap_or(0.0);
            let fib: f64 = fib100.try_into().unwrap_or(0.0);
            let sod: f64 = sod100.try_into().unwrap_or(0.0);

            // Track user frequency for smart search boost & recents (F10, F11)
            let _ = sqlx::query(
                r#"
                INSERT INTO user_food_preferences (user_id, food_id, is_favorite, use_count, last_used_at)
                VALUES ($1, $2, false, 1, now())
                ON CONFLICT (user_id, food_id)
                DO UPDATE SET use_count = user_food_preferences.use_count + 1, last_used_at = now()
                "#,
            )
            .bind(user_id)
            .bind(fid)
            .execute(&state.pool)
            .await;

            (
                name,
                (k * ratio * 100.0).round() / 100.0,
                (p * ratio * 100.0).round() / 100.0,
                (c * ratio * 100.0).round() / 100.0,
                (f * ratio * 100.0).round() / 100.0,
                (fib * ratio * 100.0).round() / 100.0,
                (sod * ratio * 100.0).round() / 100.0,
            )
        } else {
            snapshot_values(input)?
        }
    };

    let entry_id = input.id.unwrap_or_else(Uuid::now_v7);
    let serving_label: String = input.serving_label.trim().chars().take(60).collect();

    sqlx::query(
        r#"
        INSERT INTO diary_entries (
            id, user_id, log_date, meal_slot_id, food_id,
            food_name_snap, serving_label, quantity, grams_total,
            kcal, protein_g, carbs_g, fat_g, fiber_g, sodium_mg
        )
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15)
        ON CONFLICT (id) DO NOTHING
        "#,
    )
    .bind(entry_id)
    .bind(user_id)
    .bind(input.log_date)
    .bind(meal_slot_id)
    .bind(food_id)
    .bind(&food_name)
    .bind(&serving_label)
    .bind(Decimal::try_from(input.quantity).unwrap_or(Decimal::ONE))
    .bind(Decimal::try_from(input.grams_total).unwrap_or(Decimal::from(100)))
    .bind(Decimal::try_from(kcal).unwrap_or(Decimal::ZERO))
    .bind(Decimal::try_from(protein_g).unwrap_or(Decimal::ZERO))
    .bind(Decimal::try_from(carbs_g).unwrap_or(Decimal::ZERO))
    .bind(Decimal::try_from(fat_g).unwrap_or(Decimal::ZERO))
    .bind(Decimal::try_from(fiber_g).unwrap_or(Decimal::ZERO))
    .bind(Decimal::try_from(sodium_mg).unwrap_or(Decimal::ZERO))
    .execute(&state.pool)
    .await?;

    Ok(DiaryEntryDto {
        id: entry_id,
        meal_slot_id,
        food_id,
        food_name,
        serving_label,
        quantity: input.quantity,
        grams_total: input.grams_total,
        kcal,
        protein_g,
        carbs_g,
        fat_g,
        fiber_g,
        sodium_mg,
    })
}

pub async fn create_entry(
    State(state): State<AppState>,
    auth: AuthUser,
    headers: HeaderMap,
    Json(input): Json<CreateDiaryEntryInput>,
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

    match insert_diary_entry_core(&state, auth.user_id, &input).await {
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

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct UpdateDiaryEntryInput {
    pub serving_label: Option<String>,
    pub quantity: f64,
    pub grams_total: f64,
}

pub async fn update_entry(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(entry_id): Path<Uuid>,
    Json(input): Json<UpdateDiaryEntryInput>,
) -> AppResult<Json<DiaryEntryDto>> {
    if !input.grams_total.is_finite() || input.grams_total <= 0.0 || input.grams_total > 10_000.0 {
        return Err(AppError::validation(
            "Informe uma porção válida maior que zero.",
            Some("gramsTotal"),
        ));
    }

    let current: Option<EntryRow> = sqlx::query_as(
        r#"
        SELECT id, meal_slot_id, food_id, food_name_snap, serving_label,
               quantity, grams_total, kcal, protein_g, carbs_g, fat_g, fiber_g, sodium_mg
        FROM diary_entries
        WHERE id = $1 AND user_id = $2 AND deleted_at IS NULL
        "#,
    )
    .bind(entry_id)
    .bind(auth.user_id)
    .fetch_optional(&state.pool)
    .await?;

    let Some(cur) = current else {
        return Err(AppError::not_found(
            "ENTRY_NOT_FOUND",
            "Registro alimentar não encontrado.",
        ));
    };

    let old_grams: f64 = f64::try_from(cur.grams_total).unwrap_or(100.0).max(0.01);
    let scale = input.grams_total / old_grams;
    let kcal = (f64::try_from(cur.kcal).unwrap_or(0.0) * scale * 100.0).round() / 100.0;
    let protein_g = (f64::try_from(cur.protein_g).unwrap_or(0.0) * scale * 100.0).round() / 100.0;
    let carbs_g = (f64::try_from(cur.carbs_g).unwrap_or(0.0) * scale * 100.0).round() / 100.0;
    let fat_g = (f64::try_from(cur.fat_g).unwrap_or(0.0) * scale * 100.0).round() / 100.0;
    let fiber_g = (f64::try_from(cur.fiber_g).unwrap_or(0.0) * scale * 100.0).round() / 100.0;
    let sodium_mg = (f64::try_from(cur.sodium_mg).unwrap_or(0.0) * scale * 100.0).round() / 100.0;
    let serving_label = input
        .serving_label
        .map(|s| s.trim().chars().take(60).collect::<String>())
        .filter(|s| !s.is_empty())
        .unwrap_or(cur.serving_label);

    sqlx::query(
        r#"
        UPDATE diary_entries
        SET serving_label = $3, quantity = $4, grams_total = $5,
            kcal = $6, protein_g = $7, carbs_g = $8, fat_g = $9,
            fiber_g = $10, sodium_mg = $11, updated_at = now()
        WHERE id = $1 AND user_id = $2
        "#,
    )
    .bind(entry_id)
    .bind(auth.user_id)
    .bind(&serving_label)
    .bind(Decimal::try_from(input.quantity.max(0.01)).unwrap_or(Decimal::ONE))
    .bind(Decimal::try_from(input.grams_total).unwrap_or(Decimal::from(100)))
    .bind(Decimal::try_from(kcal).unwrap_or(Decimal::ZERO))
    .bind(Decimal::try_from(protein_g).unwrap_or(Decimal::ZERO))
    .bind(Decimal::try_from(carbs_g).unwrap_or(Decimal::ZERO))
    .bind(Decimal::try_from(fat_g).unwrap_or(Decimal::ZERO))
    .bind(Decimal::try_from(fiber_g).unwrap_or(Decimal::ZERO))
    .bind(Decimal::try_from(sodium_mg).unwrap_or(Decimal::ZERO))
    .execute(&state.pool)
    .await?;

    Ok(Json(DiaryEntryDto {
        id: cur.id,
        meal_slot_id: cur.meal_slot_id,
        food_id: cur.food_id,
        food_name: cur.food_name_snap,
        serving_label,
        quantity: input.quantity,
        grams_total: input.grams_total,
        kcal,
        protein_g,
        carbs_g,
        fat_g,
        fiber_g,
        sodium_mg,
    }))
}

pub async fn delete_entry(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(entry_id): Path<Uuid>,
) -> AppResult<StatusCode> {
    sqlx::query(
        "UPDATE diary_entries SET deleted_at = now(), updated_at = now() WHERE id = $1 AND user_id = $2 AND deleted_at IS NULL",
    )
    .bind(entry_id)
    .bind(auth.user_id)
    .execute(&state.pool)
    .await?;
    Ok(StatusCode::NO_CONTENT)
}

/// F06 — Desfazer exclusão (soft delete restore)
pub async fn restore_entry(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(entry_id): Path<Uuid>,
) -> AppResult<StatusCode> {
    let res = sqlx::query(
        "UPDATE diary_entries SET deleted_at = NULL, updated_at = now() WHERE id = $1 AND user_id = $2 AND deleted_at IS NOT NULL",
    )
    .bind(entry_id)
    .bind(auth.user_id)
    .execute(&state.pool)
    .await?;
    if res.rows_affected() == 0 {
        return Err(AppError::not_found(
            "ENTRY_NOT_FOUND",
            "Item não encontrado para restaurar.",
        ));
    }
    Ok(StatusCode::OK)
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CopyMealInput {
    pub from_date: NaiveDate,
    pub from_meal_slot_id: Uuid,
    pub to_date: NaiveDate,
    pub to_meal_slot_id: Uuid,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct CopyMealResp {
    pub copied_count: usize,
}

/// F06 — Copiar refeição de outro dia
pub async fn copy_meal(
    State(state): State<AppState>,
    auth: AuthUser,
    Json(input): Json<CopyMealInput>,
) -> AppResult<Json<CopyMealResp>> {
    let source_rows: Vec<EntryRow> = sqlx::query_as(
        r#"
        SELECT id, meal_slot_id, food_id, food_name_snap, serving_label,
               quantity, grams_total, kcal, protein_g, carbs_g, fat_g, fiber_g, sodium_mg
        FROM diary_entries
        WHERE user_id = $1 AND log_date = $2 AND meal_slot_id = $3 AND deleted_at IS NULL
        ORDER BY created_at ASC
        "#,
    )
    .bind(auth.user_id)
    .bind(input.from_date)
    .bind(input.from_meal_slot_id)
    .fetch_all(&state.pool)
    .await?;

    let mut copied = 0usize;
    for r in source_rows {
        sqlx::query(
            r#"
            INSERT INTO diary_entries (
                id, user_id, log_date, meal_slot_id, food_id,
                food_name_snap, serving_label, quantity, grams_total,
                kcal, protein_g, carbs_g, fat_g, fiber_g, sodium_mg
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15)
            "#,
        )
        .bind(Uuid::now_v7())
        .bind(auth.user_id)
        .bind(input.to_date)
        .bind(input.to_meal_slot_id)
        .bind(r.food_id)
        .bind(&r.food_name_snap)
        .bind(&r.serving_label)
        .bind(r.quantity)
        .bind(r.grams_total)
        .bind(r.kcal)
        .bind(r.protein_g)
        .bind(r.carbs_g)
        .bind(r.fat_g)
        .bind(r.fiber_g)
        .bind(r.sodium_mg)
        .execute(&state.pool)
        .await?;
        copied += 1;
    }

    Ok(Json(CopyMealResp {
        copied_count: copied,
    }))
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CreateMealSlotInput {
    pub id: Option<Uuid>,
    pub name: String,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct MealSlotMetaDto {
    pub id: Uuid,
    pub slug: String,
    pub name: String,
    pub sort_order: i16,
}

/// F03 — Criar refeição personalizada (ex.: Pré-treino, Ceia)
pub async fn create_meal_slot(
    State(state): State<AppState>,
    auth: AuthUser,
    Json(input): Json<CreateMealSlotInput>,
) -> AppResult<(StatusCode, Json<MealSlotMetaDto>)> {
    let name = valid_meal_name(&input.name)?;

    let (max_order,): (Option<i16>,) =
        sqlx::query_as("SELECT MAX(sort_order) FROM user_meal_slots WHERE user_id = $1")
            .bind(auth.user_id)
            .fetch_one(&state.pool)
            .await?;

    let sort_order = max_order.unwrap_or(4).saturating_add(1);
    let slug = "custom".to_string();
    let id = input.id.unwrap_or_else(Uuid::now_v7);

    sqlx::query(
        "INSERT INTO user_meal_slots (id, user_id, slug, name, sort_order) VALUES ($1, $2, $3, $4, $5) ON CONFLICT (id) DO NOTHING",
    )
    .bind(id)
    .bind(auth.user_id)
    .bind(&slug)
    .bind(&name)
    .bind(sort_order)
    .execute(&state.pool)
    .await?;

    Ok((
        StatusCode::CREATED,
        Json(MealSlotMetaDto {
            id,
            slug,
            name,
            sort_order,
        }),
    ))
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct RenameMealSlotInput {
    #[serde(default, deserialize_with = "uuid_or_none")]
    pub meal_slot_id: Option<Uuid>,
    pub meal_slug: Option<String>,
    pub name: String,
}

/// F03 — Renomear refeição. O ícone e os registros continuam os mesmos.
pub async fn rename_meal_slot(
    state: &AppState,
    user_id: Uuid,
    input: &RenameMealSlotInput,
) -> AppResult<MealSlotMetaDto> {
    let name = valid_meal_name(&input.name)?;
    let id = find_meal_slot(state, user_id, input.meal_slot_id, input.meal_slug.as_deref()).await?;
    let (slug, sort_order): (String, i16) = sqlx::query_as(
        "UPDATE user_meal_slots SET name = $3 WHERE id = $1 AND user_id = $2 RETURNING slug, sort_order",
    )
    .bind(id)
    .bind(user_id)
    .bind(&name)
    .fetch_one(&state.pool)
    .await?;
    Ok(MealSlotMetaDto { id, slug, name, sort_order })
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ArchiveMealSlotInput {
    #[serde(default, deserialize_with = "uuid_or_none")]
    pub meal_slot_id: Option<Uuid>,
    pub meal_slug: Option<String>,
    pub is_archived: bool,
}

/// F03 — Apagar ou trazer de volta uma refeição. Os alimentos já registrados nela continuam nos dias deles.
pub async fn archive_meal_slot(
    state: &AppState,
    user_id: Uuid,
    input: &ArchiveMealSlotInput,
) -> AppResult<Uuid> {
    let id = find_meal_slot(state, user_id, input.meal_slot_id, input.meal_slug.as_deref()).await?;
    sqlx::query("UPDATE user_meal_slots SET is_archived = $3 WHERE id = $1 AND user_id = $2")
        .bind(id)
        .bind(user_id)
        .bind(input.is_archived)
        .execute(&state.pool)
        .await?;
    Ok(id)
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct MealSlotRef {
    #[serde(default, deserialize_with = "uuid_or_none")]
    pub meal_slot_id: Option<Uuid>,
    pub meal_slug: Option<String>,
}

#[derive(Debug, Deserialize)]
pub struct ReorderMealSlotsInput {
    pub meals: Vec<MealSlotRef>,
}

/// F03 — Nova ordem das refeições. As que não vieram na lista (criadas em outro aparelho) ficam no fim.
pub async fn reorder_meal_slots(
    state: &AppState,
    user_id: Uuid,
    input: &ReorderMealSlotsInput,
) -> AppResult<u64> {
    if input.meals.is_empty() || input.meals.len() > 200 {
        return Err(AppError::validation("Informe a ordem das refeições.", Some("meals")));
    }
    let ids: Vec<Option<Uuid>> = input.meals.iter().map(|m| m.meal_slot_id).collect();
    let slugs: Vec<Option<&str>> = input.meals.iter().map(|m| m.meal_slug.as_deref()).collect();
    let res = sqlx::query(
        r#"
        WITH wanted AS (
            SELECT s.id, MIN(w.pos) AS pos
            FROM unnest($2::uuid[], $3::text[]) WITH ORDINALITY AS w(id, slug, pos)
            JOIN user_meal_slots s
              ON s.user_id = $1 AND (s.id = w.id OR (s.slug = w.slug AND s.slug <> 'custom'))
            GROUP BY s.id
        ), ranked AS (
            SELECT s.id, row_number() OVER (ORDER BY w.pos NULLS LAST, s.sort_order, s.name) AS pos
            FROM user_meal_slots s
            LEFT JOIN wanted w ON w.id = s.id
            WHERE s.user_id = $1
        )
        UPDATE user_meal_slots s SET sort_order = r.pos::smallint
        FROM ranked r
        WHERE s.id = r.id
        "#,
    )
    .bind(user_id)
    .bind(ids)
    .bind(slugs)
    .execute(&state.pool)
    .await?;
    Ok(res.rows_affected())
}

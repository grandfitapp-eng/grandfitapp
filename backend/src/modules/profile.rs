use axum::Json;
use axum::extract::{Path, State};
use axum::http::StatusCode;
use chrono::{Datelike, NaiveDate, Utc};
use rust_decimal::Decimal;
use serde::{Deserialize, Serialize};
use sqlx::FromRow;
use uuid::Uuid;

use crate::error::{AppError, AppResult};
use crate::modules::auth::AuthUser;
use crate::modules::diary::compute_streak_days;
use crate::state::AppState;

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CalculatedTargets {
    pub tmb: i32,
    pub tdee: i32,
    pub daily_kcal_target: i32,
    pub protein_g_target: f64,
    pub carbs_g_target: f64,
    pub fat_g_target: f64,
    pub water_ml_target: i32,
}

/// F25 — Mifflin-St Jeor TMB/TDEE + meta de proteína em g/kg e água em 35ml/kg
pub fn calculate_tmb_tdee(
    sex: &str,
    age_years: i32,
    height_cm: f64,
    weight_kg: f64,
    activity_level: &str,
    goal_type: &str,
) -> CalculatedTargets {
    let base = 10.0 * weight_kg + 6.25 * height_cm - 5.0 * f64::from(age_years.clamp(14, 100));
    let tmb_f = if sex == "female" { base - 161.0 } else { base + 5.0 };
    let tmb = (tmb_f.round() as i32).max(1000);

    let factor = match activity_level {
        "sedentary" => 1.2,
        "light" => 1.375,
        "moderate" => 1.55,
        "active" => 1.725,
        "very_active" => 1.9,
        _ => 1.55,
    };
    let tdee = ((f64::from(tmb) * factor).round() as i32).max(1200);

    let min_kcal = if sex == "female" { 1200 } else { 1500 };
    let daily_kcal = match goal_type {
        "lose" => (tdee - 410).max(min_kcal),
        "gain" => (tdee + 300).min(6000),
        _ => tdee,
    };

    let protein_per_kg = match goal_type {
        "lose" => 1.9,
        "gain" => 1.8,
        _ => 1.6,
    };
    let protein_g = (weight_kg * protein_per_kg).clamp(60.0, 260.0).round();
    let fat_g = ((f64::from(daily_kcal) * 0.28) / 9.0).clamp(35.0, 140.0).round();
    let remaining_kcal = (f64::from(daily_kcal) - protein_g * 4.0 - fat_g * 9.0).max(160.0);
    let carbs_g = (remaining_kcal / 4.0).round();
    let water_ml = (((weight_kg * 35.0) / 50.0).round() as i32 * 50).clamp(1500, 5000);

    CalculatedTargets {
        tmb,
        tdee,
        daily_kcal_target: daily_kcal,
        protein_g_target: protein_g,
        carbs_g_target: carbs_g,
        fat_g_target: fat_g,
        water_ml_target: water_ml,
    }
}

fn age_from_birth_date(birth_date: NaiveDate) -> i32 {
    let today = Utc::now().date_naive();
    let mut years = today.year() - birth_date.year();
    if (today.month(), today.day()) < (birth_date.month(), birth_date.day()) {
        years -= 1;
    }
    years.clamp(14, 100)
}

#[derive(Debug, FromRow)]
struct ProfileRow {
    display_name: String,
    email: String,
    theme_preference: String,
    sex: String,
    birth_date: NaiveDate,
    height_cm: Decimal,
    current_weight_kg: Decimal,
    activity_level: String,
    goal_type: String,
    target_weight_kg: Option<Decimal>,
    daily_kcal_target: i32,
    weekend_kcal_target: Option<i32>,
    protein_g_target: Decimal,
    carbs_g_target: Decimal,
    fat_g_target: Decimal,
    water_ml_target: i32,
    add_exercise_to_goal: bool,
    onboarding_completed: bool,
    social_privacy: String,
    bio: Option<String>,
    training_days_per_week: Option<i16>,
    daily_routine: Option<String>,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct ProfileDto {
    pub display_name: String,
    pub email: String,
    pub theme_preference: String,
    pub sex: String,
    pub birth_date: NaiveDate,
    pub age: i32,
    pub height_cm: f64,
    pub current_weight_kg: f64,
    pub activity_level: String,
    pub goal_type: String,
    pub target_weight_kg: Option<f64>,
    pub tmb: i32,
    pub tdee: i32,
    pub daily_kcal_target: i32,
    pub weekend_kcal_target: Option<i32>,
    pub protein_g_target: f64,
    pub carbs_g_target: f64,
    pub fat_g_target: f64,
    pub water_ml_target: i32,
    pub add_exercise_to_goal: bool,
    pub onboarding_completed: bool,
    pub social_privacy: String,
    pub bio: Option<String>,
    /// Nulos até a pessoa responder à primeira configuração.
    pub training_days_per_week: Option<i16>,
    pub daily_routine: Option<String>,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct UpdateProfileInput {
    pub display_name: Option<String>,
    pub theme_preference: Option<String>,
    pub sex: Option<String>,
    pub birth_date: Option<NaiveDate>,
    pub height_cm: Option<f64>,
    pub current_weight_kg: Option<f64>,
    pub activity_level: Option<String>,
    pub goal_type: Option<String>,
    pub target_weight_kg: Option<f64>,
    pub daily_kcal_target: Option<i32>,
    pub weekend_kcal_target: Option<Option<i32>>,
    pub protein_g_target: Option<f64>,
    pub carbs_g_target: Option<f64>,
    pub fat_g_target: Option<f64>,
    pub water_ml_target: Option<i32>,
    pub add_exercise_to_goal: Option<bool>,
    pub onboarding_completed: Option<bool>,
    pub social_privacy: Option<String>,
    pub bio: Option<String>,
    pub training_days_per_week: Option<i16>,
    pub daily_routine: Option<String>,
    pub recalculate: Option<bool>,
}

async fn load_profile(state: &AppState, user_id: uuid::Uuid) -> AppResult<ProfileDto> {
    let row: ProfileRow = sqlx::query_as(
        r#"
        SELECT u.display_name, u.email, u.theme_preference,
               p.sex, p.birth_date, p.height_cm, p.current_weight_kg,
               p.activity_level, p.goal_type, p.target_weight_kg,
               p.daily_kcal_target, p.weekend_kcal_target, p.protein_g_target, p.carbs_g_target, p.fat_g_target,
               p.water_ml_target, p.add_exercise_to_goal, p.onboarding_completed, p.social_privacy, p.bio,
               p.training_days_per_week, p.daily_routine
        FROM users u
        JOIN user_profiles p ON p.user_id = u.id
        WHERE u.id = $1 AND u.deleted_at IS NULL
        "#,
    )
    .bind(user_id)
    .fetch_optional(&state.pool)
    .await?
    .ok_or_else(|| AppError::not_found("PROFILE_NOT_FOUND", "Perfil não encontrado."))?;

    let age = age_from_birth_date(row.birth_date);
    let height_cm: f64 = row.height_cm.try_into().unwrap_or(175.0);
    let current_weight_kg: f64 = row.current_weight_kg.try_into().unwrap_or(75.0);
    let calc = calculate_tmb_tdee(
        &row.sex,
        age,
        height_cm,
        current_weight_kg,
        &row.activity_level,
        &row.goal_type,
    );

    Ok(ProfileDto {
        display_name: row.display_name,
        email: row.email,
        theme_preference: row.theme_preference,
        sex: row.sex,
        birth_date: row.birth_date,
        age,
        height_cm,
        current_weight_kg,
        activity_level: row.activity_level,
        goal_type: row.goal_type,
        target_weight_kg: row.target_weight_kg.and_then(|d| d.try_into().ok()),
        tmb: calc.tmb,
        tdee: calc.tdee,
        daily_kcal_target: row.daily_kcal_target,
        weekend_kcal_target: row.weekend_kcal_target,
        protein_g_target: row.protein_g_target.try_into().unwrap_or(140.0),
        carbs_g_target: row.carbs_g_target.try_into().unwrap_or(210.0),
        fat_g_target: row.fat_g_target.try_into().unwrap_or(62.0),
        water_ml_target: row.water_ml_target,
        add_exercise_to_goal: row.add_exercise_to_goal,
        onboarding_completed: row.onboarding_completed,
        social_privacy: row.social_privacy,
        bio: row.bio,
        training_days_per_week: row.training_days_per_week,
        daily_routine: row.daily_routine,
    })
}

pub async fn get_profile(
    State(state): State<AppState>,
    auth: AuthUser,
) -> AppResult<Json<ProfileDto>> {
    Ok(Json(load_profile(&state, auth.user_id).await?))
}

pub async fn update_profile(
    State(state): State<AppState>,
    auth: AuthUser,
    Json(input): Json<UpdateProfileInput>,
) -> AppResult<Json<ProfileDto>> {
    let current = load_profile(&state, auth.user_id).await?;

    let display_name = input
        .display_name
        .map(|s| s.trim().to_string())
        .filter(|s| !s.is_empty())
        .unwrap_or(current.display_name);
    if display_name.chars().count() > 80 {
        return Err(AppError::validation("Nome muito longo.", Some("displayName")));
    }

    let theme_preference = input.theme_preference.unwrap_or(current.theme_preference);
    if !matches!(theme_preference.as_str(), "system" | "light" | "dark") {
        return Err(AppError::validation(
            "Tema inválido (use system, light ou dark).",
            Some("themePreference"),
        ));
    }

    let sex = input.sex.unwrap_or(current.sex);
    if !matches!(sex.as_str(), "male" | "female") {
        return Err(AppError::validation("Sexo biológico inválido.", Some("sex")));
    }

    let birth_date = input.birth_date.unwrap_or(current.birth_date);
    let height_cm = input.height_cm.unwrap_or(current.height_cm);
    if !(100.0..=250.0).contains(&height_cm) {
        return Err(AppError::validation("Altura deve estar entre 100 e 250 cm.", Some("heightCm")));
    }

    let current_weight_kg = input.current_weight_kg.unwrap_or(current.current_weight_kg);
    if !(25.0..=350.0).contains(&current_weight_kg) {
        return Err(AppError::validation("Peso deve estar entre 25 e 350 kg.", Some("currentWeightKg")));
    }

    let activity_level = input.activity_level.unwrap_or(current.activity_level);
    if !matches!(
        activity_level.as_str(),
        "sedentary" | "light" | "moderate" | "active" | "very_active"
    ) {
        return Err(AppError::validation("Nível de atividade inválido.", Some("activityLevel")));
    }

    let goal_type = input.goal_type.unwrap_or(current.goal_type);
    if !matches!(goal_type.as_str(), "lose" | "maintain" | "gain") {
        return Err(AppError::validation("Objetivo inválido.", Some("goalType")));
    }

    let target_weight_kg = input.target_weight_kg.or(current.target_weight_kg);
    if let Some(tw) = target_weight_kg {
        if !(30.0..=300.0).contains(&tw) {
            return Err(AppError::validation(
                "Meta de peso deve estar entre 30 e 300 kg.",
                Some("targetWeightKg"),
            ));
        }
    }

    let auto_recalc = input.recalculate.unwrap_or(false);
    let computed = calculate_tmb_tdee(
        &sex,
        age_from_birth_date(birth_date),
        height_cm,
        current_weight_kg,
        &activity_level,
        &goal_type,
    );

    let daily_kcal_target = if auto_recalc && input.daily_kcal_target.is_none() {
        computed.daily_kcal_target
    } else {
        input.daily_kcal_target.unwrap_or(current.daily_kcal_target)
    };
    if !(1000..=8000).contains(&daily_kcal_target) {
        return Err(AppError::validation(
            "Meta calórica deve ficar entre 1.000 e 8.000 kcal.",
            Some("dailyKcalTarget"),
        ));
    }

    let protein_g_target = if auto_recalc && input.protein_g_target.is_none() {
        computed.protein_g_target
    } else {
        input.protein_g_target.unwrap_or(current.protein_g_target)
    };
    let carbs_g_target = if auto_recalc && input.carbs_g_target.is_none() {
        computed.carbs_g_target
    } else {
        input.carbs_g_target.unwrap_or(current.carbs_g_target)
    };
    let fat_g_target = if auto_recalc && input.fat_g_target.is_none() {
        computed.fat_g_target
    } else {
        input.fat_g_target.unwrap_or(current.fat_g_target)
    };
    let water_ml_target = if auto_recalc && input.water_ml_target.is_none() {
        computed.water_ml_target
    } else {
        input.water_ml_target.unwrap_or(current.water_ml_target)
    };
    if !(500..=10000).contains(&water_ml_target) {
        return Err(AppError::validation(
            "Meta de água deve ficar entre 500 ml e 10 L.",
            Some("waterMlTarget"),
        ));
    }

    let add_exercise_to_goal = input
        .add_exercise_to_goal
        .unwrap_or(current.add_exercise_to_goal);
    let onboarding_completed = input
        .onboarding_completed
        .unwrap_or(current.onboarding_completed);

    let weekend_kcal_target = match input.weekend_kcal_target {
        Some(Some(v)) => {
            if !(1000..=8000).contains(&v) {
                return Err(AppError::validation(
                    "Meta de fim de semana deve ficar entre 1.000 e 8.000 kcal.",
                    Some("weekendKcalTarget"),
                ));
            }
            Some(v)
        }
        Some(None) => None,
        None => current.weekend_kcal_target,
    };

    let social_privacy = input.social_privacy.unwrap_or(current.social_privacy);
    if !matches!(social_privacy.as_str(), "private" | "followers" | "public") {
        return Err(AppError::validation(
            "Privacidade inválida (use private, followers ou public).",
            Some("socialPrivacy"),
        ));
    }

    let bio = match input.bio {
        Some(b) => {
            let trimmed = b.trim().to_string();
            if trimmed.chars().count() > 240 {
                return Err(AppError::validation("Bio deve ter até 240 caracteres.", Some("bio")));
            }
            if trimmed.is_empty() { None } else { Some(trimmed) }
        }
        None => current.bio,
    };

    let training_days_per_week = input.training_days_per_week.or(current.training_days_per_week);
    if training_days_per_week.is_some_and(|days| !(0..=7).contains(&days)) {
        return Err(AppError::validation(
            "Treinos por semana deve ficar entre 0 e 7.",
            Some("trainingDaysPerWeek"),
        ));
    }
    let daily_routine = input.daily_routine.or(current.daily_routine);
    if daily_routine
        .as_deref()
        .is_some_and(|v| !matches!(v, "seated" | "standing" | "moving" | "heavy"))
    {
        return Err(AppError::validation("Rotina diária inválida.", Some("dailyRoutine")));
    }

    sqlx::query(
        "UPDATE users SET display_name = $2, theme_preference = $3, updated_at = now() WHERE id = $1",
    )
    .bind(auth.user_id)
    .bind(&display_name)
    .bind(&theme_preference)
    .execute(&state.pool)
    .await?;

    sqlx::query(
        r#"
        UPDATE user_profiles
        SET sex = $2, birth_date = $3, height_cm = $4, current_weight_kg = $5,
            activity_level = $6, goal_type = $7, target_weight_kg = $8,
            daily_kcal_target = $9, weekend_kcal_target = $10, protein_g_target = $11, carbs_g_target = $12,
            fat_g_target = $13, water_ml_target = $14, add_exercise_to_goal = $15,
            onboarding_completed = $16, social_privacy = $17, bio = $18,
            training_days_per_week = $19, daily_routine = $20, updated_at = now()
        WHERE user_id = $1
        "#,
    )
    .bind(auth.user_id)
    .bind(&sex)
    .bind(birth_date)
    .bind(Decimal::try_from(height_cm).unwrap_or(Decimal::from(175)))
    .bind(Decimal::try_from(current_weight_kg).unwrap_or(Decimal::from(75)))
    .bind(&activity_level)
    .bind(&goal_type)
    .bind(target_weight_kg.and_then(|v| Decimal::try_from(v).ok()))
    .bind(daily_kcal_target)
    .bind(weekend_kcal_target)
    .bind(Decimal::try_from(protein_g_target).unwrap_or(Decimal::from(140)))
    .bind(Decimal::try_from(carbs_g_target).unwrap_or(Decimal::from(210)))
    .bind(Decimal::try_from(fat_g_target).unwrap_or(Decimal::from(62)))
    .bind(water_ml_target)
    .bind(add_exercise_to_goal)
    .bind(onboarding_completed)
    .bind(&social_privacy)
    .bind(&bio)
    .bind(training_days_per_week)
    .bind(&daily_routine)
    .execute(&state.pool)
    .await?;

    Ok(Json(load_profile(&state, auth.user_id).await?))
}

#[derive(Debug, Serialize, FromRow)]
#[serde(rename_all = "camelCase")]
pub struct ReminderDto {
    pub id: Uuid,
    pub meal_name: String,
    pub time_hhmm: String,
    pub days_mask: String,
    pub enabled: bool,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CreateReminderInput {
    pub meal_name: String,
    pub time_hhmm: String,
    pub days_mask: Option<String>,
    pub enabled: Option<bool>,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct UpdateReminderInput {
    pub meal_name: Option<String>,
    pub time_hhmm: Option<String>,
    pub days_mask: Option<String>,
    pub enabled: Option<bool>,
}

fn validate_hhmm(s: &str) -> bool {
    let bytes = s.as_bytes();
    if bytes.len() != 5 || bytes[2] != b':' {
        return false;
    }
    let Ok(h) = s[0..2].parse::<u32>() else {
        return false;
    };
    let Ok(m) = s[3..5].parse::<u32>() else {
        return false;
    };
    h <= 23 && m <= 59
}

pub async fn list_reminders(
    State(state): State<AppState>,
    auth: AuthUser,
) -> AppResult<Json<Vec<ReminderDto>>> {
    let rows: Vec<ReminderDto> = sqlx::query_as(
        "SELECT id, meal_name, time_hhmm, days_mask, enabled FROM user_reminders WHERE user_id = $1 ORDER BY time_hhmm ASC",
    )
    .bind(auth.user_id)
    .fetch_all(&state.pool)
    .await?;
    Ok(Json(rows))
}

pub async fn create_reminder(
    State(state): State<AppState>,
    auth: AuthUser,
    Json(input): Json<CreateReminderInput>,
) -> AppResult<(StatusCode, Json<ReminderDto>)> {
    let meal_name = input.meal_name.trim().to_string();
    if meal_name.is_empty() || meal_name.chars().count() > 40 {
        return Err(AppError::validation("Informe o nome do lembrete.", Some("mealName")));
    }
    let time_hhmm = input.time_hhmm.trim().to_string();
    if !validate_hhmm(&time_hhmm) {
        return Err(AppError::validation("Horário inválido (use HH:MM).", Some("timeHhmm")));
    }
    let days_mask = input.days_mask.unwrap_or_else(|| "all".to_string());
    if !matches!(days_mask.as_str(), "all" | "weekdays" | "weekends") {
        return Err(AppError::validation("Dias inválidos.", Some("daysMask")));
    }
    let enabled = input.enabled.unwrap_or(true);
    let id = Uuid::now_v7();

    sqlx::query(
        "INSERT INTO user_reminders (id, user_id, meal_name, time_hhmm, days_mask, enabled) VALUES ($1, $2, $3, $4, $5, $6)",
    )
    .bind(id)
    .bind(auth.user_id)
    .bind(&meal_name)
    .bind(&time_hhmm)
    .bind(&days_mask)
    .bind(enabled)
    .execute(&state.pool)
    .await?;

    Ok((
        StatusCode::CREATED,
        Json(ReminderDto {
            id,
            meal_name,
            time_hhmm,
            days_mask,
            enabled,
        }),
    ))
}

pub async fn update_reminder(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(id): Path<Uuid>,
    Json(input): Json<UpdateReminderInput>,
) -> AppResult<Json<ReminderDto>> {
    let current: ReminderDto = sqlx::query_as(
        "SELECT id, meal_name, time_hhmm, days_mask, enabled FROM user_reminders WHERE id = $1 AND user_id = $2",
    )
    .bind(id)
    .bind(auth.user_id)
    .fetch_optional(&state.pool)
    .await?
    .ok_or_else(|| AppError::not_found("REMINDER_NOT_FOUND", "Lembrete não encontrado."))?;

    let meal_name = input
        .meal_name
        .map(|s| s.trim().to_string())
        .filter(|s| !s.is_empty() && s.len() <= 40)
        .unwrap_or(current.meal_name);
    let time_hhmm = match input.time_hhmm {
        Some(t) if validate_hhmm(t.trim()) => t.trim().to_string(),
        Some(_) => return Err(AppError::validation("Horário inválido (use HH:MM).", Some("timeHhmm"))),
        None => current.time_hhmm,
    };
    let days_mask = match input.days_mask {
        Some(d) if matches!(d.as_str(), "all" | "weekdays" | "weekends") => d,
        Some(_) => return Err(AppError::validation("Dias inválidos.", Some("daysMask"))),
        None => current.days_mask,
    };
    let enabled = input.enabled.unwrap_or(current.enabled);

    sqlx::query(
        "UPDATE user_reminders SET meal_name = $3, time_hhmm = $4, days_mask = $5, enabled = $6 WHERE id = $1 AND user_id = $2",
    )
    .bind(id)
    .bind(auth.user_id)
    .bind(&meal_name)
    .bind(&time_hhmm)
    .bind(&days_mask)
    .bind(enabled)
    .execute(&state.pool)
    .await?;

    Ok(Json(ReminderDto {
        id,
        meal_name,
        time_hhmm,
        days_mask,
        enabled,
    }))
}

pub async fn delete_reminder(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(id): Path<Uuid>,
) -> AppResult<StatusCode> {
    let res = sqlx::query("DELETE FROM user_reminders WHERE id = $1 AND user_id = $2")
        .bind(id)
        .bind(auth.user_id)
        .execute(&state.pool)
        .await?;
    if res.rows_affected() == 0 {
        return Err(AppError::not_found("REMINDER_NOT_FOUND", "Lembrete não encontrado."));
    }
    Ok(StatusCode::NO_CONTENT)
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct MilestoneDto {
    pub id: &'static str,
    pub title: &'static str,
    pub subtitle: &'static str,
    pub category: &'static str,
    pub achieved: bool,
    pub progress: i64,
    pub target: i64,
}

pub async fn get_milestones(
    State(state): State<AppState>,
    auth: AuthUser,
) -> AppResult<Json<Vec<MilestoneDto>>> {
    let today = Utc::now().date_naive();
    let streak = i64::from(compute_streak_days(&state, auth.user_id, today).await?);

    let (entries_count,): (i64,) = sqlx::query_as(
        "SELECT COUNT(*) FROM diary_entries WHERE user_id = $1 AND deleted_at IS NULL",
    )
    .bind(auth.user_id)
    .fetch_one(&state.pool)
    .await?;

    let (weights_count,): (i64,) =
        sqlx::query_as("SELECT COUNT(*) FROM weight_logs WHERE user_id = $1")
            .bind(auth.user_id)
            .fetch_one(&state.pool)
            .await?;

    let (water_days,): (i64,) = sqlx::query_as(
        "SELECT COUNT(DISTINCT log_date) FROM water_logs WHERE user_id = $1 AND amount_ml > 0",
    )
    .bind(auth.user_id)
    .fetch_one(&state.pool)
    .await?;

    let (exercises_count,): (i64,) = sqlx::query_as(
        "SELECT COUNT(*) FROM exercise_logs WHERE user_id = $1 AND deleted_at IS NULL",
    )
    .bind(auth.user_id)
    .fetch_one(&state.pool)
    .await?;

    let list = vec![
        MilestoneDto {
            id: "first_log",
            title: "Primeiro registro",
            subtitle: "Registre seu primeiro alimento no diário",
            category: "diario",
            achieved: entries_count >= 1,
            progress: entries_count.min(1),
            target: 1,
        },
        MilestoneDto {
            id: "ten_logs",
            title: "Ritmo em movimento",
            subtitle: "Acumule 10 registros no diário alimentar",
            category: "diario",
            achieved: entries_count >= 10,
            progress: entries_count.min(10),
            target: 10,
        },
        MilestoneDto {
            id: "streak_3",
            title: "Constância 3 dias",
            subtitle: "3 dias seguidos registrando o diário",
            category: "sequencia",
            achieved: streak >= 3,
            progress: streak.min(3),
            target: 3,
        },
        MilestoneDto {
            id: "streak_7",
            title: "Semana completa",
            subtitle: "7 dias seguidos de constância",
            category: "sequencia",
            achieved: streak >= 7,
            progress: streak.min(7),
            target: 7,
        },
        MilestoneDto {
            id: "streak_14",
            title: "Rotina sólida",
            subtitle: "14 dias seguidos sem quebrar o hábito",
            category: "sequencia",
            achieved: streak >= 14,
            progress: streak.min(14),
            target: 14,
        },
        MilestoneDto {
            id: "streak_30",
            title: "Mês consistente",
            subtitle: "30 dias seguidos de diário ativo",
            category: "sequencia",
            achieved: streak >= 30,
            progress: streak.min(30),
            target: 30,
        },
        MilestoneDto {
            id: "first_weight",
            title: "Ponto de partida",
            subtitle: "Registre sua primeira pesagem",
            category: "peso",
            achieved: weights_count >= 1,
            progress: weights_count.min(1),
            target: 1,
        },
        MilestoneDto {
            id: "five_weights",
            title: "Evolução acompanhada",
            subtitle: "Registre 5 pesagens ao longo do tempo",
            category: "peso",
            achieved: weights_count >= 5,
            progress: weights_count.min(5),
            target: 5,
        },
        MilestoneDto {
            id: "water_5",
            title: "Hidratação em dia",
            subtitle: "Registre água em 5 dias diferentes",
            category: "rotina",
            achieved: water_days >= 5,
            progress: water_days.min(5),
            target: 5,
        },
        MilestoneDto {
            id: "exercise_3",
            title: "Corpo em movimento",
            subtitle: "Registre 3 sessões de exercício",
            category: "rotina",
            achieved: exercises_count >= 3,
            progress: exercises_count.min(3),
            target: 3,
        },
    ];

    Ok(Json(list))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn mifflin_st_jeor_male_lose_computes_expected_targets() {
        let res = calculate_tmb_tdee("male", 29, 178.0, 74.2, "moderate", "lose");
        assert!(res.tmb >= 1700 && res.tmb <= 1760);
        assert!(res.tdee > res.tmb);
        assert_eq!(res.daily_kcal_target, res.tdee - 410);
        assert!(res.protein_g_target >= 135.0);
        assert!(res.water_ml_target >= 2500);
    }

    /// Os mesmos casos conferem o cálculo do app (`frontend/unit/plan.test.ts`).
    #[test]
    #[allow(clippy::unwrap_used)]
    fn shared_plan_cases_match() {
        let cases: Vec<serde_json::Value> =
            serde_json::from_str(include_str!("../../tests/fixtures/plan_cases.json")).unwrap();
        assert!(cases.len() >= 100);
        for case in cases {
            let text = |key: &str| case[key].as_str().unwrap();
            let number = |key: &str| case[key].as_f64().unwrap();
            let res = calculate_tmb_tdee(
                text("sex"),
                number("age") as i32,
                number("heightCm"),
                number("weightKg"),
                text("activityLevel"),
                text("goalType"),
            );
            let expected: CalculatedTargets = serde_json::from_value(case["expected"].clone()).unwrap();
            assert_eq!(res, expected, "{case}");
        }
    }

    #[test]
    fn mifflin_st_jeor_female_respects_safe_minimum() {
        let res = calculate_tmb_tdee("female", 35, 155.0, 50.0, "sedentary", "lose");
        assert!(res.daily_kcal_target >= 1200);
    }
}

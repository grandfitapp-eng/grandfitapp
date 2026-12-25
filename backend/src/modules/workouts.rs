use std::collections::{BTreeMap, HashMap, HashSet};

use axum::Json;
use axum::extract::{Path, Query, State};
use axum::http::{HeaderMap, StatusCode};
use axum::response::{IntoResponse, Response};
use chrono::{DateTime, Duration, NaiveDate, Utc};
use rust_decimal::Decimal;
use rust_decimal::prelude::ToPrimitive;
use serde::{Deserialize, Serialize};
use serde_json::Value;
use sqlx::FromRow;
use uuid::Uuid;

use crate::error::{AppError, AppResult};
use crate::idempotency::{self, ClaimOutcome};
use crate::modules::auth::AuthUser;
use crate::state::AppState;

const VALID_MUSCLES: &[&str] = &[
    "chest",
    "back",
    "quads",
    "hamstrings",
    "glutes",
    "shoulders",
    "biceps",
    "triceps",
    "forearms",
    "core",
    "calves",
    "cardio",
    "mobility",
];

const VALID_EQUIPMENTS: &[&str] = &[
    "bodyweight",
    "dumbbell",
    "barbell",
    "machine",
    "cable",
    "kettlebell",
    "band",
    "bench",
    "other",
];

const VALID_TRACKING_MODES: &[&str] = &[
    "weight_reps",
    "bodyweight_reps",
    "assisted_reps",
    "duration",
    "distance_duration",
];

const VALID_ACCESSORIES: &[&str] =
    &["bench", "incline_bench", "pullup_bar", "dip_bars", "anchor", "gym"];

const VALID_TRAINING_LEVELS: &[&str] = &["beginner", "intermediate", "advanced"];

const VALID_TRAINING_GOALS: &[&str] = &["health", "muscle", "strength"];

const VALID_TRAINING_MINUTES: &[i16] = &[20, 30, 45, 60];

const VALID_SET_TYPES: &[&str] = &["working", "warmup", "drop", "failure"];

// ---------------------------------------------------------------------------
// Pure domain helpers (100% deterministic & unit-tested)
// ---------------------------------------------------------------------------

pub fn normalize_pt_search(raw: &str) -> String {
    let mut out = String::with_capacity(raw.len());
    for ch in raw.chars() {
        let lower = ch.to_lowercase();
        for c in lower {
            let mapped = match c {
                'á' | 'à' | 'ã' | 'â' | 'ä' => 'a',
                'é' | 'è' | 'ê' | 'ë' => 'e',
                'í' | 'ì' | 'î' | 'ï' => 'i',
                'ó' | 'ò' | 'õ' | 'ô' | 'ö' => 'o',
                'ú' | 'ù' | 'û' | 'ü' => 'u',
                'ç' => 'c',
                'ñ' => 'n',
                other if other.is_ascii_alphanumeric() => other,
                _ => ' ',
            };
            out.push(mapped);
        }
    }
    out.split_whitespace().collect::<Vec<_>>().join(" ")
}

/// Epley 1RM formula: weight * (1 + reps / 30).
/// Returns weight directly for 1 rep and None when weight <= 0 or reps <= 0.
pub fn compute_epley_1rm(weight_kg: Option<f64>, reps: Option<i16>) -> Option<f64> {
    let w = weight_kg?;
    let r = reps?;
    if w <= 0.0 || r <= 0 {
        return None;
    }
    let est = if r == 1 {
        w
    } else {
        w * (1.0 + f64::from(r) / 30.0)
    };
    Some((est * 100.0).round() / 100.0)
}

pub fn estimate_workout_kcal(avg_met: f64, user_weight_kg: f64, duration_sec: i32) -> i32 {
    let met = avg_met.clamp(2.5, 14.0);
    let weight = user_weight_kg.clamp(35.0, 220.0);
    let hours = f64::from(duration_sec.max(60)) / 3600.0;
    // Strength sessions include rest intervals (~72% active metabolic equivalent factor)
    let kcal = (met * weight * hours * 0.72).round() as i32;
    kcal.clamp(1, 6000)
}

fn dec_to_f64(d: Decimal) -> f64 {
    d.to_f64().unwrap_or(0.0)
}

fn opt_dec_to_f64(d: Option<Decimal>) -> Option<f64> {
    d.and_then(|v| v.to_f64())
}

fn opt_f64_to_dec(v: Option<f64>) -> Option<Decimal> {
    v.and_then(|n| {
        if n.is_finite() {
            Decimal::try_from((n * 100.0).round() / 100.0).ok()
        } else {
            None
        }
    })
}

// ---------------------------------------------------------------------------
// DTOs
// ---------------------------------------------------------------------------

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct LastSessionSetSnap {
    pub set_number: i16,
    pub set_type: String,
    pub weight_kg: Option<f64>,
    pub reps: Option<i16>,
    pub duration_sec: Option<i32>,
    pub distance_m: Option<f64>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct WorkoutExerciseDto {
    pub id: Uuid,
    pub is_custom: bool,
    pub slug: Option<String>,
    pub name_pt: String,
    pub muscle_group: String,
    pub primary_muscles: Vec<String>,
    pub secondary_muscles: Vec<String>,
    pub equipment: String,
    pub tracking_mode: String,
    pub level: String,
    pub met_value: f64,
    pub instructions_pt: Vec<String>,
    pub common_mistakes_pt: Vec<String>,
    pub media_kind: String,
    pub media_url: Option<String>,
    pub poster_url: Option<String>,
    pub is_favorite: bool,
    pub best_weight_kg: Option<f64>,
    pub best_1rm_kg: Option<f64>,
    pub last_session_sets: Vec<LastSessionSetSnap>,
    pub pinned_note: Option<String>,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct WorkoutExerciseListResponse {
    pub items: Vec<WorkoutExerciseDto>,
    pub total: i64,
    pub page: i64,
    pub page_size: i64,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct WorkoutExerciseHistoryPoint {
    pub date: NaiveDate,
    pub session_title: String,
    pub max_weight_kg: Option<f64>,
    pub best_reps: Option<i16>,
    pub est_1rm_kg: Option<f64>,
    pub volume_kg: f64,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct WorkoutExerciseDetailResponse {
    pub exercise: WorkoutExerciseDto,
    pub history: Vec<WorkoutExerciseHistoryPoint>,
    pub substitutes: Vec<WorkoutExerciseDto>,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ExerciseQuery {
    pub q: Option<String>,
    pub muscle: Option<String>,
    pub equipment: Option<String>,
    pub favorites_only: Option<bool>,
    pub page: Option<i64>,
    pub page_size: Option<i64>,
}

#[derive(Debug, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CreateCustomExerciseInput {
    pub id: Option<Uuid>,
    pub name_pt: String,
    pub muscle_group: String,
    pub equipment: String,
    pub tracking_mode: Option<String>,
    pub instructions_pt: Option<Vec<String>>,
    pub pinned_note: Option<String>,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct UpdatePinnedNoteInput {
    pub pinned_note: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize, FromRow)]
#[serde(rename_all = "camelCase")]
pub struct WorkoutPrefsDto {
    pub default_rest_sec: i16,
    pub sound_enabled: bool,
    pub show_rpe: bool,
    pub sync_to_diary: bool,
    pub available_equipment: Vec<String>,
    pub available_accessories: Vec<String>,
    /// `None` até a pessoa responder: o gerador pergunta antes do primeiro treino.
    pub training_level: Option<String>,
    pub training_goal: Option<String>,
    pub training_minutes: Option<i16>,
}

impl Default for WorkoutPrefsDto {
    fn default() -> Self {
        Self {
            default_rest_sec: 90,
            sound_enabled: true,
            show_rpe: false,
            sync_to_diary: true,
            available_equipment: Vec::new(),
            available_accessories: Vec::new(),
            training_level: None,
            training_goal: None,
            training_minutes: None,
        }
    }
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct UpdateWorkoutPrefsInput {
    pub default_rest_sec: Option<i16>,
    pub sound_enabled: Option<bool>,
    pub show_rpe: Option<bool>,
    pub sync_to_diary: Option<bool>,
    pub available_equipment: Option<Vec<String>>,
    pub available_accessories: Option<Vec<String>>,
    pub training_level: Option<String>,
    pub training_goal: Option<String>,
    pub training_minutes: Option<i16>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct RoutineExerciseInput {
    pub exercise_id: Uuid,
    pub target_sets: i16,
    pub target_reps_min: Option<i16>,
    pub target_reps_max: Option<i16>,
    pub rest_seconds: Option<i16>,
    pub superset_group: Option<i16>,
    pub pinned_note: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct UpsertRoutineInput {
    pub id: Option<Uuid>,
    pub name: String,
    pub description: Option<String>,
    pub weekdays: Option<Vec<i16>>,
    pub position: Option<i16>,
    pub exercises: Vec<RoutineExerciseInput>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct RoutineExerciseDto {
    pub id: Uuid,
    pub exercise_id: Uuid,
    pub position: i16,
    pub target_sets: i16,
    pub target_reps_min: Option<i16>,
    pub target_reps_max: Option<i16>,
    pub rest_seconds: i16,
    pub superset_group: Option<i16>,
    pub pinned_note: Option<String>,
    pub exercise: WorkoutExerciseDto,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct RoutineDto {
    pub id: Uuid,
    pub name: String,
    pub description: Option<String>,
    pub weekdays: Vec<i16>,
    pub position: i16,
    pub updated_at: DateTime<Utc>,
    pub exercises: Vec<RoutineExerciseDto>,
}

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct RoutineTemplateSummaryDto {
    pub slug: String,
    pub name: String,
    pub subtitle: String,
    pub environment: String,
    pub days_per_week: i16,
    pub routine_count: usize,
    pub exercise_count: usize,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct FinishSetInput {
    pub set_number: i16,
    pub set_type: Option<String>,
    pub weight_kg: Option<f64>,
    pub reps: Option<i16>,
    pub duration_sec: Option<i32>,
    pub distance_m: Option<f64>,
    pub rpe: Option<f64>,
    pub completed: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct FinishSessionExerciseInput {
    pub exercise_id: Uuid,
    pub superset_group: Option<i16>,
    pub rest_seconds: Option<i16>,
    pub notes: Option<String>,
    pub sets: Vec<FinishSetInput>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct FinishWorkoutSessionInput {
    pub id: Option<Uuid>,
    pub routine_id: Option<Uuid>,
    pub title: String,
    pub log_date: NaiveDate,
    pub started_at: DateTime<Utc>,
    pub finished_at: Option<DateTime<Utc>>,
    pub duration_sec: i32,
    pub notes: Option<String>,
    pub sync_to_diary: Option<bool>,
    pub exercises: Vec<FinishSessionExerciseInput>,
}

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct WorkoutSetDto {
    pub id: Uuid,
    pub set_number: i16,
    pub set_type: String,
    pub weight_kg: Option<f64>,
    pub reps: Option<i16>,
    pub duration_sec: Option<i32>,
    pub distance_m: Option<f64>,
    pub rpe: Option<f64>,
    pub est_1rm_kg: Option<f64>,
    pub is_pr: bool,
}

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct WorkoutSessionExerciseDto {
    pub id: Uuid,
    pub exercise_id: Uuid,
    pub exercise_name_pt: String,
    pub muscle_group: String,
    pub equipment: String,
    pub tracking_mode: String,
    pub media_url: Option<String>,
    pub poster_url: Option<String>,
    pub position: i16,
    pub superset_group: Option<i16>,
    pub rest_seconds: i16,
    pub notes: Option<String>,
    pub sets: Vec<WorkoutSetDto>,
}

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct WorkoutSessionDto {
    pub id: Uuid,
    pub routine_id: Option<Uuid>,
    pub exercise_log_id: Option<Uuid>,
    pub title: String,
    pub log_date: NaiveDate,
    pub started_at: DateTime<Utc>,
    pub finished_at: Option<DateTime<Utc>>,
    pub duration_sec: i32,
    pub total_volume_kg: f64,
    pub total_sets: i16,
    pub kcal_burned: i32,
    pub pr_count: usize,
    pub notes: Option<String>,
    pub exercises: Vec<WorkoutSessionExerciseDto>,
}

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct WorkoutPrDto {
    pub exercise_id: Uuid,
    pub exercise_name_pt: String,
    pub kind: String,
    pub value_label: String,
    pub weight_kg: Option<f64>,
    pub reps: Option<i16>,
    pub est_1rm_kg: Option<f64>,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct FinishWorkoutResponse {
    pub session: WorkoutSessionDto,
    pub prs: Vec<WorkoutPrDto>,
    pub diary_exercise_log_id: Option<Uuid>,
    pub kcal_burned: i32,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SessionsQuery {
    pub limit: Option<i64>,
    /// Período do histórico (datas locais do treino, inclusivas).
    pub from: Option<NaiveDate>,
    pub to: Option<NaiveDate>,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct WorkoutAnalyticsQuery {
    pub range: Option<String>,
    pub exercise_id: Option<Uuid>,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct MuscleVolumePoint {
    pub muscle_group: String,
    pub weekly_sets: f64,
    pub total_sets: i64,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct TrackedExerciseOption {
    pub exercise_id: Uuid,
    pub name_pt: String,
    pub muscle_group: String,
    pub best_1rm_kg: Option<f64>,
    pub sessions_count: i64,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct StrengthProgressPoint {
    pub date: NaiveDate,
    pub max_weight_kg: f64,
    pub est_1rm_kg: f64,
    pub volume_kg: f64,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct RecentPrItem {
    pub date: NaiveDate,
    pub exercise_id: Uuid,
    pub exercise_name_pt: String,
    pub weight_kg: f64,
    pub reps: i16,
    pub est_1rm_kg: f64,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct WorkoutAnalyticsResponse {
    pub range_days: i64,
    pub total_sessions: i64,
    pub total_volume_kg: f64,
    pub total_working_sets: i64,
    pub total_prs: i64,
    pub muscle_volume: Vec<MuscleVolumePoint>,
    pub tracked_exercises: Vec<TrackedExerciseOption>,
    pub selected_exercise_id: Option<Uuid>,
    pub progression: Vec<StrengthProgressPoint>,
    pub recent_prs: Vec<RecentPrItem>,
}

// ---------------------------------------------------------------------------
// Internal DB row structs
// ---------------------------------------------------------------------------

#[derive(Debug, FromRow)]
struct ExerciseJoinRow {
    id: Uuid,
    owner_user_id: Option<Uuid>,
    slug: Option<String>,
    name_pt: String,
    muscle_group: String,
    primary_muscles: Vec<String>,
    secondary_muscles: Vec<String>,
    equipment: String,
    tracking_mode: String,
    level: String,
    met_value: Decimal,
    instructions_pt: Vec<String>,
    common_mistakes_pt: Vec<String>,
    media_kind: String,
    media_url: Option<String>,
    poster_url: Option<String>,
    is_favorite: bool,
    best_weight_kg: Option<Decimal>,
    best_1rm_kg: Option<Decimal>,
    last_session_sets: Value,
    pinned_note: Option<String>,
}

impl From<ExerciseJoinRow> for WorkoutExerciseDto {
    fn from(r: ExerciseJoinRow) -> Self {
        let snaps: Vec<LastSessionSetSnap> =
            serde_json::from_value(r.last_session_sets).unwrap_or_default();
        Self {
            id: r.id,
            is_custom: r.owner_user_id.is_some(),
            slug: r.slug,
            name_pt: r.name_pt,
            muscle_group: r.muscle_group,
            primary_muscles: r.primary_muscles,
            secondary_muscles: r.secondary_muscles,
            equipment: r.equipment,
            tracking_mode: r.tracking_mode,
            level: r.level,
            met_value: dec_to_f64(r.met_value),
            instructions_pt: r.instructions_pt,
            common_mistakes_pt: r.common_mistakes_pt,
            media_kind: r.media_kind,
            media_url: r.media_url,
            poster_url: r.poster_url,
            is_favorite: r.is_favorite,
            best_weight_kg: opt_dec_to_f64(r.best_weight_kg),
            best_1rm_kg: opt_dec_to_f64(r.best_1rm_kg),
            last_session_sets: snaps,
            pinned_note: r.pinned_note,
        }
    }
}

// ---------------------------------------------------------------------------
// Curated Brazilian Routine Templates (W08 — 6 complete packs)
// ---------------------------------------------------------------------------

struct TemplateExerciseSpec {
    slug: &'static str,
    sets: i16,
    reps_min: i16,
    reps_max: i16,
    rest_sec: i16,
}

struct TemplateRoutineSpec {
    name: &'static str,
    description: &'static str,
    weekdays: &'static [i16],
    exercises: &'static [TemplateExerciseSpec],
}

struct TemplatePackSpec {
    slug: &'static str,
    name: &'static str,
    subtitle: &'static str,
    environment: &'static str,
    days_per_week: i16,
    routines: &'static [TemplateRoutineSpec],
}

const BR_TEMPLATES: &[TemplatePackSpec] = &[
    TemplatePackSpec {
        slug: "home-bodyweight",
        name: "Casa sem equipamentos",
        subtitle: "Corpo inteiro usando apenas o peso corporal",
        environment: "Em casa",
        days_per_week: 3,
        routines: &[TemplateRoutineSpec {
            name: "Casa · Corpo Inteiro",
            description: "Rotina completa sem aparelhos (Seg / Qua / Sex)",
            weekdays: &[1, 3, 5],
            exercises: &[
                TemplateExerciseSpec { slug: "bodyweight-squat", sets: 4, reps_min: 12, reps_max: 20, rest_sec: 60 },
                TemplateExerciseSpec { slug: "pushups", sets: 4, reps_min: 8, reps_max: 15, rest_sec: 60 },
                TemplateExerciseSpec { slug: "bodyweight-walking-lunge", sets: 3, reps_min: 10, reps_max: 14, rest_sec: 60 },
                TemplateExerciseSpec { slug: "inverted-row", sets: 3, reps_min: 8, reps_max: 14, rest_sec: 75 },
                TemplateExerciseSpec { slug: "single-leg-glute-bridge", sets: 3, reps_min: 12, reps_max: 16, rest_sec: 60 },
                TemplateExerciseSpec { slug: "bench-dips", sets: 3, reps_min: 10, reps_max: 15, rest_sec: 60 },
                TemplateExerciseSpec { slug: "plank", sets: 3, reps_min: 30, reps_max: 60, rest_sec: 45 },
            ],
        }],
    },
    TemplatePackSpec {
        slug: "home-dumbbells",
        name: "Só halteres (A / B)",
        subtitle: "Superiores e inferiores completos com um par de halteres",
        environment: "Em casa",
        days_per_week: 4,
        routines: &[
            TemplateRoutineSpec {
                name: "Halteres A · Superiores",
                description: "Peito, costas, ombros e braços com halteres",
                weekdays: &[1, 4],
                exercises: &[
                    TemplateExerciseSpec { slug: "dumbbell-bench-press", sets: 4, reps_min: 8, reps_max: 12, rest_sec: 90 },
                    TemplateExerciseSpec { slug: "bent-over-two-dumbbell-row", sets: 4, reps_min: 8, reps_max: 12, rest_sec: 90 },
                    TemplateExerciseSpec { slug: "dumbbell-shoulder-press", sets: 3, reps_min: 8, reps_max: 12, rest_sec: 75 },
                    TemplateExerciseSpec { slug: "side-lateral-raise", sets: 3, reps_min: 12, reps_max: 15, rest_sec: 60 },
                    TemplateExerciseSpec { slug: "dumbbell-alternate-bicep-curl", sets: 3, reps_min: 10, reps_max: 14, rest_sec: 60 },
                    TemplateExerciseSpec { slug: "standing-dumbbell-triceps-extension", sets: 3, reps_min: 10, reps_max: 14, rest_sec: 60 },
                ],
            },
            TemplateRoutineSpec {
                name: "Halteres B · Pernas e Core",
                description: "Quadríceps, posteriores, glúteos e abdômen",
                weekdays: &[2, 5],
                exercises: &[
                    TemplateExerciseSpec { slug: "goblet-squat", sets: 4, reps_min: 10, reps_max: 14, rest_sec: 90 },
                    TemplateExerciseSpec { slug: "stiff-legged-dumbbell-deadlift", sets: 4, reps_min: 10, reps_max: 12, rest_sec: 90 },
                    TemplateExerciseSpec { slug: "split-squat-with-dumbbells", sets: 3, reps_min: 8, reps_max: 12, rest_sec: 75 },
                    TemplateExerciseSpec { slug: "dumbbell-lunges", sets: 3, reps_min: 10, reps_max: 12, rest_sec: 75 },
                    TemplateExerciseSpec { slug: "plank", sets: 3, reps_min: 40, reps_max: 60, rest_sec: 45 },
                ],
            },
        ],
    },
    TemplatePackSpec {
        slug: "gym-beginner-fb",
        name: "Iniciante Academia (Full Body)",
        subtitle: "Adaptação segura em máquinas e polias 3× por semana",
        environment: "Academia",
        days_per_week: 3,
        routines: &[TemplateRoutineSpec {
            name: "Full Body · Academia",
            description: "Treino equilibrado de adaptação geral (Seg / Qua / Sex)",
            weekdays: &[1, 3, 5],
            exercises: &[
                TemplateExerciseSpec { slug: "leg-press", sets: 3, reps_min: 10, reps_max: 14, rest_sec: 90 },
                TemplateExerciseSpec { slug: "leverage-chest-press", sets: 3, reps_min: 10, reps_max: 12, rest_sec: 75 },
                TemplateExerciseSpec { slug: "wide-grip-lat-pulldown", sets: 3, reps_min: 10, reps_max: 12, rest_sec: 75 },
                TemplateExerciseSpec { slug: "seated-leg-curl", sets: 3, reps_min: 10, reps_max: 14, rest_sec: 60 },
                TemplateExerciseSpec { slug: "dumbbell-shoulder-press", sets: 3, reps_min: 10, reps_max: 12, rest_sec: 75 },
                TemplateExerciseSpec { slug: "triceps-pushdown-rope-attachment", sets: 2, reps_min: 12, reps_max: 15, rest_sec: 60 },
                TemplateExerciseSpec { slug: "plank", sets: 3, reps_min: 30, reps_max: 45, rest_sec: 45 },
            ],
        }],
    },
    TemplatePackSpec {
        slug: "gym-abc",
        name: "Hipertrofia ABC Clássica",
        subtitle: "Divisão favorita das academias brasileiras",
        environment: "Academia",
        days_per_week: 3,
        routines: &[
            TemplateRoutineSpec {
                name: "Treino A · Peito, Ombros e Tríceps",
                description: "Empurrar completo com foco em hipertrofia",
                weekdays: &[1, 4],
                exercises: &[
                    TemplateExerciseSpec { slug: "barbell-bench-press-medium-grip", sets: 4, reps_min: 8, reps_max: 12, rest_sec: 120 },
                    TemplateExerciseSpec { slug: "incline-dumbbell-press", sets: 4, reps_min: 8, reps_max: 12, rest_sec: 90 },
                    TemplateExerciseSpec { slug: "butterfly", sets: 3, reps_min: 12, reps_max: 15, rest_sec: 60 },
                    TemplateExerciseSpec { slug: "side-lateral-raise", sets: 4, reps_min: 12, reps_max: 15, rest_sec: 60 },
                    TemplateExerciseSpec { slug: "triceps-pushdown-rope-attachment", sets: 3, reps_min: 10, reps_max: 14, rest_sec: 60 },
                    TemplateExerciseSpec { slug: "ez-bar-skullcrusher", sets: 3, reps_min: 10, reps_max: 12, rest_sec: 75 },
                ],
            },
            TemplateRoutineSpec {
                name: "Treino B · Costas, Posterior de Ombro e Bíceps",
                description: "Puxar completo para largura e espessura",
                weekdays: &[2, 5],
                exercises: &[
                    TemplateExerciseSpec { slug: "wide-grip-lat-pulldown", sets: 4, reps_min: 8, reps_max: 12, rest_sec: 90 },
                    TemplateExerciseSpec { slug: "seated-cable-rows", sets: 4, reps_min: 8, reps_max: 12, rest_sec: 90 },
                    TemplateExerciseSpec { slug: "one-arm-dumbbell-row", sets: 3, reps_min: 10, reps_max: 12, rest_sec: 75 },
                    TemplateExerciseSpec { slug: "face-pull", sets: 3, reps_min: 12, reps_max: 15, rest_sec: 60 },
                    TemplateExerciseSpec { slug: "barbell-curl", sets: 3, reps_min: 8, reps_max: 12, rest_sec: 60 },
                    TemplateExerciseSpec { slug: "alternate-hammer-curl", sets: 3, reps_min: 10, reps_max: 12, rest_sec: 60 },
                ],
            },
            TemplateRoutineSpec {
                name: "Treino C · Pernas, Glúteos e Abdômen",
                description: "Inferiores completos + core",
                weekdays: &[3, 6],
                exercises: &[
                    TemplateExerciseSpec { slug: "barbell-squat", sets: 4, reps_min: 6, reps_max: 10, rest_sec: 150 },
                    TemplateExerciseSpec { slug: "leg-press", sets: 4, reps_min: 10, reps_max: 12, rest_sec: 120 },
                    TemplateExerciseSpec { slug: "romanian-deadlift", sets: 4, reps_min: 8, reps_max: 12, rest_sec: 120 },
                    TemplateExerciseSpec { slug: "leg-extensions", sets: 3, reps_min: 12, reps_max: 15, rest_sec: 60 },
                    TemplateExerciseSpec { slug: "lying-leg-curls", sets: 3, reps_min: 10, reps_max: 14, rest_sec: 60 },
                    TemplateExerciseSpec { slug: "standing-calf-raises", sets: 4, reps_min: 12, reps_max: 16, rest_sec: 45 },
                    TemplateExerciseSpec { slug: "cable-crunch", sets: 3, reps_min: 12, reps_max: 16, rest_sec: 60 },
                ],
            },
        ],
    },
    TemplatePackSpec {
        slug: "gym-upper-lower",
        name: "Upper / Lower (4× semana)",
        subtitle: "Alta frequência para força e hipertrofia equilibrada",
        environment: "Academia",
        days_per_week: 4,
        routines: &[
            TemplateRoutineSpec {
                name: "Upper · Superiores",
                description: "Compostos e acessórios de tronco e braços",
                weekdays: &[1, 4],
                exercises: &[
                    TemplateExerciseSpec { slug: "barbell-bench-press-medium-grip", sets: 4, reps_min: 6, reps_max: 10, rest_sec: 120 },
                    TemplateExerciseSpec { slug: "bent-over-barbell-row", sets: 4, reps_min: 6, reps_max: 10, rest_sec: 120 },
                    TemplateExerciseSpec { slug: "barbell-shoulder-press", sets: 3, reps_min: 8, reps_max: 10, rest_sec: 90 },
                    TemplateExerciseSpec { slug: "close-grip-front-lat-pulldown", sets: 3, reps_min: 10, reps_max: 12, rest_sec: 75 },
                    TemplateExerciseSpec { slug: "side-lateral-raise", sets: 3, reps_min: 12, reps_max: 15, rest_sec: 60 },
                    TemplateExerciseSpec { slug: "barbell-curl", sets: 3, reps_min: 10, reps_max: 12, rest_sec: 60 },
                    TemplateExerciseSpec { slug: "triceps-pushdown-rope-attachment", sets: 3, reps_min: 10, reps_max: 14, rest_sec: 60 },
                ],
            },
            TemplateRoutineSpec {
                name: "Lower · Inferiores",
                description: "Quadríceps, posteriores, glúteos e panturrilha",
                weekdays: &[2, 5],
                exercises: &[
                    TemplateExerciseSpec { slug: "barbell-squat", sets: 4, reps_min: 6, reps_max: 8, rest_sec: 150 },
                    TemplateExerciseSpec { slug: "romanian-deadlift", sets: 4, reps_min: 8, reps_max: 10, rest_sec: 120 },
                    TemplateExerciseSpec { slug: "barbell-hip-thrust", sets: 3, reps_min: 8, reps_max: 12, rest_sec: 90 },
                    TemplateExerciseSpec { slug: "leg-extensions", sets: 3, reps_min: 12, reps_max: 15, rest_sec: 60 },
                    TemplateExerciseSpec { slug: "seated-leg-curl", sets: 3, reps_min: 10, reps_max: 14, rest_sec: 60 },
                    TemplateExerciseSpec { slug: "seated-calf-raise", sets: 4, reps_min: 12, reps_max: 16, rest_sec: 45 },
                ],
            },
        ],
    },
    TemplatePackSpec {
        slug: "gym-ppl",
        name: "Push / Pull / Legs (6×)",
        subtitle: "Volume avançado dividido por padrão de movimento",
        environment: "Academia",
        days_per_week: 6,
        routines: &[
            TemplateRoutineSpec {
                name: "Push · Empurrar",
                description: "Peitoral, deltoide anterior/medial e tríceps",
                weekdays: &[1, 4],
                exercises: &[
                    TemplateExerciseSpec { slug: "barbell-bench-press-medium-grip", sets: 4, reps_min: 6, reps_max: 10, rest_sec: 120 },
                    TemplateExerciseSpec { slug: "incline-dumbbell-press", sets: 4, reps_min: 8, reps_max: 12, rest_sec: 90 },
                    TemplateExerciseSpec { slug: "cable-crossover", sets: 3, reps_min: 12, reps_max: 15, rest_sec: 60 },
                    TemplateExerciseSpec { slug: "dumbbell-shoulder-press", sets: 3, reps_min: 8, reps_max: 12, rest_sec: 90 },
                    TemplateExerciseSpec { slug: "side-lateral-raise", sets: 4, reps_min: 12, reps_max: 15, rest_sec: 60 },
                    TemplateExerciseSpec { slug: "triceps-pushdown-rope-attachment", sets: 3, reps_min: 10, reps_max: 14, rest_sec: 60 },
                ],
            },
            TemplateRoutineSpec {
                name: "Pull · Puxar",
                description: "Dorsais, meio das costas, posterior de ombro e bíceps",
                weekdays: &[2, 5],
                exercises: &[
                    TemplateExerciseSpec { slug: "pullups", sets: 4, reps_min: 6, reps_max: 12, rest_sec: 120 },
                    TemplateExerciseSpec { slug: "bent-over-barbell-row", sets: 4, reps_min: 8, reps_max: 10, rest_sec: 120 },
                    TemplateExerciseSpec { slug: "seated-cable-rows", sets: 3, reps_min: 10, reps_max: 12, rest_sec: 90 },
                    TemplateExerciseSpec { slug: "face-pull", sets: 4, reps_min: 12, reps_max: 16, rest_sec: 60 },
                    TemplateExerciseSpec { slug: "barbell-curl", sets: 3, reps_min: 8, reps_max: 12, rest_sec: 60 },
                    TemplateExerciseSpec { slug: "alternate-hammer-curl", sets: 3, reps_min: 10, reps_max: 12, rest_sec: 60 },
                ],
            },
            TemplateRoutineSpec {
                name: "Legs · Pernas",
                description: "Quadríceps, posteriores, glúteos, panturrilha e core",
                weekdays: &[3, 6],
                exercises: &[
                    TemplateExerciseSpec { slug: "barbell-squat", sets: 4, reps_min: 6, reps_max: 10, rest_sec: 150 },
                    TemplateExerciseSpec { slug: "romanian-deadlift", sets: 4, reps_min: 8, reps_max: 10, rest_sec: 120 },
                    TemplateExerciseSpec { slug: "leg-press", sets: 3, reps_min: 10, reps_max: 12, rest_sec: 120 },
                    TemplateExerciseSpec { slug: "barbell-hip-thrust", sets: 3, reps_min: 8, reps_max: 12, rest_sec: 90 },
                    TemplateExerciseSpec { slug: "lying-leg-curls", sets: 3, reps_min: 10, reps_max: 14, rest_sec: 60 },
                    TemplateExerciseSpec { slug: "standing-calf-raises", sets: 4, reps_min: 12, reps_max: 16, rest_sec: 45 },
                    TemplateExerciseSpec { slug: "hanging-leg-raise", sets: 3, reps_min: 10, reps_max: 15, rest_sec: 60 },
                ],
            },
        ],
    },
];

// ---------------------------------------------------------------------------
// 1. Catalog, Search, Detail, Custom Exercise, Favorite & Pinned Notes
// ---------------------------------------------------------------------------

pub async fn list_exercises(
    State(state): State<AppState>,
    auth: AuthUser,
    Query(query): Query<ExerciseQuery>,
) -> AppResult<Json<WorkoutExerciseListResponse>> {
    let page = query.page.unwrap_or(1).max(1);
    let page_size = query.page_size.unwrap_or(30).clamp(1, 100);
    let offset = (page - 1) * page_size;

    let q_norm = query
        .q
        .as_deref()
        .map(normalize_pt_search)
        .filter(|s| !s.is_empty());

    let muscle = query
        .muscle
        .as_deref()
        .map(str::trim)
        .filter(|s| !s.is_empty() && *s != "all")
        .map(str::to_lowercase);

    if let Some(ref m) = muscle {
        if !VALID_MUSCLES.contains(&m.as_str()) {
            return Err(AppError::validation("Grupo muscular inválido.", Some("muscle")));
        }
    }

    let equipments: Option<Vec<String>> = query
        .equipment
        .as_deref()
        .map(|raw| {
            raw.split(',')
                .map(|s| s.trim().to_lowercase())
                .filter(|s| !s.is_empty() && s != "all")
                .collect::<Vec<_>>()
        })
        .filter(|v| !v.is_empty());

    if let Some(ref eqs) = equipments {
        if eqs.iter().any(|e| !VALID_EQUIPMENTS.contains(&e.as_str())) {
            return Err(AppError::validation("Equipamento inválido.", Some("equipment")));
        }
    }

    let favorites_only = query.favorites_only.unwrap_or(false);
    let like_pattern = q_norm.as_ref().map(|s| format!("%{s}%"));

    let total: i64 = sqlx::query_scalar(
        r#"
        SELECT COUNT(*)
        FROM workout_exercises e
        LEFT JOIN user_exercise_stats s
               ON s.exercise_id = e.id AND s.user_id = $1
        WHERE (e.owner_user_id IS NULL OR e.owner_user_id = $1)
          AND ($2::TEXT IS NULL OR e.muscle_group = $2)
          AND ($3::TEXT[] IS NULL OR e.equipment = ANY($3))
          AND (NOT $4 OR COALESCE(s.is_favorite, FALSE) = TRUE)
          AND (
            $5::TEXT IS NULL
            OR e.search_text ILIKE $6
            OR similarity(e.search_text, $5) >= 0.22
          )
        "#,
    )
    .bind(auth.user_id)
    .bind(&muscle)
    .bind(&equipments)
    .bind(favorites_only)
    .bind(&q_norm)
    .bind(&like_pattern)
    .fetch_one(&state.pool)
    .await?;

    let rows: Vec<ExerciseJoinRow> = sqlx::query_as(
        r#"
        SELECT
            e.id, e.owner_user_id, e.slug, e.name_pt, e.muscle_group,
            e.primary_muscles, e.secondary_muscles, e.equipment, e.tracking_mode,
            e.level, e.met_value, e.instructions_pt, e.common_mistakes_pt,
            e.media_kind, e.media_url, e.poster_url,
            COALESCE(s.is_favorite, FALSE) AS is_favorite,
            s.best_weight_kg, s.best_1rm_kg,
            COALESCE(s.last_session_sets, '[]'::jsonb) AS last_session_sets,
            s.pinned_note
        FROM workout_exercises e
        LEFT JOIN user_exercise_stats s
               ON s.exercise_id = e.id AND s.user_id = $1
        WHERE (e.owner_user_id IS NULL OR e.owner_user_id = $1)
          AND ($2::TEXT IS NULL OR e.muscle_group = $2)
          AND ($3::TEXT[] IS NULL OR e.equipment = ANY($3))
          AND (NOT $4 OR COALESCE(s.is_favorite, FALSE) = TRUE)
          AND (
            $5::TEXT IS NULL
            OR e.search_text ILIKE $6
            OR similarity(e.search_text, $5) >= 0.22
          )
        ORDER BY
          CASE WHEN $5::TEXT IS NOT NULL AND e.search_text ILIKE $6 THEN 1 ELSE 0 END DESC,
          CASE WHEN $5::TEXT IS NOT NULL THEN similarity(e.search_text, $5) ELSE 0 END DESC,
          COALESCE(s.is_favorite, FALSE) DESC,
          CASE WHEN e.owner_user_id = $1 THEN 1 ELSE 0 END DESC,
          e.popularity_score DESC,
          e.name_pt ASC
        LIMIT $7 OFFSET $8
        "#,
    )
    .bind(auth.user_id)
    .bind(&muscle)
    .bind(&equipments)
    .bind(favorites_only)
    .bind(&q_norm)
    .bind(&like_pattern)
    .bind(page_size)
    .bind(offset)
    .fetch_all(&state.pool)
    .await?;

    Ok(Json(WorkoutExerciseListResponse {
        items: rows.into_iter().map(WorkoutExerciseDto::from).collect(),
        total,
        page,
        page_size,
    }))
}

pub async fn get_exercise_detail(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(exercise_id): Path<Uuid>,
) -> AppResult<Json<WorkoutExerciseDetailResponse>> {
    let row: Option<ExerciseJoinRow> = sqlx::query_as(
        r#"
        SELECT
            e.id, e.owner_user_id, e.slug, e.name_pt, e.muscle_group,
            e.primary_muscles, e.secondary_muscles, e.equipment, e.tracking_mode,
            e.level, e.met_value, e.instructions_pt, e.common_mistakes_pt,
            e.media_kind, e.media_url, e.poster_url,
            COALESCE(s.is_favorite, FALSE) AS is_favorite,
            s.best_weight_kg, s.best_1rm_kg,
            COALESCE(s.last_session_sets, '[]'::jsonb) AS last_session_sets,
            s.pinned_note
        FROM workout_exercises e
        LEFT JOIN user_exercise_stats s
               ON s.exercise_id = e.id AND s.user_id = $1
        WHERE e.id = $2
          AND (e.owner_user_id IS NULL OR e.owner_user_id = $1)
        "#,
    )
    .bind(auth.user_id)
    .bind(exercise_id)
    .fetch_optional(&state.pool)
    .await?;

    let exercise = match row {
        Some(r) => WorkoutExerciseDto::from(r),
        None => return Err(AppError::not_found("EXERCISE_NOT_FOUND", "Exercício não encontrado.")),
    };

    #[derive(FromRow)]
    struct ExHistoryRow {
        log_date: NaiveDate,
        title: String,
        max_weight_kg: Option<Decimal>,
        best_reps: Option<i16>,
        est_1rm_kg: Option<Decimal>,
        volume_kg: Decimal,
    }

    let history_rows: Vec<ExHistoryRow> = sqlx::query_as(
        r#"
        SELECT
            ws.log_date,
            ws.title,
            MAX(wset.weight_kg) FILTER (WHERE wset.set_type <> 'warmup') AS max_weight_kg,
            MAX(wset.reps) FILTER (WHERE wset.set_type <> 'warmup') AS best_reps,
            MAX(wset.est_1rm_kg) FILTER (WHERE wset.set_type <> 'warmup') AS est_1rm_kg,
            COALESCE(SUM(COALESCE(wset.weight_kg, 0) * COALESCE(wset.reps, 0)) FILTER (WHERE wset.set_type <> 'warmup'), 0) AS volume_kg
        FROM workout_sessions ws
        JOIN workout_session_exercises wse ON wse.session_id = ws.id
        JOIN workout_sets wset ON wset.session_exercise_id = wse.id
        WHERE ws.user_id = $1
          AND ws.deleted_at IS NULL
          AND wse.exercise_id = $2
        GROUP BY ws.id, ws.log_date, ws.title, ws.started_at
        ORDER BY ws.log_date DESC, ws.started_at DESC
        LIMIT 12
        "#,
    )
    .bind(auth.user_id)
    .bind(exercise_id)
    .fetch_all(&state.pool)
    .await?;

    let history = history_rows
        .into_iter()
        .map(|r| WorkoutExerciseHistoryPoint {
            date: r.log_date,
            session_title: r.title,
            max_weight_kg: opt_dec_to_f64(r.max_weight_kg),
            best_reps: r.best_reps,
            est_1rm_kg: opt_dec_to_f64(r.est_1rm_kg),
            volume_kg: dec_to_f64(r.volume_kg),
        })
        .collect();

    let sub_rows: Vec<ExerciseJoinRow> = sqlx::query_as(
        r#"
        SELECT
            e.id, e.owner_user_id, e.slug, e.name_pt, e.muscle_group,
            e.primary_muscles, e.secondary_muscles, e.equipment, e.tracking_mode,
            e.level, e.met_value, e.instructions_pt, e.common_mistakes_pt,
            e.media_kind, e.media_url, e.poster_url,
            COALESCE(s.is_favorite, FALSE) AS is_favorite,
            s.best_weight_kg, s.best_1rm_kg,
            COALESCE(s.last_session_sets, '[]'::jsonb) AS last_session_sets,
            s.pinned_note
        FROM workout_exercises ref
        JOIN workout_exercises e ON e.muscle_group = ref.muscle_group AND e.id <> ref.id
        LEFT JOIN user_exercise_stats s
               ON s.exercise_id = e.id AND s.user_id = $1
        LEFT JOIN user_workout_prefs p ON p.user_id = $1
        WHERE ref.id = $2
          AND (e.owner_user_id IS NULL OR e.owner_user_id = $1)
        ORDER BY
          COALESCE(e.movement_pattern = ref.movement_pattern, FALSE) DESC,
          (COALESCE(cardinality(p.available_equipment), 0) = 0
            OR e.equipment = ANY(p.available_equipment)) DESC,
          ABS(array_position(ARRAY['beginner','intermediate','advanced'], e.level)
            - array_position(ARRAY['beginner','intermediate','advanced'], ref.level)) ASC,
          e.popularity_score DESC,
          e.name_pt ASC
        LIMIT 6
        "#,
    )
    .bind(auth.user_id)
    .bind(exercise_id)
    .fetch_all(&state.pool)
    .await?;

    Ok(Json(WorkoutExerciseDetailResponse {
        exercise,
        history,
        substitutes: sub_rows.into_iter().map(WorkoutExerciseDto::from).collect(),
    }))
}

pub async fn create_custom_exercise(
    State(state): State<AppState>,
    auth: AuthUser,
    headers: HeaderMap,
    Json(input): Json<CreateCustomExerciseInput>,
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

    let name_pt = input.name_pt.trim().to_string();
    if name_pt.is_empty() || name_pt.chars().count() > 120 {
        if let Some(ref key) = idem_key {
            idempotency::release_key_on_error(&state.pool, auth.user_id, key).await;
        }
        return Err(AppError::validation(
            "Informe o nome do exercício (até 120 caracteres).",
            Some("namePt"),
        ));
    }

    let muscle = input.muscle_group.trim().to_lowercase();
    if !VALID_MUSCLES.contains(&muscle.as_str()) {
        if let Some(ref key) = idem_key {
            idempotency::release_key_on_error(&state.pool, auth.user_id, key).await;
        }
        return Err(AppError::validation("Grupo muscular inválido.", Some("muscleGroup")));
    }

    let equipment = input.equipment.trim().to_lowercase();
    if !VALID_EQUIPMENTS.contains(&equipment.as_str()) {
        if let Some(ref key) = idem_key {
            idempotency::release_key_on_error(&state.pool, auth.user_id, key).await;
        }
        return Err(AppError::validation("Equipamento inválido.", Some("equipment")));
    }

    let tracking_mode = input
        .tracking_mode
        .as_deref()
        .map(|s| s.trim().to_lowercase())
        .unwrap_or_else(|| {
            if equipment == "bodyweight" {
                "bodyweight_reps".to_string()
            } else {
                "weight_reps".to_string()
            }
        });
    if !VALID_TRACKING_MODES.contains(&tracking_mode.as_str()) {
        if let Some(ref key) = idem_key {
            idempotency::release_key_on_error(&state.pool, auth.user_id, key).await;
        }
        return Err(AppError::validation("Modo de registro inválido.", Some("trackingMode")));
    }

    let instructions: Vec<String> = input
        .instructions_pt
        .unwrap_or_default()
        .into_iter()
        .map(|s| s.trim().to_string())
        .filter(|s| !s.is_empty())
        .take(8)
        .collect();

    let pinned_note = input
        .pinned_note
        .as_deref()
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .map(|s| s.chars().take(240).collect::<String>());

    let id = input.id.unwrap_or_else(Uuid::now_v7);
    let search_text = format!("{} {} {}", normalize_pt_search(&name_pt), muscle, equipment);
    let primary_muscles = vec![muscle.clone()];
    let secondary_muscles: Vec<String> = Vec::new();
    let mistakes: Vec<String> = Vec::new();

    let insert_res = sqlx::query(
        r#"
        INSERT INTO workout_exercises (
            id, owner_user_id, slug, name_pt, search_text, muscle_group,
            primary_muscles, secondary_muscles, equipment, tracking_mode,
            level, met_value, instructions_pt, common_mistakes_pt,
            media_kind, media_url, poster_url, popularity_score
        )
        VALUES (
            $1, $2, NULL, $3, $4, $5,
            $6, $7, $8, $9,
            'intermediate', 5.00, $10, $11,
            'svg', NULL, NULL, 10
        )
        ON CONFLICT (id) DO NOTHING
        "#,
    )
    .bind(id)
    .bind(auth.user_id)
    .bind(&name_pt)
    .bind(&search_text)
    .bind(&muscle)
    .bind(&primary_muscles)
    .bind(&secondary_muscles)
    .bind(&equipment)
    .bind(&tracking_mode)
    .bind(&instructions)
    .bind(&mistakes)
    .execute(&state.pool)
    .await;

    if let Err(err) = insert_res {
        if let Some(ref key) = idem_key {
            idempotency::release_key_on_error(&state.pool, auth.user_id, key).await;
        }
        return Err(err.into());
    }

    if let Some(ref note) = pinned_note {
        let _ = sqlx::query(
            r#"
            INSERT INTO user_exercise_stats (user_id, exercise_id, pinned_note)
            VALUES ($1, $2, $3)
            ON CONFLICT (user_id, exercise_id)
            DO UPDATE SET pinned_note = EXCLUDED.pinned_note, updated_at = now()
            "#,
        )
        .bind(auth.user_id)
        .bind(id)
        .bind(note)
        .execute(&state.pool)
        .await;
    }

    let dto = WorkoutExerciseDto {
        id,
        is_custom: true,
        slug: None,
        name_pt,
        muscle_group: muscle,
        primary_muscles,
        secondary_muscles,
        equipment,
        tracking_mode,
        level: "intermediate".to_string(),
        met_value: 5.0,
        instructions_pt: instructions,
        common_mistakes_pt: mistakes,
        media_kind: "svg".to_string(),
        media_url: None,
        poster_url: None,
        is_favorite: false,
        best_weight_kg: None,
        best_1rm_kg: None,
        last_session_sets: Vec::new(),
        pinned_note,
    };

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

pub async fn toggle_exercise_favorite(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(exercise_id): Path<Uuid>,
) -> AppResult<Json<Value>> {
    let exists: bool = sqlx::query_scalar(
        "SELECT EXISTS(SELECT 1 FROM workout_exercises WHERE id = $1 AND (owner_user_id IS NULL OR owner_user_id = $2))",
    )
    .bind(exercise_id)
    .bind(auth.user_id)
    .fetch_one(&state.pool)
    .await?;

    if !exists {
        return Err(AppError::not_found("EXERCISE_NOT_FOUND", "Exercício não encontrado."));
    }

    let is_fav: bool = sqlx::query_scalar(
        r#"
        INSERT INTO user_exercise_stats (user_id, exercise_id, is_favorite)
        VALUES ($1, $2, TRUE)
        ON CONFLICT (user_id, exercise_id)
        DO UPDATE SET is_favorite = NOT user_exercise_stats.is_favorite, updated_at = now()
        RETURNING is_favorite
        "#,
    )
    .bind(auth.user_id)
    .bind(exercise_id)
    .fetch_one(&state.pool)
    .await?;

    Ok(Json(serde_json::json!({
        "exerciseId": exercise_id,
        "isFavorite": is_fav
    })))
}

pub async fn update_exercise_note(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(exercise_id): Path<Uuid>,
    Json(input): Json<UpdatePinnedNoteInput>,
) -> AppResult<Json<Value>> {
    let note = input
        .pinned_note
        .as_deref()
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .map(|s| s.chars().take(240).collect::<String>());

    sqlx::query(
        r#"
        INSERT INTO user_exercise_stats (user_id, exercise_id, pinned_note)
        VALUES ($1, $2, $3)
        ON CONFLICT (user_id, exercise_id)
        DO UPDATE SET pinned_note = EXCLUDED.pinned_note, updated_at = now()
        "#,
    )
    .bind(auth.user_id)
    .bind(exercise_id)
    .bind(&note)
    .execute(&state.pool)
    .await?;

    Ok(Json(serde_json::json!({
        "exerciseId": exercise_id,
        "pinnedNote": note
    })))
}

// ---------------------------------------------------------------------------
// 2. Workout Preferences (W31)
// ---------------------------------------------------------------------------

pub(crate) async fn load_prefs(state: &AppState, user_id: Uuid) -> AppResult<WorkoutPrefsDto> {
    let row: Option<WorkoutPrefsDto> = sqlx::query_as(
        r#"
        SELECT default_rest_sec, sound_enabled, show_rpe, sync_to_diary, available_equipment,
               available_accessories, training_level, training_goal, training_minutes
        FROM user_workout_prefs
        WHERE user_id = $1
        "#,
    )
    .bind(user_id)
    .fetch_optional(&state.pool)
    .await?;
    Ok(row.unwrap_or_default())
}

pub async fn get_prefs(
    State(state): State<AppState>,
    auth: AuthUser,
) -> AppResult<Json<WorkoutPrefsDto>> {
    Ok(Json(load_prefs(&state, auth.user_id).await?))
}

fn known_values(values: Vec<String>, valid: &[&str]) -> Vec<String> {
    values
        .into_iter()
        .map(|v| v.trim().to_lowercase())
        .filter(|v| valid.contains(&v.as_str()))
        .collect()
}

pub async fn update_prefs(
    State(state): State<AppState>,
    auth: AuthUser,
    Json(input): Json<UpdateWorkoutPrefsInput>,
) -> AppResult<Json<WorkoutPrefsDto>> {
    if input.training_level.as_deref().is_some_and(|v| !VALID_TRAINING_LEVELS.contains(&v)) {
        return Err(AppError::validation("Experiência inválida.", Some("trainingLevel")));
    }
    if input.training_goal.as_deref().is_some_and(|v| !VALID_TRAINING_GOALS.contains(&v)) {
        return Err(AppError::validation("Objetivo inválido.", Some("trainingGoal")));
    }
    if input.training_minutes.is_some_and(|v| !VALID_TRAINING_MINUTES.contains(&v)) {
        return Err(AppError::validation(
            "Escolha 20, 30, 45 ou 60 minutos.",
            Some("trainingMinutes"),
        ));
    }

    let current = load_prefs(&state, auth.user_id).await?;
    let prefs = WorkoutPrefsDto {
        default_rest_sec: input
            .default_rest_sec
            .unwrap_or(current.default_rest_sec)
            .clamp(15, 600),
        sound_enabled: input.sound_enabled.unwrap_or(current.sound_enabled),
        show_rpe: input.show_rpe.unwrap_or(current.show_rpe),
        sync_to_diary: input.sync_to_diary.unwrap_or(current.sync_to_diary),
        available_equipment: input
            .available_equipment
            .map_or(current.available_equipment, |v| known_values(v, VALID_EQUIPMENTS)),
        available_accessories: input
            .available_accessories
            .map_or(current.available_accessories, |v| known_values(v, VALID_ACCESSORIES)),
        training_level: input.training_level.or(current.training_level),
        training_goal: input.training_goal.or(current.training_goal),
        training_minutes: input.training_minutes.or(current.training_minutes),
    };

    sqlx::query(
        r#"
        INSERT INTO user_workout_prefs (
            user_id, default_rest_sec, sound_enabled, show_rpe, sync_to_diary, available_equipment,
            available_accessories, training_level, training_goal, training_minutes, updated_at
        )
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, now())
        ON CONFLICT (user_id)
        DO UPDATE SET
            default_rest_sec = EXCLUDED.default_rest_sec,
            sound_enabled = EXCLUDED.sound_enabled,
            show_rpe = EXCLUDED.show_rpe,
            sync_to_diary = EXCLUDED.sync_to_diary,
            available_equipment = EXCLUDED.available_equipment,
            available_accessories = EXCLUDED.available_accessories,
            training_level = EXCLUDED.training_level,
            training_goal = EXCLUDED.training_goal,
            training_minutes = EXCLUDED.training_minutes,
            updated_at = now()
        "#,
    )
    .bind(auth.user_id)
    .bind(prefs.default_rest_sec)
    .bind(prefs.sound_enabled)
    .bind(prefs.show_rpe)
    .bind(prefs.sync_to_diary)
    .bind(&prefs.available_equipment)
    .bind(&prefs.available_accessories)
    .bind(&prefs.training_level)
    .bind(&prefs.training_goal)
    .bind(prefs.training_minutes)
    .execute(&state.pool)
    .await?;

    Ok(Json(prefs))
}

// ---------------------------------------------------------------------------
// 3. Routines & Curated BR Templates (W08, W09, W10)
// ---------------------------------------------------------------------------

pub async fn list_templates() -> Json<Vec<RoutineTemplateSummaryDto>> {
    Json(
        BR_TEMPLATES
            .iter()
            .map(|t| RoutineTemplateSummaryDto {
                slug: t.slug.to_string(),
                name: t.name.to_string(),
                subtitle: t.subtitle.to_string(),
                environment: t.environment.to_string(),
                days_per_week: t.days_per_week,
                routine_count: t.routines.len(),
                exercise_count: t.routines.iter().map(|r| r.exercises.len()).sum(),
            })
            .collect(),
    )
}

async fn load_routines_for_user(
    state: &AppState,
    user_id: Uuid,
    only_routine_id: Option<Uuid>,
) -> AppResult<Vec<RoutineDto>> {
    #[derive(FromRow)]
    struct RoutineHeaderRow {
        id: Uuid,
        name: String,
        description: Option<String>,
        weekdays: Vec<i16>,
        position: i16,
        updated_at: DateTime<Utc>,
    }

    let routines: Vec<RoutineHeaderRow> = sqlx::query_as(
        r#"
        SELECT id, name, description, weekdays, position, updated_at
        FROM workout_routines
        WHERE user_id = $1
          AND deleted_at IS NULL
          AND is_archived = FALSE
          AND ($2::UUID IS NULL OR id = $2)
        ORDER BY position ASC, created_at ASC
        "#,
    )
    .bind(user_id)
    .bind(only_routine_id)
    .fetch_all(&state.pool)
    .await?;

    if routines.is_empty() {
        return Ok(Vec::new());
    }

    let routine_ids: Vec<Uuid> = routines.iter().map(|r| r.id).collect();

    #[derive(FromRow)]
    struct RoutineItemRow {
        id: Uuid,
        routine_id: Uuid,
        exercise_id: Uuid,
        position: i16,
        target_sets: i16,
        target_reps_min: Option<i16>,
        target_reps_max: Option<i16>,
        rest_seconds: i16,
        superset_group: Option<i16>,
        routine_pinned_note: Option<String>,
        owner_user_id: Option<Uuid>,
        slug: Option<String>,
        name_pt: String,
        muscle_group: String,
        primary_muscles: Vec<String>,
        secondary_muscles: Vec<String>,
        equipment: String,
        tracking_mode: String,
        level: String,
        met_value: Decimal,
        instructions_pt: Vec<String>,
        common_mistakes_pt: Vec<String>,
        media_kind: String,
        media_url: Option<String>,
        poster_url: Option<String>,
        is_favorite: bool,
        best_weight_kg: Option<Decimal>,
        best_1rm_kg: Option<Decimal>,
        last_session_sets: Value,
        stat_pinned_note: Option<String>,
    }

    let item_rows: Vec<RoutineItemRow> = sqlx::query_as(
        r#"
        SELECT
            re.id, re.routine_id, re.exercise_id, re.position,
            re.target_sets, re.target_reps_min, re.target_reps_max,
            re.rest_seconds, re.superset_group,
            re.pinned_note AS routine_pinned_note,
            e.owner_user_id, e.slug, e.name_pt, e.muscle_group,
            e.primary_muscles, e.secondary_muscles, e.equipment, e.tracking_mode,
            e.level, e.met_value, e.instructions_pt, e.common_mistakes_pt,
            e.media_kind, e.media_url, e.poster_url,
            COALESCE(s.is_favorite, FALSE) AS is_favorite,
            s.best_weight_kg, s.best_1rm_kg,
            COALESCE(s.last_session_sets, '[]'::jsonb) AS last_session_sets,
            s.pinned_note AS stat_pinned_note
        FROM workout_routine_exercises re
        JOIN workout_exercises e ON e.id = re.exercise_id
        LEFT JOIN user_exercise_stats s ON s.exercise_id = e.id AND s.user_id = $1
        WHERE re.routine_id = ANY($2)
        ORDER BY re.position ASC
        "#,
    )
    .bind(user_id)
    .bind(&routine_ids)
    .fetch_all(&state.pool)
    .await?;

    let mut by_routine: HashMap<Uuid, Vec<RoutineExerciseDto>> = HashMap::new();
    for r in item_rows {
        let snaps: Vec<LastSessionSetSnap> =
            serde_json::from_value(r.last_session_sets).unwrap_or_default();
        let ex_dto = WorkoutExerciseDto {
            id: r.exercise_id,
            is_custom: r.owner_user_id.is_some(),
            slug: r.slug,
            name_pt: r.name_pt,
            muscle_group: r.muscle_group,
            primary_muscles: r.primary_muscles,
            secondary_muscles: r.secondary_muscles,
            equipment: r.equipment,
            tracking_mode: r.tracking_mode,
            level: r.level,
            met_value: dec_to_f64(r.met_value),
            instructions_pt: r.instructions_pt,
            common_mistakes_pt: r.common_mistakes_pt,
            media_kind: r.media_kind,
            media_url: r.media_url,
            poster_url: r.poster_url,
            is_favorite: r.is_favorite,
            best_weight_kg: opt_dec_to_f64(r.best_weight_kg),
            best_1rm_kg: opt_dec_to_f64(r.best_1rm_kg),
            last_session_sets: snaps,
            pinned_note: r.stat_pinned_note.clone().or(r.routine_pinned_note.clone()),
        };
        by_routine
            .entry(r.routine_id)
            .or_default()
            .push(RoutineExerciseDto {
                id: r.id,
                exercise_id: r.exercise_id,
                position: r.position,
                target_sets: r.target_sets,
                target_reps_min: r.target_reps_min,
                target_reps_max: r.target_reps_max,
                rest_seconds: r.rest_seconds,
                superset_group: r.superset_group,
                pinned_note: r.routine_pinned_note.or(r.stat_pinned_note),
                exercise: ex_dto,
            });
    }

    Ok(routines
        .into_iter()
        .map(|r| RoutineDto {
            id: r.id,
            name: r.name,
            description: r.description,
            weekdays: r.weekdays,
            position: r.position,
            updated_at: r.updated_at,
            exercises: by_routine.remove(&r.id).unwrap_or_default(),
        })
        .collect())
}

pub async fn list_routines(
    State(state): State<AppState>,
    auth: AuthUser,
) -> AppResult<Json<Vec<RoutineDto>>> {
    let items = load_routines_for_user(&state, auth.user_id, None).await?;
    Ok(Json(items))
}

pub async fn upsert_routine_core(
    state: &AppState,
    user_id: Uuid,
    routine_id_override: Option<Uuid>,
    input: &UpsertRoutineInput,
) -> AppResult<RoutineDto> {
    let name = input.name.trim().to_string();
    if name.is_empty() || name.chars().count() > 100 {
        return Err(AppError::validation(
            "Informe o nome da ficha (até 100 caracteres).",
            Some("name"),
        ));
    }
    if input.exercises.len() > 30 {
        return Err(AppError::validation(
            "Cada ficha aceita no máximo 30 exercícios.",
            Some("exercises"),
        ));
    }

    let description = input
        .description
        .as_deref()
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .map(|s| s.chars().take(280).collect::<String>());

    let weekdays: Vec<i16> = input
        .weekdays
        .clone()
        .unwrap_or_default()
        .into_iter()
        .filter(|d| (0..=6).contains(d))
        .collect::<HashSet<_>>()
        .into_iter()
        .collect();
    let mut weekdays_sorted = weekdays;
    weekdays_sorted.sort_unstable();

    let id = routine_id_override
        .or(input.id)
        .unwrap_or_else(Uuid::now_v7);

    let mut tx = state.pool.begin().await?;

    let existing_owner: Option<(Uuid,)> =
        sqlx::query_as("SELECT user_id FROM workout_routines WHERE id = $1")
            .bind(id)
            .fetch_optional(&mut *tx)
            .await?;

    if let Some((owner,)) = existing_owner {
        if owner != user_id {
            return Err(AppError::forbidden("Sem permissão para editar esta ficha."));
        }
        sqlx::query(
            r#"
            UPDATE workout_routines
            SET name = $1, description = $2, weekdays = $3,
                position = COALESCE($4, position),
                deleted_at = NULL, updated_at = now()
            WHERE id = $5 AND user_id = $6
            "#,
        )
        .bind(&name)
        .bind(&description)
        .bind(&weekdays_sorted)
        .bind(input.position)
        .bind(id)
        .bind(user_id)
        .execute(&mut *tx)
        .await?;
    } else {
        let next_pos: i16 = match input.position {
            Some(p) => p,
            None => {
                let count: i64 = sqlx::query_scalar(
                    "SELECT COUNT(*) FROM workout_routines WHERE user_id = $1 AND deleted_at IS NULL",
                )
                .bind(user_id)
                .fetch_one(&mut *tx)
                .await?;
                i16::try_from(count).unwrap_or(0)
            }
        };
        sqlx::query(
            r#"
            INSERT INTO workout_routines (id, user_id, name, description, weekdays, position)
            VALUES ($1, $2, $3, $4, $5, $6)
            "#,
        )
        .bind(id)
        .bind(user_id)
        .bind(&name)
        .bind(&description)
        .bind(&weekdays_sorted)
        .bind(next_pos)
        .execute(&mut *tx)
        .await?;
    }

    sqlx::query("DELETE FROM workout_routine_exercises WHERE routine_id = $1")
        .bind(id)
        .execute(&mut *tx)
        .await?;

    for (idx, ex) in input.exercises.iter().enumerate() {
        let valid_ex: bool = sqlx::query_scalar(
            "SELECT EXISTS(SELECT 1 FROM workout_exercises WHERE id = $1 AND (owner_user_id IS NULL OR owner_user_id = $2))",
        )
        .bind(ex.exercise_id)
        .bind(user_id)
        .fetch_one(&mut *tx)
        .await?;
        if !valid_ex {
            return Err(AppError::validation(
                "Um dos exercícios selecionados não foi encontrado.",
                Some("exercises"),
            ));
        }
        let target_sets = ex.target_sets.clamp(1, 20);
        // Fichas antigas podem chegar com a faixa invertida, inclusive pela fila do aparelho.
        // Recusar deixaria a ficha presa, então os dois valores trocam de lugar.
        let (reps_min, reps_max) = match (
            ex.target_reps_min.map(|v| v.clamp(1, 200)),
            ex.target_reps_max.map(|v| v.clamp(1, 200)),
        ) {
            (Some(min), Some(max)) if min > max => (Some(max), Some(min)),
            range => range,
        };
        let rest_sec = ex.rest_seconds.unwrap_or(90).clamp(0, 600);
        let note = ex
            .pinned_note
            .as_deref()
            .map(str::trim)
            .filter(|s| !s.is_empty())
            .map(|s| s.chars().take(240).collect::<String>());

        sqlx::query(
            r#"
            INSERT INTO workout_routine_exercises (
                id, routine_id, exercise_id, position, target_sets,
                target_reps_min, target_reps_max, rest_seconds, superset_group, pinned_note
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
            "#,
        )
        .bind(Uuid::now_v7())
        .bind(id)
        .bind(ex.exercise_id)
        .bind(idx as i16)
        .bind(target_sets)
        .bind(reps_min)
        .bind(reps_max)
        .bind(rest_sec)
        .bind(ex.superset_group)
        .bind(&note)
        .execute(&mut *tx)
        .await?;

        if let Some(ref n) = note {
            sqlx::query(
                r#"
                INSERT INTO user_exercise_stats (user_id, exercise_id, pinned_note)
                VALUES ($1, $2, $3)
                ON CONFLICT (user_id, exercise_id)
                DO UPDATE SET pinned_note = EXCLUDED.pinned_note, updated_at = now()
                "#,
            )
            .bind(user_id)
            .bind(ex.exercise_id)
            .bind(n)
            .execute(&mut *tx)
            .await?;
        }
    }

    tx.commit().await?;

    let mut loaded = load_routines_for_user(state, user_id, Some(id)).await?;
    loaded
        .pop()
        .ok_or_else(|| AppError::Internal(anyhow::anyhow!("falha ao recarregar ficha salva")))
}

pub async fn create_routine(
    State(state): State<AppState>,
    auth: AuthUser,
    headers: HeaderMap,
    Json(input): Json<UpsertRoutineInput>,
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

    match upsert_routine_core(&state, auth.user_id, None, &input).await {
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

pub async fn update_routine(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(routine_id): Path<Uuid>,
    Json(input): Json<UpsertRoutineInput>,
) -> AppResult<Json<RoutineDto>> {
    let dto = upsert_routine_core(&state, auth.user_id, Some(routine_id), &input).await?;
    Ok(Json(dto))
}

pub async fn delete_routine(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(routine_id): Path<Uuid>,
) -> AppResult<StatusCode> {
    sqlx::query(
        "UPDATE workout_routines SET deleted_at = now(), updated_at = now() WHERE id = $1 AND user_id = $2 AND deleted_at IS NULL",
    )
    .bind(routine_id)
    .bind(auth.user_id)
    .execute(&state.pool)
    .await?;
    Ok(StatusCode::NO_CONTENT)
}

pub async fn clone_template(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(slug): Path<String>,
) -> AppResult<(StatusCode, Json<Vec<RoutineDto>>)> {
    let Some(pack) = BR_TEMPLATES.iter().find(|t| t.slug == slug) else {
        return Err(AppError::not_found("TEMPLATE_NOT_FOUND", "Modelo de ficha não encontrado."));
    };

    let all_slugs: Vec<String> = pack
        .routines
        .iter()
        .flat_map(|r| r.exercises.iter().map(|e| e.slug.to_string()))
        .collect();

    let found_rows: Vec<(String, Uuid)> = sqlx::query_as(
        "SELECT slug, id FROM workout_exercises WHERE owner_user_id IS NULL AND slug = ANY($1)",
    )
    .bind(&all_slugs)
    .fetch_all(&state.pool)
    .await?;

    let slug_map: HashMap<String, Uuid> = found_rows.into_iter().collect();

    let mut created = Vec::with_capacity(pack.routines.len());
    for r in pack.routines {
        let mut ex_inputs = Vec::with_capacity(r.exercises.len());
        for spec in r.exercises {
            if let Some(&ex_id) = slug_map.get(spec.slug) {
                ex_inputs.push(RoutineExerciseInput {
                    exercise_id: ex_id,
                    target_sets: spec.sets,
                    target_reps_min: Some(spec.reps_min),
                    target_reps_max: Some(spec.reps_max),
                    rest_seconds: Some(spec.rest_sec),
                    superset_group: None,
                    pinned_note: None,
                });
            }
        }
        let dto = upsert_routine_core(
            &state,
            auth.user_id,
            None,
            &UpsertRoutineInput {
                id: None,
                name: r.name.to_string(),
                description: Some(r.description.to_string()),
                weekdays: Some(r.weekdays.to_vec()),
                position: None,
                exercises: ex_inputs,
            },
        )
        .await?;
        created.push(dto);
    }

    Ok((StatusCode::CREATED, Json(created)))
}

// ---------------------------------------------------------------------------
// 4. Workout Sessions & Transactional Finish (W11-W20, Diary Bridge W17)
// ---------------------------------------------------------------------------

async fn load_sessions_for_user(
    state: &AppState,
    user_id: Uuid,
    only_session_id: Option<Uuid>,
    period: (Option<NaiveDate>, Option<NaiveDate>),
    limit: i64,
) -> AppResult<Vec<WorkoutSessionDto>> {
    #[derive(FromRow)]
    struct SessionRow {
        id: Uuid,
        routine_id: Option<Uuid>,
        exercise_log_id: Option<Uuid>,
        title: String,
        log_date: NaiveDate,
        started_at: DateTime<Utc>,
        finished_at: Option<DateTime<Utc>>,
        duration_sec: Option<i32>,
        total_volume_kg: Decimal,
        total_sets: i16,
        kcal_burned: i32,
        notes: Option<String>,
    }

    let sessions: Vec<SessionRow> = sqlx::query_as(
        r#"
        SELECT
            id, routine_id, exercise_log_id, title, log_date,
            started_at, finished_at, duration_sec, total_volume_kg,
            total_sets, kcal_burned, notes
        FROM workout_sessions
        WHERE user_id = $1
          AND deleted_at IS NULL
          AND ($2::UUID IS NULL OR id = $2)
          AND ($3::DATE IS NULL OR log_date >= $3)
          AND ($4::DATE IS NULL OR log_date <= $4)
        ORDER BY log_date DESC, started_at DESC
        LIMIT $5
        "#,
    )
    .bind(user_id)
    .bind(only_session_id)
    .bind(period.0)
    .bind(period.1)
    .bind(limit)
    .fetch_all(&state.pool)
    .await?;

    if sessions.is_empty() {
        return Ok(Vec::new());
    }

    let session_ids: Vec<Uuid> = sessions.iter().map(|s| s.id).collect();

    #[derive(FromRow)]
    struct SessionExRow {
        id: Uuid,
        session_id: Uuid,
        exercise_id: Uuid,
        name_pt: String,
        muscle_group: String,
        equipment: String,
        tracking_mode: String,
        media_url: Option<String>,
        poster_url: Option<String>,
        position: i16,
        superset_group: Option<i16>,
        rest_seconds: i16,
        notes: Option<String>,
    }

    let ex_rows: Vec<SessionExRow> = sqlx::query_as(
        r#"
        SELECT
            se.id, se.session_id, se.exercise_id,
            e.name_pt, e.muscle_group, e.equipment, e.tracking_mode,
            e.media_url, e.poster_url,
            se.position, se.superset_group, se.rest_seconds, se.notes
        FROM workout_session_exercises se
        JOIN workout_exercises e ON e.id = se.exercise_id
        WHERE se.session_id = ANY($1)
        ORDER BY se.position ASC
        "#,
    )
    .bind(&session_ids)
    .fetch_all(&state.pool)
    .await?;

    let se_ids: Vec<Uuid> = ex_rows.iter().map(|e| e.id).collect();

    #[derive(FromRow)]
    struct SetRow {
        id: Uuid,
        session_exercise_id: Uuid,
        set_number: i16,
        set_type: String,
        weight_kg: Option<Decimal>,
        reps: Option<i16>,
        duration_sec: Option<i32>,
        distance_m: Option<Decimal>,
        rpe: Option<Decimal>,
        est_1rm_kg: Option<Decimal>,
        is_pr: bool,
    }

    let set_rows: Vec<SetRow> = if se_ids.is_empty() {
        Vec::new()
    } else {
        sqlx::query_as(
            r#"
            SELECT
                id, session_exercise_id, set_number, set_type, weight_kg,
                reps, duration_sec, distance_m, rpe, est_1rm_kg, is_pr
            FROM workout_sets
            WHERE session_exercise_id = ANY($1)
            ORDER BY set_number ASC
            "#,
        )
        .bind(&se_ids)
        .fetch_all(&state.pool)
        .await?
    };

    let mut sets_by_se: HashMap<Uuid, Vec<WorkoutSetDto>> = HashMap::new();
    for s in set_rows {
        sets_by_se.entry(s.session_exercise_id).or_default().push(WorkoutSetDto {
            id: s.id,
            set_number: s.set_number,
            set_type: s.set_type,
            weight_kg: opt_dec_to_f64(s.weight_kg),
            reps: s.reps,
            duration_sec: s.duration_sec,
            distance_m: opt_dec_to_f64(s.distance_m),
            rpe: opt_dec_to_f64(s.rpe),
            est_1rm_kg: opt_dec_to_f64(s.est_1rm_kg),
            is_pr: s.is_pr,
        });
    }

    let mut ex_by_session: HashMap<Uuid, Vec<WorkoutSessionExerciseDto>> = HashMap::new();
    for e in ex_rows {
        let sets = sets_by_se.remove(&e.id).unwrap_or_default();
        ex_by_session
            .entry(e.session_id)
            .or_default()
            .push(WorkoutSessionExerciseDto {
                id: e.id,
                exercise_id: e.exercise_id,
                exercise_name_pt: e.name_pt,
                muscle_group: e.muscle_group,
                equipment: e.equipment,
                tracking_mode: e.tracking_mode,
                media_url: e.media_url,
                poster_url: e.poster_url,
                position: e.position,
                superset_group: e.superset_group,
                rest_seconds: e.rest_seconds,
                notes: e.notes,
                sets,
            });
    }

    Ok(sessions
        .into_iter()
        .map(|s| {
            let exercises = ex_by_session.remove(&s.id).unwrap_or_default();
            let pr_count = exercises
                .iter()
                .flat_map(|ex| ex.sets.iter())
                .filter(|st| st.is_pr)
                .count();
            WorkoutSessionDto {
                id: s.id,
                routine_id: s.routine_id,
                exercise_log_id: s.exercise_log_id,
                title: s.title,
                log_date: s.log_date,
                started_at: s.started_at,
                finished_at: s.finished_at,
                duration_sec: s.duration_sec.unwrap_or(0),
                total_volume_kg: dec_to_f64(s.total_volume_kg),
                total_sets: s.total_sets,
                kcal_burned: s.kcal_burned,
                pr_count,
                notes: s.notes,
                exercises,
            }
        })
        .collect())
}

pub async fn list_sessions(
    State(state): State<AppState>,
    auth: AuthUser,
    Query(query): Query<SessionsQuery>,
) -> AppResult<Json<Vec<WorkoutSessionDto>>> {
    let limit = query.limit.unwrap_or(25).clamp(1, 100);
    let items = load_sessions_for_user(&state, auth.user_id, None, (query.from, query.to), limit).await?;
    Ok(Json(items))
}

pub async fn get_session_detail(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(session_id): Path<Uuid>,
) -> AppResult<Json<WorkoutSessionDto>> {
    let mut items = load_sessions_for_user(&state, auth.user_id, Some(session_id), (None, None), 1).await?;
    match items.pop() {
        Some(s) => Ok(Json(s)),
        None => Err(AppError::not_found("SESSION_NOT_FOUND", "Treino não encontrado.")),
    }
}

pub async fn delete_session(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(session_id): Path<Uuid>,
) -> AppResult<StatusCode> {
    let linked: Option<(Option<Uuid>,)> = sqlx::query_as(
        "UPDATE workout_sessions SET deleted_at = now(), updated_at = now() WHERE id = $1 AND user_id = $2 AND deleted_at IS NULL RETURNING exercise_log_id",
    )
    .bind(session_id)
    .bind(auth.user_id)
    .fetch_optional(&state.pool)
    .await?;

    if let Some((Some(ex_log_id),)) = linked {
        let _ = sqlx::query(
            "UPDATE exercise_logs SET deleted_at = now() WHERE id = $1 AND user_id = $2 AND deleted_at IS NULL",
        )
        .bind(ex_log_id)
        .bind(auth.user_id)
        .execute(&state.pool)
        .await;
    }

    Ok(StatusCode::NO_CONTENT)
}

pub async fn finish_session_core(
    state: &AppState,
    user_id: Uuid,
    session_id_override: Option<Uuid>,
    input: &FinishWorkoutSessionInput,
) -> AppResult<FinishWorkoutResponse> {
    let title = input.title.trim().to_string();
    if title.is_empty() || title.chars().count() > 120 {
        return Err(AppError::validation(
            "Informe o título do treino (até 120 caracteres).",
            Some("title"),
        ));
    }
    if input.exercises.is_empty() {
        return Err(AppError::validation(
            "Adicione pelo menos um exercício ao treino antes de finalizar.",
            Some("exercises"),
        ));
    }

    let duration_sec = input.duration_sec.clamp(30, 43200);
    let finished_at = input.finished_at.unwrap_or_else(Utc::now);
    let session_id = session_id_override
        .or(input.id)
        .unwrap_or_else(Uuid::now_v7);

    // Check if session already exists (idempotent replay by session UUID)
    let existing_session: Option<(Uuid, Option<Uuid>, i32)> = sqlx::query_as(
        "SELECT user_id, exercise_log_id, kcal_burned FROM workout_sessions WHERE id = $1 AND deleted_at IS NULL",
    )
    .bind(session_id)
    .fetch_optional(&state.pool)
    .await?;

    if let Some((owner, ex_log_id, kcal)) = existing_session {
        if owner != user_id {
            return Err(AppError::forbidden("Sem permissão para alterar este treino."));
        }
        let mut loaded = load_sessions_for_user(state, user_id, Some(session_id), (None, None), 1).await?;
        if let Some(session) = loaded.pop() {
            return Ok(FinishWorkoutResponse {
                session,
                prs: Vec::new(),
                diary_exercise_log_id: ex_log_id,
                kcal_burned: kcal,
            });
        }
    }

    let mut tx = state.pool.begin().await?;

    // Validate routine ownership if linked
    let safe_routine_id = if let Some(rid) = input.routine_id {
        let owns: bool = sqlx::query_scalar(
            "SELECT EXISTS(SELECT 1 FROM workout_routines WHERE id = $1 AND user_id = $2)",
        )
        .bind(rid)
        .bind(user_id)
        .fetch_one(&mut *tx)
        .await?;
        if owns { Some(rid) } else { None }
    } else {
        None
    };

    // Fetch exercise metadata (name_pt, met_value)
    let ex_ids: Vec<Uuid> = input.exercises.iter().map(|e| e.exercise_id).collect();
    let meta_rows: Vec<(Uuid, String, Decimal)> = sqlx::query_as(
        "SELECT id, name_pt, met_value FROM workout_exercises WHERE id = ANY($1) AND (owner_user_id IS NULL OR owner_user_id = $2)",
    )
    .bind(&ex_ids)
    .bind(user_id)
    .fetch_all(&mut *tx)
    .await?;

    let meta_map: HashMap<Uuid, (String, f64)> = meta_rows
        .into_iter()
        .map(|(id, name, met)| (id, (name, dec_to_f64(met))))
        .collect();

    if meta_map.len() < ex_ids.iter().collect::<HashSet<_>>().len() {
        return Err(AppError::validation(
            "Um ou mais exercícios do treino não existem no catálogo.",
            Some("exercises"),
        ));
    }

    #[derive(FromRow)]
    struct PrevStatRow {
        exercise_id: Uuid,
        best_weight_kg: Option<Decimal>,
        best_1rm_kg: Option<Decimal>,
        best_set_volume_kg: Option<Decimal>,
    }

    // Fetch previous user stats for PR detection
    let stat_rows: Vec<PrevStatRow> = sqlx::query_as(
        "SELECT exercise_id, best_weight_kg, best_1rm_kg, best_set_volume_kg FROM user_exercise_stats WHERE user_id = $1 AND exercise_id = ANY($2)",
    )
    .bind(user_id)
    .bind(&ex_ids)
    .fetch_all(&mut *tx)
    .await?;

    let mut prev_stats: HashMap<Uuid, (f64, f64, f64)> = stat_rows
        .into_iter()
        .map(|r| {
            (
                r.exercise_id,
                (
                    opt_dec_to_f64(r.best_weight_kg).unwrap_or(0.0),
                    opt_dec_to_f64(r.best_1rm_kg).unwrap_or(0.0),
                    opt_dec_to_f64(r.best_set_volume_kg).unwrap_or(0.0),
                ),
            )
        })
        .collect();

    // User weight + sync preference
    let weight_row: Option<(Decimal,)> =
        sqlx::query_as("SELECT current_weight_kg FROM user_profiles WHERE user_id = $1")
            .bind(user_id)
            .fetch_optional(&mut *tx)
            .await?;
    let user_weight_kg = weight_row
        .and_then(|(w,)| w.to_f64())
        .unwrap_or(75.0);

    let pref_sync: Option<(bool,)> =
        sqlx::query_as("SELECT sync_to_diary FROM user_workout_prefs WHERE user_id = $1")
            .bind(user_id)
            .fetch_optional(&mut *tx)
            .await?;
    let should_sync_diary = input
        .sync_to_diary
        .unwrap_or_else(|| pref_sync.map(|(b,)| b).unwrap_or(true));

    // Calculate average MET, total volume, total working sets and PRs
    let met_sum: f64 = input
        .exercises
        .iter()
        .filter_map(|e| meta_map.get(&e.exercise_id).map(|(_, m)| *m))
        .sum();
    let avg_met = if input.exercises.is_empty() {
        5.2
    } else {
        met_sum / (input.exercises.len() as f64)
    };
    let kcal_burned = estimate_workout_kcal(avg_met, user_weight_kg, duration_sec);

    struct ComputedSet {
        set_number: i16,
        set_type: String,
        weight_kg: Option<f64>,
        reps: Option<i16>,
        duration_sec: Option<i32>,
        distance_m: Option<f64>,
        rpe: Option<f64>,
        est_1rm: Option<f64>,
        is_pr: bool,
    }

    let mut total_volume_kg = 0.0_f64;
    let mut total_working_sets = 0_i16;
    let mut detected_prs: Vec<WorkoutPrDto> = Vec::new();
    let mut computed_exercises: Vec<(usize, Vec<ComputedSet>, Vec<LastSessionSetSnap>)> =
        Vec::with_capacity(input.exercises.len());

    for (ex_idx, ex) in input.exercises.iter().enumerate() {
        let ex_name = meta_map
            .get(&ex.exercise_id)
            .map(|(n, _)| n.clone())
            .unwrap_or_default();

        let prev = prev_stats.entry(ex.exercise_id).or_insert((0.0, 0.0, 0.0));
        let had_history = prev.0 > 0.0 || prev.1 > 0.0 || prev.2 > 0.0;
        let mut best_w = prev.0;
        let mut best_1rm = prev.1;
        let mut best_sv = prev.2;

        let mut comp_sets = Vec::new();
        let mut snaps = Vec::new();

        for (s_idx, st) in ex.sets.iter().enumerate() {
            if !st.completed {
                continue;
            }
            let set_type = st
                .set_type
                .as_deref()
                .map(|v| v.trim().to_lowercase())
                .filter(|v| VALID_SET_TYPES.contains(&v.as_str()))
                .unwrap_or_else(|| "working".to_string());

            let weight_kg = st.weight_kg.map(|w| w.clamp(0.0, 1000.0));
            let reps = st.reps.map(|r| r.clamp(0, 500));
            let dur = st.duration_sec.map(|d| d.clamp(0, 43200));
            let dist = st.distance_m.map(|d| d.clamp(0.0, 200000.0));
            let rpe = st.rpe.map(|r| r.clamp(5.0, 10.0));

            let is_warmup = set_type == "warmup";
            let est_1rm = if is_warmup {
                None
            } else {
                compute_epley_1rm(weight_kg, reps)
            };

            let mut is_pr = false;
            if !is_warmup {
                total_working_sets = total_working_sets.saturating_add(1);
                let w = weight_kg.unwrap_or(0.0);
                let r = reps.unwrap_or(0);
                let sv = w * f64::from(r);
                total_volume_kg += sv;

                let e1 = est_1rm.unwrap_or(0.0);
                let beat_1rm = e1 > best_1rm + 0.05 && w > 0.0 && r > 0;
                let beat_weight = w > best_w + 0.05 && r > 0;

                if had_history && (beat_1rm || beat_weight) {
                    is_pr = true;
                    let (kind, value_label) = if beat_weight {
                        ("max_weight".to_string(), format!("{w:.1} kg × {r}"))
                    } else {
                        ("est_1rm".to_string(), format!("1RM {e1:.1} kg"))
                    };
                    detected_prs.push(WorkoutPrDto {
                        exercise_id: ex.exercise_id,
                        exercise_name_pt: ex_name.clone(),
                        kind,
                        value_label,
                        weight_kg,
                        reps,
                        est_1rm_kg: est_1rm,
                    });
                }

                if w > best_w {
                    best_w = w;
                }
                if e1 > best_1rm {
                    best_1rm = e1;
                }
                if sv > best_sv {
                    best_sv = sv;
                }
            }

            let set_num = if st.set_number > 0 {
                st.set_number
            } else {
                (s_idx + 1) as i16
            };

            snaps.push(LastSessionSetSnap {
                set_number: set_num,
                set_type: set_type.clone(),
                weight_kg,
                reps,
                duration_sec: dur,
                distance_m: dist,
            });

            comp_sets.push(ComputedSet {
                set_number: set_num,
                set_type,
                weight_kg,
                reps,
                duration_sec: dur,
                distance_m: dist,
                rpe,
                est_1rm,
                is_pr,
            });
        }

        prev.0 = best_w;
        prev.1 = best_1rm;
        prev.2 = best_sv;

        computed_exercises.push((ex_idx, comp_sets, snaps));
    }

    // Bridge automatically into Diary `exercise_logs` (W17)
    let diary_exercise_log_id = if should_sync_diary && kcal_burned > 0 {
        let log_id = Uuid::now_v7();
        let act_name: String = title.chars().take(80).collect();
        let duration_min = ((duration_sec + 30) / 60).clamp(1, 1440) as i16;
        sqlx::query(
            r#"
            INSERT INTO exercise_logs (id, user_id, log_date, activity_name, met_value, duration_min, kcal_burned, source)
            VALUES ($1, $2, $3, $4, $5, $6, $7, 'met')
            "#,
        )
        .bind(log_id)
        .bind(user_id)
        .bind(input.log_date)
        .bind(&act_name)
        .bind(opt_f64_to_dec(Some(avg_met)))
        .bind(duration_min)
        .bind(kcal_burned)
        .execute(&mut *tx)
        .await?;
        Some(log_id)
    } else {
        None
    };

    let notes = input
        .notes
        .as_deref()
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .map(|s| s.chars().take(500).collect::<String>());

    sqlx::query(
        r#"
        INSERT INTO workout_sessions (
            id, user_id, routine_id, exercise_log_id, title, log_date,
            started_at, finished_at, duration_sec, total_volume_kg,
            total_sets, kcal_burned, notes
        )
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13)
        "#,
    )
    .bind(session_id)
    .bind(user_id)
    .bind(safe_routine_id)
    .bind(diary_exercise_log_id)
    .bind(&title)
    .bind(input.log_date)
    .bind(input.started_at)
    .bind(finished_at)
    .bind(duration_sec)
    .bind(opt_f64_to_dec(Some(total_volume_kg)).unwrap_or(Decimal::ZERO))
    .bind(total_working_sets)
    .bind(kcal_burned)
    .bind(&notes)
    .execute(&mut *tx)
    .await?;

    for (pos, (ex_idx, comp_sets, snaps)) in computed_exercises.into_iter().enumerate() {
        let ex_in = &input.exercises[ex_idx];
        let se_id = Uuid::now_v7();
        let ex_note = ex_in
            .notes
            .as_deref()
            .map(str::trim)
            .filter(|s| !s.is_empty())
            .map(|s| s.chars().take(240).collect::<String>());

        sqlx::query(
            r#"
            INSERT INTO workout_session_exercises (
                id, session_id, exercise_id, position, superset_group, rest_seconds, notes
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7)
            "#,
        )
        .bind(se_id)
        .bind(session_id)
        .bind(ex_in.exercise_id)
        .bind(pos as i16)
        .bind(ex_in.superset_group)
        .bind(ex_in.rest_seconds.unwrap_or(90).clamp(0, 600))
        .bind(&ex_note)
        .execute(&mut *tx)
        .await?;

        for st in comp_sets {
            sqlx::query(
                r#"
                INSERT INTO workout_sets (
                    id, session_exercise_id, set_number, set_type, weight_kg,
                    reps, duration_sec, distance_m, rpe, est_1rm_kg, is_pr, completed_at
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
                "#,
            )
            .bind(Uuid::now_v7())
            .bind(se_id)
            .bind(st.set_number)
            .bind(&st.set_type)
            .bind(opt_f64_to_dec(st.weight_kg))
            .bind(st.reps)
            .bind(st.duration_sec)
            .bind(opt_f64_to_dec(st.distance_m))
            .bind(opt_f64_to_dec(st.rpe))
            .bind(opt_f64_to_dec(st.est_1rm))
            .bind(st.is_pr)
            .bind(finished_at)
            .execute(&mut *tx)
            .await?;
        }

        // Upsert materialized user_exercise_stats for O(1) "Anterior" & PRs
        if !snaps.is_empty() {
            let (bw, b1, bv) = prev_stats
                .get(&ex_in.exercise_id)
                .copied()
                .unwrap_or((0.0, 0.0, 0.0));
            let snaps_val = serde_json::to_value(&snaps).unwrap_or_else(|_| serde_json::json!([]));
            sqlx::query(
                r#"
                INSERT INTO user_exercise_stats (
                    user_id, exercise_id, best_weight_kg, best_1rm_kg,
                    best_set_volume_kg, last_session_sets, pinned_note, updated_at
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7, now())
                ON CONFLICT (user_id, exercise_id)
                DO UPDATE SET
                    best_weight_kg = GREATEST(COALESCE(user_exercise_stats.best_weight_kg, 0), COALESCE(EXCLUDED.best_weight_kg, 0)),
                    best_1rm_kg = GREATEST(COALESCE(user_exercise_stats.best_1rm_kg, 0), COALESCE(EXCLUDED.best_1rm_kg, 0)),
                    best_set_volume_kg = GREATEST(COALESCE(user_exercise_stats.best_set_volume_kg, 0), COALESCE(EXCLUDED.best_set_volume_kg, 0)),
                    last_session_sets = EXCLUDED.last_session_sets,
                    pinned_note = COALESCE(EXCLUDED.pinned_note, user_exercise_stats.pinned_note),
                    updated_at = now()
                "#,
            )
            .bind(user_id)
            .bind(ex_in.exercise_id)
            .bind(if bw > 0.0 { opt_f64_to_dec(Some(bw)) } else { None })
            .bind(if b1 > 0.0 { opt_f64_to_dec(Some(b1)) } else { None })
            .bind(if bv > 0.0 { opt_f64_to_dec(Some(bv)) } else { None })
            .bind(snaps_val)
            .bind(&ex_note)
            .execute(&mut *tx)
            .await?;
        }
    }

    tx.commit().await?;

    let mut loaded = load_sessions_for_user(state, user_id, Some(session_id), (None, None), 1).await?;
    let session = loaded
        .pop()
        .ok_or_else(|| AppError::Internal(anyhow::anyhow!("falha ao recarregar sessão salva")))?;

    Ok(FinishWorkoutResponse {
        session,
        prs: detected_prs,
        diary_exercise_log_id,
        kcal_burned,
    })
}

pub async fn finish_session(
    State(state): State<AppState>,
    auth: AuthUser,
    headers: HeaderMap,
    Json(input): Json<FinishWorkoutSessionInput>,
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

    match finish_session_core(&state, auth.user_id, None, &input).await {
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

pub async fn finish_session_by_id(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(session_id): Path<Uuid>,
    headers: HeaderMap,
    Json(input): Json<FinishWorkoutSessionInput>,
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

    match finish_session_core(&state, auth.user_id, Some(session_id), &input).await {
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

// ---------------------------------------------------------------------------
// 5. Strength Analytics (`Progresso > Força` — W21)
// ---------------------------------------------------------------------------

pub async fn get_analytics(
    State(state): State<AppState>,
    auth: AuthUser,
    Query(query): Query<WorkoutAnalyticsQuery>,
) -> AppResult<Json<WorkoutAnalyticsResponse>> {
    let range_days: i64 = match query.range.as_deref() {
        Some("7d") => 7,
        Some("90d") => 90,
        _ => 30,
    };
    let since_date = Utc::now().date_naive() - Duration::days(range_days - 1);
    let weeks = (range_days as f64 / 7.0).max(1.0);

    let (total_sessions, total_vol_dec, total_working_sets): (i64, Decimal, i64) = sqlx::query_as(
        r#"
        SELECT
            COUNT(*),
            COALESCE(SUM(total_volume_kg), 0),
            COALESCE(SUM(total_sets), 0)::BIGINT
        FROM workout_sessions
        WHERE user_id = $1 AND deleted_at IS NULL AND log_date >= $2
        "#,
    )
    .bind(auth.user_id)
    .bind(since_date)
    .fetch_one(&state.pool)
    .await?;

    let total_prs: i64 = sqlx::query_scalar(
        r#"
        SELECT COUNT(*)
        FROM workout_sets wset
        JOIN workout_session_exercises se ON se.id = wset.session_exercise_id
        JOIN workout_sessions ws ON ws.id = se.session_id
        WHERE ws.user_id = $1 AND ws.deleted_at IS NULL AND ws.log_date >= $2 AND wset.is_pr = TRUE
        "#,
    )
    .bind(auth.user_id)
    .bind(since_date)
    .fetch_one(&state.pool)
    .await?;

    let muscle_rows: Vec<(String, i64)> = sqlx::query_as(
        r#"
        SELECT e.muscle_group, COUNT(wset.id)
        FROM workout_sets wset
        JOIN workout_session_exercises se ON se.id = wset.session_exercise_id
        JOIN workout_sessions ws ON ws.id = se.session_id
        JOIN workout_exercises e ON e.id = se.exercise_id
        WHERE ws.user_id = $1
          AND ws.deleted_at IS NULL
          AND ws.log_date >= $2
          AND wset.set_type <> 'warmup'
        GROUP BY e.muscle_group
        ORDER BY COUNT(wset.id) DESC
        "#,
    )
    .bind(auth.user_id)
    .bind(since_date)
    .fetch_all(&state.pool)
    .await?;

    let muscle_volume: Vec<MuscleVolumePoint> = muscle_rows
        .into_iter()
        .map(|(muscle_group, total_sets)| MuscleVolumePoint {
            muscle_group,
            weekly_sets: ((total_sets as f64 / weeks) * 10.0).round() / 10.0,
            total_sets,
        })
        .collect();

    let tracked_rows: Vec<(Uuid, String, String, Option<Decimal>, i64)> = sqlx::query_as(
        r#"
        SELECT
            e.id, e.name_pt, e.muscle_group,
            MAX(wset.est_1rm_kg) AS best_1rm_kg,
            COUNT(DISTINCT ws.id) AS sessions_count
        FROM workout_sessions ws
        JOIN workout_session_exercises se ON se.session_id = ws.id
        JOIN workout_sets wset ON wset.session_exercise_id = se.id
        JOIN workout_exercises e ON e.id = se.exercise_id
        WHERE ws.user_id = $1
          AND ws.deleted_at IS NULL
          AND wset.set_type <> 'warmup'
          AND COALESCE(wset.weight_kg, 0) > 0
        GROUP BY e.id, e.name_pt, e.muscle_group
        ORDER BY sessions_count DESC, best_1rm_kg DESC NULLS LAST
        LIMIT 12
        "#,
    )
    .bind(auth.user_id)
    .fetch_all(&state.pool)
    .await?;

    let tracked_exercises: Vec<TrackedExerciseOption> = tracked_rows
        .into_iter()
        .map(|(exercise_id, name_pt, muscle_group, best, cnt)| TrackedExerciseOption {
            exercise_id,
            name_pt,
            muscle_group,
            best_1rm_kg: opt_dec_to_f64(best),
            sessions_count: cnt,
        })
        .collect();

    let selected_exercise_id = query
        .exercise_id
        .or_else(|| tracked_exercises.first().map(|t| t.exercise_id));

    let progression: Vec<StrengthProgressPoint> = if let Some(sel_id) = selected_exercise_id {
        let rows: Vec<(NaiveDate, Option<Decimal>, Option<Decimal>, Decimal)> = sqlx::query_as(
            r#"
            SELECT
                ws.log_date,
                MAX(wset.weight_kg) AS max_weight_kg,
                MAX(wset.est_1rm_kg) AS est_1rm_kg,
                COALESCE(SUM(COALESCE(wset.weight_kg, 0) * COALESCE(wset.reps, 0)), 0) AS volume_kg
            FROM workout_sessions ws
            JOIN workout_session_exercises se ON se.session_id = ws.id
            JOIN workout_sets wset ON wset.session_exercise_id = se.id
            WHERE ws.user_id = $1
              AND ws.deleted_at IS NULL
              AND ws.log_date >= $2
              AND se.exercise_id = $3
              AND wset.set_type <> 'warmup'
            GROUP BY ws.log_date
            ORDER BY ws.log_date ASC
            "#,
        )
        .bind(auth.user_id)
        .bind(since_date)
        .bind(sel_id)
        .fetch_all(&state.pool)
        .await?;

        let mut by_day: BTreeMap<NaiveDate, StrengthProgressPoint> = BTreeMap::new();
        for (date, max_w, e1, vol) in rows {
            by_day.insert(
                date,
                StrengthProgressPoint {
                    date,
                    max_weight_kg: opt_dec_to_f64(max_w).unwrap_or(0.0),
                    est_1rm_kg: opt_dec_to_f64(e1).unwrap_or(0.0),
                    volume_kg: dec_to_f64(vol),
                },
            );
        }
        by_day.into_values().collect()
    } else {
        Vec::new()
    };

    #[derive(FromRow)]
    struct RecentPrRow {
        log_date: NaiveDate,
        exercise_id: Uuid,
        name_pt: String,
        weight_kg: Option<Decimal>,
        reps: Option<i16>,
        est_1rm_kg: Option<Decimal>,
    }

    let pr_rows: Vec<RecentPrRow> = sqlx::query_as(
        r#"
        SELECT ws.log_date, e.id AS exercise_id, e.name_pt, wset.weight_kg, wset.reps, wset.est_1rm_kg
        FROM workout_sets wset
        JOIN workout_session_exercises se ON se.id = wset.session_exercise_id
        JOIN workout_sessions ws ON ws.id = se.session_id
        JOIN workout_exercises e ON e.id = se.exercise_id
        WHERE ws.user_id = $1 AND ws.deleted_at IS NULL AND wset.is_pr = TRUE
        ORDER BY ws.log_date DESC, wset.completed_at DESC NULLS LAST
        LIMIT 8
        "#,
    )
    .bind(auth.user_id)
    .fetch_all(&state.pool)
    .await?;

    let recent_prs = pr_rows
        .into_iter()
        .map(|r| RecentPrItem {
            date: r.log_date,
            exercise_id: r.exercise_id,
            exercise_name_pt: r.name_pt,
            weight_kg: opt_dec_to_f64(r.weight_kg).unwrap_or(0.0),
            reps: r.reps.unwrap_or(0),
            est_1rm_kg: opt_dec_to_f64(r.est_1rm_kg).unwrap_or(0.0),
        })
        .collect();

    Ok(Json(WorkoutAnalyticsResponse {
        range_days,
        total_sessions,
        total_volume_kg: dec_to_f64(total_vol_dec),
        total_working_sets,
        total_prs,
        muscle_volume,
        tracked_exercises,
        selected_exercise_id,
        progression,
        recent_prs,
    }))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn epley_1rm_computes_accurately_for_valid_sets() {
        assert_eq!(compute_epley_1rm(Some(100.0), Some(1)), Some(100.0));
        // 80 kg x 10 reps => 80 * (1 + 10/30) = 106.67
        assert_eq!(compute_epley_1rm(Some(80.0), Some(10)), Some(106.67));
        assert_eq!(compute_epley_1rm(Some(0.0), Some(10)), None);
        assert_eq!(compute_epley_1rm(Some(60.0), Some(0)), None);
        assert_eq!(compute_epley_1rm(None, Some(8)), None);
    }

    #[test]
    fn normalize_pt_search_strips_accents_and_punctuation() {
        assert_eq!(
            normalize_pt_search("Elevação Pélvica / Glúteos!"),
            "elevacao pelvica gluteos"
        );
        assert_eq!(
            normalize_pt_search("  Agachamento Búlgaro — Halteres  "),
            "agachamento bulgaro halteres"
        );
    }

    #[test]
    fn estimate_workout_kcal_respects_bounds_and_met() {
        // 5.8 MET * 80 kg * 1h * 0.72 = 334 kcal
        assert_eq!(estimate_workout_kcal(5.8, 80.0, 3600), 334);
        assert!(estimate_workout_kcal(1.0, 40.0, 10) >= 1);
        assert!(estimate_workout_kcal(25.0, 200.0, 40000) <= 6000);
    }
}

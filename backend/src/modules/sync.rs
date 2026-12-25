use axum::Json;
use axum::extract::{Path, State};
use axum::http::{HeaderMap, StatusCode};
use chrono::NaiveDate;
use serde::de::DeserializeOwned;
use serde::{Deserialize, Serialize};
use serde_json::Value;
use uuid::Uuid;

use crate::error::{AppError, AppResult};
use crate::idempotency::{self, ClaimOutcome};
use crate::modules::auth::AuthUser;
use crate::modules::diary::{self, insert_diary_entry_core};
use crate::modules::exercises::log_exercise_core;
use crate::modules::water::add_water_core;
use crate::modules::weights::{UpsertWeightInput, upsert_weight_core};
use crate::modules::workouts::{
    self, FinishWorkoutSessionInput, UpsertRoutineInput, finish_session_core, upsert_routine_core,
};
use crate::modules::{community, foods, profile, recipes};
use crate::state::AppState;

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SyncMutation {
    pub idempotency_key: String,
    pub op: String,
    pub payload: Value,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SyncBatchInput {
    pub mutations: Vec<SyncMutation>,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct SyncMutationResult {
    pub idempotency_key: String,
    pub status: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub result: Option<Value>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub error: Option<String>,
    /// `false`: a operação nunca será aceita e o aparelho pode descartá-la.
    pub retryable: bool,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct SyncBatchResponse {
    pub processed: usize,
    pub results: Vec<SyncMutationResult>,
}

#[derive(Debug, Deserialize)]
struct IdPayload {
    id: Uuid,
}

/// Alteração de um item existente: o `id` e os campos da rota REST correspondente.
#[derive(Debug, Deserialize)]
struct WithId<T> {
    id: Uuid,
    #[serde(flatten)]
    input: T,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
struct FavoritePayload {
    id: Uuid,
    is_favorite: bool,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
struct WeightSyncPayload {
    log_date: NaiveDate,
    #[serde(flatten)]
    input: UpsertWeightInput,
}

fn payload<T: DeserializeOwned>(m: &SyncMutation) -> AppResult<T> {
    serde_json::from_value(m.payload.clone())
        .map_err(|e| AppError::validation(format!("Payload {} inválido: {e}", m.op), None))
}

fn to_value<T: Serialize>(value: T) -> AppResult<Value> {
    serde_json::to_value(value)
        .map_err(|e| AppError::Internal(anyhow::anyhow!("serialização falhou: {e}")))
}

/// Executa um comando sobre um item da própria conta (`$1` = id, `$2` = conta).
async fn run_owned(state: &AppState, user_id: Uuid, id: Uuid, sql: &'static str) -> AppResult<Value> {
    sqlx::query(sql)
        .bind(id)
        .bind(user_id)
        .execute(&state.pool)
        .await?;
    Ok(serde_json::json!({ "id": id }))
}

async fn apply_mutation(state: &AppState, auth: &AuthUser, m: &SyncMutation) -> AppResult<Value> {
    let user_id = auth.user_id;
    let app = || State(state.clone());
    let user = || auth.clone();

    match m.op.as_str() {
        // Diário, água, exercícios e peso
        "meal_slot.create" => {
            to_value(diary::create_meal_slot(app(), user(), Json(payload(m)?)).await?.1.0)
        }
        "meal_slot.rename" => {
            to_value(diary::rename_meal_slot(state, user_id, &payload(m)?).await?)
        }
        "meal_slot.archive" => {
            let id = diary::archive_meal_slot(state, user_id, &payload(m)?).await?;
            Ok(serde_json::json!({ "id": id }))
        }
        "meal_slot.reorder" => {
            let count = diary::reorder_meal_slots(state, user_id, &payload(m)?).await?;
            Ok(serde_json::json!({ "count": count }))
        }
        "diary_entry.create" => to_value(insert_diary_entry_core(state, user_id, &payload(m)?).await?),
        "diary_entry.update" => {
            let p: WithId<diary::UpdateDiaryEntryInput> = payload(m)?;
            to_value(diary::update_entry(app(), user(), Path(p.id), Json(p.input)).await?.0)
        }
        "diary_entry.delete" => {
            let p: IdPayload = payload(m)?;
            run_owned(state, user_id, p.id, "UPDATE diary_entries SET deleted_at = now(), updated_at = now() WHERE id = $1 AND user_id = $2").await
        }
        "diary_entry.restore" => {
            let p: IdPayload = payload(m)?;
            run_owned(state, user_id, p.id, "UPDATE diary_entries SET deleted_at = NULL, updated_at = now() WHERE id = $1 AND user_id = $2").await
        }
        "water.add" => to_value(add_water_core(state, user_id, &payload(m)?).await?),
        "exercise.add" => to_value(log_exercise_core(state, user_id, &payload(m)?).await?),
        "exercise.delete" => {
            let p: IdPayload = payload(m)?;
            run_owned(state, user_id, p.id, "UPDATE exercise_logs SET deleted_at = now() WHERE id = $1 AND user_id = $2").await
        }
        "weight.upsert" => {
            let p: WeightSyncPayload = payload(m)?;
            to_value(upsert_weight_core(state, user_id, p.log_date, &p.input).await?)
        }

        // Alimentos, receitas e combos
        "food.create" => to_value(foods::create_food(app(), user(), Json(payload(m)?)).await?.1.0),
        "food.favorite" => {
            let p: FavoritePayload = payload(m)?;
            sqlx::query(
                r#"
                INSERT INTO user_food_preferences (user_id, food_id, is_favorite, use_count, last_used_at)
                VALUES ($1, $2, $3, 0, now())
                ON CONFLICT (user_id, food_id) DO UPDATE SET is_favorite = EXCLUDED.is_favorite
                "#,
            )
            .bind(user_id)
            .bind(p.id)
            .bind(p.is_favorite)
            .execute(&state.pool)
            .await?;
            Ok(serde_json::json!({ "id": p.id }))
        }
        "food.report" => {
            let p: WithId<foods::ReportFoodInput> = payload(m)?;
            foods::report_food(app(), user(), Path(p.id), Json(p.input)).await?;
            Ok(serde_json::json!({ "id": p.id }))
        }
        "recipe.create" => to_value(recipes::create_recipe(app(), user(), Json(payload(m)?)).await?.1.0),
        "recipe.delete" => {
            let p: IdPayload = payload(m)?;
            run_owned(state, user_id, p.id, "DELETE FROM user_recipes WHERE id = $1 AND user_id = $2").await
        }

        // Treino
        "workout_exercise.create" => {
            workouts::create_custom_exercise(app(), user(), HeaderMap::new(), Json(payload(m)?)).await?;
            Ok(serde_json::json!({}))
        }
        "workout_exercise.favorite" => {
            let p: FavoritePayload = payload(m)?;
            sqlx::query(
                r#"
                INSERT INTO user_exercise_stats (user_id, exercise_id, is_favorite)
                VALUES ($1, $2, $3)
                ON CONFLICT (user_id, exercise_id)
                DO UPDATE SET is_favorite = EXCLUDED.is_favorite, updated_at = now()
                "#,
            )
            .bind(user_id)
            .bind(p.id)
            .bind(p.is_favorite)
            .execute(&state.pool)
            .await?;
            Ok(serde_json::json!({ "id": p.id }))
        }
        "workout_exercise.note" => {
            let p: WithId<workouts::UpdatePinnedNoteInput> = payload(m)?;
            to_value(workouts::update_exercise_note(app(), user(), Path(p.id), Json(p.input)).await?.0)
        }
        "workout_prefs.update" => {
            to_value(workouts::update_prefs(app(), user(), Json(payload(m)?)).await?.0)
        }
        "workout_routine.upsert" => {
            let input: UpsertRoutineInput = payload(m)?;
            to_value(upsert_routine_core(state, user_id, input.id, &input).await?)
        }
        "workout_routine.delete" => {
            let p: IdPayload = payload(m)?;
            run_owned(state, user_id, p.id, "UPDATE workout_routines SET deleted_at = now(), updated_at = now() WHERE id = $1 AND user_id = $2").await
        }
        "workout_session.finish" => {
            let input: FinishWorkoutSessionInput = payload(m)?;
            to_value(finish_session_core(state, user_id, input.id, &input).await?)
        }

        // Perfil, lembretes e jornal
        "profile.update" => to_value(profile::update_profile(app(), user(), Json(payload(m)?)).await?.0),
        "reminder.update" => {
            let p: WithId<profile::UpdateReminderInput> = payload(m)?;
            to_value(profile::update_reminder(app(), user(), Path(p.id), Json(p.input)).await?.0)
        }
        "reminder.delete" => {
            let p: IdPayload = payload(m)?;
            run_owned(state, user_id, p.id, "DELETE FROM user_reminders WHERE id = $1 AND user_id = $2").await
        }
        "community_post.create" => {
            let id = community::create_post(app(), user(), Json(payload(m)?)).await?.1.0.id;
            Ok(serde_json::json!({ "id": id }))
        }
        "community_post.delete" => {
            let p: IdPayload = payload(m)?;
            run_owned(state, user_id, p.id, "UPDATE community_posts SET deleted_at = now() WHERE id = $1 AND user_id = $2 AND deleted_at IS NULL").await
        }
        "community_post.report" => {
            let p: WithId<community::ReportPostInput> = payload(m)?;
            community::report_post(app(), user(), Path(p.id), Json(p.input)).await?;
            Ok(serde_json::json!({ "id": p.id }))
        }
        "community_user.block" => {
            let p: IdPayload = payload(m)?;
            community::block_user(app(), user(), Path(p.id)).await?;
            Ok(serde_json::json!({ "id": p.id }))
        }
        other => Err(AppError::bad_request(
            "UNSUPPORTED_SYNC_OP",
            format!("Operação de sincronização não suportada: {other}"),
        )),
    }
}

/// F33 — Sincronização em lote da fila offline (IndexedDB sync_outbox)
pub async fn sync_batch(
    State(state): State<AppState>,
    auth: AuthUser,
    Json(input): Json<SyncBatchInput>,
) -> AppResult<Json<SyncBatchResponse>> {
    if input.mutations.len() > 100 {
        return Err(AppError::validation(
            "Envie no máximo 100 operações por lote de sincronização.",
            Some("mutations"),
        ));
    }

    let mut results = Vec::with_capacity(input.mutations.len());

    for m in &input.mutations {
        let key = m.idempotency_key.trim();
        if key.is_empty() || key.len() > 128 {
            results.push(SyncMutationResult {
                idempotency_key: m.idempotency_key.clone(),
                status: "error".to_string(),
                result: None,
                error: Some("Idempotency-Key inválida.".to_string()),
                retryable: false,
            });
            continue;
        }

        let req_hash = idempotency::hash_payload(&serde_json::json!({
            "op": &m.op,
            "payload": &m.payload
        }))?;

        match idempotency::claim_key(&state.pool, auth.user_id, key, &req_hash).await {
            Ok(ClaimOutcome::Replay { body, .. }) => {
                results.push(SyncMutationResult {
                    idempotency_key: key.to_string(),
                    status: "replayed".to_string(),
                    result: Some(body),
                    error: None,
                    retryable: false,
                });
            }
            Ok(ClaimOutcome::Claimed) => match apply_mutation(&state, &auth, m).await {
                Ok(val) => {
                    let _ = idempotency::complete_key(
                        &state.pool,
                        auth.user_id,
                        key,
                        StatusCode::OK,
                        &val,
                    )
                    .await;
                    results.push(SyncMutationResult {
                        idempotency_key: key.to_string(),
                        status: "ok".to_string(),
                        result: Some(val),
                        error: None,
                        retryable: false,
                    });
                }
                Err(err) => {
                    idempotency::release_key_on_error(&state.pool, auth.user_id, key).await;
                    results.push(SyncMutationResult {
                        idempotency_key: key.to_string(),
                        status: "error".to_string(),
                        result: None,
                        error: Some(err.to_string()),
                        retryable: err.is_retryable(),
                    });
                }
            },
            Err(err) => {
                results.push(SyncMutationResult {
                    idempotency_key: key.to_string(),
                    status: "conflict".to_string(),
                    result: None,
                    error: Some(err.to_string()),
                    retryable: err.is_retryable(),
                });
            }
        }
    }

    Ok(Json(SyncBatchResponse {
        processed: results.len(),
        results,
    }))
}

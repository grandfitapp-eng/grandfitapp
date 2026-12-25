use axum::Json;
use axum::extract::{Path, State};
use axum::http::StatusCode;
use chrono::NaiveDate;
use rust_decimal::Decimal;
use serde::{Deserialize, Serialize};
use sqlx::FromRow;
use uuid::Uuid;

use crate::error::{AppError, AppResult};
use crate::modules::auth::AuthUser;
use crate::modules::diary::{CreateDiaryEntryInput, DiaryEntryDto, insert_diary_entry_core};
use crate::state::AppState;

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct RecipeItemDto {
    pub id: Uuid,
    pub food_id: Uuid,
    pub food_name: String,
    pub grams_total: f64,
    pub kcal: f64,
    pub protein_g: f64,
    pub carbs_g: f64,
    pub fat_g: f64,
}

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct RecipeDto {
    pub id: Uuid,
    pub kind: String,
    pub name: String,
    pub servings_yield: f64,
    pub total_grams: f64,
    pub kcal_per_serving: f64,
    pub protein_per_serving: f64,
    pub carbs_per_serving: f64,
    pub fat_per_serving: f64,
    pub items: Vec<RecipeItemDto>,
}

#[derive(Debug, FromRow)]
struct RecipeRow {
    id: Uuid,
    kind: String,
    name: String,
    servings_yield: Decimal,
}

#[derive(Debug, FromRow)]
struct RecipeItemJoinedRow {
    id: Uuid,
    recipe_id: Uuid,
    food_id: Uuid,
    grams_total: Decimal,
    food_name: String,
    kcal_per_100: Decimal,
    protein_per_100: Decimal,
    carbs_per_100: Decimal,
    fat_per_100: Decimal,
}

async fn hydrate_recipes(state: &AppState, rows: Vec<RecipeRow>) -> AppResult<Vec<RecipeDto>> {
    if rows.is_empty() {
        return Ok(Vec::new());
    }
    let ids: Vec<Uuid> = rows.iter().map(|r| r.id).collect();
    let item_rows: Vec<RecipeItemJoinedRow> = sqlx::query_as(
        r#"
        SELECT i.id, i.recipe_id, i.food_id, i.grams_total,
               f.name AS food_name,
               f.kcal_per_100, f.protein_per_100, f.carbs_per_100, f.fat_per_100
        FROM user_recipe_items i
        JOIN foods f ON f.id = i.food_id
        WHERE i.recipe_id = ANY($1)
        ORDER BY i.id ASC
        "#,
    )
    .bind(&ids)
    .fetch_all(&state.pool)
    .await?;

    let mut out = Vec::with_capacity(rows.len());
    for r in rows {
        let servings: f64 = f64::try_from(r.servings_yield).unwrap_or(1.0).max(0.1);
        let mut items = Vec::new();
        let mut sum_grams = 0.0;
        let mut sum_kcal = 0.0;
        let mut sum_p = 0.0;
        let mut sum_c = 0.0;
        let mut sum_f = 0.0;

        for it in item_rows.iter().filter(|x| x.recipe_id == r.id) {
            let grams: f64 = it.grams_total.try_into().unwrap_or(0.0);
            let ratio = grams / 100.0;
            let k = (f64::try_from(it.kcal_per_100).unwrap_or(0.0) * ratio * 100.0).round() / 100.0;
            let p = (f64::try_from(it.protein_per_100).unwrap_or(0.0) * ratio * 100.0).round() / 100.0;
            let c = (f64::try_from(it.carbs_per_100).unwrap_or(0.0) * ratio * 100.0).round() / 100.0;
            let f = (f64::try_from(it.fat_per_100).unwrap_or(0.0) * ratio * 100.0).round() / 100.0;
            sum_grams += grams;
            sum_kcal += k;
            sum_p += p;
            sum_c += c;
            sum_f += f;
            items.push(RecipeItemDto {
                id: it.id,
                food_id: it.food_id,
                food_name: it.food_name.clone(),
                grams_total: grams,
                kcal: k,
                protein_g: p,
                carbs_g: c,
                fat_g: f,
            });
        }

        out.push(RecipeDto {
            id: r.id,
            kind: r.kind,
            name: r.name,
            servings_yield: servings,
            total_grams: (sum_grams * 10.0).round() / 10.0,
            kcal_per_serving: ((sum_kcal / servings) * 10.0).round() / 10.0,
            protein_per_serving: ((sum_p / servings) * 10.0).round() / 10.0,
            carbs_per_serving: ((sum_c / servings) * 10.0).round() / 10.0,
            fat_per_serving: ((sum_f / servings) * 10.0).round() / 10.0,
            items,
        });
    }

    Ok(out)
}

/// F18 & F19 — Listar receitas e combos salvos do usuário
pub async fn list_recipes(
    State(state): State<AppState>,
    auth: AuthUser,
) -> AppResult<Json<Vec<RecipeDto>>> {
    let rows: Vec<RecipeRow> = sqlx::query_as(
        r#"
        SELECT id, kind, name, servings_yield
        FROM user_recipes
        WHERE user_id = $1
        ORDER BY updated_at DESC, created_at DESC
        "#,
    )
    .bind(auth.user_id)
    .fetch_all(&state.pool)
    .await?;

    Ok(Json(hydrate_recipes(&state, rows).await?))
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CreateRecipeItemInput {
    pub food_id: Uuid,
    pub grams_total: f64,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CreateRecipeInput {
    pub id: Option<Uuid>,
    pub kind: Option<String>,
    pub name: String,
    pub servings_yield: Option<f64>,
    pub items: Vec<CreateRecipeItemInput>,
}

/// F18 & F19 — Criar receita composta ou combo salvo
pub async fn create_recipe(
    State(state): State<AppState>,
    auth: AuthUser,
    Json(input): Json<CreateRecipeInput>,
) -> AppResult<(StatusCode, Json<RecipeDto>)> {
    let name = input.name.trim().to_string();
    if name.is_empty() || name.chars().count() > 120 {
        return Err(AppError::validation(
            "Informe o nome da receita ou combo (até 120 caracteres).",
            Some("name"),
        ));
    }

    let kind = match input.kind.as_deref() {
        Some("combo") => "combo".to_string(),
        _ => "recipe".to_string(),
    };

    let servings_yield = input.servings_yield.unwrap_or(1.0);
    if !servings_yield.is_finite() || !(0.1..=100.0).contains(&servings_yield) {
        return Err(AppError::validation(
            "Rendimento deve ficar entre 0,1 e 100 porções.",
            Some("servingsYield"),
        ));
    }

    if input.items.is_empty() || input.items.len() > 40 {
        return Err(AppError::validation(
            "Adicione entre 1 e 40 ingredientes.",
            Some("items"),
        ));
    }

    for item in &input.items {
        if !item.grams_total.is_finite() || item.grams_total <= 0.0 || item.grams_total > 10_000.0 {
            return Err(AppError::validation(
                "Cada ingrediente deve ter quantidade válida maior que zero.",
                Some("items"),
            ));
        }
    }

    let mut tx = state.pool.begin().await?;
    let recipe_id = input.id.unwrap_or_else(Uuid::now_v7);
    let servings_dec = Decimal::try_from((servings_yield * 100.0).round() / 100.0)
        .unwrap_or(Decimal::ONE);

    sqlx::query(
        r#"
        INSERT INTO user_recipes (id, user_id, kind, name, servings_yield)
        VALUES ($1, $2, $3, $4, $5)
        "#,
    )
    .bind(recipe_id)
    .bind(auth.user_id)
    .bind(&kind)
    .bind(&name)
    .bind(servings_dec)
    .execute(&mut *tx)
    .await?;

    for item in &input.items {
        let allowed: Option<(Uuid,)> = sqlx::query_as(
            "SELECT id FROM foods WHERE id = $1 AND (source <> 'private' OR created_by = $2)",
        )
        .bind(item.food_id)
        .bind(auth.user_id)
        .fetch_optional(&mut *tx)
        .await?;

        if allowed.is_none() {
            return Err(AppError::not_found(
                "FOOD_NOT_FOUND",
                "Um dos ingredientes selecionados não foi encontrado.",
            ));
        }

        sqlx::query(
            r#"
            INSERT INTO user_recipe_items (id, recipe_id, food_id, grams_total)
            VALUES ($1, $2, $3, $4)
            "#,
        )
        .bind(Uuid::now_v7())
        .bind(recipe_id)
        .bind(item.food_id)
        .bind(
            Decimal::try_from((item.grams_total * 100.0).round() / 100.0)
                .unwrap_or(Decimal::from(100)),
        )
        .execute(&mut *tx)
        .await?;
    }

    tx.commit().await?;

    let mut hydrated = hydrate_recipes(
        &state,
        vec![RecipeRow {
            id: recipe_id,
            kind,
            name,
            servings_yield: servings_dec,
        }],
    )
    .await?;

    let dto = hydrated
        .pop()
        .ok_or_else(|| AppError::Internal(anyhow::anyhow!("falha ao carregar receita criada")))?;
    Ok((StatusCode::CREATED, Json(dto)))
}

pub async fn delete_recipe(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(recipe_id): Path<Uuid>,
) -> AppResult<StatusCode> {
    sqlx::query("DELETE FROM user_recipes WHERE id = $1 AND user_id = $2")
        .bind(recipe_id)
        .bind(auth.user_id)
        .execute(&state.pool)
        .await?;
    Ok(StatusCode::NO_CONTENT)
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct LogRecipeInput {
    pub log_date: NaiveDate,
    pub meal_slot_id: Uuid,
    pub servings: Option<f64>,
}

/// F18 & F19 — Lançar receita ou combo em 1 toque no diário
pub async fn log_recipe(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(recipe_id): Path<Uuid>,
    Json(input): Json<LogRecipeInput>,
) -> AppResult<(StatusCode, Json<Vec<DiaryEntryDto>>)> {
    let row: Option<RecipeRow> = sqlx::query_as(
        "SELECT id, kind, name, servings_yield FROM user_recipes WHERE id = $1 AND user_id = $2",
    )
    .bind(recipe_id)
    .bind(auth.user_id)
    .fetch_optional(&state.pool)
    .await?;

    let Some(r) = row else {
        return Err(AppError::not_found(
            "RECIPE_NOT_FOUND",
            "Receita ou combo não encontrado.",
        ));
    };

    let servings_req = input.servings.unwrap_or(1.0);
    if !servings_req.is_finite() || !(0.1..=50.0).contains(&servings_req) {
        return Err(AppError::validation(
            "Informe uma quantidade de porções válida.",
            Some("servings"),
        ));
    }

    let mut hydrated = hydrate_recipes(&state, vec![r]).await?;
    let Some(recipe) = hydrated.pop() else {
        return Err(AppError::not_found(
            "RECIPE_NOT_FOUND",
            "Receita ou combo não encontrado.",
        ));
    };

    let mut created = Vec::new();
    if recipe.kind == "combo" {
        for item in &recipe.items {
            let grams = ((item.grams_total * servings_req) * 10.0).round() / 10.0;
            let entry = insert_diary_entry_core(
                &state,
                auth.user_id,
                &CreateDiaryEntryInput {
                    id: None,
                    log_date: input.log_date,
                    meal_slot_id: Some(input.meal_slot_id),
                meal_slug: None,
                    food_id: Some(item.food_id),
                    food_name: Some(item.food_name.clone()),
                    serving_label: format!("{grams:.0} g"),
                    quantity: servings_req,
                    grams_total: grams,
                    kcal: None,
                    protein_g: None,
                    carbs_g: None,
                    fat_g: None,
                    fiber_g: None,
                    sodium_mg: None,
                },
            )
            .await?;
            created.push(entry);
        }
    } else {
        let grams_per_serving = (recipe.total_grams / recipe.servings_yield.max(0.1)).max(1.0);
        let grams_total = (grams_per_serving * servings_req * 10.0).round() / 10.0;
        let label = if (servings_req - 1.0).abs() < 0.01 {
            format!("1 porção ({grams_total:.0} g)")
        } else {
            format!("{servings_req:.1} porções ({grams_total:.0} g)")
        };
        let entry = insert_diary_entry_core(
            &state,
            auth.user_id,
            &CreateDiaryEntryInput {
                id: None,
                log_date: input.log_date,
                meal_slot_id: Some(input.meal_slot_id),
                meal_slug: None,
                food_id: None,
                food_name: Some(recipe.name),
                serving_label: label,
                quantity: servings_req,
                grams_total,
                kcal: Some((recipe.kcal_per_serving * servings_req * 10.0).round() / 10.0),
                protein_g: Some((recipe.protein_per_serving * servings_req * 10.0).round() / 10.0),
                carbs_g: Some((recipe.carbs_per_serving * servings_req * 10.0).round() / 10.0),
                fat_g: Some((recipe.fat_per_serving * servings_req * 10.0).round() / 10.0),
                fiber_g: Some(0.0),
                sodium_mg: Some(0.0),
            },
        )
        .await?;
        created.push(entry);
    }

    Ok((StatusCode::CREATED, Json(created)))
}

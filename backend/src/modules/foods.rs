use std::collections::HashMap;

use axum::Json;
use axum::extract::{Path, Query, State};
use axum::http::StatusCode;
use rust_decimal::Decimal;
use serde::{Deserialize, Serialize};
use sqlx::FromRow;
use uuid::Uuid;

use crate::error::{AppError, AppResult};
use crate::modules::auth::{AuthUser, OptionalAuthUser};
use crate::modules::search_indexer::FOODS_INDEX;
use crate::state::AppState;

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct FoodServingDto {
    pub id: Uuid,
    pub label: String,
    pub amount_in_base: f64,
    pub is_default: bool,
}

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct FoodDto {
    pub id: Uuid,
    pub source: String,
    pub barcode: Option<String>,
    pub name: String,
    pub brand: Option<String>,
    pub category: Option<String>,
    pub base_unit: String,
    pub kcal_per_100: f64,
    pub protein_per_100: f64,
    pub carbs_per_100: f64,
    pub fat_per_100: f64,
    pub fiber_per_100: f64,
    pub sodium_mg_per_100: f64,
    pub is_verified: bool,
    pub is_favorite: bool,
    pub servings: Vec<FoodServingDto>,
}

#[derive(Debug, FromRow)]
struct FoodRow {
    id: Uuid,
    source: String,
    barcode: Option<String>,
    name: String,
    brand: Option<String>,
    category: Option<String>,
    base_unit: String,
    kcal_per_100: Decimal,
    protein_per_100: Decimal,
    carbs_per_100: Decimal,
    fat_per_100: Decimal,
    fiber_per_100: Decimal,
    sodium_mg_per_100: Decimal,
    is_verified: bool,
}

#[derive(Debug, FromRow)]
struct ServingRow {
    id: Uuid,
    food_id: Uuid,
    label: String,
    amount_in_base: Decimal,
    is_default: bool,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SearchQuery {
    pub q: Option<String>,
    pub filter: Option<String>,
    pub page: Option<u32>,
    pub page_size: Option<u32>,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct PaginatedFoods {
    pub data: Vec<FoodDto>,
    pub pagination: PaginationMeta,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct PaginationMeta {
    pub page: u32,
    pub page_size: u32,
    pub total_items: u64,
    pub total_pages: u32,
}

#[derive(Debug, Deserialize)]
struct MeiliSearchHit {
    id: String,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
struct MeiliSearchResp {
    hits: Vec<MeiliSearchHit>,
    estimated_total_hits: Option<u64>,
}

async fn hydrate_foods(
    state: &AppState,
    rows: Vec<FoodRow>,
    user_id: Option<Uuid>,
) -> AppResult<Vec<FoodDto>> {
    if rows.is_empty() {
        return Ok(Vec::new());
    }
    let ids: Vec<Uuid> = rows.iter().map(|r| r.id).collect();

    let serving_rows: Vec<ServingRow> = sqlx::query_as(
        r#"
        SELECT id, food_id, label, amount_in_base, is_default
        FROM food_servings
        WHERE food_id = ANY($1)
        ORDER BY is_default DESC, amount_in_base ASC
        "#,
    )
    .bind(&ids)
    .fetch_all(&state.pool)
    .await?;

    let mut servings_map: HashMap<Uuid, Vec<FoodServingDto>> = HashMap::new();
    for s in serving_rows {
        servings_map.entry(s.food_id).or_default().push(FoodServingDto {
            id: s.id,
            label: s.label,
            amount_in_base: s.amount_in_base.try_into().unwrap_or(100.0),
            is_default: s.is_default,
        });
    }

    let mut fav_set: HashMap<Uuid, bool> = HashMap::new();
    if let Some(uid) = user_id {
        let favs: Vec<(Uuid, bool)> = sqlx::query_as(
            "SELECT food_id, is_favorite FROM user_food_preferences WHERE user_id = $1 AND food_id = ANY($2)",
        )
        .bind(uid)
        .bind(&ids)
        .fetch_all(&state.pool)
        .await?;
        for (fid, is_fav) in favs {
            fav_set.insert(fid, is_fav);
        }
    }

    Ok(rows
        .into_iter()
        .map(|r| {
            let servings = servings_map.remove(&r.id).unwrap_or_else(|| {
                vec![FoodServingDto {
                    id: r.id,
                    label: format!("100 {}", r.base_unit),
                    amount_in_base: 100.0,
                    is_default: true,
                }]
            });
            FoodDto {
                id: r.id,
                source: r.source,
                barcode: r.barcode,
                name: r.name,
                brand: r.brand,
                category: r.category,
                base_unit: r.base_unit,
                kcal_per_100: r.kcal_per_100.try_into().unwrap_or(0.0),
                protein_per_100: r.protein_per_100.try_into().unwrap_or(0.0),
                carbs_per_100: r.carbs_per_100.try_into().unwrap_or(0.0),
                fat_per_100: r.fat_per_100.try_into().unwrap_or(0.0),
                fiber_per_100: r.fiber_per_100.try_into().unwrap_or(0.0),
                sodium_mg_per_100: r.sodium_mg_per_100.try_into().unwrap_or(0.0),
                is_verified: r.is_verified,
                is_favorite: *fav_set.get(&r.id).unwrap_or(&false),
                servings,
            }
        })
        .collect())
}

pub async fn search_foods(
    State(state): State<AppState>,
    OptionalAuthUser(auth): OptionalAuthUser,
    Query(query): Query<SearchQuery>,
) -> AppResult<Json<PaginatedFoods>> {
    let q = query.q.unwrap_or_default().trim().to_string();
    let filter = query.filter.unwrap_or_else(|| "all".to_string()).to_lowercase();
    let page = query.page.unwrap_or(1).max(1);
    let page_size = query.page_size.unwrap_or(20).clamp(1, 50);
    let offset = i64::from((page - 1) * page_size);
    let limit = i64::from(page_size);
    let uid = auth.as_ref().map(|a| a.user_id);

    // Handle user-scoped filters directly in PostgreSQL
    if filter == "favorites" {
        let Some(user_id) = uid else {
            return Ok(Json(PaginatedFoods {
                data: Vec::new(),
                pagination: PaginationMeta {
                    page,
                    page_size,
                    total_items: 0,
                    total_pages: 0,
                },
            }));
        };
        let rows: Vec<FoodRow> = sqlx::query_as(
            r#"
            SELECT f.id, f.source, f.barcode, f.name, f.brand, f.category, f.base_unit,
                   f.kcal_per_100, f.protein_per_100, f.carbs_per_100, f.fat_per_100,
                   f.fiber_per_100, f.sodium_mg_per_100, f.is_verified
            FROM user_food_preferences p
            JOIN foods f ON f.id = p.food_id
            WHERE p.user_id = $1 AND p.is_favorite = true
              AND ($2 = '' OR unaccent(f.name) ILIKE '%' || unaccent($2) || '%')
            ORDER BY p.use_count DESC, p.last_used_at DESC
            LIMIT $3 OFFSET $4
            "#,
        )
        .bind(user_id)
        .bind(&q)
        .bind(limit)
        .bind(offset)
        .fetch_all(&state.pool)
        .await?;
        let total = rows.len() as u64;
        let data = hydrate_foods(&state, rows, uid).await?;
        return Ok(Json(PaginatedFoods {
            data,
            pagination: PaginationMeta {
                page,
                page_size,
                total_items: total,
                total_pages: u32::from(total > 0),
            },
        }));
    }

    if filter == "frequent" {
        let Some(user_id) = uid else {
            return Ok(Json(PaginatedFoods {
                data: Vec::new(),
                pagination: PaginationMeta {
                    page,
                    page_size,
                    total_items: 0,
                    total_pages: 0,
                },
            }));
        };
        let rows: Vec<FoodRow> = sqlx::query_as(
            r#"
            SELECT f.id, f.source, f.barcode, f.name, f.brand, f.category, f.base_unit,
                   f.kcal_per_100, f.protein_per_100, f.carbs_per_100, f.fat_per_100,
                   f.fiber_per_100, f.sodium_mg_per_100, f.is_verified
            FROM user_food_preferences p
            JOIN foods f ON f.id = p.food_id
            WHERE p.user_id = $1 AND p.use_count > 0
              AND ($2 = '' OR unaccent(f.name) ILIKE '%' || unaccent($2) || '%')
            ORDER BY p.use_count DESC, p.last_used_at DESC
            LIMIT $3 OFFSET $4
            "#,
        )
        .bind(user_id)
        .bind(&q)
        .bind(limit)
        .bind(offset)
        .fetch_all(&state.pool)
        .await?;
        let total = rows.len() as u64;
        let data = hydrate_foods(&state, rows, uid).await?;
        return Ok(Json(PaginatedFoods {
            data,
            pagination: PaginationMeta {
                page,
                page_size,
                total_items: total,
                total_pages: u32::from(total > 0),
            },
        }));
    }

    if filter == "recent" {
        let Some(user_id) = uid else {
            return Ok(Json(PaginatedFoods {
                data: Vec::new(),
                pagination: PaginationMeta {
                    page,
                    page_size,
                    total_items: 0,
                    total_pages: 0,
                },
            }));
        };
        let rows: Vec<FoodRow> = sqlx::query_as(
            r#"
            SELECT f.id, f.source, f.barcode, f.name, f.brand, f.category, f.base_unit,
                   f.kcal_per_100, f.protein_per_100, f.carbs_per_100, f.fat_per_100,
                   f.fiber_per_100, f.sodium_mg_per_100, f.is_verified
            FROM user_food_preferences p
            JOIN foods f ON f.id = p.food_id
            WHERE p.user_id = $1
              AND ($2 = '' OR unaccent(f.name) ILIKE '%' || unaccent($2) || '%')
            ORDER BY p.last_used_at DESC
            LIMIT $3 OFFSET $4
            "#,
        )
        .bind(user_id)
        .bind(&q)
        .bind(limit)
        .bind(offset)
        .fetch_all(&state.pool)
        .await?;
        let total = rows.len() as u64;
        let data = hydrate_foods(&state, rows, uid).await?;
        return Ok(Json(PaginatedFoods {
            data,
            pagination: PaginationMeta {
                page,
                page_size,
                total_items: total,
                total_pages: u32::from(total > 0),
            },
        }));
    }

    if filter == "mine" {
        let Some(user_id) = uid else {
            return Ok(Json(PaginatedFoods {
                data: Vec::new(),
                pagination: PaginationMeta {
                    page,
                    page_size,
                    total_items: 0,
                    total_pages: 0,
                },
            }));
        };
        let rows: Vec<FoodRow> = sqlx::query_as(
            r#"
            SELECT id, source, barcode, name, brand, category, base_unit,
                   kcal_per_100, protein_per_100, carbs_per_100, fat_per_100,
                   fiber_per_100, sodium_mg_per_100, is_verified
            FROM foods
            WHERE created_by = $1
              AND ($2 = '' OR unaccent(name) ILIKE '%' || unaccent($2) || '%')
            ORDER BY created_at DESC
            LIMIT $3 OFFSET $4
            "#,
        )
        .bind(user_id)
        .bind(&q)
        .bind(limit)
        .bind(offset)
        .fetch_all(&state.pool)
        .await?;
        let total = rows.len() as u64;
        let data = hydrate_foods(&state, rows, uid).await?;
        return Ok(Json(PaginatedFoods {
            data,
            pagination: PaginationMeta {
                page,
                page_size,
                total_items: total,
                total_pages: u32::from(total > 0),
            },
        }));
    }

    // Try Meilisearch first when query is non-empty (F07: <50ms typo & accent tolerant)
    if state.indexer.enabled() && !q.is_empty() {
        let tenant_filter = match uid {
            Some(user_id) => format!("(source != \"private\" OR created_by = \"{user_id}\")"),
            None => "source != \"private\"".to_string(),
        };
        let full_filter = match filter.as_str() {
            "taco" => format!("{tenant_filter} AND (source = \"taco\" OR source = \"tbca\")"),
            "packaged" => format!("{tenant_filter} AND source = \"openfoodfacts\""),
            _ => tenant_filter,
        };

        let url = format!(
            "{}/indexes/{}/search",
            state.indexer.meili_url(),
            FOODS_INDEX
        );
        let meili_res = state
            .indexer
            .http()
            .post(&url)
            .bearer_auth(state.indexer.meili_key())
            .json(&serde_json::json!({
                "q": q,
                "filter": full_filter,
                "limit": page_size,
                "offset": (page - 1) * page_size
            }))
            .send()
            .await;

        if let Ok(resp) = meili_res {
            if resp.status().is_success() {
                if let Ok(parsed) = resp.json::<MeiliSearchResp>().await {
                    let hit_ids: Vec<Uuid> = parsed
                        .hits
                        .iter()
                        .filter_map(|h| Uuid::parse_str(&h.id).ok())
                        .collect();
                    if !hit_ids.is_empty() {
                        let rows: Vec<FoodRow> = sqlx::query_as(
                            r#"
                            SELECT id, source, barcode, name, brand, category, base_unit,
                                   kcal_per_100, protein_per_100, carbs_per_100, fat_per_100,
                                   fiber_per_100, sodium_mg_per_100, is_verified
                            FROM foods
                            WHERE id = ANY($1)
                            "#,
                        )
                        .bind(&hit_ids)
                        .fetch_all(&state.pool)
                        .await?;

                        let mut by_id: HashMap<Uuid, FoodRow> =
                            rows.into_iter().map(|r| (r.id, r)).collect();
                        let ordered: Vec<FoodRow> = hit_ids
                            .into_iter()
                            .filter_map(|id| by_id.remove(&id))
                            .collect();
                        let total = parsed.estimated_total_hits.unwrap_or(ordered.len() as u64);
                        let total_pages = total.div_ceil(u64::from(page_size)) as u32;
                        let data = hydrate_foods(&state, ordered, uid).await?;
                        return Ok(Json(PaginatedFoods {
                            data,
                            pagination: PaginationMeta {
                                page,
                                page_size,
                                total_items: total,
                                total_pages,
                            },
                        }));
                    }
                }
            }
        }
    }

    // PostgreSQL fallback (also used for empty query popular browsing)
    let rows: Vec<FoodRow> = sqlx::query_as(
        r#"
        SELECT id, source, barcode, name, brand, category, base_unit,
               kcal_per_100, protein_per_100, carbs_per_100, fat_per_100,
               fiber_per_100, sodium_mg_per_100, is_verified
        FROM foods
        WHERE (source <> 'private' OR created_by = $1)
          AND ($2 <> 'taco' OR source IN ('taco', 'tbca'))
          AND ($2 <> 'packaged' OR source = 'openfoodfacts')
          AND (
              $3 = ''
              OR unaccent(name) ILIKE '%' || unaccent($3) || '%'
              OR COALESCE(unaccent(brand), '') ILIKE '%' || unaccent($3) || '%'
              OR similarity(unaccent(name), unaccent($3)) > 0.25
          )
        ORDER BY
          CASE WHEN $3 = '' THEN popularity_score ELSE 0 END DESC,
          similarity(unaccent(name), unaccent($3)) DESC,
          popularity_score DESC
        LIMIT $4 OFFSET $5
        "#,
    )
    .bind(uid)
    .bind(&filter)
    .bind(&q)
    .bind(limit)
    .bind(offset)
    .fetch_all(&state.pool)
    .await?;

    let (total_count,): (i64,) = sqlx::query_as(
        r#"
        SELECT COUNT(*)
        FROM foods
        WHERE (source <> 'private' OR created_by = $1)
          AND ($2 <> 'taco' OR source IN ('taco', 'tbca'))
          AND ($2 <> 'packaged' OR source = 'openfoodfacts')
          AND (
              $3 = ''
              OR unaccent(name) ILIKE '%' || unaccent($3) || '%'
              OR COALESCE(unaccent(brand), '') ILIKE '%' || unaccent($3) || '%'
              OR similarity(unaccent(name), unaccent($3)) > 0.25
          )
        "#,
    )
    .bind(uid)
    .bind(&filter)
    .bind(&q)
    .fetch_one(&state.pool)
    .await?;

    let total = u64::try_from(total_count.max(0)).unwrap_or(0);
    let total_pages = total.div_ceil(u64::from(page_size)) as u32;
    let data = hydrate_foods(&state, rows, uid).await?;

    Ok(Json(PaginatedFoods {
        data,
        pagination: PaginationMeta {
            page,
            page_size,
            total_items: total,
            total_pages,
        },
    }))
}

/// F09 & F15 — Lookup local + cache-aside Open Food Facts
pub async fn get_by_barcode(
    State(state): State<AppState>,
    OptionalAuthUser(auth): OptionalAuthUser,
    Path(ean): Path<String>,
) -> AppResult<Json<FoodDto>> {
    let clean = ean.trim();
    if !(8..=14).contains(&clean.len()) || !clean.bytes().all(|b| b.is_ascii_digit()) {
        return Err(AppError::validation(
            "Código de barras deve conter entre 8 e 14 dígitos numéricos.",
            Some("barcode"),
        ));
    }
    let uid = auth.as_ref().map(|a| a.user_id);

    let local: Option<FoodRow> = sqlx::query_as(
        r#"
        SELECT id, source, barcode, name, brand, category, base_unit,
               kcal_per_100, protein_per_100, carbs_per_100, fat_per_100,
               fiber_per_100, sodium_mg_per_100, is_verified
        FROM foods
        WHERE barcode = $1 AND (source <> 'private' OR created_by = $2)
        ORDER BY is_verified DESC, created_at ASC
        LIMIT 1
        "#,
    )
    .bind(clean)
    .bind(uid)
    .fetch_optional(&state.pool)
    .await?;

    if let Some(row) = local {
        let mut hydrated = hydrate_foods(&state, vec![row], uid).await?;
        if let Some(dto) = hydrated.pop() {
            return Ok(Json(dto));
        }
    }

    // Cache miss -> Open Food Facts cache-aside
    let Some(off) = state.off_client.fetch_barcode(clean).await else {
        return Err(AppError::not_found(
            "BARCODE_NOT_FOUND",
            "Produto não encontrado. Você pode cadastrá-lo agora com este código.",
        ));
    };

    let new_id = Uuid::now_v7();
    let inserted: Option<FoodRow> = sqlx::query_as(
        r#"
        INSERT INTO foods (
            id, source, external_id, barcode, name, brand, category, base_unit,
            kcal_per_100, protein_per_100, carbs_per_100, fat_per_100,
            fiber_per_100, sodium_mg_per_100, is_verified, popularity_score
        )
        VALUES ($1, 'openfoodfacts', $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, false, 10)
        ON CONFLICT (barcode) WHERE barcode IS NOT NULL AND source <> 'private' DO NOTHING
        RETURNING id, source, barcode, name, brand, category, base_unit,
                  kcal_per_100, protein_per_100, carbs_per_100, fat_per_100,
                  fiber_per_100, sodium_mg_per_100, is_verified
        "#,
    )
    .bind(new_id)
    .bind(&off.external_id)
    .bind(&off.barcode)
    .bind(&off.name)
    .bind(&off.brand)
    .bind(&off.category)
    .bind(&off.base_unit)
    .bind(Decimal::try_from(off.kcal_per_100).unwrap_or(Decimal::ZERO))
    .bind(Decimal::try_from(off.protein_per_100).unwrap_or(Decimal::ZERO))
    .bind(Decimal::try_from(off.carbs_per_100).unwrap_or(Decimal::ZERO))
    .bind(Decimal::try_from(off.fat_per_100).unwrap_or(Decimal::ZERO))
    .bind(Decimal::try_from(off.fiber_per_100).unwrap_or(Decimal::ZERO))
    .bind(Decimal::try_from(off.sodium_mg_per_100).unwrap_or(Decimal::ZERO))
    .fetch_optional(&state.pool)
    .await?;

    let row = match inserted {
        Some(r) => {
            if let Some(grams) = off.serving_grams {
                let label = off
                    .serving_label
                    .unwrap_or_else(|| format!("1 porção ({grams:.0} g)"));
                let _ = sqlx::query(
                    "INSERT INTO food_servings (id, food_id, label, amount_in_base, is_default) VALUES ($1, $2, $3, $4, true)",
                )
                .bind(Uuid::now_v7())
                .bind(r.id)
                .bind(label)
                .bind(Decimal::try_from(grams).unwrap_or(Decimal::from(100)))
                .execute(&state.pool)
                .await;
            }
            if state.indexer.enabled() {
                let _ = sqlx::query(
                    "INSERT INTO search_index_outbox (food_id, operation) VALUES ($1, 'upsert')",
                )
                .bind(r.id)
                .execute(&state.pool)
                .await;
            }
            r
        }
        None => sqlx::query_as(
            r#"
            SELECT id, source, barcode, name, brand, category, base_unit,
                   kcal_per_100, protein_per_100, carbs_per_100, fat_per_100,
                   fiber_per_100, sodium_mg_per_100, is_verified
            FROM foods WHERE barcode = $1 AND source <> 'private' LIMIT 1
            "#,
        )
        .bind(clean)
        .fetch_one(&state.pool)
        .await?,
    };

    let mut hydrated = hydrate_foods(&state, vec![row], uid).await?;
    let dto = hydrated
        .pop()
        .ok_or_else(|| AppError::not_found("BARCODE_NOT_FOUND", "Produto não encontrado."))?;
    Ok(Json(dto))
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CreateFoodInput {
    pub id: Option<Uuid>,
    pub name: String,
    pub brand: Option<String>,
    pub barcode: Option<String>,
    pub base_unit: Option<String>,
    pub serving_label: Option<String>,
    pub serving_grams: f64,
    pub kcal_per_serving: f64,
    pub protein_per_serving: f64,
    pub carbs_per_serving: f64,
    pub fat_per_serving: f64,
    pub fiber_per_serving: Option<f64>,
    pub sodium_mg_per_serving: Option<f64>,
    pub share_with_community: Option<bool>,
}

/// F16 & F17 — Criar alimento personalizado (privado ou comunidade)
pub async fn create_food(
    State(state): State<AppState>,
    auth: AuthUser,
    Json(input): Json<CreateFoodInput>,
) -> AppResult<(StatusCode, Json<FoodDto>)> {
    let name = input.name.trim().to_string();
    if name.is_empty() || name.chars().count() > 160 {
        return Err(AppError::validation(
            "Informe o nome do alimento (até 160 caracteres).",
            Some("name"),
        ));
    }
    if !input.serving_grams.is_finite() || input.serving_grams <= 0.0 || input.serving_grams > 5000.0 {
        return Err(AppError::validation(
            "Informe uma porção base válida em gramas ou ml.",
            Some("servingGrams"),
        ));
    }

    let factor = 100.0 / input.serving_grams;
    let kcal_100 = (input.kcal_per_serving * factor).clamp(0.0, 950.0);
    let protein_100 = (input.protein_per_serving * factor).clamp(0.0, 100.0);
    let carbs_100 = (input.carbs_per_serving * factor).clamp(0.0, 100.0);
    let fat_100 = (input.fat_per_serving * factor).clamp(0.0, 100.0);
    let fiber_100 = (input.fiber_per_serving.unwrap_or(0.0) * factor).clamp(0.0, 100.0);
    let sodium_100 = (input.sodium_mg_per_serving.unwrap_or(0.0) * factor).clamp(0.0, 40000.0);

    let barcode = input
        .barcode
        .map(|b| b.trim().to_string())
        .filter(|b| !b.is_empty());
    if let Some(ref b) = barcode {
        if !(8..=14).contains(&b.len()) || !b.bytes().all(|c| c.is_ascii_digit()) {
            return Err(AppError::validation(
                "Código de barras deve ter de 8 a 14 números.",
                Some("barcode"),
            ));
        }
    }

    let base_unit = match input.base_unit.as_deref() {
        Some("ml") => "ml",
        _ => "g",
    };
    // Só pode haver um alimento público por código de barras: o repetido fica só para quem criou.
    let barcode_taken: bool = sqlx::query_scalar(
        "SELECT EXISTS(SELECT 1 FROM foods WHERE barcode = $1 AND source <> 'private')",
    )
    .bind(&barcode)
    .fetch_one(&state.pool)
    .await?;
    let source = if input.share_with_community.unwrap_or(false) && !barcode_taken {
        "community"
    } else {
        "private"
    };
    let brand = input
        .brand
        .map(|b| b.trim().chars().take(100).collect::<String>())
        .filter(|b| !b.is_empty());

    let food_id = input.id.unwrap_or_else(Uuid::now_v7);
    let row: FoodRow = sqlx::query_as(
        r#"
        INSERT INTO foods (
            id, source, barcode, name, brand, base_unit,
            kcal_per_100, protein_per_100, carbs_per_100, fat_per_100,
            fiber_per_100, sodium_mg_per_100, is_verified, created_by
        )
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, false, $13)
        RETURNING id, source, barcode, name, brand, category, base_unit,
                  kcal_per_100, protein_per_100, carbs_per_100, fat_per_100,
                  fiber_per_100, sodium_mg_per_100, is_verified
        "#,
    )
    .bind(food_id)
    .bind(source)
    .bind(&barcode)
    .bind(&name)
    .bind(&brand)
    .bind(base_unit)
    .bind(Decimal::try_from((kcal_100 * 100.0).round() / 100.0).unwrap_or(Decimal::ZERO))
    .bind(Decimal::try_from((protein_100 * 100.0).round() / 100.0).unwrap_or(Decimal::ZERO))
    .bind(Decimal::try_from((carbs_100 * 100.0).round() / 100.0).unwrap_or(Decimal::ZERO))
    .bind(Decimal::try_from((fat_100 * 100.0).round() / 100.0).unwrap_or(Decimal::ZERO))
    .bind(Decimal::try_from((fiber_100 * 100.0).round() / 100.0).unwrap_or(Decimal::ZERO))
    .bind(Decimal::try_from((sodium_100 * 100.0).round() / 100.0).unwrap_or(Decimal::ZERO))
    .bind(auth.user_id)
    .fetch_one(&state.pool)
    .await?;

    let serving_label = input
        .serving_label
        .map(|s| s.trim().chars().take(60).collect::<String>())
        .filter(|s| !s.is_empty())
        .unwrap_or_else(|| format!("{} {}", input.serving_grams, base_unit));

    sqlx::query(
        "INSERT INTO food_servings (id, food_id, label, amount_in_base, is_default) VALUES ($1, $2, $3, $4, true)",
    )
    .bind(Uuid::now_v7())
    .bind(food_id)
    .bind(&serving_label)
    .bind(Decimal::try_from(input.serving_grams).unwrap_or(Decimal::from(100)))
    .execute(&state.pool)
    .await?;

    if state.indexer.enabled() {
        sqlx::query("INSERT INTO search_index_outbox (food_id, operation) VALUES ($1, 'upsert')")
            .bind(food_id)
            .execute(&state.pool)
            .await?;
    }

    let mut hydrated = hydrate_foods(&state, vec![row], Some(auth.user_id)).await?;
    let dto = hydrated
        .pop()
        .ok_or_else(|| AppError::Internal(anyhow::anyhow!("falha ao hidratar alimento criado")))?;
    Ok((StatusCode::CREATED, Json(dto)))
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct ToggleFavoriteResp {
    pub food_id: Uuid,
    pub is_favorite: bool,
}

pub async fn toggle_favorite(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(food_id): Path<Uuid>,
) -> AppResult<Json<ToggleFavoriteResp>> {
    let (is_favorite,): (bool,) = sqlx::query_as(
        r#"
        INSERT INTO user_food_preferences (user_id, food_id, is_favorite, use_count, last_used_at)
        VALUES ($1, $2, true, 0, now())
        ON CONFLICT (user_id, food_id)
        DO UPDATE SET is_favorite = NOT user_food_preferences.is_favorite
        RETURNING is_favorite
        "#,
    )
    .bind(auth.user_id)
    .bind(food_id)
    .fetch_one(&state.pool)
    .await?;

    Ok(Json(ToggleFavoriteResp {
        food_id,
        is_favorite,
    }))
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct RecentFoodsQuery {
    pub meal_slot_id: Option<Uuid>,
}

pub async fn list_recent(
    State(state): State<AppState>,
    auth: AuthUser,
    Query(query): Query<RecentFoodsQuery>,
) -> AppResult<Json<Vec<FoodDto>>> {
    let rows: Vec<FoodRow> = if let Some(slot_id) = query.meal_slot_id {
        sqlx::query_as(
            r#"
            SELECT f.id, f.source, f.barcode, f.name, f.brand, f.category, f.base_unit,
                   f.kcal_per_100, f.protein_per_100, f.carbs_per_100, f.fat_per_100,
                   f.fiber_per_100, f.sodium_mg_per_100, f.is_verified
            FROM user_food_preferences p
            JOIN foods f ON f.id = p.food_id
            LEFT JOIN (
                SELECT food_id, COUNT(*) AS meal_hits, MAX(created_at) AS meal_last_used
                FROM diary_entries
                WHERE user_id = $1 AND meal_slot_id = $2 AND deleted_at IS NULL AND food_id IS NOT NULL
                GROUP BY food_id
            ) m ON m.food_id = f.id
            WHERE p.user_id = $1
            ORDER BY (m.meal_hits IS NOT NULL) DESC, COALESCE(m.meal_hits, 0) DESC, p.last_used_at DESC
            LIMIT 30
            "#,
        )
        .bind(auth.user_id)
        .bind(slot_id)
        .fetch_all(&state.pool)
        .await?
    } else {
        sqlx::query_as(
            r#"
            SELECT f.id, f.source, f.barcode, f.name, f.brand, f.category, f.base_unit,
                   f.kcal_per_100, f.protein_per_100, f.carbs_per_100, f.fat_per_100,
                   f.fiber_per_100, f.sodium_mg_per_100, f.is_verified
            FROM user_food_preferences p
            JOIN foods f ON f.id = p.food_id
            WHERE p.user_id = $1
            ORDER BY p.last_used_at DESC
            LIMIT 30
            "#,
        )
        .bind(auth.user_id)
        .fetch_all(&state.pool)
        .await?
    };
    Ok(Json(hydrate_foods(&state, rows, Some(auth.user_id)).await?))
}

pub async fn list_frequent(
    State(state): State<AppState>,
    auth: AuthUser,
) -> AppResult<Json<Vec<FoodDto>>> {
    let rows: Vec<FoodRow> = sqlx::query_as(
        r#"
        SELECT f.id, f.source, f.barcode, f.name, f.brand, f.category, f.base_unit,
               f.kcal_per_100, f.protein_per_100, f.carbs_per_100, f.fat_per_100,
               f.fiber_per_100, f.sodium_mg_per_100, f.is_verified
        FROM user_food_preferences p
        JOIN foods f ON f.id = p.food_id
        WHERE p.user_id = $1 AND p.use_count > 0
        ORDER BY p.use_count DESC, p.last_used_at DESC
        LIMIT 30
        "#,
    )
    .bind(auth.user_id)
    .fetch_all(&state.pool)
    .await?;
    Ok(Json(hydrate_foods(&state, rows, Some(auth.user_id)).await?))
}

pub async fn list_favorites(
    State(state): State<AppState>,
    auth: AuthUser,
) -> AppResult<Json<Vec<FoodDto>>> {
    let rows: Vec<FoodRow> = sqlx::query_as(
        r#"
        SELECT f.id, f.source, f.barcode, f.name, f.brand, f.category, f.base_unit,
               f.kcal_per_100, f.protein_per_100, f.carbs_per_100, f.fat_per_100,
               f.fiber_per_100, f.sodium_mg_per_100, f.is_verified
        FROM user_food_preferences p
        JOIN foods f ON f.id = p.food_id
        WHERE p.user_id = $1 AND p.is_favorite = true
        ORDER BY p.use_count DESC, p.last_used_at DESC
        LIMIT 50
        "#,
    )
    .bind(auth.user_id)
    .fetch_all(&state.pool)
    .await?;
    Ok(Json(hydrate_foods(&state, rows, Some(auth.user_id)).await?))
}

#[derive(Debug, Deserialize)]
pub struct ReportFoodInput {
    pub reason: String,
}

/// F12 — Reportar tabela nutricional divergente
pub async fn report_food(
    State(state): State<AppState>,
    auth: AuthUser,
    Path(food_id): Path<Uuid>,
    Json(input): Json<ReportFoodInput>,
) -> AppResult<StatusCode> {
    let reason = input.reason.trim();
    if reason.is_empty() || reason.chars().count() > 500 {
        return Err(AppError::validation(
            "Descreva brevemente o erro nutricional encontrado (até 500 caracteres).",
            Some("reason"),
        ));
    }

    sqlx::query("INSERT INTO food_reports (id, food_id, user_id, reason) VALUES ($1, $2, $3, $4)")
        .bind(Uuid::now_v7())
        .bind(food_id)
        .bind(auth.user_id)
        .bind(reason)
        .execute(&state.pool)
        .await?;

    Ok(StatusCode::CREATED)
}

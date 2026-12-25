use std::collections::HashMap;

use anyhow::{Context, Result};
use rust_decimal::Decimal;
use serde::Deserialize;
use sqlx::PgPool;
use uuid::Uuid;

const TACO_JSON: &str = include_str!("../data/taco_br.json");
const OFF_BR_JSON: &str = include_str!("../data/off_br_popular.json");
const EXERCISES_JSON: &str = include_str!("../data/exercises_met.json");
const WORKOUT_GENERATOR_JSON: &str = include_str!("../data/workout_generator_br.json");
const WORKOUT_EXERCISES_JSON: &str = include_str!("../data/workout_exercises_br.json");

#[derive(Debug, Deserialize)]
struct SeedServing {
    label: String,
    amount: Decimal,
    is_default: bool,
}

#[derive(Debug, Deserialize)]
struct SeedFood {
    external_id: String,
    source: String,
    name: String,
    brand: Option<String>,
    barcode: Option<String>,
    category: Option<String>,
    base_unit: String,
    kcal: Decimal,
    protein: Decimal,
    carbs: Decimal,
    fat: Decimal,
    fiber: Decimal,
    sodium: Decimal,
    popularity: i32,
    servings: Vec<SeedServing>,
}

#[derive(Debug, Deserialize)]
struct SeedExercise {
    slug: String,
    name: String,
    category: String,
    met: Decimal,
}

#[derive(Debug, Deserialize)]
struct SeedWorkoutExercise {
    id: Uuid,
    slug: String,
    name_pt: String,
    search_text: String,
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
}

/// Classificação para o gerador de treinos, feita à mão em `scripts/workout_generator/`.
#[derive(Debug, Default, Deserialize)]
struct SeedGeneratorInfo {
    slug: String,
    mechanic: Option<String>,
    movement_pattern: Option<String>,
    variation_family: Option<String>,
    requirements: Vec<String>,
    is_unilateral: bool,
    generator_status: String,
}

async fn seed_food_list(pool: &PgPool, foods: Vec<SeedFood>, index_foods: bool) -> Result<usize> {
    let mut inserted_foods = 0usize;
    for food in foods {
        let new_id = Uuid::now_v7();
        let is_verified = matches!(food.source.as_str(), "taco" | "tbca");
        let inserted: Option<(Uuid,)> = sqlx::query_as(
            r#"
            INSERT INTO foods (
                id, source, external_id, barcode, name, brand, category, base_unit,
                kcal_per_100, protein_per_100, carbs_per_100, fat_per_100,
                fiber_per_100, sodium_mg_per_100, is_verified, popularity_score
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16)
            ON CONFLICT DO NOTHING
            RETURNING id
            "#,
        )
        .bind(new_id)
        .bind(&food.source)
        .bind(&food.external_id)
        .bind(&food.barcode)
        .bind(&food.name)
        .bind(&food.brand)
        .bind(&food.category)
        .bind(&food.base_unit)
        .bind(food.kcal)
        .bind(food.protein)
        .bind(food.carbs)
        .bind(food.fat)
        .bind(food.fiber)
        .bind(food.sodium)
        .bind(is_verified)
        .bind(food.popularity)
        .fetch_optional(pool)
        .await?;

        if let Some((food_id,)) = inserted {
            inserted_foods += 1;
            for srv in food.servings {
                sqlx::query(
                    r#"
                    INSERT INTO food_servings (id, food_id, label, amount_in_base, is_default)
                    VALUES ($1, $2, $3, $4, $5)
                    "#,
                )
                .bind(Uuid::now_v7())
                .bind(food_id)
                .bind(&srv.label)
                .bind(srv.amount)
                .bind(srv.is_default)
                .execute(pool)
                .await?;
            }

            if index_foods {
                sqlx::query(
                    "INSERT INTO search_index_outbox (food_id, operation) VALUES ($1, 'upsert')",
                )
                .bind(food_id)
                .execute(pool)
                .await?;
            }
        }
    }
    Ok(inserted_foods)
}

pub async fn run_seed(pool: &PgPool, index_foods: bool) -> Result<()> {
    let taco_foods: Vec<SeedFood> =
        serde_json::from_str(TACO_JSON).context("falha ao ler data/taco_br.json")?;
    let off_foods: Vec<SeedFood> =
        serde_json::from_str(OFF_BR_JSON).context("falha ao ler data/off_br_popular.json")?;
    let exercises: Vec<SeedExercise> =
        serde_json::from_str(EXERCISES_JSON).context("falha ao ler data/exercises_met.json")?;

    let inserted_taco = seed_food_list(pool, taco_foods, index_foods).await?;
    let inserted_off = seed_food_list(pool, off_foods, index_foods).await?;

    for ex in exercises {
        sqlx::query(
            r#"
            INSERT INTO exercise_catalog (id, slug, name, category, met_value)
            VALUES ($1, $2, $3, $4, $5)
            ON CONFLICT (slug) DO NOTHING
            "#,
        )
        .bind(Uuid::now_v7())
        .bind(&ex.slug)
        .bind(&ex.name)
        .bind(&ex.category)
        .bind(ex.met)
        .execute(pool)
        .await?;
    }

    // O catálogo oficial é regravado quando o texto do JSON muda, senão uma correção de nome ou
    // de passo a passo nunca chegaria aos bancos já populados. Linhas iguais não são tocadas.
    let mut changed_workouts = 0usize;
    let workout_items: Vec<SeedWorkoutExercise> = serde_json::from_str(WORKOUT_EXERCISES_JSON)
        .context("falha ao ler data/workout_exercises_br.json")?;
    let generator_items: Vec<SeedGeneratorInfo> = serde_json::from_str(WORKOUT_GENERATOR_JSON)
        .context("falha ao ler data/workout_generator_br.json")?;
    let generator: HashMap<&str, &SeedGeneratorInfo> =
        generator_items.iter().map(|g| (g.slug.as_str(), g)).collect();
    // Exercício oficial sem classificação foi deixado de fora de propósito.
    let excluded = SeedGeneratorInfo {
        generator_status: "excluded".to_string(),
        ..SeedGeneratorInfo::default()
    };
    {
        let mut tx = pool.begin().await?;
        for (idx, w) in workout_items.iter().enumerate() {
            // Curated Brazilian flagship exercises sit first in JSON; give them top popularity
            let popularity: i32 = if idx < 80 {
                200 - (idx as i32)
            } else if w.media_kind == "webp" {
                20
            } else {
                0
            };
            let gen_info = generator.get(w.slug.as_str()).copied().unwrap_or(&excluded);
            let res = sqlx::query(
                r#"
                INSERT INTO workout_exercises (
                    id, owner_user_id, slug, name_pt, search_text, muscle_group,
                    primary_muscles, secondary_muscles, equipment, tracking_mode,
                    level, met_value, instructions_pt, common_mistakes_pt,
                    media_kind, media_url, poster_url, popularity_score,
                    mechanic, movement_pattern, variation_family, requirements,
                    is_unilateral, generator_status
                )
                VALUES (
                    $1, NULL, $2, $3, $4, $5,
                    $6, $7, $8, $9,
                    $10, $11, $12, $13,
                    $14, $15, $16, $17,
                    $18, $19, $20, $21,
                    $22, $23
                )
                ON CONFLICT (slug) DO UPDATE
                SET name_pt = EXCLUDED.name_pt,
                    search_text = EXCLUDED.search_text,
                    muscle_group = EXCLUDED.muscle_group,
                    primary_muscles = EXCLUDED.primary_muscles,
                    secondary_muscles = EXCLUDED.secondary_muscles,
                    equipment = EXCLUDED.equipment,
                    tracking_mode = EXCLUDED.tracking_mode,
                    level = EXCLUDED.level,
                    met_value = EXCLUDED.met_value,
                    popularity_score = EXCLUDED.popularity_score,
                    mechanic = EXCLUDED.mechanic,
                    movement_pattern = EXCLUDED.movement_pattern,
                    variation_family = EXCLUDED.variation_family,
                    requirements = EXCLUDED.requirements,
                    is_unilateral = EXCLUDED.is_unilateral,
                    generator_status = EXCLUDED.generator_status,
                    instructions_pt = EXCLUDED.instructions_pt,
                    common_mistakes_pt = EXCLUDED.common_mistakes_pt,
                    media_kind = EXCLUDED.media_kind,
                    media_url = EXCLUDED.media_url,
                    poster_url = EXCLUDED.poster_url,
                    updated_at = now()
                WHERE workout_exercises.owner_user_id IS NULL
                  AND (workout_exercises.name_pt, workout_exercises.search_text,
                       workout_exercises.muscle_group, workout_exercises.primary_muscles,
                       workout_exercises.secondary_muscles, workout_exercises.equipment,
                       workout_exercises.tracking_mode, workout_exercises.instructions_pt,
                       workout_exercises.common_mistakes_pt, workout_exercises.media_kind,
                       workout_exercises.media_url, workout_exercises.poster_url,
                       workout_exercises.level, workout_exercises.met_value,
                       workout_exercises.popularity_score, workout_exercises.mechanic,
                       workout_exercises.movement_pattern, workout_exercises.variation_family,
                       workout_exercises.requirements, workout_exercises.is_unilateral,
                       workout_exercises.generator_status)
                      IS DISTINCT FROM
                      (EXCLUDED.name_pt, EXCLUDED.search_text,
                       EXCLUDED.muscle_group, EXCLUDED.primary_muscles,
                       EXCLUDED.secondary_muscles, EXCLUDED.equipment,
                       EXCLUDED.tracking_mode, EXCLUDED.instructions_pt,
                       EXCLUDED.common_mistakes_pt, EXCLUDED.media_kind,
                       EXCLUDED.media_url, EXCLUDED.poster_url,
                       EXCLUDED.level, EXCLUDED.met_value,
                       EXCLUDED.popularity_score, EXCLUDED.mechanic,
                       EXCLUDED.movement_pattern, EXCLUDED.variation_family,
                       EXCLUDED.requirements, EXCLUDED.is_unilateral,
                       EXCLUDED.generator_status)
                "#,
            )
            .bind(w.id)
            .bind(&w.slug)
            .bind(&w.name_pt)
            .bind(&w.search_text)
            .bind(&w.muscle_group)
            .bind(&w.primary_muscles)
            .bind(&w.secondary_muscles)
            .bind(&w.equipment)
            .bind(&w.tracking_mode)
            .bind(&w.level)
            .bind(w.met_value)
            .bind(&w.instructions_pt)
            .bind(&w.common_mistakes_pt)
            .bind(&w.media_kind)
            .bind(&w.media_url)
            .bind(&w.poster_url)
            .bind(popularity)
            .bind(&gen_info.mechanic)
            .bind(&gen_info.movement_pattern)
            .bind(&gen_info.variation_family)
            .bind(&gen_info.requirements)
            .bind(gen_info.is_unilateral)
            .bind(&gen_info.generator_status)
            .execute(&mut *tx)
            .await?;
            changed_workouts += res.rows_affected() as usize;
        }
        tx.commit().await?;
    }

    tracing::info!(
        inserted_foods = inserted_taco + inserted_off,
        inserted_taco,
        inserted_off,
        changed_workouts,
        "seed brasileiro concluído"
    );
    Ok(())
}

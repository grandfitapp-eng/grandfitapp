use std::time::Duration;

use reqwest::Client;
use rust_decimal::Decimal;
use serde::Serialize;
use sqlx::{FromRow, PgPool};
use uuid::Uuid;

pub const FOODS_INDEX: &str = "foods_br";

#[derive(Clone)]
pub struct SearchIndexer {
    http: Client,
    meili_url: String,
    meili_key: String,
}

#[derive(Debug, FromRow)]
struct FoodIndexRow {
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
    is_verified: bool,
    created_by: Option<Uuid>,
    popularity_score: i32,
}

#[derive(Debug, Serialize)]
struct MeiliFoodDoc {
    id: String,
    source: String,
    barcode: Option<String>,
    name: String,
    brand: Option<String>,
    category: Option<String>,
    base_unit: String,
    kcal_per_100: f64,
    protein_per_100: f64,
    carbs_per_100: f64,
    fat_per_100: f64,
    is_verified: bool,
    created_by: Option<String>,
    popularity_score: i32,
}

impl SearchIndexer {
    pub fn new(meili_url: String, meili_key: String) -> Self {
        let http = Client::builder()
            .timeout(Duration::from_secs(5))
            .build()
            .unwrap_or_else(|_| Client::new());
        Self {
            http,
            meili_url: meili_url.trim_end_matches('/').to_string(),
            meili_key,
        }
    }

    pub fn enabled(&self) -> bool {
        !self.meili_url.is_empty()
    }

    pub fn meili_url(&self) -> &str {
        &self.meili_url
    }

    pub fn meili_key(&self) -> &str {
        &self.meili_key
    }

    pub fn http(&self) -> &Client {
        &self.http
    }

    pub async fn is_healthy(&self) -> bool {
        let url = format!("{}/health", self.meili_url);
        matches!(self.http.get(&url).send().await, Ok(r) if r.status().is_success())
    }

    pub async fn ensure_index_configured(&self) -> anyhow::Result<()> {
        let create_url = format!("{}/indexes", self.meili_url);
        let _ = self
            .http
            .post(&create_url)
            .bearer_auth(&self.meili_key)
            .json(&serde_json::json!({
                "uid": FOODS_INDEX,
                "primaryKey": "id"
            }))
            .send()
            .await;

        let settings_url = format!("{}/indexes/{}/settings", self.meili_url, FOODS_INDEX);
        let settings = serde_json::json!({
            "searchableAttributes": ["name", "brand", "barcode", "category"],
            "filterableAttributes": ["source", "is_verified", "created_by", "barcode"],
            "sortableAttributes": ["popularity_score", "kcal_per_100"],
            "rankingRules": [
                "words",
                "typo",
                "proximity",
                "attribute",
                "sort",
                "exactness",
                "popularity_score:desc"
            ],
            "synonyms": {
                "aipim": ["mandioca", "macaxeira"],
                "mandioca": ["aipim", "macaxeira"],
                "macaxeira": ["mandioca", "aipim"],
                "mexerica": ["tangerina", "bergamota"],
                "tangerina": ["mexerica", "bergamota"],
                "bergamota": ["tangerina", "mexerica"],
                "mandioquinha": ["batata baroa"],
                "frango": ["peito de frango"],
                "whey": ["whey protein", "proteina"]
            }
        });

        let res = self
            .http
            .patch(&settings_url)
            .bearer_auth(&self.meili_key)
            .json(&settings)
            .send()
            .await?;

        if !res.status().is_success() {
            let status = res.status();
            let txt = res.text().await.unwrap_or_default();
            anyhow::bail!("Meilisearch settings falhou ({status}): {txt}");
        }
        Ok(())
    }

    pub async fn drain_outbox_once(&self, pool: &PgPool) -> anyhow::Result<usize> {
        let events: Vec<(i64, Uuid, String)> = sqlx::query_as(
            r#"
            SELECT id, food_id, operation
            FROM search_index_outbox
            WHERE processed_at IS NULL
            ORDER BY id ASC
            LIMIT 200
            "#,
        )
        .fetch_all(pool)
        .await?;

        if events.is_empty() {
            return Ok(0);
        }

        let mut upsert_ids = Vec::new();
        let mut delete_ids = Vec::new();
        let mut event_ids = Vec::with_capacity(events.len());

        for (ev_id, food_id, op) in events {
            event_ids.push(ev_id);
            if op == "delete" {
                delete_ids.push(food_id.to_string());
            } else {
                upsert_ids.push(food_id);
            }
        }

        if !upsert_ids.is_empty() {
            let rows: Vec<FoodIndexRow> = sqlx::query_as(
                r#"
                SELECT id, source, barcode, name, brand, category, base_unit,
                       kcal_per_100, protein_per_100, carbs_per_100, fat_per_100,
                       is_verified, created_by, popularity_score
                FROM foods
                WHERE id = ANY($1)
                "#,
            )
            .bind(&upsert_ids)
            .fetch_all(pool)
            .await?;

            let docs: Vec<MeiliFoodDoc> = rows
                .into_iter()
                .map(|r| MeiliFoodDoc {
                    id: r.id.to_string(),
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
                    is_verified: r.is_verified,
                    created_by: r.created_by.map(|u| u.to_string()),
                    popularity_score: r.popularity_score,
                })
                .collect();

            if !docs.is_empty() {
                let url = format!("{}/indexes/{}/documents", self.meili_url, FOODS_INDEX);
                let res = self
                    .http
                    .post(&url)
                    .bearer_auth(&self.meili_key)
                    .json(&docs)
                    .send()
                    .await?;
                if !res.status().is_success() {
                    let status = res.status();
                    let body = res.text().await.unwrap_or_default();
                    anyhow::bail!("Meilisearch upsert falhou ({status}): {body}");
                }
            }
        }

        if !delete_ids.is_empty() {
            let url = format!(
                "{}/indexes/{}/documents/delete-batch",
                self.meili_url, FOODS_INDEX
            );
            let res = self
                .http
                .post(&url)
                .bearer_auth(&self.meili_key)
                .json(&delete_ids)
                .send()
                .await?;
            if !res.status().is_success() {
                let status = res.status();
                let body = res.text().await.unwrap_or_default();
                anyhow::bail!("Meilisearch delete falhou ({status}): {body}");
            }
        }

        sqlx::query(
            "UPDATE search_index_outbox SET processed_at = now() WHERE id = ANY($1)",
        )
        .bind(&event_ids)
        .execute(pool)
        .await?;

        Ok(event_ids.len())
    }

    pub fn spawn_background_worker(self, pool: PgPool) {
        tokio::spawn(async move {
            let mut interval = tokio::time::interval(Duration::from_secs(3));
            loop {
                interval.tick().await;
                if let Err(err) = self.drain_outbox_once(&pool).await {
                    tracing::warn!(error = %err, "search_index_outbox drain failed");
                }
            }
        });
    }
}

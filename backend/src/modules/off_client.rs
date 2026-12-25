use std::sync::Arc;
use std::time::Duration;

use reqwest::Client;
use serde::Deserialize;
use tokio::sync::Semaphore;

#[derive(Clone)]
pub struct OffClient {
    http: Client,
    base_url: String,
    semaphore: Arc<Semaphore>,
}

#[derive(Debug, Clone)]
pub struct NormalizedOffProduct {
    pub barcode: String,
    pub external_id: String,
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
    pub serving_label: Option<String>,
    pub serving_grams: Option<f64>,
}

#[derive(Debug, Deserialize)]
struct OffApiResponse {
    status: Option<i32>,
    product: Option<OffProductRaw>,
}

#[derive(Debug, Deserialize)]
struct OffProductRaw {
    product_name_pt: Option<String>,
    product_name: Option<String>,
    brands: Option<String>,
    categories: Option<String>,
    serving_size: Option<String>,
    serving_quantity: Option<serde_json::Value>,
    nutriments: Option<OffNutrimentsRaw>,
}

#[derive(Debug, Deserialize)]
struct OffNutrimentsRaw {
    #[serde(rename = "energy-kcal_100g")]
    energy_kcal_100g: Option<f64>,
    #[serde(rename = "energy-kj_100g")]
    energy_kj_100g: Option<f64>,
    proteins_100g: Option<f64>,
    carbohydrates_100g: Option<f64>,
    fat_100g: Option<f64>,
    fiber_100g: Option<f64>,
    sodium_100g: Option<f64>,
}

impl OffClient {
    pub fn new(
        base_url: String,
        user_agent: String,
        timeout: Duration,
        max_concurrency: usize,
    ) -> Self {
        let http = Client::builder()
            .user_agent(user_agent)
            .timeout(timeout)
            .build()
            .unwrap_or_else(|_| Client::new());
        Self {
            http,
            base_url: base_url.trim_end_matches('/').to_string(),
            semaphore: Arc::new(Semaphore::new(max_concurrency.max(1))),
        }
    }

    pub async fn fetch_barcode(&self, ean: &str) -> Option<NormalizedOffProduct> {
        // Strict barcode format check prevents SSRF/path injection
        if !(8..=14).contains(&ean.len()) || !ean.bytes().all(|b| b.is_ascii_digit()) {
            return None;
        }

        let _permit = self.semaphore.acquire().await.ok()?;
        let url = format!("{}/api/v2/product/{ean}.json", self.base_url);

        let res = self.http.get(&url).send().await.ok()?;
        if !res.status().is_success() {
            return None;
        }

        let payload: OffApiResponse = res.json().await.ok()?;
        if payload.status != Some(1) {
            return None;
        }

        let product = payload.product?;
        let raw_name = product
            .product_name_pt
            .or(product.product_name)
            .map(|s| s.trim().to_string())
            .filter(|s| !s.is_empty())?;
        let name: String = raw_name.chars().take(160).collect();

        let nutriments = product.nutriments?;
        let kcal = nutriments
            .energy_kcal_100g
            .or_else(|| nutriments.energy_kj_100g.map(|kj| kj / 4.184))?;
        if !kcal.is_finite() || !(0.0..=950.0).contains(&kcal) {
            return None;
        }

        let clamp_macro = |v: Option<f64>| -> f64 {
            match v {
                Some(x) if x.is_finite() && (0.0..=100.0).contains(&x) => (x * 100.0).round() / 100.0,
                _ => 0.0,
            }
        };

        let sodium_mg = match nutriments.sodium_100g {
            Some(g) if g.is_finite() && (0.0..=40.0).contains(&g) => (g * 1000.0).round(),
            _ => 0.0,
        };

        let brand = product
            .brands
            .map(|b| b.split(',').next().unwrap_or("").trim().to_string())
            .filter(|b| !b.is_empty())
            .map(|b| b.chars().take(100).collect());

        let category = product
            .categories
            .map(|c| c.split(',').next().unwrap_or("").trim().to_string())
            .filter(|c| !c.is_empty())
            .map(|c| c.chars().take(80).collect());

        let serving_grams = product.serving_quantity.and_then(|v| match v {
            serde_json::Value::Number(n) => n.as_f64(),
            serde_json::Value::String(s) => s.trim().replace(',', ".").parse::<f64>().ok(),
            _ => None,
        }).filter(|g| g.is_finite() && *g > 0.0 && *g <= 5000.0);

        let serving_label = product
            .serving_size
            .map(|s| s.trim().chars().take(60).collect::<String>())
            .filter(|s| !s.is_empty());

        Some(NormalizedOffProduct {
            barcode: ean.to_string(),
            external_id: format!("OFF-{ean}"),
            name,
            brand,
            category,
            base_unit: "g".to_string(),
            kcal_per_100: (kcal * 100.0).round() / 100.0,
            protein_per_100: clamp_macro(nutriments.proteins_100g),
            carbs_per_100: clamp_macro(nutriments.carbohydrates_100g),
            fat_per_100: clamp_macro(nutriments.fat_100g),
            fiber_per_100: clamp_macro(nutriments.fiber_100g),
            sodium_mg_per_100: sodium_mg,
            serving_label,
            serving_grams,
        })
    }
}

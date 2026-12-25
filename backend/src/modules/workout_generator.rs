//! Catálogo do gerador de treinos. O treino é montado no aparelho; aqui só sai a lista liberada.

use axum::extract::State;
use axum::http::header::{CACHE_CONTROL, CONTENT_TYPE, ETAG, IF_NONE_MATCH};
use axum::http::{HeaderMap, StatusCode};
use axum::response::{IntoResponse, Response};
use serde::Serialize;
use sha2::{Digest, Sha256};
use sqlx::FromRow;
use uuid::Uuid;

use crate::error::{AppError, AppResult};
use crate::modules::auth::AuthUser;
use crate::state::AppState;

#[derive(Debug, FromRow, Serialize)]
#[serde(rename_all = "camelCase")]
struct GeneratorExercise {
    id: Uuid,
    slug: String,
    name_pt: String,
    muscle_group: String,
    primary_muscles: Vec<String>,
    secondary_muscles: Vec<String>,
    equipment: String,
    tracking_mode: String,
    level: String,
    met_value: f64,
    mechanic: String,
    movement_pattern: String,
    variation_family: String,
    requirements: Vec<String>,
    is_unilateral: bool,
    generator_status: String,
    popularity_score: i32,
    instructions_pt: Vec<String>,
    common_mistakes_pt: Vec<String>,
    media_kind: String,
    media_url: Option<String>,
    poster_url: Option<String>,
}

#[derive(Serialize)]
struct GeneratorCatalog<'a> {
    version: &'a str,
    items: &'a [GeneratorExercise],
}

/// `If-None-Match` aceita lista, `*` e marca fraca: o Nginx enfraquece o `ETag` ao comprimir.
fn matches_etag(headers: &HeaderMap, version: &str) -> bool {
    headers
        .get(IF_NONE_MATCH)
        .and_then(|v| v.to_str().ok())
        .is_some_and(|raw| {
            raw.split(',').map(str::trim).any(|tag| {
                tag == "*" || tag.trim_start_matches("W/").trim_matches('"') == version
            })
        })
}

pub async fn get_catalog(
    State(state): State<AppState>,
    _auth: AuthUser,
    headers: HeaderMap,
) -> AppResult<Response> {
    let items: Vec<GeneratorExercise> = sqlx::query_as(
        r#"
        SELECT id, slug, name_pt, muscle_group, primary_muscles, secondary_muscles, equipment,
               tracking_mode, level, met_value::FLOAT8 AS met_value, mechanic, movement_pattern,
               variation_family, requirements, is_unilateral, generator_status, popularity_score,
               instructions_pt, common_mistakes_pt, media_kind, media_url, poster_url
        FROM workout_exercises
        WHERE owner_user_id IS NULL
          AND slug IS NOT NULL
          AND generator_status IN ('eligible', 'experienced_only')
        ORDER BY slug
        "#,
    )
    .fetch_all(&state.pool)
    .await?;

    let content = serde_json::to_vec(&items).map_err(|e| AppError::Internal(e.into()))?;
    let mut version = hex::encode(Sha256::digest(&content));
    version.truncate(16);
    let caching = [(ETAG, format!("\"{version}\"")), (CACHE_CONTROL, "private, no-cache".to_string())];

    if matches_etag(&headers, &version) {
        return Ok((StatusCode::NOT_MODIFIED, caching).into_response());
    }
    let body = serde_json::to_vec(&GeneratorCatalog { version: &version, items: &items })
        .map_err(|e| AppError::Internal(e.into()))?;
    Ok((caching, [(CONTENT_TYPE, "application/json")], body).into_response())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn matches_etag_should_accept_weak_and_listed_tags() {
        for (sent, expected) in [
            ("\"abc\"", true),
            ("W/\"abc\"", true),
            ("\"x\", W/\"abc\"", true),
            ("*", true),
            ("\"abcd\"", false),
        ] {
            let mut headers = HeaderMap::new();
            headers.insert(IF_NONE_MATCH, axum::http::HeaderValue::from_static(sent));
            assert_eq!(matches_etag(&headers, "abc"), expected, "{sent}");
        }
        assert!(!matches_etag(&HeaderMap::new(), "abc"));
    }
}

use axum::extract::State;
use axum::http::header::{
    ACCEPT, AUTHORIZATION, CONTENT_TYPE, HeaderName, HeaderValue, REFERRER_POLICY,
    X_CONTENT_TYPE_OPTIONS, X_FRAME_OPTIONS,
};
use axum::http::{Method, StatusCode};
use axum::routing::{delete, get, patch, post, put};
use axum::{Json, Router, middleware};
use tower_http::compression::CompressionLayer;
use tower_http::cors::{AllowOrigin, CorsLayer};
use tower_http::limit::RequestBodyLimitLayer;
use tower_http::request_id::{MakeRequestUuid, PropagateRequestIdLayer, SetRequestIdLayer};
use tower_http::set_header::SetResponseHeaderLayer;
use tower_http::trace::TraceLayer;

use crate::modules::{
    analytics, auth, community, diary, exercises, foods, profile, push, recipes, sync, water,
    weights, workout_generator, workouts,
};
use crate::rate_limit::{RateLimiter, rate_limit_middleware};
use crate::state::AppState;

async fn health_live() -> (StatusCode, Json<serde_json::Value>) {
    (
        StatusCode::OK,
        Json(serde_json::json!({ "status": "ok", "service": "grandfit-api" })),
    )
}

async fn health_ready(State(state): State<AppState>) -> (StatusCode, Json<serde_json::Value>) {
    let db_ok = sqlx::query_scalar::<_, i32>("SELECT 1")
        .fetch_one(&state.pool)
        .await
        .is_ok();
    let search_status = if !state.indexer.enabled() {
        "disabled"
    } else if state.indexer.is_healthy().await {
        "ok"
    } else {
        "fallback_pg_trgm"
    };

    let status = if db_ok {
        StatusCode::OK
    } else {
        StatusCode::SERVICE_UNAVAILABLE
    };

    (
        status,
        Json(serde_json::json!({
            "status": if db_ok { "ready" } else { "degraded" },
            "dependencies": {
                "postgres": if db_ok { "ok" } else { "down" },
                "meilisearch": search_status
            }
        })),
    )
}

pub fn build_router(state: AppState) -> Router {
    let auth_limiter = RateLimiter::per_minute(30);
    let general_limiter = RateLimiter::per_minute(240);

    let auth_routes = Router::new()
        .route("/register", post(auth::register))
        .route("/login", post(auth::login))
        .route("/refresh", post(auth::refresh))
        .route("/logout", post(auth::logout))
        .route("/me", get(auth::me))
        .route("/verify-email", post(auth::verify_email))
        .route("/resend-verification", post(auth::resend_verification))
        .route("/otp/request", post(auth::request_login_otp))
        .route("/otp/verify", post(auth::verify_login_otp))
        .route("/password/forgot", post(auth::forgot_password))
        .route("/password/reset", post(auth::reset_password))
        .route("/password/change", post(auth::change_password))
        .route("/email/change/request", post(auth::request_email_change))
        .route("/email/change/confirm", post(auth::confirm_email_change))
        .route("/sessions", get(auth::list_sessions))
        .route("/sessions/{family_id}", delete(auth::revoke_session))
        .route("/sessions/revoke-others", post(auth::revoke_other_sessions))
        .layer(middleware::from_fn_with_state(
            auth_limiter,
            rate_limit_middleware,
        ));

    let api_v1 = Router::new()
        .nest("/auth", auth_routes)
        // Profile, Reminders, Milestones & Account (F23-F26, F35, v2 Bloco D)
        .route("/profile", get(profile::get_profile).patch(profile::update_profile))
        .route(
            "/reminders",
            get(profile::list_reminders).post(profile::create_reminder),
        )
        .route(
            "/reminders/{id}",
            patch(profile::update_reminder).delete(profile::delete_reminder),
        )
        .route("/push", get(push::get_push_config))
        .route(
            "/push/subscriptions",
            post(push::subscribe).delete(push::unsubscribe),
        )
        .route("/milestones", get(profile::get_milestones))
        .route("/account/export", get(auth::export_account))
        .route("/account", delete(auth::delete_account))
        // Foods & Barcode (F07-F12, F15-F17, v2 Bloco B)
        .route("/foods", post(foods::create_food))
        .route("/foods/search", get(foods::search_foods))
        .route("/foods/recent", get(foods::list_recent))
        .route("/foods/frequent", get(foods::list_frequent))
        .route("/foods/favorites", get(foods::list_favorites))
        .route("/foods/barcode/{ean}", get(foods::get_by_barcode))
        .route("/foods/{id}/favorite", post(foods::toggle_favorite))
        .route("/foods/{id}/report", post(foods::report_food))
        // Diary & Meal Slots (F01-F06, F30, F31, v2 Bloco A)
        .route("/diary", get(diary::get_diary_day))
        .route("/diary/month-days", get(diary::get_month_days))
        .route("/diary/entries", post(diary::create_entry))
        .route(
            "/diary/entries/{id}",
            patch(diary::update_entry).delete(diary::delete_entry),
        )
        .route("/diary/entries/{id}/restore", post(diary::restore_entry))
        .route("/diary/copy-meal", post(diary::copy_meal))
        .route("/diary/meal-slots", post(diary::create_meal_slot))
        // Water & Exercises (F20-F23)
        .route("/water", post(water::add_water))
        .route("/exercises/catalog", get(exercises::list_catalog))
        .route("/exercises", post(exercises::log_exercise))
        .route("/exercises/{id}", delete(exercises::delete_exercise))
        // Weights & Analytics (F27-F29, v2 Bloco C)
        .route("/weights", get(weights::list_weights))
        .route("/weights/{date}", put(weights::upsert_weight))
        .route("/analytics/summary", get(analytics::get_summary))
        // Recipes & Combos (F18, F19)
        .route("/recipes", get(recipes::list_recipes).post(recipes::create_recipe))
        .route("/recipes/{id}", delete(recipes::delete_recipe))
        .route("/recipes/{id}/log", post(recipes::log_recipe))
        // Community, Journal & Meal Photo Album (v2 Bloco E)
        .route("/community/feed", get(community::get_feed))
        .route("/community/journal", get(community::get_my_journal))
        .route("/community/album", get(community::get_album))
        .route("/community/posts", post(community::create_post))
        .route("/community/posts/{id}", delete(community::delete_post))
        .route("/community/posts/{id}/like", post(community::toggle_like))
        .route(
            "/community/posts/{id}/comments",
            get(community::list_comments).post(community::add_comment),
        )
        .route("/community/posts/{id}/report", post(community::report_post))
        .route("/community/people", get(community::search_people))
        .route("/community/users/{id}/follow", post(community::toggle_follow))
        .route("/community/users/{id}/block", post(community::block_user))
        // Fitness Workouts Module (W01-W32)
        .route(
            "/workouts/exercises",
            get(workouts::list_exercises).post(workouts::create_custom_exercise),
        )
        .route("/workouts/exercises/{id}", get(workouts::get_exercise_detail))
        .route(
            "/workouts/exercises/{id}/favorite",
            post(workouts::toggle_exercise_favorite),
        )
        .route(
            "/workouts/exercises/{id}/note",
            put(workouts::update_exercise_note),
        )
        .route(
            "/workouts/prefs",
            get(workouts::get_prefs).patch(workouts::update_prefs),
        )
        .route("/workouts/generator/catalog", get(workout_generator::get_catalog))
        .route("/workouts/templates", get(workouts::list_templates))
        .route(
            "/workouts/routines",
            get(workouts::list_routines).post(workouts::create_routine),
        )
        .route(
            "/workouts/routines/{id}",
            patch(workouts::update_routine).delete(workouts::delete_routine),
        )
        .route(
            "/workouts/routines/templates/{slug}",
            post(workouts::clone_template),
        )
        .route("/workouts/sessions", get(workouts::list_sessions))
        .route("/workouts/sessions/finish", post(workouts::finish_session))
        .route(
            "/workouts/sessions/{id}",
            get(workouts::get_session_detail).delete(workouts::delete_session),
        )
        .route(
            "/workouts/sessions/{id}/finish",
            post(workouts::finish_session_by_id),
        )
        .route("/workouts/analytics", get(workouts::get_analytics))
        // Offline Sync Batch (F33)
        .route("/sync/batch", post(sync::sync_batch))
        .layer(middleware::from_fn_with_state(
            general_limiter,
            rate_limit_middleware,
        ));

    let allowed_origins: Vec<HeaderValue> = state
        .config
        .cors_allowed_origins
        .iter()
        .filter_map(|origin| HeaderValue::from_str(origin).ok())
        .collect();

    let idempotency_header = HeaderName::from_static("idempotency-key");
    let request_id_header = HeaderName::from_static("x-request-id");

    let cors = CorsLayer::new()
        .allow_origin(AllowOrigin::list(allowed_origins))
        .allow_credentials(true)
        .allow_methods([
            Method::GET,
            Method::POST,
            Method::PATCH,
            Method::PUT,
            Method::DELETE,
            Method::OPTIONS,
        ])
        .allow_headers([
            AUTHORIZATION,
            CONTENT_TYPE,
            ACCEPT,
            idempotency_header,
            request_id_header.clone(),
        ])
        .expose_headers([request_id_header.clone()]);

    Router::new()
        .route("/health/live", get(health_live))
        .route("/health/ready", get(health_ready))
        .nest("/api/v1", api_v1)
        .with_state(state)
        .layer(SetResponseHeaderLayer::overriding(
            X_CONTENT_TYPE_OPTIONS,
            HeaderValue::from_static("nosniff"),
        ))
        .layer(SetResponseHeaderLayer::overriding(
            X_FRAME_OPTIONS,
            HeaderValue::from_static("DENY"),
        ))
        .layer(SetResponseHeaderLayer::overriding(
            REFERRER_POLICY,
            HeaderValue::from_static("strict-origin-when-cross-origin"),
        ))
        .layer(CompressionLayer::new())
        .layer(RequestBodyLimitLayer::new(2 * 1024 * 1024))
        .layer(cors)
        .layer(TraceLayer::new_for_http())
        .layer(PropagateRequestIdLayer::new(request_id_header.clone()))
        .layer(SetRequestIdLayer::new(request_id_header, MakeRequestUuid))
}

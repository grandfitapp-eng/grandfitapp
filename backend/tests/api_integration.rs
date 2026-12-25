#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic)]

use std::time::Duration;

use axum::body::Body;
use axum::http::header::{AUTHORIZATION, CONTENT_TYPE, COOKIE, SET_COOKIE};
use axum::http::{Method, Request, StatusCode};
use http_body_util::BodyExt;
use serde_json::{Value, json};
use sqlx::postgres::PgPoolOptions;
use tower::ServiceExt;
use uuid::Uuid;

use grandfit_api::app::build_router;
use grandfit_api::config::{Config, EmailConfig, EmailProviderKind, PushConfig, SmtpTlsMode};
use grandfit_api::modules::mailer::Mailer;
use grandfit_api::run_migrations_and_seed;
use grandfit_api::state::AppState;

async fn setup_app_with_mailer(
    provider: EmailProviderKind,
) -> (axum::Router, sqlx::PgPool, Mailer) {
    let _ = dotenvy::from_filename("../.env");
    let database_url = std::env::var("DATABASE_URL")
        .unwrap_or_else(|_| "postgres://grandfit:grandfit_dev_change_me@localhost:5432/grandfit".to_string());
    let meili_url = std::env::var("MEILI_URL").unwrap_or_else(|_| "http://localhost:7700".to_string());
    let meili_key = std::env::var("MEILI_MASTER_KEY")
        .unwrap_or_else(|_| "grandfit_meili_dev_master_key_32chars".to_string());

    let pool = PgPoolOptions::new()
        .max_connections(5)
        .acquire_timeout(Duration::from_secs(5))
        .connect(&database_url)
        .await
        .expect("connect test postgres");

    // Os testes rodam juntos no mesmo banco: só um por vez o prepara.
    static PREPARING: tokio::sync::Mutex<()> = tokio::sync::Mutex::const_new(());
    let preparing = PREPARING.lock().await;
    run_migrations_and_seed(&pool, !meili_url.is_empty())
        .await
        .expect("migrations and seed");
    drop(preparing);

    let config = Config {
        api_host: "127.0.0.1".to_string(),
        api_port: 0,
        database_url,
        meili_url,
        meili_master_key: meili_key,
        jwt_secret: "test_secret_key_for_grandfit_integration_suite_64chars_minimum".to_string(),
        jwt_access_ttl_seconds: 900,
        refresh_token_ttl_days: 30,
        cookie_secure: false,
        cors_allowed_origins: vec!["http://localhost:5173".to_string()],
        off_base_url: "http://127.0.0.1:9".to_string(), // closed port so tests never hit live internet
        off_user_agent: "GrandFit-Test/0.1".to_string(),
        off_timeout: Duration::from_millis(400),
        off_max_concurrency: 2,
        email: EmailConfig {
            provider,
            from: "GrandFit <ola@grandfit.app>".to_string(),
            reply_to: Some("suporte@grandfit.app".to_string()),
            app_public_url: "http://localhost:5173".to_string(),
            smtp_host: "127.0.0.1".to_string(),
            smtp_port: 1026,
            smtp_username: None,
            smtp_password: None,
            smtp_tls_mode: SmtpTlsMode::None,
            resend_api_key: None,
            resend_api_url: "https://api.resend.com".to_string(),
        },
        push: Some(PushConfig {
            // Chave de exemplo do RFC 8291, usada só em testes.
            vapid_private_key: "yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw".to_string(),
            vapid_subject: "https://grandfit.app".to_string(),
        }),
    };

    let state = AppState::new(pool.clone(), config).expect("app state");
    let mailer = state.mailer.clone();
    if state.indexer.enabled() {
        let _ = state.indexer.ensure_index_configured().await;
        let _ = state.indexer.drain_outbox_once(&pool).await;
    }

    (build_router(state), pool, mailer)
}

async fn setup_app() -> (axum::Router, sqlx::PgPool) {
    let (router, pool, _) = setup_app_with_mailer(EmailProviderKind::Log).await;
    (router, pool)
}

async fn json_req(
    app: &axum::Router,
    method: Method,
    uri: &str,
    token: Option<&str>,
    extra_headers: &[(&str, &str)],
    body: Option<Value>,
) -> (StatusCode, axum::http::HeaderMap, Value) {
    let mut builder = Request::builder().method(method).uri(uri);
    if let Some(tok) = token {
        builder = builder.header(AUTHORIZATION, format!("Bearer {tok}"));
    }
    for (k, v) in extra_headers {
        builder = builder.header(*k, *v);
    }
    let req = if let Some(b) = body {
        builder
            .header(CONTENT_TYPE, "application/json")
            .body(Body::from(b.to_string()))
            .unwrap()
    } else {
        builder.body(Body::empty()).unwrap()
    };

    let res = app.clone().oneshot(req).await.unwrap();
    let status = res.status();
    let headers = res.headers().clone();
    let bytes = res.into_body().collect().await.unwrap().to_bytes();
    let val = if bytes.is_empty() {
        Value::Null
    } else {
        serde_json::from_slice(&bytes).unwrap_or_else(|_| Value::String(String::from_utf8_lossy(&bytes).into_owned()))
    };
    (status, headers, val)
}

fn extract_refresh_cookie(headers: &axum::http::HeaderMap) -> Option<String> {
    headers
        .get_all(SET_COOKIE)
        .iter()
        .filter_map(|v| v.to_str().ok())
        .find(|s| s.starts_with("grandfit_refresh="))
        .and_then(|s| s.split(';').next())
        .map(ToOwned::to_owned)
}

#[tokio::test]
async fn full_grandfit_api_lifecycle() {
    let (app, pool) = setup_app().await;

    // 1. Health probes + security headers + x-request-id
    let (st, hdrs, live) = json_req(&app, Method::GET, "/health/live", None, &[], None).await;
    assert_eq!(st, StatusCode::OK);
    assert_eq!(live["status"], "ok");
    assert!(hdrs.contains_key("x-request-id"));
    assert_eq!(hdrs.get("x-content-type-options").unwrap(), "nosniff");
    assert_eq!(hdrs.get("x-frame-options").unwrap(), "DENY");

    let (st, _, ready) = json_req(&app, Method::GET, "/health/ready", None, &[], None).await;
    assert_eq!(st, StatusCode::OK);
    assert_eq!(ready["dependencies"]["postgres"], "ok");

    // 2. Register User A & test Refresh Rotation + Family Reuse Detection
    let email_a = format!("marina.{}@grandfit.test", Uuid::now_v7());
    let (st, reg_hdrs, reg_body) = json_req(
        &app,
        Method::POST,
        "/api/v1/auth/register",
        None,
        &[],
        Some(json!({
            "email": email_a,
            "password": "SenhaForte123!",
            "displayName": "Marina Teste"
        })),
    )
    .await;
    assert_eq!(st, StatusCode::CREATED, "register failed: {reg_body}");
    let access_a = reg_body["accessToken"].as_str().unwrap().to_string();
    let cookie_1 = extract_refresh_cookie(&reg_hdrs).expect("refresh cookie set");

    // Rotate refresh token once -> succeeds and issues cookie_2
    let (st, rot_hdrs, rot_body) = json_req(
        &app,
        Method::POST,
        "/api/v1/auth/refresh",
        None,
        &[(COOKIE.as_str(), &cookie_1)],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK, "refresh rotation failed: {rot_body}");
    let cookie_2 = extract_refresh_cookie(&rot_hdrs).expect("rotated cookie set");
    assert_ne!(cookie_1, cookie_2);

    // Lost response: cookie_1 again, before cookie_2 was ever used, gets a new session.
    let renew = async |cookie: &str| {
        let (st, hdrs, _) = json_req(
            &app, Method::POST, "/api/v1/auth/refresh", None, &[(COOKIE.as_str(), cookie)], None,
        )
        .await;
        (st, extract_refresh_cookie(&hdrs))
    };
    let (st, cookie_3) = renew(&cookie_1).await;
    assert_eq!(st, StatusCode::OK);
    let cookie_3 = cookie_3.expect("retry cookie set");

    // cookie_3 is used normally. From here a replayed cookie_1 is reuse: the whole family dies.
    let (st, cookie_4) = renew(&cookie_3).await;
    assert_eq!(st, StatusCode::OK);
    let cookie_4 = cookie_4.expect("rotated cookie set");
    assert_eq!(renew(&cookie_1).await.0, StatusCode::UNAUTHORIZED);
    assert_eq!(renew(&cookie_4).await.0, StatusCode::UNAUTHORIZED);

    let login = async || {
        let (st, hdrs, _) = json_req(
            &app, Method::POST, "/api/v1/auth/login", None, &[],
            Some(json!({ "email": email_a, "password": "SenhaForte123!" })),
        )
        .await;
        assert_eq!(st, StatusCode::OK);
        extract_refresh_cookie(&hdrs).expect("login cookie")
    };

    // The session replaced by a retry is dead, and using it also ends the family.
    let first = login().await;
    let replaced = renew(&first).await.1.expect("cookie");
    let current = renew(&first).await.1.expect("cookie");
    assert_eq!(renew(&replaced).await.0, StatusCode::UNAUTHORIZED);
    assert_eq!(renew(&current).await.0, StatusCode::UNAUTHORIZED);

    // After the window, a replay is always reuse.
    let first = login().await;
    let current = renew(&first).await.1.expect("cookie");
    sqlx::query(
        "UPDATE refresh_tokens SET rotated_at = rotated_at - interval '61 seconds' WHERE user_id = (SELECT id FROM users WHERE email = $1)",
    )
    .bind(&email_a)
    .execute(&pool)
    .await
    .unwrap();
    assert_eq!(renew(&first).await.0, StatusCode::UNAUTHORIZED);
    assert_eq!(renew(&current).await.0, StatusCode::UNAUTHORIZED);

    // Signing out is final, even inside the window.
    let first = login().await;
    let current = renew(&first).await.1.expect("cookie");
    json_req(&app, Method::POST, "/api/v1/auth/logout", None, &[(COOKIE.as_str(), &current)], None).await;
    assert_eq!(renew(&first).await.0, StatusCode::UNAUTHORIZED);

    // Fresh login works cleanly
    let (st, _, login_body) = json_req(
        &app,
        Method::POST,
        "/api/v1/auth/login",
        None,
        &[],
        Some(json!({
            "email": email_a,
            "password": "SenhaForte123!"
        })),
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    let token_a = login_body["accessToken"].as_str().unwrap().to_string();
    assert!(!token_a.is_empty() && !access_a.is_empty());

    // 3. Profile TMB/TDEE recalculation & manual override (F23-F26)
    let (st, _, prof) = json_req(&app, Method::GET, "/api/v1/profile", Some(&token_a), &[], None).await;
    assert_eq!(st, StatusCode::OK);
    assert_eq!(prof["displayName"], "Marina Teste");

    let (st, _, updated_prof) = json_req(
        &app,
        Method::PATCH,
        "/api/v1/profile",
        Some(&token_a),
        &[],
        Some(json!({
            "sex": "male",
            "birthDate": "1996-05-10",
            "heightCm": 178.0,
            "currentWeightKg": 78.4,
            "targetWeightKg": 74.0,
            "activityLevel": "moderate",
            "goalType": "lose",
            "recalculate": true,
            "onboardingCompleted": true,
            "themePreference": "dark"
        })),
    )
    .await;
    assert_eq!(st, StatusCode::OK, "profile update failed: {updated_prof}");
    assert_eq!(updated_prof["themePreference"], "dark");
    assert!(updated_prof["dailyKcalTarget"].as_i64().unwrap() >= 1500);
    assert!(updated_prof["waterMlTarget"].as_i64().unwrap() >= 2500);

    // 4. Foods Search (PT-BR accent-insensitive, barcode, custom private food + multi-tenant isolation)
    let (st, _, acai_res) = json_req(
        &app,
        Method::GET,
        "/api/v1/foods/search?q=acai",
        Some(&token_a),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    let acai_list = acai_res["data"].as_array().unwrap();
    assert!(!acai_list.is_empty(), "expected Açaí in search results");
    let first_food_id = acai_list[0]["id"].as_str().unwrap().to_string();

    // Barcode local hit (from TACO/BR seed)
    let (st, _, bar_res) = json_req(
        &app,
        Method::GET,
        "/api/v1/foods/barcode/7891000100103",
        Some(&token_a),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK, "barcode hit failed: {bar_res}");
    assert_eq!(bar_res["barcode"], "7891000100103");

    // Barcode miss -> 404 BARCODE_NOT_FOUND
    let (st, _, miss_res) = json_req(
        &app,
        Method::GET,
        "/api/v1/foods/barcode/7899999999999",
        Some(&token_a),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::NOT_FOUND);
    assert_eq!(miss_res["error"]["code"], "BARCODE_NOT_FOUND");

    // Create private custom food (F17) + verify User B cannot search it!
    let unique_priv = format!("Bolo Secreto {}", &Uuid::now_v7().to_string()[..8]);
    let (st, _, created_food) = json_req(
        &app,
        Method::POST,
        "/api/v1/foods",
        Some(&token_a),
        &[],
        Some(json!({
            "name": unique_priv,
            "brand": "Caseiro",
            "servingLabel": "1 fatia (80 g)",
            "servingGrams": 80.0,
            "kcalPerServing": 210.0,
            "proteinPerServing": 6.5,
            "carbsPerServing": 28.0,
            "fatPerServing": 8.0,
            "shareWithCommunity": false
        })),
    )
    .await;
    assert_eq!(st, StatusCode::CREATED, "create food failed: {created_food}");
    let private_food_id = created_food["id"].as_str().unwrap().to_string();

    // Register User B to test multi-tenant isolation
    let email_b = format!("outro.{}@grandfit.test", Uuid::now_v7());
    let (st, _, reg_b) = json_req(
        &app,
        Method::POST,
        "/api/v1/auth/register",
        None,
        &[],
        Some(json!({
            "email": email_b,
            "password": "OutraSenha123!",
            "displayName": "User B"
        })),
    )
    .await;
    assert_eq!(st, StatusCode::CREATED);
    let token_b = reg_b["accessToken"].as_str().unwrap().to_string();

    let (st, _, search_b) = json_req(
        &app,
        Method::GET,
        &format!("/api/v1/foods/search?q={}", unique_priv.replace(' ', "%20")),
        Some(&token_b),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert!(
        !search_b["data"]
            .as_array()
            .unwrap()
            .iter()
            .any(|f| f["id"].as_str() == Some(private_food_id.as_str())),
        "User B MUST NOT see User A private food!"
    );

    // Favorites & Report (F11, F12)
    let (st, _, fav_resp) = json_req(
        &app,
        Method::POST,
        &format!("/api/v1/foods/{first_food_id}/favorite"),
        Some(&token_a),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert_eq!(fav_resp["isFavorite"], true);

    let (st, _, favs) = json_req(&app, Method::GET, "/api/v1/foods/favorites", Some(&token_a), &[], None).await;
    assert_eq!(st, StatusCode::OK);
    assert!(!favs.as_array().unwrap().is_empty());

    let (st, _, _) = json_req(
        &app,
        Method::POST,
        &format!("/api/v1/foods/{first_food_id}/report"),
        Some(&token_a),
        &[],
        Some(json!({ "reason": "Valor de proteína ligeiramente diferente do rótulo." })),
    )
    .await;
    assert_eq!(st, StatusCode::CREATED);

    // 5. Diary GET + Idempotent POST (replay + 422 divergence) + PATCH + Soft DELETE + Restore + Copy Meal + Custom Slot
    let today = chrono::Utc::now().date_naive().to_string();
    let yesterday = (chrono::Utc::now().date_naive() - chrono::Duration::days(1)).to_string();
    let (st, _, diary_empty) = json_req(
        &app,
        Method::GET,
        &format!("/api/v1/diary?date={today}"),
        Some(&token_a),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    let meals = diary_empty["meals"].as_array().unwrap();
    assert_eq!(meals.len(), 4);
    let lunch_slot_id = meals[1]["id"].as_str().unwrap().to_string();

    // Create custom meal slot (F03)
    let (st, _, custom_slot) = json_req(
        &app,
        Method::POST,
        "/api/v1/diary/meal-slots",
        Some(&token_a),
        &[],
        Some(json!({ "name": "Pré-treino" })),
    )
    .await;
    assert_eq!(st, StatusCode::CREATED);
    assert_eq!(custom_slot["name"], "Pré-treino");

    // Idempotent diary entry creation
    let idem_key = format!("idem-{}", Uuid::now_v7());
    let entry_payload = json!({
        "logDate": today,
        "mealSlotId": lunch_slot_id,
        "foodId": first_food_id,
        "servingLabel": "1 tigela (200 g)",
        "quantity": 1.0,
        "gramsTotal": 200.0
    });

    let (st, _, entry_1) = json_req(
        &app,
        Method::POST,
        "/api/v1/diary/entries",
        Some(&token_a),
        &[("idempotency-key", &idem_key)],
        Some(entry_payload.clone()),
    )
    .await;
    assert_eq!(st, StatusCode::CREATED, "create diary entry failed: {entry_1}");
    let entry_id = entry_1["id"].as_str().unwrap().to_string();

    // Exact replay returns identical entry ID without duplicating!
    let (st, _, entry_replay) = json_req(
        &app,
        Method::POST,
        "/api/v1/diary/entries",
        Some(&token_a),
        &[("idempotency-key", &idem_key)],
        Some(entry_payload),
    )
    .await;
    assert_eq!(st, StatusCode::CREATED);
    assert_eq!(entry_replay["id"], entry_1["id"]);

    // Divergent payload with same Idempotency-Key -> 422 IDEMPOTENCY_KEY_REUSED
    let (st, _, err_reused) = json_req(
        &app,
        Method::POST,
        "/api/v1/diary/entries",
        Some(&token_a),
        &[("idempotency-key", &idem_key)],
        Some(json!({
            "logDate": today,
            "mealSlotId": lunch_slot_id,
            "foodId": first_food_id,
            "servingLabel": "2 tigelas (400 g)",
            "quantity": 2.0,
            "gramsTotal": 400.0
        })),
    )
    .await;
    assert_eq!(st, StatusCode::UNPROCESSABLE_ENTITY);
    assert_eq!(err_reused["error"]["code"], "IDEMPOTENCY_KEY_REUSED");

    // PATCH scales nutrition proportionally
    let orig_kcal = entry_1["kcal"].as_f64().unwrap();
    let (st, _, patched) = json_req(
        &app,
        Method::PATCH,
        &format!("/api/v1/diary/entries/{entry_id}"),
        Some(&token_a),
        &[],
        Some(json!({ "quantity": 1.5, "gramsTotal": 300.0 })),
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert!((patched["kcal"].as_f64().unwrap() - orig_kcal * 1.5).abs() < 1.0);

    // DELETE + Undo Restore (F06)
    let (st, _, _) = json_req(
        &app,
        Method::DELETE,
        &format!("/api/v1/diary/entries/{entry_id}"),
        Some(&token_a),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::NO_CONTENT);

    let (st, _, _) = json_req(
        &app,
        Method::POST,
        &format!("/api/v1/diary/entries/{entry_id}/restore"),
        Some(&token_a),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK);

    // Copy meal to yesterday (F06)
    let (st, _, copied) = json_req(
        &app,
        Method::POST,
        "/api/v1/diary/copy-meal",
        Some(&token_a),
        &[],
        Some(json!({
            "fromDate": today,
            "fromMealSlotId": lunch_slot_id,
            "toDate": yesterday,
            "toMealSlotId": lunch_slot_id
        })),
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert_eq!(copied["copiedCount"], 1);

    // 6. Water & Exercises (F20-F23)
    let water_key = format!("water-{}", Uuid::now_v7());
    let (st, _, w1) = json_req(
        &app,
        Method::POST,
        "/api/v1/water",
        Some(&token_a),
        &[("idempotency-key", &water_key)],
        Some(json!({ "logDate": today, "amountMl": 250 })),
    )
    .await;
    assert_eq!(st, StatusCode::CREATED);
    assert_eq!(w1["totalMl"], 250);

    let (st, _, ex_cat) = json_req(&app, Method::GET, "/api/v1/exercises/catalog", Some(&token_a), &[], None).await;
    assert_eq!(st, StatusCode::OK);
    assert!(ex_cat.as_array().unwrap().len() >= 20);

    let (st, _, ex_log) = json_req(
        &app,
        Method::POST,
        "/api/v1/exercises",
        Some(&token_a),
        &[],
        Some(json!({
            "logDate": today,
            "activityName": "Corrida moderada",
            "metValue": 8.0,
            "durationMin": 30
        })),
    )
    .await;
    assert_eq!(st, StatusCode::CREATED);
    assert!(ex_log["kcalBurned"].as_i64().unwrap() > 200);

    // 7. Weights (with F28 body measurements) & Analytics Summary (F27, F29)
    let (st, _, wt) = json_req(
        &app,
        Method::PUT,
        &format!("/api/v1/weights/{today}"),
        Some(&token_a),
        &[],
        Some(json!({
            "weightKg": 78.1,
            "waistCm": 84.5,
            "bodyFatPct": 16.8
        })),
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert_eq!(wt["waistCm"], 84.5);

    let (st, _, summary) = json_req(
        &app,
        Method::GET,
        "/api/v1/analytics/summary?range=30d",
        Some(&token_a),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK, "analytics summary failed: {summary}");
    assert_eq!(summary["range"], "30d");
    assert_eq!(summary["calorieSeries"].as_array().unwrap().len(), 7);
    assert!(summary["streakDays"].as_i64().unwrap() >= 2);

    // 8. Recipes & Combos (F18, F19)
    let (st, _, combo) = json_req(
        &app,
        Method::POST,
        "/api/v1/recipes",
        Some(&token_a),
        &[],
        Some(json!({
            "kind": "combo",
            "name": "Pós-treino Rápido",
            "servingsYield": 1.0,
            "items": [
                { "foodId": first_food_id, "gramsTotal": 150.0 },
                { "foodId": private_food_id, "gramsTotal": 80.0 }
            ]
        })),
    )
    .await;
    assert_eq!(st, StatusCode::CREATED, "create combo failed: {combo}");
    let combo_id = combo["id"].as_str().unwrap().to_string();

    let (st, _, logged_combo) = json_req(
        &app,
        Method::POST,
        &format!("/api/v1/recipes/{combo_id}/log"),
        Some(&token_a),
        &[],
        Some(json!({
            "logDate": today,
            "mealSlotId": lunch_slot_id,
            "servings": 1.0
        })),
    )
    .await;
    assert_eq!(st, StatusCode::CREATED);
    assert_eq!(logged_combo.as_array().unwrap().len(), 2);

    // 9. Offline Sync Batch & Idempotent Replay (F33)
    let sync_k1 = format!("sync-w-{}", Uuid::now_v7());
    let sync_k2 = format!("sync-e-{}", Uuid::now_v7());
    let batch_body = json!({
        "mutations": [
            {
                "idempotencyKey": sync_k1,
                "op": "water.add",
                "payload": { "logDate": today, "amountMl": 300 }
            },
            {
                "idempotencyKey": sync_k2,
                "op": "diary_entry.create",
                "payload": {
                    "logDate": today,
                    "mealSlotId": lunch_slot_id,
                    "foodId": first_food_id,
                    "servingLabel": "100 g",
                    "quantity": 1.0,
                    "gramsTotal": 100.0
                }
            }
        ]
    });

    let (st, _, sync_1) = json_req(
        &app,
        Method::POST,
        "/api/v1/sync/batch",
        Some(&token_a),
        &[],
        Some(batch_body.clone()),
    )
    .await;
    assert_eq!(st, StatusCode::OK, "sync batch failed: {sync_1}");
    assert_eq!(sync_1["results"][0]["status"], "ok");
    assert_eq!(sync_1["results"][1]["status"], "ok");

    // Replaying exact batch must report "replayed" with zero duplicates
    let (st, _, sync_2) = json_req(
        &app,
        Method::POST,
        "/api/v1/sync/batch",
        Some(&token_a),
        &[],
        Some(batch_body),
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert_eq!(sync_2["results"][0]["status"], "replayed");
    assert_eq!(sync_2["results"][1]["status"], "replayed");

    // 9.5. v2 Endpoints (Blocos A-E): month-days, frequent, analytics pro, weekend target, reminders, milestones, community & album
    let (st, _, month_days) = json_req(
        &app,
        Method::GET,
        "/api/v1/diary/month-days?year=2026&month=12",
        Some(&token_a),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert!(month_days["loggedDates"].is_array());

    let (st, _, freq) = json_req(
        &app,
        Method::GET,
        "/api/v1/foods/frequent",
        Some(&token_a),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert!(freq.is_array());

    let (st, _, ana_pro) = json_req(
        &app,
        Method::GET,
        "/api/v1/analytics/summary?range=30d",
        Some(&token_a),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert!(ana_pro["mealBreakdown"].is_array());
    assert!(ana_pro["topFoods"].is_array());
    assert_eq!(ana_pro["nutrients"].as_array().unwrap().len(), 5);

    let (st, _, prof_v2) = json_req(
        &app,
        Method::PATCH,
        "/api/v1/profile",
        Some(&token_a),
        &[],
        Some(json!({
            "weekendKcalTarget": 2150,
            "socialPrivacy": "public",
            "bio": "Constância todo dia"
        })),
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert_eq!(prof_v2["weekendKcalTarget"], 2150);
    assert_eq!(prof_v2["socialPrivacy"], "public");

    let (st, _, rem) = json_req(
        &app,
        Method::POST,
        "/api/v1/reminders",
        Some(&token_a),
        &[],
        Some(json!({ "mealName": "Almoço", "timeHhmm": "12:30", "daysMask": "weekdays" })),
    )
    .await;
    assert_eq!(st, StatusCode::CREATED);
    let rem_id = rem["id"].as_str().unwrap().to_string();

    let (st, _, rem_upd) = json_req(
        &app,
        Method::PATCH,
        &format!("/api/v1/reminders/{rem_id}"),
        Some(&token_a),
        &[],
        Some(json!({ "enabled": false })),
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert_eq!(rem_upd["enabled"], false);

    let (st, _, milestones) = json_req(
        &app,
        Method::GET,
        "/api/v1/milestones",
        Some(&token_a),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert!(milestones.as_array().unwrap().len() >= 8);

    // Reject unsafe SVG photo payload in community post
    let (st, _, _) = json_req(
        &app,
        Method::POST,
        "/api/v1/community/posts",
        Some(&token_a),
        &[],
        Some(json!({
            "caption": "Teste XSS",
            "photoData": "data:image/svg+xml;base64,PHN2Zz48L3N2Zz4="
        })),
    )
    .await;
    assert_eq!(st, StatusCode::UNPROCESSABLE_ENTITY);

    // O limite conta letras, não bytes: 500 letras com acento cabem.
    for (letters, expected) in [(500, StatusCode::CREATED), (501, StatusCode::UNPROCESSABLE_ENTITY)] {
        let (st, _, body) = json_req(
            &app,
            Method::POST,
            "/api/v1/community/posts",
            Some(&token_b),
            &[],
            Some(json!({ "kind": "note", "caption": "ã".repeat(letters), "visibility": "private" })),
        )
        .await;
        assert_eq!(st, expected, "caption with {letters} letters: {body}");
    }

    // Create valid meal post with tiny JPEG data URI
    let (st, _, post) = json_req(
        &app,
        Method::POST,
        "/api/v1/community/posts",
        Some(&token_a),
        &[],
        Some(json!({
            "kind": "meal",
            "caption": "Almoço equilibrado pós-treino",
            "mealLabel": "Almoço",
            "kcal": 540,
            "proteinG": 44.0,
            "photoData": "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAEBAQEBAQEBAQEBAQEBAQ==",
            "visibility": "public"
        })),
    )
    .await;
    assert_eq!(st, StatusCode::CREATED, "create_post failed: {post}");
    let post_id = post["id"].as_str().unwrap().to_string();

    let (st, _, like_resp) = json_req(
        &app,
        Method::POST,
        &format!("/api/v1/community/posts/{post_id}/like"),
        Some(&token_b),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert_eq!(like_resp["liked"], true);
    assert_eq!(like_resp["likesCount"], 1);

    let (st, _, comment) = json_req(
        &app,
        Method::POST,
        &format!("/api/v1/community/posts/{post_id}/comments"),
        Some(&token_b),
        &[],
        Some(json!({ "body": "Prato excelente!" })),
    )
    .await;
    assert_eq!(st, StatusCode::CREATED);
    assert_eq!(comment["body"], "Prato excelente!");

    let (st, _, album) = json_req(
        &app,
        Method::GET,
        "/api/v1/community/album",
        Some(&token_a),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert_eq!(album.as_array().unwrap().len(), 1);

    let (st, _, journal) = json_req(
        &app,
        Method::GET,
        "/api/v1/community/journal",
        Some(&token_a),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert_eq!(journal["postsCount"], 1);

    let (st, _, _) = json_req(
        &app,
        Method::DELETE,
        &format!("/api/v1/community/posts/{post_id}"),
        Some(&token_a),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::NO_CONTENT);

    let (st, _, _) = json_req(
        &app,
        Method::DELETE,
        &format!("/api/v1/reminders/{rem_id}"),
        Some(&token_a),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::NO_CONTENT);

    // 10. LGPD Export (JSON + CSV) & Account Deletion (F35)
    let (st, _, export_json) = json_req(
        &app,
        Method::GET,
        "/api/v1/account/export?format=json",
        Some(&token_a),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert!(!export_json["diaryEntries"].as_array().unwrap().is_empty());

    let (st, csv_hdrs, export_csv) = json_req(
        &app,
        Method::GET,
        "/api/v1/account/export?format=csv",
        Some(&token_a),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert!(
        csv_hdrs
            .get(CONTENT_TYPE)
            .unwrap()
            .to_str()
            .unwrap()
            .contains("text/csv")
    );
    assert!(export_csv.as_str().unwrap().starts_with("data,alimento,porcao"));

    // Delete both test accounts cleanly (LGPD)
    let (st, _, _) = json_req(&app, Method::DELETE, "/api/v1/account", Some(&token_a), &[], None).await;
    assert_eq!(st, StatusCode::NO_CONTENT);
    // Outra tela aberta com a conta já excluída: volta para a entrada, sem erro interno.
    for path in ["/api/v1/diary", "/api/v1/weights", "/api/v1/analytics/summary"] {
        let (st, _, _) = json_req(&app, Method::GET, path, Some(&token_a), &[], None).await;
        assert_eq!(st, StatusCode::UNAUTHORIZED, "{path}");
    }
    let (st, _, _) = json_req(&app, Method::DELETE, "/api/v1/account", Some(&token_b), &[], None).await;
    assert_eq!(st, StatusCode::NO_CONTENT);

    // Deleted user cannot fetch profile anymore
    let (st, _, _) = json_req(&app, Method::GET, "/api/v1/profile", Some(&token_a), &[], None).await;
    assert_eq!(st, StatusCode::NOT_FOUND);

    // Clean up test private food if any remained (ON DELETE SET NULL on created_by)
    let _ = sqlx::query("DELETE FROM foods WHERE name = $1")
        .bind(&unique_priv)
        .execute(&pool)
        .await;
}

fn extract_six_digit_code(text_body: &str) -> String {
    for line in text_body.lines() {
        if let Some(rest) = line.strip_prefix("Seu código:") {
            let digits: String = rest.chars().filter(char::is_ascii_digit).collect();
            if digits.len() == 6 {
                return digits;
            }
        }
    }
    panic!("6-digit OTP code not found in email body: {text_body}");
}

async fn fetch_latest_outbox_body(pool: &sqlx::PgPool, recipient: &str, email_type: &str) -> String {
    let (body,): (String,) = sqlx::query_as(
        r#"
        SELECT text_body
        FROM email_outbox
        WHERE LOWER(recipient_email) = LOWER($1)
          AND email_type = $2
        ORDER BY created_at DESC
        LIMIT 1
        "#,
    )
    .bind(recipient)
    .bind(email_type)
    .fetch_one(pool)
    .await
    .expect("outbox row exists");
    body
}

#[tokio::test]
async fn email_auth_full_lifecycle() {
    // Use real Mailpit SMTP on localhost:1026 if listening, else Log driver
    let provider = if tokio::net::TcpStream::connect("127.0.0.1:1026").await.is_ok() {
        EmailProviderKind::Smtp
    } else {
        EmailProviderKind::Log
    };
    let (app, pool, mailer) = setup_app_with_mailer(provider).await;

    let email = format!("auth-e2e-{}@grandfit.test", Uuid::now_v7());
    let new_email = format!("auth-new-{}@grandfit.test", Uuid::now_v7());

    // 1. Register -> queues verify_email OTP in email_outbox
    let (st, reg_hdrs, reg_body) = json_req(
        &app,
        Method::POST,
        "/api/v1/auth/register",
        None,
        &[("user-agent", "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0) Safari/604.1")],
        Some(json!({
            "email": email,
            "password": "SenhaInicial123!",
            "displayName": "Marina Auth"
        })),
    )
    .await;
    assert_eq!(st, StatusCode::CREATED);
    assert_eq!(reg_body["user"]["emailVerified"], false);
    assert_eq!(reg_body["verificationEmailSent"], true);
    let token_1 = reg_body["accessToken"].as_str().unwrap().to_string();
    let cookie_1 = extract_refresh_cookie(&reg_hdrs).expect("cookie_1");

    // Drain outbox -> real SMTP to Mailpit (or Log)
    let drained = mailer.drain_outbox_once(&pool).await.expect("drain outbox");
    assert!(drained >= 1);
    let verify_body = fetch_latest_outbox_body(&pool, &email, "verify_email").await;
    let verify_code = extract_six_digit_code(&verify_body);

    // 2. Wrong OTP fails, correct OTP succeeds, replay fails (single-use)
    let wrong_code = if verify_code == "000000" { "111111" } else { "000000" };
    let (st, _, _) = json_req(
        &app,
        Method::POST,
        "/api/v1/auth/verify-email",
        Some(&token_1),
        &[],
        Some(json!({ "code": wrong_code })),
    )
    .await;
    assert_eq!(st, StatusCode::BAD_REQUEST);

    let (st, _, v_res) = json_req(
        &app,
        Method::POST,
        "/api/v1/auth/verify-email",
        Some(&token_1),
        &[],
        Some(json!({ "code": verify_code })),
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert_eq!(v_res["verified"], true);
    assert_eq!(v_res["user"]["emailVerified"], true);

    // Replay same code must fail
    let (st, _, _) = json_req(
        &app,
        Method::POST,
        "/api/v1/auth/verify-email",
        Some(&token_1),
        &[],
        Some(json!({ "code": verify_code })),
    )
    .await;
    assert_eq!(st, StatusCode::BAD_REQUEST);

    // 3. Anti-enumeration on unknown email OTP login
    let (st, _, anon_otp) = json_req(
        &app,
        Method::POST,
        "/api/v1/auth/otp/request",
        None,
        &[],
        Some(json!({ "email": "nao-existe-jamais@grandfit.test" })),
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert_eq!(anon_otp["sent"], true);

    // 4. Passwordless OTP Login for existing user (creates 2nd session device!)
    let (st, _, _) = json_req(
        &app,
        Method::POST,
        "/api/v1/auth/otp/request",
        None,
        &[],
        Some(json!({ "email": email })),
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    let _ = mailer.drain_outbox_once(&pool).await.unwrap();
    let otp_body = fetch_latest_outbox_body(&pool, &email, "login_otp").await;
    let otp_code = extract_six_digit_code(&otp_body);

    let (st, otp_hdrs, otp_login) = json_req(
        &app,
        Method::POST,
        "/api/v1/auth/otp/verify",
        None,
        &[("user-agent", "Mozilla/5.0 (Linux; Android 15) Chrome/131.0")],
        Some(json!({ "email": email, "code": otp_code })),
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    let token_2 = otp_login["accessToken"].as_str().unwrap().to_string();
    let cookie_2 = extract_refresh_cookie(&otp_hdrs).expect("cookie_2");

    // 5. Active sessions listing & revoke-others
    let (st, _, sess_res) = json_req(
        &app,
        Method::GET,
        "/api/v1/auth/sessions",
        Some(&token_2),
        &[("cookie", cookie_2.as_str())],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    let sessions = sess_res["sessions"].as_array().unwrap();
    assert_eq!(sessions.len(), 2);
    assert_eq!(sessions[0]["isCurrent"], true);

    let (st, _, rev_res) = json_req(
        &app,
        Method::POST,
        "/api/v1/auth/sessions/revoke-others",
        Some(&token_2),
        &[("cookie", cookie_2.as_str())],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert_eq!(rev_res["revokedCount"], 1);

    // Old device refresh cookie_1 is now revoked!
    let (st, _, _) = json_req(
        &app,
        Method::POST,
        "/api/v1/auth/refresh",
        None,
        &[("cookie", cookie_1.as_str())],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::UNAUTHORIZED);

    // 6. Password reset via email OTP revokes all active sessions & queues alert
    let (st, _, _) = json_req(
        &app,
        Method::POST,
        "/api/v1/auth/password/forgot",
        None,
        &[],
        Some(json!({ "email": email })),
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    let _ = mailer.drain_outbox_once(&pool).await.unwrap();
    let reset_body = fetch_latest_outbox_body(&pool, &email, "password_reset").await;
    let reset_code = extract_six_digit_code(&reset_body);

    let (st, reset_hdrs, reset_res) = json_req(
        &app,
        Method::POST,
        "/api/v1/auth/password/reset",
        None,
        &[],
        Some(json!({
            "email": email,
            "code": reset_code,
            "newPassword": "NovaSenhaForte456!"
        })),
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    let token_3 = reset_res["accessToken"].as_str().unwrap().to_string();
    let cookie_3 = extract_refresh_cookie(&reset_hdrs).expect("cookie_3");

    // Prior session cookie_2 must have been revoked by password reset
    let (st, _, _) = json_req(
        &app,
        Method::POST,
        "/api/v1/auth/refresh",
        None,
        &[("cookie", cookie_2.as_str())],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::UNAUTHORIZED);

    // Security alert email was queued and drains cleanly
    let _ = mailer.drain_outbox_once(&pool).await.unwrap();
    let alert_body = fetch_latest_outbox_body(&pool, &email, "password_changed").await;
    assert!(alert_body.contains("senha da sua conta GrandFit foi atualizada"));

    // 7. Authenticated password change
    let (st, _, _) = json_req(
        &app,
        Method::POST,
        "/api/v1/auth/password/change",
        Some(&token_3),
        &[("cookie", cookie_3.as_str())],
        Some(json!({
            "currentPassword": "NovaSenhaForte456!",
            "newPassword": "TerceiraSenha789!"
        })),
    )
    .await;
    assert_eq!(st, StatusCode::OK);

    // 8. Authenticated email change request + confirmation
    let (st, _, _) = json_req(
        &app,
        Method::POST,
        "/api/v1/auth/email/change/request",
        Some(&token_3),
        &[],
        Some(json!({
            "newEmail": new_email,
            "currentPassword": "TerceiraSenha789!"
        })),
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    let _ = mailer.drain_outbox_once(&pool).await.unwrap();
    let ch_body = fetch_latest_outbox_body(&pool, &new_email, "email_change").await;
    let ch_code = extract_six_digit_code(&ch_body);

    let (st, _, ch_res) = json_req(
        &app,
        Method::POST,
        "/api/v1/auth/email/change/confirm",
        Some(&token_3),
        &[("cookie", cookie_3.as_str())],
        Some(json!({ "code": ch_code })),
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert_eq!(ch_res["user"]["email"], new_email);
    assert_eq!(ch_res["user"]["emailVerified"], true);
    let token_4 = ch_res["accessToken"].as_str().unwrap().to_string();

    // 9. Progressive lockout after 5 bad password attempts
    for _ in 0..5 {
        let (st, _, _) = json_req(
            &app,
            Method::POST,
            "/api/v1/auth/login",
            None,
            &[("x-forwarded-for", "203.0.113.42")],
            Some(json!({
                "email": new_email,
                "password": "SenhaErradaQualquer!"
            })),
        )
        .await;
        assert_eq!(st, StatusCode::UNAUTHORIZED);
    }
    let (st, _, _) = json_req(
        &app,
        Method::POST,
        "/api/v1/auth/login",
        None,
        &[("x-forwarded-for", "203.0.113.42")],
        Some(json!({
            "email": new_email,
            "password": "TerceiraSenha789!"
        })),
    )
    .await;
    assert_eq!(st, StatusCode::TOO_MANY_REQUESTS);

    // Clean up test user + outbox rows + login attempts
    let (st, _, _) = json_req(&app, Method::DELETE, "/api/v1/account", Some(&token_4), &[], None).await;
    assert_eq!(st, StatusCode::NO_CONTENT);
    let _ = sqlx::query("DELETE FROM auth_login_attempts WHERE email_lower IN ($1, $2)")
        .bind(&email)
        .bind(&new_email)
        .execute(&pool)
        .await;
    let _ = sqlx::query("DELETE FROM email_outbox WHERE LOWER(recipient_email) IN ($1, $2)")
        .bind(&email)
        .bind(&new_email)
        .execute(&pool)
        .await;
}

#[tokio::test]
async fn workout_full_lifecycle() {
    let (app, pool) = setup_app().await;
    let email = format!("workout-e2e-{}@grandfit.test", Uuid::now_v7());
    let today = chrono::Utc::now().date_naive().to_string();

    // 1. Register user
    let (st, _, reg) = json_req(
        &app,
        Method::POST,
        "/api/v1/auth/register",
        None,
        &[],
        Some(json!({
            "email": email,
            "password": "SenhaTreino123!",
            "displayName": "Atleta GrandFit"
        })),
    )
    .await;
    assert_eq!(st, StatusCode::CREATED);
    let token = reg["accessToken"].as_str().unwrap().to_string();

    // 2. Search PT-BR seeded catalog (800+ exercises) + filters
    let (st, _, cat_all) = json_req(
        &app,
        Method::GET,
        "/api/v1/workouts/exercises?page=1&pageSize=20",
        Some(&token),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK, "list exercises failed: {cat_all}");
    assert!(cat_all["total"].as_i64().unwrap() >= 800);

    let (st, _, cat_supino) = json_req(
        &app,
        Method::GET,
        "/api/v1/workouts/exercises?q=supino&muscle=chest",
        Some(&token),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    let supino_items = cat_supino["items"].as_array().unwrap();
    assert!(!supino_items.is_empty());
    let supino_id = supino_items[0]["id"].as_str().unwrap().to_string();
    assert!(supino_items[0]["mediaUrl"].as_str().unwrap_or("").contains("/media/exercises/"));

    // Filter bodyweight home exercises
    let (st, _, cat_home) = json_req(
        &app,
        Method::GET,
        "/api/v1/workouts/exercises?equipment=bodyweight&pageSize=10",
        Some(&token),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert!(cat_home["total"].as_i64().unwrap() >= 100);

    // 3. Exercise detail + substitutes + favorite + pinned note
    let (st, _, detail) = json_req(
        &app,
        Method::GET,
        &format!("/api/v1/workouts/exercises/{supino_id}"),
        Some(&token),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert!(!detail["exercise"]["instructionsPt"].as_array().unwrap().is_empty());
    assert!(!detail["substitutes"].as_array().unwrap().is_empty());

    let (st, _, fav_res) = json_req(
        &app,
        Method::POST,
        &format!("/api/v1/workouts/exercises/{supino_id}/favorite"),
        Some(&token),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert_eq!(fav_res["isFavorite"], true);

    let (st, _, note_res) = json_req(
        &app,
        Method::PUT,
        &format!("/api/v1/workouts/exercises/{supino_id}/note"),
        Some(&token),
        &[],
        Some(json!({ "pinnedNote": "Banco no furo 3, pegada média" })),
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert_eq!(note_res["pinnedNote"], "Banco no furo 3, pegada média");

    // 4. Create custom exercise + update prefs
    let (st, _, custom_ex) = json_req(
        &app,
        Method::POST,
        "/api/v1/workouts/exercises",
        Some(&token),
        &[],
        Some(json!({
            "namePt": "Supino guilhotina pausado",
            "muscleGroup": "chest",
            "equipment": "barbell",
            "instructionsPt": ["Desça com pausa de 2 segundos no peito."]
        })),
    )
    .await;
    assert_eq!(st, StatusCode::CREATED);
    assert_eq!(custom_ex["isCustom"], true);

    let (st, _, prefs) = json_req(
        &app,
        Method::PATCH,
        "/api/v1/workouts/prefs",
        Some(&token),
        &[],
        Some(json!({
            "defaultRestSec": 75,
            "showRpe": true,
            "availableEquipment": ["dumbbell", "bodyweight", "barbell"]
        })),
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert_eq!(prefs["defaultRestSec"], 75);
    assert_eq!(prefs["showRpe"], true);

    // 5. List & clone curated BR template (gym-abc)
    let (st, _, templates) = json_req(
        &app,
        Method::GET,
        "/api/v1/workouts/templates",
        Some(&token),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert_eq!(templates.as_array().unwrap().len(), 6);

    let (st, _, cloned) = json_req(
        &app,
        Method::POST,
        "/api/v1/workouts/routines/templates/gym-abc",
        Some(&token),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::CREATED, "clone template failed: {cloned}");
    assert_eq!(cloned.as_array().unwrap().len(), 3);
    let routine_a_id = cloned[0]["id"].as_str().unwrap().to_string();

    // 6. Finish Session 1 -> checks volume (excluding warmup!), Diary exercise_logs bridge & last_session_sets
    let started_1 = chrono::Utc::now() - chrono::Duration::minutes(48);
    let (st, _, fin_1) = json_req(
        &app,
        Method::POST,
        "/api/v1/workouts/sessions/finish",
        Some(&token),
        &[],
        Some(json!({
            "routineId": routine_a_id,
            "title": "Treino A · Peito & Tríceps",
            "logDate": today,
            "startedAt": started_1.to_rfc3339(),
            "durationSec": 2880,
            "syncToDiary": true,
            "exercises": [
                {
                    "exerciseId": supino_id,
                    "restSeconds": 90,
                    "sets": [
                        { "setNumber": 1, "setType": "warmup", "weightKg": 40.0, "reps": 12, "completed": true },
                        { "setNumber": 2, "setType": "working", "weightKg": 70.0, "reps": 10, "completed": true },
                        { "setNumber": 3, "setType": "working", "weightKg": 70.0, "reps": 10, "completed": true }
                    ]
                }
            ]
        })),
    )
    .await;
    assert_eq!(st, StatusCode::CREATED, "finish session 1 failed: {fin_1}");
    // Volume = 70*10 + 70*10 = 1400 (warmup 40*12 ignored!)
    assert_eq!(fin_1["session"]["totalVolumeKg"], 1400.0);
    assert_eq!(fin_1["session"]["totalSets"], 2);
    assert!(fin_1["diaryExerciseLogId"].as_str().is_some());
    assert!(fin_1["kcalBurned"].as_i64().unwrap() > 50);

    // Verify Diary automatically received the synced workout in exercises[]
    let (st, _, diary_today) = json_req(
        &app,
        Method::GET,
        &format!("/api/v1/diary?date={today}"),
        Some(&token),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    let diary_exercises = diary_today["exercises"].as_array().unwrap();
    assert_eq!(diary_exercises.len(), 1);
    assert!(diary_exercises[0]["activityName"].as_str().unwrap().contains("Treino A"));

    // 7. Finish Session 2 with heavier weight -> MUST detect PR automatically!
    let (st, _, fin_2) = json_req(
        &app,
        Method::POST,
        "/api/v1/workouts/sessions/finish",
        Some(&token),
        &[],
        Some(json!({
            "routineId": routine_a_id,
            "title": "Treino A · Progressão",
            "logDate": today,
            "startedAt": started_1.to_rfc3339(),
            "durationSec": 2700,
            "syncToDiary": false,
            "exercises": [
                {
                    "exerciseId": supino_id,
                    "restSeconds": 90,
                    "sets": [
                        { "setNumber": 1, "setType": "working", "weightKg": 80.0, "reps": 10, "rpe": 8.5, "completed": true }
                    ]
                }
            ]
        })),
    )
    .await;
    assert_eq!(st, StatusCode::CREATED, "finish session 2 failed: {fin_2}");
    assert!(!fin_2["prs"].as_array().unwrap().is_empty());
    assert_eq!(fin_2["session"]["prCount"], 1);

    // 8. Strength Analytics (`Progresso > Força`)
    let (st, _, strength) = json_req(
        &app,
        Method::GET,
        &format!("/api/v1/workouts/analytics?range=30d&exerciseId={supino_id}"),
        Some(&token),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK, "workout analytics failed: {strength}");
    assert_eq!(strength["totalSessions"], 2);
    assert_eq!(strength["totalWorkingSets"], 3);
    assert_eq!(strength["totalPrs"], 1);
    assert!(!strength["muscleVolume"].as_array().unwrap().is_empty());
    assert!(!strength["progression"].as_array().unwrap().is_empty());
    assert!(!strength["recentPrs"].as_array().unwrap().is_empty());

    // 9. LGPD export includes routines, sessions and PRs (W32)
    let (st, _, exported) = json_req(
        &app,
        Method::GET,
        "/api/v1/account/export?format=json",
        Some(&token),
        &[],
        None,
    )
    .await;
    assert_eq!(st, StatusCode::OK);
    assert_eq!(exported["workoutRoutines"].as_array().unwrap().len(), 3);
    assert_eq!(exported["workoutSessions"].as_array().unwrap().len(), 2);
    assert!(!exported["workoutPrs"].as_array().unwrap().is_empty());

    // 10. Clean up test account (cascade deletes routines, sessions, sets, stats)
    let (st, _, _) = json_req(&app, Method::DELETE, "/api/v1/account", Some(&token), &[], None).await;
    assert_eq!(st, StatusCode::NO_CONTENT);
    let _ = sqlx::query("DELETE FROM email_outbox WHERE LOWER(recipient_email) = LOWER($1)")
        .bind(&email)
        .execute(&pool)
        .await;
}

#[tokio::test]
async fn reminder_push_full_lifecycle() {
    use std::sync::Arc;
    use std::sync::atomic::{AtomicU16, AtomicUsize, Ordering};

    let (app, pool) = setup_app().await;
    let register = |name: &'static str| {
        let app = app.clone();
        async move {
            let (st, _, body) = json_req(
                &app,
                Method::POST,
                "/api/v1/auth/register",
                None,
                &[],
                Some(json!({
                    "email": format!("push-{name}-{}@grandfit.test", Uuid::now_v7()),
                    "password": "SenhaLembrete123!",
                    "displayName": "Pessoa Lembrete"
                })),
            )
            .await;
            assert_eq!(st, StatusCode::CREATED);
            body["accessToken"].as_str().unwrap().to_string()
        }
    };
    let token = register("a").await;
    let other_token = register("b").await;

    // A chave pública só é entregue a quem entrou na conta.
    let (st, _, _) = json_req(&app, Method::GET, "/api/v1/push", None, &[], None).await;
    assert_eq!(st, StatusCode::UNAUTHORIZED);
    let (st, _, cfg) = json_req(&app, Method::GET, "/api/v1/push", Some(&token), &[], None).await;
    assert_eq!(st, StatusCode::OK);
    assert_eq!(cfg["publicKey"].as_str().unwrap().len(), 87);

    // Endereço interno é recusado: o servidor nunca chama um destino arbitrário.
    let p256dh = "BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4";
    let auth_key = "BTBZMqHH6r4Tts7J_aSIgg";
    let (st, _, _) = json_req(
        &app,
        Method::POST,
        "/api/v1/push/subscriptions",
        Some(&token),
        &[],
        Some(json!({
            "endpoint": "http://127.0.0.1:5432/x",
            "keys": { "p256dh": p256dh, "auth": auth_key },
            "timezone": "America/Sao_Paulo"
        })),
    )
    .await;
    assert_eq!(st, StatusCode::UNPROCESSABLE_ENTITY);

    // Serviço de push simulado, com resposta configurável.
    let hits = Arc::new(AtomicUsize::new(0));
    let reply = Arc::new(AtomicU16::new(503));
    let (h, r) = (hits.clone(), reply.clone());
    let mock = axum::Router::new().route(
        "/push/{id}",
        axum::routing::post(move |headers: axum::http::HeaderMap, body: axum::body::Bytes| {
            let (h, r) = (h.clone(), r.clone());
            async move {
                assert_eq!(headers["content-encoding"], "aes128gcm");
                assert!(headers[AUTHORIZATION].to_str().unwrap().starts_with("vapid t="));
                assert!(body.len() > 86);
                h.fetch_add(1, Ordering::SeqCst);
                StatusCode::from_u16(r.load(Ordering::SeqCst)).unwrap()
            }
        }),
    );
    let listener = tokio::net::TcpListener::bind("127.0.0.1:0").await.unwrap();
    let endpoint = format!("http://{}/push/{}", listener.local_addr().unwrap(), Uuid::now_v7());
    tokio::spawn(async move { axum::serve(listener, mock).await.unwrap() });

    let (st, _, me) = json_req(&app, Method::GET, "/api/v1/auth/me", Some(&token), &[], None).await;
    assert_eq!(st, StatusCode::OK);
    let user_id: Uuid = me["id"]
        .as_str()
        .or_else(|| me["user"]["id"].as_str())
        .unwrap()
        .parse()
        .unwrap();
    let sub_id = Uuid::now_v7();
    sqlx::query(
        "INSERT INTO push_subscriptions (id, user_id, endpoint, p256dh, auth, timezone, created_at)
         VALUES ($1, $2, $3, $4, $5, 'America/Sao_Paulo', now() - INTERVAL '2 days')",
    )
    .bind(sub_id)
    .bind(user_id)
    .bind(&endpoint)
    .bind(p256dh)
    .bind(auth_key)
    .execute(&pool)
    .await
    .unwrap();

    let now_hhmm: String =
        sqlx::query_scalar("SELECT to_char(now() AT TIME ZONE 'America/Sao_Paulo', 'HH24:MI')")
            .fetch_one(&pool)
            .await
            .unwrap();
    let (st, _, rem) = json_req(
        &app,
        Method::POST,
        "/api/v1/reminders",
        Some(&token),
        &[],
        Some(json!({ "mealName": "Almoço", "timeHhmm": now_hhmm, "daysMask": "all", "enabled": true })),
    )
    .await;
    assert_eq!(st, StatusCode::CREATED);
    let reminder_id: Uuid = rem["id"].as_str().unwrap().parse().unwrap();

    let sender = grandfit_api::modules::push::PushSender::new(&PushConfig {
        vapid_private_key: "yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw".to_string(),
        vapid_subject: "https://grandfit.app".to_string(),
    })
    .unwrap();

    // Criado depois do horário de hoje: só vale a partir de amanhã.
    sender.deliver_due_reminders(&pool).await.unwrap();
    assert_eq!(hits.load(Ordering::SeqCst), 0);
    sqlx::query("UPDATE user_reminders SET created_at = now() - INTERVAL '2 days' WHERE id = $1")
        .bind(reminder_id)
        .execute(&pool)
        .await
        .unwrap();

    // Falha temporária libera nova tentativa; depois do envio, não repete no mesmo dia.
    sender.deliver_due_reminders(&pool).await.unwrap();
    assert_eq!(hits.load(Ordering::SeqCst), 1);
    reply.store(201, Ordering::SeqCst);
    sender.deliver_due_reminders(&pool).await.unwrap();
    sender.deliver_due_reminders(&pool).await.unwrap();
    assert_eq!(hits.load(Ordering::SeqCst), 2);

    // Lembrete desligado não toca.
    let clear = "DELETE FROM reminder_deliveries WHERE subscription_id = $1";
    sqlx::query(clear).bind(sub_id).execute(&pool).await.unwrap();
    let uri = format!("/api/v1/reminders/{reminder_id}");
    for (enabled, expected) in [(false, 2), (true, 3)] {
        let (st, _, _) = json_req(
            &app,
            Method::PATCH,
            &uri,
            Some(&token),
            &[],
            Some(json!({ "enabled": enabled })),
        )
        .await;
        assert_eq!(st, StatusCode::OK);
        sender.deliver_due_reminders(&pool).await.unwrap();
        assert_eq!(hits.load(Ordering::SeqCst), expected);
    }

    // Outra conta não consegue desligar este aparelho.
    let count = "SELECT COUNT(*) FROM push_subscriptions WHERE id = $1";
    let (st, _, _) = json_req(
        &app,
        Method::DELETE,
        "/api/v1/push/subscriptions",
        Some(&other_token),
        &[],
        Some(json!({ "endpoint": endpoint })),
    )
    .await;
    assert_eq!(st, StatusCode::NO_CONTENT);
    let left: i64 = sqlx::query_scalar(count).bind(sub_id).fetch_one(&pool).await.unwrap();
    assert_eq!(left, 1);

    // O navegador cancelou a assinatura (410): o aparelho sai do banco.
    sqlx::query(clear).bind(sub_id).execute(&pool).await.unwrap();
    reply.store(410, Ordering::SeqCst);
    sender.deliver_due_reminders(&pool).await.unwrap();
    let left: i64 = sqlx::query_scalar(count).bind(sub_id).fetch_one(&pool).await.unwrap();
    assert_eq!(left, 0);

    sqlx::query("DELETE FROM users WHERE id = $1")
        .bind(user_id)
        .execute(&pool)
        .await
        .unwrap();
}

/// Tudo que o app grava sem internet, ou antes de a conta existir, precisa chegar à conta.
#[tokio::test]
async fn offline_queue_reaches_the_account() {
    let (app, pool) = setup_app().await;
    let (st, _, body) = json_req(
        &app,
        Method::POST,
        "/api/v1/auth/register",
        None,
        &[],
        Some(json!({
            "email": format!("fila-{}@grandfit.test", Uuid::now_v7()),
            "password": "SenhaFila123!",
            "displayName": "Pessoa Fila"
        })),
    )
    .await;
    assert_eq!(st, StatusCode::CREATED);
    let token = body["accessToken"].as_str().unwrap().to_string();
    let today = chrono::Utc::now().date_naive().to_string();
    let (food, exercise, routine, recipe, post, slot, entry) = (
        Uuid::now_v7(), Uuid::now_v7(), Uuid::now_v7(), Uuid::now_v7(),
        Uuid::now_v7(), Uuid::now_v7(), Uuid::now_v7(),
    );
    let op = |name: &str, payload: Value| {
        json!({ "idempotencyKey": Uuid::now_v7().to_string(), "op": name, "payload": payload })
    };
    let send = async |mutations: Vec<Value>| {
        let (st, _, res) = json_req(
            &app, Method::POST, "/api/v1/sync/batch", Some(&token), &[],
            Some(json!({ "mutations": mutations })),
        )
        .await;
        assert_eq!(st, StatusCode::OK, "{res}");
        res["results"].as_array().unwrap().clone()
    };
    let entry_payload = |id: Uuid, slot: Value, slug: &str, food: Value| {
        json!({
            "id": id, "logDate": today, "mealSlotId": slot, "mealSlug": slug, "foodId": food,
            "foodName": "Bolo da vó", "servingLabel": "1 fatia", "quantity": 1, "gramsTotal": 50,
            "kcal": 150, "proteinG": 3, "carbsG": 20, "fatG": 6
        })
    };

    let results = send(vec![
        op("food.create", json!({
            "id": food, "name": "Bolo da vó", "servingGrams": 50, "kcalPerServing": 150,
            "proteinPerServing": 3, "carbsPerServing": 20, "fatPerServing": 6
        })),
        op("food.favorite", json!({ "id": food, "isFavorite": true })),
        op("meal_slot.create", json!({ "id": slot, "name": "Lanchinho" })),
        op("meal_slot.rename", json!({ "mealSlotId": slot, "mealSlug": "custom", "name": "Ceia" })),
        op("meal_slot.rename", json!({ "mealSlotId": "slot-dinner", "mealSlug": "dinner", "name": "É".repeat(40) })),
        op("diary_entry.create", entry_payload(entry, json!("slot-lunch"), "lunch", json!(food))),
        op("diary_entry.create", entry_payload(Uuid::now_v7(), json!(slot), "custom", json!(food))),
        op("diary_entry.create", entry_payload(Uuid::now_v7(), json!("slot-dinner"), "dinner", json!(Uuid::now_v7()))),
        op("diary_entry.update", json!({ "id": entry, "quantity": 2, "gramsTotal": 100 })),
        op("recipe.create", json!({ "id": recipe, "kind": "combo", "name": "Lanche", "items": [{ "foodId": food, "gramsTotal": 50 }] })),
        op("workout_exercise.create", json!({ "id": exercise, "namePt": "Remada na toalha", "muscleGroup": "back", "equipment": "bodyweight" })),
        op("workout_exercise.favorite", json!({ "id": exercise, "isFavorite": true })),
        op("workout_exercise.note", json!({ "id": exercise, "pinnedNote": "Porta firme" })),
        op("workout_routine.upsert", json!({ "id": routine, "name": "Casa", "exercises": [{ "exerciseId": exercise, "targetSets": 3 }] })),
        op("workout_prefs.update", json!({ "defaultRestSec": 120 })),
        op("profile.update", json!({ "waterMlTarget": 3100, "trainingDaysPerWeek": 4, "dailyRoutine": "standing" })),
        op("community_post.create", json!({ "id": post, "kind": "note", "caption": "Primeiro treino", "visibility": "private" })),
    ])
    .await;
    for (index, item) in results.iter().enumerate() {
        assert_eq!(item["status"], "ok", "operação {index}: {item}");
    }

    let get = async |path: String| json_req(&app, Method::GET, &path, Some(&token), &[], None).await.2;
    let day = get(format!("/api/v1/diary?date={today}")).await;
    let meal = |name: &str| {
        day["meals"].as_array().unwrap().iter()
            .find(|m| m["slug"] == name || m["name"] == name)
            .unwrap_or_else(|| panic!("sem {name}: {day}"))["entries"].clone()
    };
    assert_eq!(meal("lunch")[0]["foodId"], json!(food));
    assert_eq!(meal("lunch")[0]["kcal"], 300.0);
    assert_eq!(meal("Ceia").as_array().unwrap().len(), 1);
    // Alimento desconhecido pelo servidor: a refeição fica, sem o vínculo.
    assert_eq!(meal("dinner")[0]["kcal"], 150.0);
    assert!(meal("dinner")[0]["foodId"].is_null());
    assert_eq!(get("/api/v1/foods/favorites".into()).await[0]["id"], json!(food));
    assert_eq!(get("/api/v1/recipes".into()).await[0]["id"], json!(recipe));
    let routines = get("/api/v1/workouts/routines".into()).await;
    assert_eq!(routines[0]["exercises"][0]["exerciseId"], json!(exercise));
    let detail = get(format!("/api/v1/workouts/exercises/{exercise}")).await;
    assert_eq!(detail["exercise"]["pinnedNote"], "Porta firme");
    assert_eq!(detail["exercise"]["isFavorite"], true);
    assert_eq!(get("/api/v1/workouts/prefs".into()).await["defaultRestSec"], 120);
    let profile = get("/api/v1/profile".into()).await;
    assert_eq!(profile["waterMlTarget"], 3100);
    assert_eq!(profile["trainingDaysPerWeek"], 4);
    assert_eq!(profile["dailyRoutine"], "standing");
    assert_eq!(profile["onboardingCompleted"], false);
    for bad in [json!({ "trainingDaysPerWeek": 8 }), json!({ "dailyRoutine": "parado" })] {
        let (st, _, _) = json_req(&app, Method::PATCH, "/api/v1/profile", Some(&token), &[], Some(bad)).await;
        assert!(st.is_client_error());
    }
    assert_eq!(get("/api/v1/community/journal".into()).await["posts"][0]["id"], json!(post));

    // Refeição apagada some dos outros dias, mas os alimentos e o total do dia continuam.
    let order = |day: &Value| -> Vec<String> {
        day["meals"].as_array().unwrap().iter()
            .map(|m| m["name"].as_str().unwrap().chars().take(12).collect())
            .collect()
    };
    let kcal_before = day["consumedKcal"].clone();
    let results = send(vec![
        op("meal_slot.archive", json!({ "mealSlotId": "slot-lunch", "mealSlug": "lunch", "isArchived": true })),
        // Sem conta, as padrão vão só com o tipo; `snacks` ficou de fora e vai para o fim.
        op("meal_slot.reorder", json!({ "meals": [
            { "mealSlotId": slot, "mealSlug": "custom" },
            { "mealSlotId": "slot-dinner", "mealSlug": "dinner" },
            { "mealSlotId": "slot-lunch", "mealSlug": "lunch" },
            { "mealSlotId": "slot-breakfast", "mealSlug": "breakfast" }
        ] })),
        op("meal_slot.reorder", json!({ "meals": [] })),
        op("meal_slot.archive", json!({ "mealSlotId": Uuid::now_v7(), "mealSlug": "custom", "isArchived": true })),
    ])
    .await;
    assert_eq!(results[0]["status"], "ok", "{}", results[0]);
    assert_eq!(results[1]["status"], "ok", "{}", results[1]);
    assert_ne!(results[2]["status"], "ok");
    assert_ne!(results[3]["status"], "ok");
    let day = get(format!("/api/v1/diary?date={today}")).await;
    assert_eq!(order(&day), ["Ceia", "ÉÉÉÉÉÉÉÉÉÉÉÉ", "Almoço", "Café da manh", "Lanches"]);
    assert_eq!(day["consumedKcal"], kcal_before);
    let lunch = day["meals"].as_array().unwrap().iter().find(|m| m["slug"] == "lunch").unwrap();
    assert_eq!(lunch["isArchived"], true);
    assert_eq!(lunch["entries"][0]["kcal"], 300.0);
    send(vec![op("meal_slot.archive", json!({ "mealSlug": "lunch", "isArchived": false }))]).await;
    let day = get(format!("/api/v1/diary?date={today}")).await;
    assert!(day["meals"].as_array().unwrap().iter().all(|m| m["isArchived"] == false), "{day}");

    // O que nunca será aceito volta marcado para descarte, sem derrubar o resto do lote.
    let results = send(vec![
        op("diary_entry.update", json!({ "id": Uuid::now_v7(), "quantity": 1, "gramsTotal": 100 })),
        op("food.favorite", json!({ "id": Uuid::now_v7(), "isFavorite": true })),
        op("nao.existe", json!({})),
        op("recipe.delete", json!({ "id": recipe })),
        op("community_post.delete", json!({ "id": post })),
    ])
    .await;
    for item in &results[..3] {
        assert_eq!(item["status"], "error", "{item}");
        assert_eq!(item["retryable"], false, "{item}");
    }
    assert_eq!(results[3]["status"], "ok");
    assert_eq!(results[4]["status"], "ok");
    assert_eq!(get("/api/v1/recipes".into()).await, json!([]));

    let (st, _, _) = json_req(&app, Method::DELETE, "/api/v1/account", Some(&token), &[], None).await;
    assert_eq!(st, StatusCode::NO_CONTENT);
    // Alimento e exercício próprios, mesmo em uso, somem junto com a conta.
    let left: i64 = sqlx::query_scalar(
        "SELECT (SELECT COUNT(*) FROM foods WHERE id = $1) + (SELECT COUNT(*) FROM workout_exercises WHERE id = $2)",
    )
    .bind(food)
    .bind(exercise)
    .fetch_one(&pool)
    .await
    .unwrap();
    assert_eq!(left, 0);
}

#[tokio::test]
async fn workout_generator_catalog_and_prefs() {
    let (app, pool) = setup_app().await;
    let uri = "/api/v1/workouts/generator/catalog";
    let (st, _, reg) = json_req(
        &app,
        Method::POST,
        "/api/v1/auth/register",
        None,
        &[],
        Some(json!({
            "email": format!("generator-{}@grandfit.test", Uuid::now_v7()),
            "password": "SenhaTreino123!",
            "displayName": "Pessoa do gerador"
        })),
    )
    .await;
    assert_eq!(st, StatusCode::CREATED);
    let token = reg["accessToken"].as_str().unwrap().to_string();

    // 1. Só com conta, e só exercícios liberados e completos
    let (st, _, _) = json_req(&app, Method::GET, uri, None, &[], None).await;
    assert_eq!(st, StatusCode::UNAUTHORIZED);

    let (st, headers, catalog) = json_req(&app, Method::GET, uri, Some(&token), &[], None).await;
    assert_eq!(st, StatusCode::OK, "catalog failed: {catalog}");
    let items = catalog["items"].as_array().unwrap();
    assert!(items.len() >= 380, "só {} exercícios liberados", items.len());
    for item in items {
        let status = item["generatorStatus"].as_str().unwrap();
        assert!(["eligible", "experienced_only"].contains(&status));
        assert_eq!(status == "eligible", item["level"] == "beginner", "{}", item["slug"]);
        assert!(!item["variationFamily"].as_str().unwrap().is_empty());
        assert!(!item["instructionsPt"].as_array().unwrap().is_empty());
    }
    let slugs: Vec<&str> = items.iter().filter_map(|i| i["slug"].as_str()).collect();
    for forbidden in ["wide-grip-pulldown-behind-the-neck", "neck-press", "power-clean"] {
        assert!(!slugs.contains(&forbidden), "{forbidden} não pode ser gerado");
    }

    // 2. Nada mudou: resposta vazia, mesmo com a marca enfraquecida pelo Nginx
    let etag = headers["etag"].to_str().unwrap().to_string();
    assert_eq!(etag.trim_matches('"'), catalog["version"].as_str().unwrap());
    for sent in [etag.clone(), format!("W/{etag}")] {
        let (st, _, _) =
            json_req(&app, Method::GET, uri, Some(&token), &[("if-none-match", &sent)], None).await;
        assert_eq!(st, StatusCode::NOT_MODIFIED);
    }

    // 3. Correção de nível chega a um banco já populado (ISS-027)
    sqlx::query("UPDATE workout_exercises SET level = 'beginner', popularity_score = -1 WHERE slug = 'pullups'")
        .execute(&pool)
        .await
        .unwrap();
    run_migrations_and_seed(&pool, false).await.unwrap();
    let (level, popularity): (String, i32) =
        sqlx::query_as("SELECT level, popularity_score FROM workout_exercises WHERE slug = 'pullups'")
            .fetch_one(&pool)
            .await
            .unwrap();
    assert_eq!(level, "intermediate");
    assert!(popularity > 100);

    // 4. Preferências: nada respondido, valor inválido recusado, resto preservado
    let prefs_uri = "/api/v1/workouts/prefs";
    let (_, _, prefs) = json_req(&app, Method::GET, prefs_uri, Some(&token), &[], None).await;
    assert!(prefs["trainingLevel"].is_null());
    let (st, _, prefs) = json_req(
        &app,
        Method::PATCH,
        prefs_uri,
        Some(&token),
        &[],
        Some(json!({
            "trainingLevel": "intermediate",
            "trainingGoal": "muscle",
            "trainingMinutes": 45,
            "availableEquipment": ["cable"],
            "availableAccessories": ["bench", "piscina"]
        })),
    )
    .await;
    assert_eq!(st, StatusCode::OK, "{prefs}");
    assert_eq!(prefs["availableAccessories"], json!(["bench"]));
    for (field, value) in [
        ("trainingLevel", json!("mestre")),
        ("trainingGoal", json!("secar")),
        ("trainingMinutes", json!(47)),
    ] {
        let (st, _, err) = json_req(
            &app,
            Method::PATCH,
            prefs_uri,
            Some(&token),
            &[],
            Some(json!({ field: value })),
        )
        .await;
        assert_eq!(st, StatusCode::UNPROCESSABLE_ENTITY, "{field}: {err}");
    }
    let (_, _, prefs) = json_req(
        &app,
        Method::PATCH,
        prefs_uri,
        Some(&token),
        &[],
        Some(json!({ "showRpe": true })),
    )
    .await;
    assert_eq!(prefs["trainingLevel"], "intermediate");
    assert_eq!(prefs["trainingMinutes"], 45);

    // 5. Alternativas: mesmo movimento e equipamento da pessoa primeiro (ISS-030)
    let pulldown = items.iter().find(|i| i["slug"] == "wide-grip-lat-pulldown").unwrap();
    let detail_uri = format!("/api/v1/workouts/exercises/{}", pulldown["id"].as_str().unwrap());
    let (_, _, detail) = json_req(&app, Method::GET, &detail_uri, Some(&token), &[], None).await;
    let first = &detail["substitutes"][0];
    assert_eq!(first["equipment"], "cable");
    let found = items.iter().find(|i| i["slug"] == first["slug"]).unwrap();
    assert_eq!(found["movementPattern"], "vertical_pull");

    // 6. Faixa de repetições invertida é arrumada, não recusada (ISS-028)
    let (st, _, routine) = json_req(
        &app,
        Method::POST,
        "/api/v1/workouts/routines",
        Some(&token),
        &[("idempotency-key", &Uuid::now_v7().to_string())],
        Some(json!({
            "name": "Ficha invertida",
            "exercises": [{
                "exerciseId": pulldown["id"], "targetSets": 3,
                "targetRepsMin": 15, "targetRepsMax": 8
            }]
        })),
    )
    .await;
    assert!(st.is_success(), "{routine}");
    assert_eq!(routine["exercises"][0]["targetRepsMin"], 8);
    assert_eq!(routine["exercises"][0]["targetRepsMax"], 15);
}

use std::sync::OnceLock;

use argon2::Argon2;
use argon2::password_hash::rand_core::OsRng;
use argon2::password_hash::{PasswordHash, PasswordHasher, PasswordVerifier, SaltString};
use axum::Json;
use axum::extract::{FromRequestParts, Path, Query, State};
use axum::http::header::{AUTHORIZATION, CONTENT_DISPOSITION, CONTENT_TYPE, USER_AGENT};
use axum::http::request::Parts;
use axum::http::{HeaderMap, HeaderValue, StatusCode};
use axum::response::{IntoResponse, Response};
use axum_extra::extract::cookie::{Cookie, CookieJar, SameSite};
use chrono::{DateTime, Duration, Utc};
use hmac::{Hmac, Mac};
use jsonwebtoken::{DecodingKey, EncodingKey, Header, Validation};
use rand::{Rng, RngCore};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use sqlx::{FromRow, PgExecutor, PgPool};
use subtle::ConstantTimeEq;
use uuid::Uuid;

use crate::error::{AppError, AppResult};
use crate::modules::mailer::{EmailType, require_valid_email_format};
use crate::state::AppState;

const REFRESH_COOKIE_NAME: &str = "grandfit_refresh";
/// A lost refresh response can be retried for this long (ISS-024).
const REFRESH_RETRY_WINDOW_SECONDS: i64 = 60;
const OTP_TTL_MINUTES: i64 = 15;
const OTP_RESEND_COOLDOWN_SECS: i64 = 60;
const OTP_MAX_PER_HOUR: i64 = 6;
const LOGIN_LOCKOUT_WINDOW_MINS: i64 = 15;
const LOGIN_MAX_FAILURES_PER_EMAIL: i64 = 5;
const LOGIN_MAX_FAILURES_PER_IP: i64 = 20;

type HmacSha256 = Hmac<Sha256>;

#[derive(Debug, Clone)]
pub struct AuthUser {
    pub user_id: Uuid,
    pub email: String,
}

#[derive(Debug, Clone)]
pub struct OptionalAuthUser(pub Option<AuthUser>);

#[derive(Debug, Serialize, Deserialize)]
struct Claims {
    sub: String,
    email: String,
    exp: usize,
    iat: usize,
}

#[derive(Debug, Clone)]
struct ClientMeta {
    user_agent: Option<String>,
    ip_prefix: Option<String>,
    ip_key: String,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct RegisterInput {
    pub email: String,
    pub password: String,
    pub display_name: String,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct LoginInput {
    pub email: String,
    pub password: String,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct VerifyEmailInput {
    pub email: Option<String>,
    pub code: String,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct EmailOnlyInput {
    pub email: Option<String>,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct RequiredEmailInput {
    pub email: String,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct OtpLoginVerifyInput {
    pub email: String,
    pub code: String,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct PasswordResetInput {
    pub email: String,
    pub code: String,
    pub new_password: String,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ChangePasswordInput {
    pub current_password: String,
    pub new_password: String,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct RequestEmailChangeInput {
    pub new_email: String,
    pub current_password: String,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ConfirmEmailChangeInput {
    pub code: String,
}

#[derive(Debug, Serialize, Clone)]
#[serde(rename_all = "camelCase")]
pub struct AuthUserDto {
    pub id: Uuid,
    pub email: String,
    pub display_name: String,
    pub theme_preference: String,
    pub email_verified: bool,
    pub email_verified_at: Option<DateTime<Utc>>,
    pub pending_email: Option<String>,
    pub password_changed_at: Option<DateTime<Utc>>,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct AuthResponse {
    pub access_token: String,
    pub expires_in: i64,
    pub user: AuthUserDto,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub verification_email_sent: Option<bool>,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct ChallengeSentResponse {
    pub sent: bool,
    pub cooldown_seconds: i64,
    pub expires_in_seconds: i64,
    pub message: String,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct SessionItemDto {
    pub family_id: Uuid,
    pub device_label: String,
    pub ip_prefix: Option<String>,
    pub created_at: DateTime<Utc>,
    pub last_used_at: DateTime<Utc>,
    pub expires_at: DateTime<Utc>,
    pub is_current: bool,
}

#[derive(Debug, FromRow)]
struct UserAuthRow {
    id: Uuid,
    email: String,
    password_hash: String,
    display_name: String,
    theme_preference: String,
    email_verified_at: Option<DateTime<Utc>>,
    pending_email: Option<String>,
    password_changed_at: Option<DateTime<Utc>>,
}

impl From<&UserAuthRow> for AuthUserDto {
    fn from(r: &UserAuthRow) -> Self {
        Self {
            id: r.id,
            email: r.email.clone(),
            display_name: r.display_name.clone(),
            theme_preference: r.theme_preference.clone(),
            email_verified: r.email_verified_at.is_some(),
            email_verified_at: r.email_verified_at,
            pending_email: r.pending_email.clone(),
            password_changed_at: r.password_changed_at,
        }
    }
}

#[derive(Debug, FromRow)]
struct ChallengeRow {
    id: Uuid,
    user_id: Option<Uuid>,
    code_hash: String,
    attempts: i16,
    max_attempts: i16,
    expires_at: DateTime<Utc>,
}

#[derive(Debug, FromRow)]
struct RefreshTokenRow {
    id: Uuid,
    user_id: Uuid,
    family_id: Uuid,
    expires_at: DateTime<Utc>,
    revoked_at: Option<DateTime<Utc>>,
    rotated_at: Option<DateTime<Utc>>,
    created_at: DateTime<Utc>,
    user_agent: Option<String>,
    ip_prefix: Option<String>,
}

#[derive(Debug, FromRow)]
struct ActiveSessionRow {
    family_id: Uuid,
    user_agent: Option<String>,
    ip_prefix: Option<String>,
    created_at: DateTime<Utc>,
    last_used_at: DateTime<Utc>,
    expires_at: DateTime<Utc>,
}

#[derive(Debug, FromRow)]
struct ExportDiaryRow {
    log_date: chrono::NaiveDate,
    food_name_snap: String,
    serving_label: String,
    grams_total: rust_decimal::Decimal,
    kcal: rust_decimal::Decimal,
    protein_g: rust_decimal::Decimal,
    carbs_g: rust_decimal::Decimal,
    fat_g: rust_decimal::Decimal,
}

fn decode_bearer(parts: &Parts, secret: &str) -> Result<AuthUser, AppError> {
    let header = parts
        .headers
        .get(AUTHORIZATION)
        .and_then(|v| v.to_str().ok())
        .ok_or_else(|| AppError::unauthorized("Token de autenticação ausente."))?;

    let token = header
        .strip_prefix("Bearer ")
        .ok_or_else(|| AppError::unauthorized("Formato de autenticação inválido."))?
        .trim();

    let mut validation = Validation::default();
    validation.validate_exp = true;

    let decoded = jsonwebtoken::decode::<Claims>(
        token,
        &DecodingKey::from_secret(secret.as_bytes()),
        &validation,
    )
    .map_err(|_| AppError::unauthorized("Sessão expirada ou token inválido."))?;

    let user_id = Uuid::parse_str(&decoded.claims.sub)
        .map_err(|_| AppError::unauthorized("Identificador de usuário inválido no token."))?;

    Ok(AuthUser {
        user_id,
        email: decoded.claims.email,
    })
}

impl FromRequestParts<AppState> for AuthUser {
    type Rejection = AppError;

    async fn from_request_parts(
        parts: &mut Parts,
        state: &AppState,
    ) -> Result<Self, Self::Rejection> {
        decode_bearer(parts, &state.config.jwt_secret)
    }
}

impl FromRequestParts<AppState> for OptionalAuthUser {
    type Rejection = AppError;

    async fn from_request_parts(
        parts: &mut Parts,
        state: &AppState,
    ) -> Result<Self, Self::Rejection> {
        if parts.headers.get(AUTHORIZATION).is_none() {
            return Ok(Self(None));
        }
        Ok(Self(decode_bearer(parts, &state.config.jwt_secret).ok()))
    }
}

fn dummy_argon2_hash() -> &'static str {
    static DUMMY: OnceLock<String> = OnceLock::new();
    DUMMY.get_or_init(|| {
        let salt = SaltString::generate(&mut OsRng);
        Argon2::default()
            .hash_password(b"grandfit-timing-equalizer-placeholder", &salt)
            .map(|h| h.to_string())
            .unwrap_or_default()
    })
}

fn hash_password(password: &str) -> AppResult<String> {
    let salt = SaltString::generate(&mut OsRng);
    let hash = Argon2::default()
        .hash_password(password.as_bytes(), &salt)
        .map_err(|e| AppError::Internal(anyhow::anyhow!("falha ao gerar hash de senha: {e}")))?;
    Ok(hash.to_string())
}

fn verify_password(password: &str, hash: &str) -> bool {
    let Ok(parsed) = PasswordHash::new(hash) else {
        return false;
    };
    Argon2::default()
        .verify_password(password.as_bytes(), &parsed)
        .is_ok()
}

fn validate_password_policy(password: &str, field: &'static str) -> AppResult<()> {
    if password.len() < 8 || password.len() > 128 {
        return Err(AppError::validation(
            "A senha deve ter entre 8 e 128 caracteres.",
            Some(field),
        ));
    }
    Ok(())
}

fn normalize_otp_code(raw: &str) -> AppResult<String> {
    let digits: String = raw.chars().filter(char::is_ascii_digit).collect();
    if digits.len() != 6 {
        return Err(AppError::validation(
            "Informe o código de 6 dígitos enviado para o seu e-mail.",
            Some("code"),
        ));
    }
    Ok(digits)
}

fn generate_refresh_token() -> String {
    let mut bytes = [0u8; 32];
    OsRng.fill_bytes(&mut bytes);
    hex::encode(bytes)
}

fn generate_otp_code() -> String {
    let value: u32 = OsRng.gen_range(0..1_000_000);
    format!("{value:06}")
}

fn sha256_hex(raw: &str) -> String {
    let mut hasher = Sha256::new();
    hasher.update(raw.as_bytes());
    hex::encode(hasher.finalize())
}

fn compute_otp_hmac_hex(
    secret: &str,
    challenge_id: Uuid,
    purpose: &str,
    email_lower: &str,
    code: &str,
) -> AppResult<String> {
    let mut mac = HmacSha256::new_from_slice(secret.as_bytes())
        .map_err(|e| AppError::Internal(anyhow::anyhow!("falha ao inicializar HMAC OTP: {e}")))?;
    mac.update(b"grandfit-otp-v1:");
    mac.update(challenge_id.as_bytes());
    mac.update(b":");
    mac.update(purpose.as_bytes());
    mac.update(b":");
    mac.update(email_lower.as_bytes());
    mac.update(b":");
    mac.update(code.as_bytes());
    Ok(hex::encode(mac.finalize().into_bytes()))
}

fn constant_time_hex_eq(a: &str, b: &str) -> bool {
    a.len() == b.len() && bool::from(a.as_bytes().ct_eq(b.as_bytes()))
}

fn extract_client_meta(headers: &HeaderMap) -> ClientMeta {
    let user_agent = headers
        .get(USER_AGENT)
        .and_then(|v| v.to_str().ok())
        .map(|s| truncate_str(s.trim(), 200))
        .filter(|s| !s.is_empty());

    let raw_ip = headers
        .get("x-forwarded-for")
        .and_then(|v| v.to_str().ok())
        .and_then(|v| v.split(',').next())
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .or_else(|| {
            headers
                .get("x-real-ip")
                .and_then(|v| v.to_str().ok())
                .map(str::trim)
                .filter(|s| !s.is_empty())
        })
        .unwrap_or("local");

    let ip_prefix = anonymize_ip(raw_ip);
    let ip_key = sha256_hex(raw_ip).chars().take(24).collect();

    ClientMeta {
        user_agent,
        ip_prefix,
        ip_key,
    }
}

fn anonymize_ip(ip: &str) -> Option<String> {
    if ip == "local" || ip.is_empty() {
        return Some("rede local".to_string());
    }
    if ip.contains('.') {
        let parts: Vec<&str> = ip.split('.').collect();
        if parts.len() == 4 {
            return Some(format!("{}.{}.{}.x", parts[0], parts[1], parts[2]));
        }
    }
    if ip.contains(':') {
        let parts: Vec<&str> = ip.split(':').take(3).collect();
        if !parts.is_empty() {
            return Some(format!("{}::/48", parts.join(":")));
        }
    }
    Some(truncate_str(ip, 32))
}

fn format_device_label(user_agent: Option<&str>) -> String {
    let Some(ua) = user_agent else {
        return "Dispositivo web".to_string();
    };
    let lower = ua.to_lowercase();
    let os = if lower.contains("iphone") {
        "iPhone"
    } else if lower.contains("ipad") {
        "iPad"
    } else if lower.contains("android") {
        "Android"
    } else if lower.contains("macintosh") || lower.contains("mac os") {
        "Mac"
    } else if lower.contains("windows") {
        "Windows"
    } else if lower.contains("linux") {
        "Linux"
    } else {
        "Dispositivo"
    };

    let browser = if lower.contains("grandfit/") {
        "Aplicativo"
    } else if lower.contains("edg/") {
        "Edge"
    } else if lower.contains("firefox/") {
        "Firefox"
    } else if lower.contains("chrome/") || lower.contains("crios/") {
        "Chrome"
    } else if lower.contains("safari/") {
        "Safari"
    } else {
        "Navegador"
    };

    format!("{os} · {browser}")
}

fn truncate_str(s: &str, max_bytes: usize) -> String {
    if s.len() <= max_bytes {
        return s.to_string();
    }
    let mut end = max_bytes;
    while end > 0 && !s.is_char_boundary(end) {
        end -= 1;
    }
    s[..end].to_string()
}

fn sign_access_token(
    user_id: Uuid,
    email: &str,
    secret: &str,
    ttl_seconds: i64,
) -> AppResult<String> {
    let now = Utc::now();
    let exp = now + Duration::seconds(ttl_seconds);
    let claims = Claims {
        sub: user_id.to_string(),
        email: email.to_string(),
        iat: usize::try_from(now.timestamp().max(0)).unwrap_or(0),
        exp: usize::try_from(exp.timestamp().max(0)).unwrap_or(0),
    };
    jsonwebtoken::encode(
        &Header::default(),
        &claims,
        &EncodingKey::from_secret(secret.as_bytes()),
    )
    .map_err(|e| AppError::Internal(anyhow::anyhow!("falha ao assinar JWT: {e}")))
}

fn build_refresh_cookie(token: String, ttl_days: i64, secure: bool) -> Cookie<'static> {
    Cookie::build((REFRESH_COOKIE_NAME, token))
        .http_only(true)
        .same_site(SameSite::Lax)
        .secure(secure)
        .path("/api/v1/auth")
        .max_age(time::Duration::days(ttl_days))
        .build()
}

fn clear_refresh_cookie(secure: bool) -> Cookie<'static> {
    Cookie::build((REFRESH_COOKIE_NAME, ""))
        .http_only(true)
        .same_site(SameSite::Lax)
        .secure(secure)
        .path("/api/v1/auth")
        .max_age(time::Duration::seconds(0))
        .build()
}

pub async fn create_default_meal_slots(pool: &PgPool, user_id: Uuid) -> AppResult<()> {
    let defaults = [
        ("breakfast", "Café da manhã", 1i16),
        ("lunch", "Almoço", 2i16),
        ("snacks", "Lanches", 3i16),
        ("dinner", "Jantar", 4i16),
    ];
    for (slug, name, order) in defaults {
        sqlx::query(
            r#"
            INSERT INTO user_meal_slots (id, user_id, slug, name, sort_order)
            VALUES ($1, $2, $3, $4, $5)
            "#,
        )
        .bind(Uuid::now_v7())
        .bind(user_id)
        .bind(slug)
        .bind(name)
        .bind(order)
        .execute(pool)
        .await?;
    }
    Ok(())
}

async fn log_audit_event(
    pool: &PgPool,
    user_id: Option<Uuid>,
    event_type: &str,
    meta: &ClientMeta,
    metadata: serde_json::Value,
) {
    let _ = sqlx::query(
        r#"
        INSERT INTO auth_audit_logs (user_id, event_type, ip_prefix, user_agent, metadata)
        VALUES ($1, $2, $3, $4, $5)
        "#,
    )
    .bind(user_id)
    .bind(event_type)
    .bind(&meta.ip_prefix)
    .bind(&meta.user_agent)
    .bind(metadata)
    .execute(pool)
    .await;
}

async fn check_login_lockout(pool: &PgPool, email_lower: &str, meta: &ClientMeta) -> AppResult<()> {
    let window_start = Utc::now() - Duration::minutes(LOGIN_LOCKOUT_WINDOW_MINS);

    let (email_fails,): (i64,) = sqlx::query_as(
        r#"
        SELECT COUNT(*)
        FROM auth_login_attempts
        WHERE email_lower = $1
          AND NOT succeeded
          AND created_at >= $2
        "#,
    )
    .bind(email_lower)
    .bind(window_start)
    .fetch_one(pool)
    .await?;

    if email_fails >= LOGIN_MAX_FAILURES_PER_EMAIL {
        log_audit_event(
            pool,
            None,
            "login_locked",
            meta,
            serde_json::json!({ "reason": "email_failures", "count": email_fails }),
        )
        .await;
        return Err(AppError::TooManyRequests {
            retry_after_secs: 300,
        });
    }

    let (ip_fails,): (i64,) = sqlx::query_as(
        r#"
        SELECT COUNT(*)
        FROM auth_login_attempts
        WHERE ip_key = $1
          AND NOT succeeded
          AND created_at >= $2
        "#,
    )
    .bind(&meta.ip_key)
    .bind(window_start)
    .fetch_one(pool)
    .await?;

    if ip_fails >= LOGIN_MAX_FAILURES_PER_IP {
        log_audit_event(
            pool,
            None,
            "login_locked",
            meta,
            serde_json::json!({ "reason": "ip_failures", "count": ip_fails }),
        )
        .await;
        return Err(AppError::TooManyRequests {
            retry_after_secs: 300,
        });
    }

    Ok(())
}

async fn record_login_attempt(
    pool: &PgPool,
    email_lower: &str,
    meta: &ClientMeta,
    succeeded: bool,
) {
    let _ = sqlx::query(
        r#"
        INSERT INTO auth_login_attempts (email_lower, ip_key, succeeded)
        VALUES ($1, $2, $3)
        "#,
    )
    .bind(email_lower)
    .bind(&meta.ip_key)
    .bind(succeeded)
    .execute(pool)
    .await;

    if succeeded {
        // Clear old failed attempts for this email after legitimate login
        let _ = sqlx::query(
            "DELETE FROM auth_login_attempts WHERE email_lower = $1 AND NOT succeeded",
        )
        .bind(email_lower)
        .execute(pool)
        .await;
    }
}

async fn fetch_user_by_id(
    db: impl PgExecutor<'_>,
    user_id: Uuid,
) -> AppResult<Option<UserAuthRow>> {
    sqlx::query_as(
        r#"
        SELECT id, email, password_hash, display_name, theme_preference,
               email_verified_at, pending_email, password_changed_at
        FROM users
        WHERE id = $1 AND deleted_at IS NULL
        "#,
    )
    .bind(user_id)
    .fetch_optional(db)
    .await
    .map_err(AppError::from)
}

async fn fetch_user_by_email(pool: &PgPool, email_lower: &str) -> AppResult<Option<UserAuthRow>> {
    sqlx::query_as(
        r#"
        SELECT id, email, password_hash, display_name, theme_preference,
               email_verified_at, pending_email, password_changed_at
        FROM users
        WHERE LOWER(email) = $1 AND deleted_at IS NULL
        "#,
    )
    .bind(email_lower)
    .fetch_optional(pool)
    .await
    .map_err(AppError::from)
}

async fn enforce_challenge_rate_limit(
    pool: &PgPool,
    email_lower: &str,
    purpose: &str,
) -> AppResult<()> {
    let latest: Option<(DateTime<Utc>,)> = sqlx::query_as(
        r#"
        SELECT created_at
        FROM auth_email_challenges
        WHERE LOWER(email) = $1
          AND purpose = $2
        ORDER BY created_at DESC
        LIMIT 1
        "#,
    )
    .bind(email_lower)
    .bind(purpose)
    .fetch_optional(pool)
    .await?;

    if let Some((created_at,)) = latest {
        let elapsed = (Utc::now() - created_at).num_seconds();
        if elapsed < OTP_RESEND_COOLDOWN_SECS {
            let wait = u64::try_from((OTP_RESEND_COOLDOWN_SECS - elapsed).max(1)).unwrap_or(60);
            return Err(AppError::TooManyRequests {
                retry_after_secs: wait,
            });
        }
    }

    let one_hour_ago = Utc::now() - Duration::hours(1);
    let (hourly_count,): (i64,) = sqlx::query_as(
        r#"
        SELECT COUNT(*)
        FROM auth_email_challenges
        WHERE LOWER(email) = $1
          AND purpose = $2
          AND created_at >= $3
        "#,
    )
    .bind(email_lower)
    .bind(purpose)
    .bind(one_hour_ago)
    .fetch_one(pool)
    .await?;

    if hourly_count >= OTP_MAX_PER_HOUR {
        return Err(AppError::TooManyRequests {
            retry_after_secs: 900,
        });
    }

    Ok(())
}

async fn create_and_enqueue_otp_challenge(
    state: &AppState,
    user_id: Uuid,
    target_email: &str,
    display_name: &str,
    email_type: EmailType,
) -> AppResult<Uuid> {
    let email_lower = target_email.trim().to_lowercase();
    let purpose = email_type.as_str();
    let challenge_id = Uuid::now_v7();
    let code = generate_otp_code();
    let code_hash = compute_otp_hmac_hex(
        &state.config.jwt_secret,
        challenge_id,
        purpose,
        &email_lower,
        &code,
    )?;
    let expires_at = Utc::now() + Duration::minutes(OTP_TTL_MINUTES);

    let outbound = state.mailer.build_otp_email(
        challenge_id,
        email_type,
        &email_lower,
        display_name,
        &code,
        OTP_TTL_MINUTES,
    );

    let mut tx = state.pool.begin().await?;

    // Invalidate any previous active challenges for the same email + purpose
    sqlx::query(
        r#"
        UPDATE auth_email_challenges
        SET consumed_at = now()
        WHERE LOWER(email) = $1
          AND purpose = $2
          AND consumed_at IS NULL
        "#,
    )
    .bind(&email_lower)
    .bind(purpose)
    .execute(&mut *tx)
    .await?;

    sqlx::query(
        r#"
        INSERT INTO auth_email_challenges (
            id, user_id, email, purpose, code_hash, expires_at
        )
        VALUES ($1, $2, $3, $4, $5, $6)
        "#,
    )
    .bind(challenge_id)
    .bind(user_id)
    .bind(&email_lower)
    .bind(purpose)
    .bind(&code_hash)
    .bind(expires_at)
    .execute(&mut *tx)
    .await?;

    state.mailer.enqueue(&mut *tx, &outbound).await?;

    tx.commit().await?;
    state.mailer.notify_worker();

    Ok(challenge_id)
}

async fn verify_and_consume_otp_challenge(
    state: &AppState,
    email_lower: &str,
    purpose: &str,
    code: &str,
) -> AppResult<ChallengeRow> {
    let row: Option<ChallengeRow> = sqlx::query_as(
        r#"
        SELECT id, user_id, code_hash, attempts, max_attempts, expires_at
        FROM auth_email_challenges
        WHERE LOWER(email) = $1
          AND purpose = $2
          AND consumed_at IS NULL
        ORDER BY created_at DESC
        LIMIT 1
        "#,
    )
    .bind(email_lower)
    .bind(purpose)
    .fetch_optional(&state.pool)
    .await?;

    let Some(challenge) = row else {
        return Err(AppError::bad_request(
            "OTP_INVALID_OR_EXPIRED",
            "Código inválido ou expirado. Peça um novo código.",
        ));
    };

    if challenge.expires_at < Utc::now() {
        let _ = sqlx::query("UPDATE auth_email_challenges SET consumed_at = now() WHERE id = $1")
            .bind(challenge.id)
            .execute(&state.pool)
            .await;
        return Err(AppError::bad_request(
            "OTP_INVALID_OR_EXPIRED",
            "Este código expirou. Solicite um novo código de 6 dígitos.",
        ));
    }

    if challenge.attempts >= challenge.max_attempts {
        let _ = sqlx::query("UPDATE auth_email_challenges SET consumed_at = now() WHERE id = $1")
            .bind(challenge.id)
            .execute(&state.pool)
            .await;
        return Err(AppError::bad_request(
            "OTP_MAX_ATTEMPTS",
            "Limite de tentativas excedido para este código. Solicite um novo código.",
        ));
    }

    let expected_hash = compute_otp_hmac_hex(
        &state.config.jwt_secret,
        challenge.id,
        purpose,
        email_lower,
        code,
    )?;

    if !constant_time_hex_eq(&challenge.code_hash, &expected_hash) {
        let next_attempts = challenge.attempts + 1;
        if next_attempts >= challenge.max_attempts {
            sqlx::query(
                "UPDATE auth_email_challenges SET attempts = $2, consumed_at = now() WHERE id = $1",
            )
            .bind(challenge.id)
            .bind(next_attempts)
            .execute(&state.pool)
            .await?;
            return Err(AppError::bad_request(
                "OTP_MAX_ATTEMPTS",
                "Muitas tentativas incorretas. Solicite um novo código.",
            ));
        }

        sqlx::query("UPDATE auth_email_challenges SET attempts = $2 WHERE id = $1")
            .bind(challenge.id)
            .bind(next_attempts)
            .execute(&state.pool)
            .await?;
        return Err(AppError::bad_request(
            "OTP_INVALID_OR_EXPIRED",
            "Código incorreto. Confira os 6 dígitos e tente novamente.",
        ));
    }

    // Atomic single-use claim prevents race conditions on concurrent requests
    let claimed = sqlx::query(
        r#"
        UPDATE auth_email_challenges
        SET consumed_at = now(), attempts = attempts + 1
        WHERE id = $1 AND consumed_at IS NULL
        "#,
    )
    .bind(challenge.id)
    .execute(&state.pool)
    .await?;

    if claimed.rows_affected() == 0 {
        return Err(AppError::bad_request(
            "OTP_INVALID_OR_EXPIRED",
            "Este código já foi utilizado. Solicite um novo se precisar.",
        ));
    }

    Ok(challenge)
}

async fn resolve_current_family_id(pool: &PgPool, jar: &CookieJar) -> Option<Uuid> {
    let cookie = jar.get(REFRESH_COOKIE_NAME)?;
    let token_hash = sha256_hex(cookie.value());
    let row: Option<(Uuid,)> = sqlx::query_as(
        "SELECT family_id FROM refresh_tokens WHERE token_hash = $1 AND revoked_at IS NULL",
    )
    .bind(&token_hash)
    .fetch_optional(pool)
    .await
    .ok()?;
    row.map(|(f,)| f)
}

async fn issue_session(
    state: &AppState,
    db: impl PgExecutor<'_>,
    user: AuthUserDto,
    family_id: Uuid,
    meta: &ClientMeta,
    verification_email_sent: Option<bool>,
) -> AppResult<(CookieJar, AuthResponse)> {
    let access_token = sign_access_token(
        user.id,
        &user.email,
        &state.config.jwt_secret,
        state.config.jwt_access_ttl_seconds,
    )?;

    let raw_refresh = generate_refresh_token();
    let token_hash = sha256_hex(&raw_refresh);
    let expires_at = Utc::now() + Duration::days(state.config.refresh_token_ttl_days);

    sqlx::query(
        r#"
        INSERT INTO refresh_tokens (
            id, user_id, family_id, token_hash, expires_at, user_agent, ip_prefix, last_used_at
        )
        VALUES ($1, $2, $3, $4, $5, $6, $7, now())
        "#,
    )
    .bind(Uuid::now_v7())
    .bind(user.id)
    .bind(family_id)
    .bind(&token_hash)
    .bind(expires_at)
    .bind(&meta.user_agent)
    .bind(&meta.ip_prefix)
    .execute(db)
    .await?;

    let jar = CookieJar::new().add(build_refresh_cookie(
        raw_refresh,
        state.config.refresh_token_ttl_days,
        state.config.cookie_secure,
    ));

    Ok((
        jar,
        AuthResponse {
            access_token,
            expires_in: state.config.jwt_access_ttl_seconds,
            user,
            verification_email_sent,
        },
    ))
}

pub async fn register(
    State(state): State<AppState>,
    headers: HeaderMap,
    Json(input): Json<RegisterInput>,
) -> AppResult<impl IntoResponse> {
    let email = require_valid_email_format(&input.email)?;
    let display_name = input.display_name.trim().to_string();
    validate_password_policy(&input.password, "password")?;

    if display_name.is_empty() || display_name.chars().count() > 80 {
        return Err(AppError::validation(
            "Informe seu nome (até 80 caracteres).",
            Some("displayName"),
        ));
    }

    let existing: Option<(Uuid,)> =
        sqlx::query_as("SELECT id FROM users WHERE LOWER(email) = $1 AND deleted_at IS NULL")
            .bind(&email)
            .fetch_optional(&state.pool)
            .await?;

    if existing.is_some() {
        return Err(AppError::conflict(
            "EMAIL_ALREADY_EXISTS",
            "Este e-mail já possui uma conta cadastrada.",
        ));
    }

    let password_hash = hash_password(&input.password)?;
    let user_id = Uuid::now_v7();
    let meta = extract_client_meta(&headers);

    sqlx::query(
        r#"
        INSERT INTO users (id, email, password_hash, display_name)
        VALUES ($1, $2, $3, $4)
        "#,
    )
    .bind(user_id)
    .bind(&email)
    .bind(&password_hash)
    .bind(&display_name)
    .execute(&state.pool)
    .await?;

    sqlx::query("INSERT INTO user_profiles (user_id) VALUES ($1)")
        .bind(user_id)
        .execute(&state.pool)
        .await?;

    create_default_meal_slots(&state.pool, user_id).await?;

    // Immediately queue 6-digit email verification code
    create_and_enqueue_otp_challenge(
        &state,
        user_id,
        &email,
        &display_name,
        EmailType::VerifyEmail,
    )
    .await?;

    log_audit_event(
        &state.pool,
        Some(user_id),
        "register",
        &meta,
        serde_json::json!({ "verificationQueued": true }),
    )
    .await;

    let user = AuthUserDto {
        id: user_id,
        email,
        display_name,
        theme_preference: "system".to_string(),
        email_verified: false,
        email_verified_at: None,
        pending_email: None,
        password_changed_at: None,
    };

    let (jar, body) = issue_session(&state, &state.pool, user, Uuid::now_v7(), &meta, Some(true)).await?;
    Ok((StatusCode::CREATED, jar, Json(body)))
}

pub async fn login(
    State(state): State<AppState>,
    headers: HeaderMap,
    Json(input): Json<LoginInput>,
) -> AppResult<impl IntoResponse> {
    let email = input.email.trim().to_lowercase();
    if email.is_empty() || input.password.is_empty() {
        return Err(AppError::validation(
            "Informe e-mail e senha para entrar.",
            None,
        ));
    }

    let meta = extract_client_meta(&headers);
    check_login_lockout(&state.pool, &email, &meta).await?;

    let row = fetch_user_by_email(&state.pool, &email).await?;

    let Some(user_row) = row else {
        // Timing-attack mitigation: always run Argon2id verification even for unknown emails
        let _ = verify_password(&input.password, dummy_argon2_hash());
        record_login_attempt(&state.pool, &email, &meta, false).await;
        log_audit_event(
            &state.pool,
            None,
            "login_failed",
            &meta,
            serde_json::json!({ "method": "password" }),
        )
        .await;
        return Err(AppError::unauthorized("E-mail ou senha incorretos."));
    };

    if !verify_password(&input.password, &user_row.password_hash) {
        record_login_attempt(&state.pool, &email, &meta, false).await;
        log_audit_event(
            &state.pool,
            Some(user_row.id),
            "login_failed",
            &meta,
            serde_json::json!({ "method": "password" }),
        )
        .await;
        return Err(AppError::unauthorized("E-mail ou senha incorretos."));
    }

    record_login_attempt(&state.pool, &email, &meta, true).await;
    log_audit_event(
        &state.pool,
        Some(user_row.id),
        "login_password",
        &meta,
        serde_json::json!({}),
    )
    .await;

    let user = AuthUserDto::from(&user_row);
    let (jar, body) = issue_session(&state, &state.pool, user, Uuid::now_v7(), &meta, None).await?;
    Ok((StatusCode::OK, jar, Json(body)))
}

pub async fn me(State(state): State<AppState>, auth: AuthUser) -> AppResult<impl IntoResponse> {
    let Some(row) = fetch_user_by_id(&state.pool, auth.user_id).await? else {
        return Err(AppError::unauthorized("Conta não encontrada."));
    };
    Ok((StatusCode::OK, Json(AuthUserDto::from(&row))))
}

pub async fn verify_email(
    State(state): State<AppState>,
    headers: HeaderMap,
    OptionalAuthUser(opt_auth): OptionalAuthUser,
    Json(input): Json<VerifyEmailInput>,
) -> AppResult<impl IntoResponse> {
    let code = normalize_otp_code(&input.code)?;
    let target_email = match (opt_auth.as_ref(), input.email.as_deref()) {
        (Some(auth_user), _) => auth_user.email.trim().to_lowercase(),
        (None, Some(raw)) => require_valid_email_format(raw)?,
        (None, None) => {
            return Err(AppError::validation(
                "Informe seu e-mail para confirmar o código.",
                Some("email"),
            ));
        }
    };

    let meta = extract_client_meta(&headers);
    let challenge =
        verify_and_consume_otp_challenge(&state, &target_email, EmailType::VerifyEmail.as_str(), &code)
            .await?;

    let user_id = match challenge.user_id {
        Some(uid) => uid,
        None => {
            return Err(AppError::bad_request(
                "OTP_INVALID_OR_EXPIRED",
                "Código inválido ou expirado.",
            ));
        }
    };

    sqlx::query(
        r#"
        UPDATE users
        SET email_verified_at = COALESCE(email_verified_at, now()),
            updated_at = now()
        WHERE id = $1 AND deleted_at IS NULL
        "#,
    )
    .bind(user_id)
    .execute(&state.pool)
    .await?;

    log_audit_event(
        &state.pool,
        Some(user_id),
        "email_verified",
        &meta,
        serde_json::json!({}),
    )
    .await;

    let Some(user_row) = fetch_user_by_id(&state.pool, user_id).await? else {
        return Err(AppError::unauthorized("Conta não encontrada."));
    };

    Ok((
        StatusCode::OK,
        Json(serde_json::json!({
            "verified": true,
            "user": AuthUserDto::from(&user_row)
        })),
    ))
}

pub async fn resend_verification(
    State(state): State<AppState>,
    OptionalAuthUser(opt_auth): OptionalAuthUser,
    Json(input): Json<EmailOnlyInput>,
) -> AppResult<impl IntoResponse> {
    let target_email = match (opt_auth.as_ref(), input.email.as_deref()) {
        (Some(auth_user), _) => auth_user.email.trim().to_lowercase(),
        (None, Some(raw)) => require_valid_email_format(raw)?,
        (None, None) => {
            return Err(AppError::validation(
                "Informe o e-mail para reenviar o código.",
                Some("email"),
            ));
        }
    };

    if let Some(user_row) = fetch_user_by_email(&state.pool, &target_email).await? {
        if user_row.email_verified_at.is_none() {
            enforce_challenge_rate_limit(
                &state.pool,
                &target_email,
                EmailType::VerifyEmail.as_str(),
            )
            .await?;

            create_and_enqueue_otp_challenge(
                &state,
                user_row.id,
                &user_row.email,
                &user_row.display_name,
                EmailType::VerifyEmail,
            )
            .await?;
        }
    }

    Ok((
        StatusCode::OK,
        Json(ChallengeSentResponse {
            sent: true,
            cooldown_seconds: OTP_RESEND_COOLDOWN_SECS,
            expires_in_seconds: OTP_TTL_MINUTES * 60,
            message: "Se este e-mail ainda estiver pendente de confirmação, enviamos um novo código de 6 dígitos.".to_string(),
        }),
    ))
}

pub async fn request_login_otp(
    State(state): State<AppState>,
    Json(input): Json<RequiredEmailInput>,
) -> AppResult<impl IntoResponse> {
    let email = require_valid_email_format(&input.email)?;

    if let Some(user_row) = fetch_user_by_email(&state.pool, &email).await? {
        enforce_challenge_rate_limit(&state.pool, &email, EmailType::LoginOtp.as_str()).await?;
        create_and_enqueue_otp_challenge(
            &state,
            user_row.id,
            &user_row.email,
            &user_row.display_name,
            EmailType::LoginOtp,
        )
        .await?;
    }

    Ok((
        StatusCode::OK,
        Json(ChallengeSentResponse {
            sent: true,
            cooldown_seconds: OTP_RESEND_COOLDOWN_SECS,
            expires_in_seconds: OTP_TTL_MINUTES * 60,
            message: "Se este e-mail tiver conta no GrandFit, enviamos um código de 6 dígitos."
                .to_string(),
        }),
    ))
}

pub async fn verify_login_otp(
    State(state): State<AppState>,
    headers: HeaderMap,
    Json(input): Json<OtpLoginVerifyInput>,
) -> AppResult<impl IntoResponse> {
    let email = require_valid_email_format(&input.email)?;
    let code = normalize_otp_code(&input.code)?;
    let meta = extract_client_meta(&headers);

    check_login_lockout(&state.pool, &email, &meta).await?;

    let challenge = match verify_and_consume_otp_challenge(
        &state,
        &email,
        EmailType::LoginOtp.as_str(),
        &code,
    )
    .await
    {
        Ok(c) => c,
        Err(err) => {
            record_login_attempt(&state.pool, &email, &meta, false).await;
            log_audit_event(
                &state.pool,
                None,
                "login_failed",
                &meta,
                serde_json::json!({ "method": "email_otp" }),
            )
            .await;
            return Err(err);
        }
    };

    let Some(user_id) = challenge.user_id else {
        return Err(AppError::unauthorized("Código inválido ou expirado."));
    };

    // Proving control of the inbox verifies the email automatically
    sqlx::query(
        r#"
        UPDATE users
        SET email_verified_at = COALESCE(email_verified_at, now()),
            updated_at = now()
        WHERE id = $1 AND deleted_at IS NULL
        "#,
    )
    .bind(user_id)
    .execute(&state.pool)
    .await?;

    let Some(user_row) = fetch_user_by_id(&state.pool, user_id).await? else {
        return Err(AppError::unauthorized("Conta não encontrada."));
    };

    record_login_attempt(&state.pool, &email, &meta, true).await;
    log_audit_event(
        &state.pool,
        Some(user_row.id),
        "login_otp",
        &meta,
        serde_json::json!({}),
    )
    .await;

    let user = AuthUserDto::from(&user_row);
    let (jar, body) = issue_session(&state, &state.pool, user, Uuid::now_v7(), &meta, None).await?;
    Ok((StatusCode::OK, jar, Json(body)))
}

pub async fn forgot_password(
    State(state): State<AppState>,
    Json(input): Json<RequiredEmailInput>,
) -> AppResult<impl IntoResponse> {
    let email = require_valid_email_format(&input.email)?;

    if let Some(user_row) = fetch_user_by_email(&state.pool, &email).await? {
        enforce_challenge_rate_limit(&state.pool, &email, EmailType::PasswordReset.as_str())
            .await?;
        create_and_enqueue_otp_challenge(
            &state,
            user_row.id,
            &user_row.email,
            &user_row.display_name,
            EmailType::PasswordReset,
        )
        .await?;
    }

    Ok((
        StatusCode::OK,
        Json(ChallengeSentResponse {
            sent: true,
            cooldown_seconds: OTP_RESEND_COOLDOWN_SECS,
            expires_in_seconds: OTP_TTL_MINUTES * 60,
            message: "Se este e-mail tiver conta no GrandFit, enviamos um código para redefinir sua senha.".to_string(),
        }),
    ))
}

pub async fn reset_password(
    State(state): State<AppState>,
    headers: HeaderMap,
    Json(input): Json<PasswordResetInput>,
) -> AppResult<impl IntoResponse> {
    let email = require_valid_email_format(&input.email)?;
    let code = normalize_otp_code(&input.code)?;
    validate_password_policy(&input.new_password, "newPassword")?;
    let meta = extract_client_meta(&headers);

    check_login_lockout(&state.pool, &email, &meta).await?;

    let challenge = match verify_and_consume_otp_challenge(
        &state,
        &email,
        EmailType::PasswordReset.as_str(),
        &code,
    )
    .await
    {
        Ok(c) => c,
        Err(err) => {
            record_login_attempt(&state.pool, &email, &meta, false).await;
            return Err(err);
        }
    };

    let Some(user_id) = challenge.user_id else {
        return Err(AppError::bad_request(
            "OTP_INVALID_OR_EXPIRED",
            "Código inválido ou expirado.",
        ));
    };

    let new_hash = hash_password(&input.new_password)?;
    let alert_event_id = Uuid::now_v7();

    let Some(user_before) = fetch_user_by_id(&state.pool, user_id).await? else {
        return Err(AppError::unauthorized("Conta não encontrada."));
    };

    let alert_email = state.mailer.build_password_changed_email(
        alert_event_id,
        &user_before.email,
        &user_before.display_name,
    );

    let mut tx = state.pool.begin().await?;

    sqlx::query(
        r#"
        UPDATE users
        SET password_hash = $2,
            password_changed_at = now(),
            email_verified_at = COALESCE(email_verified_at, now()),
            updated_at = now()
        WHERE id = $1 AND deleted_at IS NULL
        "#,
    )
    .bind(user_id)
    .bind(&new_hash)
    .execute(&mut *tx)
    .await?;

    // Revoke ALL active refresh sessions across all devices
    sqlx::query(
        "UPDATE refresh_tokens SET revoked_at = now() WHERE user_id = $1 AND revoked_at IS NULL",
    )
    .bind(user_id)
    .execute(&mut *tx)
    .await?;

    state.mailer.enqueue(&mut *tx, &alert_email).await?;
    tx.commit().await?;
    state.mailer.notify_worker();

    record_login_attempt(&state.pool, &email, &meta, true).await;
    log_audit_event(
        &state.pool,
        Some(user_id),
        "password_reset",
        &meta,
        serde_json::json!({ "allSessionsRevoked": true }),
    )
    .await;

    let Some(user_after) = fetch_user_by_id(&state.pool, user_id).await? else {
        return Err(AppError::unauthorized("Conta não encontrada."));
    };

    let (jar, body) = issue_session(
        &state,
        &state.pool,
        AuthUserDto::from(&user_after),
        Uuid::now_v7(),
        &meta,
        None,
    )
    .await?;
    Ok((StatusCode::OK, jar, Json(body)))
}

pub async fn change_password(
    State(state): State<AppState>,
    headers: HeaderMap,
    jar: CookieJar,
    auth: AuthUser,
    Json(input): Json<ChangePasswordInput>,
) -> AppResult<impl IntoResponse> {
    validate_password_policy(&input.new_password, "newPassword")?;
    if input.current_password == input.new_password {
        return Err(AppError::validation(
            "A nova senha deve ser diferente da senha atual.",
            Some("newPassword"),
        ));
    }

    let Some(user_row) = fetch_user_by_id(&state.pool, auth.user_id).await? else {
        return Err(AppError::unauthorized("Conta não encontrada."));
    };

    if !verify_password(&input.current_password, &user_row.password_hash) {
        return Err(AppError::unauthorized("Senha atual incorreta."));
    }

    let new_hash = hash_password(&input.new_password)?;
    let meta = extract_client_meta(&headers);
    let current_family = resolve_current_family_id(&state.pool, &jar).await;
    let alert_email = state.mailer.build_password_changed_email(
        Uuid::now_v7(),
        &user_row.email,
        &user_row.display_name,
    );

    let mut tx = state.pool.begin().await?;

    sqlx::query(
        r#"
        UPDATE users
        SET password_hash = $2,
            password_changed_at = now(),
            updated_at = now()
        WHERE id = $1 AND deleted_at IS NULL
        "#,
    )
    .bind(auth.user_id)
    .bind(&new_hash)
    .execute(&mut *tx)
    .await?;

    if let Some(fam) = current_family {
        sqlx::query(
            r#"
            UPDATE refresh_tokens
            SET revoked_at = now()
            WHERE user_id = $1 AND family_id <> $2 AND revoked_at IS NULL
            "#,
        )
        .bind(auth.user_id)
        .bind(fam)
        .execute(&mut *tx)
        .await?;
    } else {
        sqlx::query(
            "UPDATE refresh_tokens SET revoked_at = now() WHERE user_id = $1 AND revoked_at IS NULL",
        )
        .bind(auth.user_id)
        .execute(&mut *tx)
        .await?;
    }

    state.mailer.enqueue(&mut *tx, &alert_email).await?;
    tx.commit().await?;
    state.mailer.notify_worker();

    log_audit_event(
        &state.pool,
        Some(auth.user_id),
        "password_changed",
        &meta,
        serde_json::json!({ "otherSessionsRevoked": true }),
    )
    .await;

    Ok((
        StatusCode::OK,
        Json(serde_json::json!({
            "updated": true,
            "message": "Senha atualizada e outras sessões encerradas."
        })),
    ))
}

pub async fn request_email_change(
    State(state): State<AppState>,
    auth: AuthUser,
    Json(input): Json<RequestEmailChangeInput>,
) -> AppResult<impl IntoResponse> {
    let new_email = require_valid_email_format(&input.new_email)?;
    let Some(user_row) = fetch_user_by_id(&state.pool, auth.user_id).await? else {
        return Err(AppError::unauthorized("Conta não encontrada."));
    };

    if !verify_password(&input.current_password, &user_row.password_hash) {
        return Err(AppError::unauthorized("Senha atual incorreta."));
    }

    if user_row.email.eq_ignore_ascii_case(&new_email) {
        return Err(AppError::validation(
            "Informe um endereço de e-mail diferente do atual.",
            Some("newEmail"),
        ));
    }

    let conflict: Option<(Uuid,)> = sqlx::query_as(
        "SELECT id FROM users WHERE LOWER(email) = $1 AND id <> $2 AND deleted_at IS NULL",
    )
    .bind(&new_email)
    .bind(auth.user_id)
    .fetch_optional(&state.pool)
    .await?;

    if conflict.is_some() {
        return Err(AppError::conflict(
            "EMAIL_ALREADY_EXISTS",
            "Este e-mail já está em uso por outra conta.",
        ));
    }

    enforce_challenge_rate_limit(&state.pool, &new_email, EmailType::EmailChange.as_str()).await?;

    sqlx::query("UPDATE users SET pending_email = $2, updated_at = now() WHERE id = $1")
        .bind(auth.user_id)
        .bind(&new_email)
        .execute(&state.pool)
        .await?;

    create_and_enqueue_otp_challenge(
        &state,
        auth.user_id,
        &new_email,
        &user_row.display_name,
        EmailType::EmailChange,
    )
    .await?;

    Ok((
        StatusCode::OK,
        Json(ChallengeSentResponse {
            sent: true,
            cooldown_seconds: OTP_RESEND_COOLDOWN_SECS,
            expires_in_seconds: OTP_TTL_MINUTES * 60,
            message: format!("Enviamos um código de 6 dígitos para {new_email}."),
        }),
    ))
}

pub async fn confirm_email_change(
    State(state): State<AppState>,
    headers: HeaderMap,
    jar: CookieJar,
    auth: AuthUser,
    Json(input): Json<ConfirmEmailChangeInput>,
) -> AppResult<impl IntoResponse> {
    let code = normalize_otp_code(&input.code)?;
    let Some(user_row) = fetch_user_by_id(&state.pool, auth.user_id).await? else {
        return Err(AppError::unauthorized("Conta não encontrada."));
    };

    let Some(pending) = user_row.pending_email.clone() else {
        return Err(AppError::bad_request(
            "NO_PENDING_EMAIL",
            "Não há nenhuma troca de e-mail pendente.",
        ));
    };

    let pending_lower = pending.trim().to_lowercase();
    let challenge = verify_and_consume_otp_challenge(
        &state,
        &pending_lower,
        EmailType::EmailChange.as_str(),
        &code,
    )
    .await?;

    if challenge.user_id != Some(auth.user_id) {
        return Err(AppError::forbidden(
            "Este código não pertence à sua conta.",
        ));
    }

    let conflict: Option<(Uuid,)> = sqlx::query_as(
        "SELECT id FROM users WHERE LOWER(email) = $1 AND id <> $2 AND deleted_at IS NULL",
    )
    .bind(&pending_lower)
    .bind(auth.user_id)
    .fetch_optional(&state.pool)
    .await?;

    if conflict.is_some() {
        return Err(AppError::conflict(
            "EMAIL_ALREADY_EXISTS",
            "Este e-mail já está em uso por outra conta.",
        ));
    }

    sqlx::query(
        r#"
        UPDATE users
        SET email = $2,
            pending_email = NULL,
            email_verified_at = now(),
            updated_at = now()
        WHERE id = $1 AND deleted_at IS NULL
        "#,
    )
    .bind(auth.user_id)
    .bind(&pending_lower)
    .execute(&state.pool)
    .await?;

    let meta = extract_client_meta(&headers);
    log_audit_event(
        &state.pool,
        Some(auth.user_id),
        "email_changed",
        &meta,
        serde_json::json!({}),
    )
    .await;

    let Some(updated_row) = fetch_user_by_id(&state.pool, auth.user_id).await? else {
        return Err(AppError::unauthorized("Conta não encontrada."));
    };

    let family_id = resolve_current_family_id(&state.pool, &jar)
        .await
        .unwrap_or_else(Uuid::now_v7);

    // Issue updated JWT carrying the new email claim
    let (new_jar, body) =
        issue_session(&state, &state.pool, AuthUserDto::from(&updated_row), family_id, &meta, None).await?;
    Ok((StatusCode::OK, new_jar, Json(body)))
}

pub async fn list_sessions(
    State(state): State<AppState>,
    jar: CookieJar,
    auth: AuthUser,
) -> AppResult<impl IntoResponse> {
    let current_family = resolve_current_family_id(&state.pool, &jar).await;

    let rows: Vec<ActiveSessionRow> = sqlx::query_as(
        r#"
        SELECT DISTINCT ON (family_id)
               family_id, user_agent, ip_prefix, created_at, last_used_at, expires_at
        FROM refresh_tokens
        WHERE user_id = $1
          AND revoked_at IS NULL
          AND expires_at > now()
        ORDER BY family_id, last_used_at DESC
        "#,
    )
    .bind(auth.user_id)
    .fetch_all(&state.pool)
    .await?;

    let mut sessions: Vec<SessionItemDto> = rows
        .into_iter()
        .map(|r| SessionItemDto {
            is_current: current_family == Some(r.family_id),
            family_id: r.family_id,
            device_label: format_device_label(r.user_agent.as_deref()),
            ip_prefix: r.ip_prefix,
            created_at: r.created_at,
            last_used_at: r.last_used_at,
            expires_at: r.expires_at,
        })
        .collect();

    sessions.sort_by(|a, b| {
        b.is_current
            .cmp(&a.is_current)
            .then_with(|| b.last_used_at.cmp(&a.last_used_at))
    });

    Ok((
        StatusCode::OK,
        Json(serde_json::json!({ "sessions": sessions })),
    ))
}

pub async fn revoke_session(
    State(state): State<AppState>,
    headers: HeaderMap,
    auth: AuthUser,
    Path(family_id): Path<Uuid>,
) -> AppResult<impl IntoResponse> {
    let res = sqlx::query(
        r#"
        UPDATE refresh_tokens
        SET revoked_at = now()
        WHERE user_id = $1 AND family_id = $2 AND revoked_at IS NULL
        "#,
    )
    .bind(auth.user_id)
    .bind(family_id)
    .execute(&state.pool)
    .await?;

    if res.rows_affected() > 0 {
        let meta = extract_client_meta(&headers);
        log_audit_event(
            &state.pool,
            Some(auth.user_id),
            "sessions_revoked",
            &meta,
            serde_json::json!({ "scope": "single", "familyId": family_id }),
        )
        .await;
    }

    Ok(StatusCode::NO_CONTENT)
}

pub async fn revoke_other_sessions(
    State(state): State<AppState>,
    headers: HeaderMap,
    jar: CookieJar,
    auth: AuthUser,
) -> AppResult<impl IntoResponse> {
    let current_family = resolve_current_family_id(&state.pool, &jar).await;

    let affected = if let Some(fam) = current_family {
        sqlx::query(
            r#"
            UPDATE refresh_tokens
            SET revoked_at = now()
            WHERE user_id = $1 AND family_id <> $2 AND revoked_at IS NULL
            "#,
        )
        .bind(auth.user_id)
        .bind(fam)
        .execute(&state.pool)
        .await?
        .rows_affected()
    } else {
        sqlx::query(
            "UPDATE refresh_tokens SET revoked_at = now() WHERE user_id = $1 AND revoked_at IS NULL",
        )
        .bind(auth.user_id)
        .execute(&state.pool)
        .await?
        .rows_affected()
    };

    let meta = extract_client_meta(&headers);
    log_audit_event(
        &state.pool,
        Some(auth.user_id),
        "sessions_revoked",
        &meta,
        serde_json::json!({ "scope": "others", "revokedCount": affected }),
    )
    .await;

    Ok((
        StatusCode::OK,
        Json(serde_json::json!({ "revokedCount": affected })),
    ))
}

pub async fn refresh(
    State(state): State<AppState>,
    headers: HeaderMap,
    jar: CookieJar,
) -> AppResult<impl IntoResponse> {
    let Some(cookie) = jar.get(REFRESH_COOKIE_NAME) else {
        return Err(AppError::unauthorized(
            "Sessão encerrada. Faça login novamente.",
        ));
    };
    let token_hash = sha256_hex(cookie.value());

    // The row lock serializes concurrent exchanges of the same token (two tabs, or a retry).
    let mut tx = state.pool.begin().await?;
    let row: Option<RefreshTokenRow> = sqlx::query_as(
        r#"
        SELECT id, user_id, family_id, expires_at, revoked_at, rotated_at,
               created_at, user_agent, ip_prefix
        FROM refresh_tokens
        WHERE token_hash = $1
        FOR UPDATE
        "#,
    )
    .bind(&token_hash)
    .fetch_optional(&mut *tx)
    .await?;

    let Some(RefreshTokenRow {
        id: token_id,
        user_id,
        family_id,
        expires_at,
        revoked_at,
        rotated_at,
        created_at,
        user_agent: prev_ua,
        ip_prefix: prev_ip,
    }) = row
    else {
        return Err(AppError::unauthorized(
            "Sessão inválida. Faça login novamente.",
        ));
    };

    let mut meta = extract_client_meta(&headers);
    if meta.user_agent.is_none() {
        meta.user_agent = prev_ua;
    }
    if meta.ip_prefix.is_none() {
        meta.ip_prefix = prev_ip;
    }

    // Reuse detection: an exchanged token replayed revokes the whole family. The exception is a lost
    // response: right after the exchange, while no newer token of the family was ever used.
    if revoked_at.is_some() {
        let recent = rotated_at
            .is_some_and(|at| Utc::now() - at < Duration::seconds(REFRESH_RETRY_WINDOW_SECONDS));
        let is_retry = recent
            && sqlx::query_scalar::<_, bool>(
                r#"
                SELECT EXISTS (
                    SELECT 1 FROM refresh_tokens WHERE family_id = $1 AND revoked_at IS NULL
                ) AND NOT EXISTS (
                    SELECT 1 FROM refresh_tokens
                    WHERE family_id = $1 AND created_at > $2 AND rotated_at IS NOT NULL
                )
                "#,
            )
            .bind(family_id)
            .bind(created_at)
            .fetch_one(&mut *tx)
            .await?;

        sqlx::query(
            "UPDATE refresh_tokens SET revoked_at = now() WHERE family_id = $1 AND revoked_at IS NULL",
        )
        .bind(family_id)
        .execute(&mut *tx)
        .await?;

        if !is_retry {
            tx.commit().await?;
            log_audit_event(
                &state.pool,
                Some(user_id),
                "session_reuse_detected",
                &meta,
                serde_json::json!({ "familyId": family_id }),
            )
            .await;
            return Err(AppError::unauthorized(
                "Sessão revogada por segurança. Entre novamente.",
            ));
        }
    }

    if expires_at < Utc::now() {
        return Err(AppError::unauthorized("Sessão expirada. Entre novamente."));
    }

    // Revoke current token before issuing rotated replacement
    sqlx::query(
        r#"
        UPDATE refresh_tokens
        SET revoked_at = COALESCE(revoked_at, now()), rotated_at = COALESCE(rotated_at, now())
        WHERE id = $1
        "#,
    )
    .bind(token_id)
    .execute(&mut *tx)
    .await?;

    let Some(user_row) = fetch_user_by_id(&mut *tx, user_id).await? else {
        return Err(AppError::unauthorized("Conta não encontrada."));
    };

    let (new_jar, body) = issue_session(
        &state,
        &mut *tx,
        AuthUserDto::from(&user_row),
        family_id,
        &meta,
        None,
    )
    .await?;
    tx.commit().await?;

    Ok((StatusCode::OK, new_jar, Json(body)))
}

pub async fn logout(State(state): State<AppState>, jar: CookieJar) -> AppResult<impl IntoResponse> {
    if let Some(cookie) = jar.get(REFRESH_COOKIE_NAME) {
        let token_hash = sha256_hex(cookie.value());
        let fam: Option<(Uuid,)> =
            sqlx::query_as("SELECT family_id FROM refresh_tokens WHERE token_hash = $1")
                .bind(&token_hash)
                .fetch_optional(&state.pool)
                .await?;
        if let Some((family_id,)) = fam {
            let _ = sqlx::query(
                "UPDATE refresh_tokens SET revoked_at = now() WHERE family_id = $1 AND revoked_at IS NULL",
            )
            .bind(family_id)
            .execute(&state.pool)
            .await;
        }
    }

    let cleared = jar.add(clear_refresh_cookie(state.config.cookie_secure));
    Ok((StatusCode::NO_CONTENT, cleared))
}

#[derive(Debug, Deserialize)]
pub struct ExportQuery {
    pub format: Option<String>,
}

/// F35 — Exportação completa LGPD (JSON ou CSV)
pub async fn export_account(
    State(state): State<AppState>,
    auth: AuthUser,
    Query(query): Query<ExportQuery>,
) -> AppResult<Response> {
    let format = query.format.as_deref().unwrap_or("json").to_lowercase();

    let entries: Vec<ExportDiaryRow> = sqlx::query_as(
        r#"
        SELECT log_date, food_name_snap, serving_label, grams_total, kcal, protein_g, carbs_g, fat_g
        FROM diary_entries
        WHERE user_id = $1 AND deleted_at IS NULL
        ORDER BY log_date DESC, created_at ASC
        "#,
    )
    .bind(auth.user_id)
    .fetch_all(&state.pool)
    .await?;

    if format == "csv" {
        let mut out =
            String::from("data,alimento,porcao,gramas,kcal,proteina_g,carbo_g,gordura_g\n");
        for e in entries {
            let safe_name = e.food_name_snap.replace('"', "\"\"");
            let safe_srv = e.serving_label.replace('"', "\"\"");
            out.push_str(&format!(
                "{},\"{}\",\"{}\",{},{},{},{},{}\n",
                e.log_date,
                safe_name,
                safe_srv,
                e.grams_total,
                e.kcal,
                e.protein_g,
                e.carbs_g,
                e.fat_g
            ));
        }
        let mut res = (StatusCode::OK, out).into_response();
        res.headers_mut().insert(
            CONTENT_TYPE,
            HeaderValue::from_static("text/csv; charset=utf-8"),
        );
        res.headers_mut().insert(
            CONTENT_DISPOSITION,
            HeaderValue::from_static("attachment; filename=\"grandfit-dados.csv\""),
        );
        return Ok(res);
    }

    let weights: Vec<(
        chrono::NaiveDate,
        rust_decimal::Decimal,
        Option<rust_decimal::Decimal>,
        Option<rust_decimal::Decimal>,
    )> = sqlx::query_as(
        "SELECT log_date, weight_kg, waist_cm, body_fat_pct FROM weight_logs WHERE user_id = $1 ORDER BY log_date DESC",
    )
    .bind(auth.user_id)
    .fetch_all(&state.pool)
    .await?;

    let workout_routines: Vec<(Uuid, String, Option<String>, Vec<i16>)> = sqlx::query_as(
        "SELECT id, name, description, weekdays FROM workout_routines WHERE user_id = $1 AND deleted_at IS NULL ORDER BY position ASC",
    )
    .bind(auth.user_id)
    .fetch_all(&state.pool)
    .await?;

    #[derive(sqlx::FromRow)]
    struct ExportWorkoutSessionRow {
        id: Uuid,
        log_date: chrono::NaiveDate,
        title: String,
        duration_sec: Option<i32>,
        total_volume_kg: rust_decimal::Decimal,
        total_sets: i16,
        kcal_burned: i32,
    }

    let workout_sessions: Vec<ExportWorkoutSessionRow> = sqlx::query_as(
        "SELECT id, log_date, title, duration_sec, total_volume_kg, total_sets, kcal_burned FROM workout_sessions WHERE user_id = $1 AND deleted_at IS NULL ORDER BY log_date DESC",
    )
    .bind(auth.user_id)
    .fetch_all(&state.pool)
    .await?;

    let workout_prs: Vec<(
        String,
        Option<rust_decimal::Decimal>,
        Option<rust_decimal::Decimal>,
    )> = sqlx::query_as(
        r#"
        SELECT e.name_pt, s.best_weight_kg, s.best_1rm_kg
        FROM user_exercise_stats s
        JOIN workout_exercises e ON e.id = s.exercise_id
        WHERE s.user_id = $1 AND (s.best_weight_kg IS NOT NULL OR s.best_1rm_kg IS NOT NULL)
        ORDER BY s.best_1rm_kg DESC NULLS LAST
        "#,
    )
    .bind(auth.user_id)
    .fetch_all(&state.pool)
    .await?;

    let workout_prefs = crate::modules::workouts::load_prefs(&state, auth.user_id).await?;

    let payload = serde_json::json!({
        "exportedAt": Utc::now().to_rfc3339(),
        "user": { "id": auth.user_id, "email": auth.email },
        "diaryEntries": entries.into_iter().map(|e| serde_json::json!({
            "date": e.log_date, "food": e.food_name_snap, "serving": e.serving_label,
            "grams": e.grams_total, "kcal": e.kcal,
            "proteinG": e.protein_g, "carbsG": e.carbs_g, "fatG": e.fat_g
        })).collect::<Vec<_>>(),
        "weights": weights.into_iter().map(|(d, w, waist, bf)| serde_json::json!({
            "date": d, "weightKg": w, "waistCm": waist, "bodyFatPct": bf
        })).collect::<Vec<_>>(),
        "workoutPrefs": workout_prefs,
        "workoutRoutines": workout_routines.into_iter().map(|(id, name, desc, weekdays)| serde_json::json!({
            "id": id, "name": name, "description": desc, "weekdays": weekdays
        })).collect::<Vec<_>>(),
        "workoutSessions": workout_sessions.into_iter().map(|s| serde_json::json!({
            "id": s.id, "date": s.log_date, "title": s.title, "durationSec": s.duration_sec,
            "totalVolumeKg": s.total_volume_kg, "totalSets": s.total_sets, "kcalBurned": s.kcal_burned
        })).collect::<Vec<_>>(),
        "workoutPrs": workout_prs.into_iter().map(|(name, bw, b1)| serde_json::json!({
            "exercise": name, "bestWeightKg": bw, "best1rmKg": b1
        })).collect::<Vec<_>>()
    });

    Ok((StatusCode::OK, Json(payload)).into_response())
}

/// F35 — Exclusão definitiva da conta (LGPD)
pub async fn delete_account(
    State(state): State<AppState>,
    auth: AuthUser,
    jar: CookieJar,
) -> AppResult<impl IntoResponse> {
    // Estes dados apontam para refeições, alimentos e exercícios da própria conta, e o banco não
    // deixa apagar o que ainda está em uso: saem primeiro, na ordem de dependência.
    let mut tx = state.pool.begin().await?;
    for sql in [
        "DELETE FROM diary_entries WHERE user_id = $1",
        "DELETE FROM user_recipes WHERE user_id = $1",
        "DELETE FROM workout_sessions WHERE user_id = $1",
        "DELETE FROM workout_routines WHERE user_id = $1",
        "DELETE FROM foods WHERE created_by = $1 AND source = 'private'",
        "DELETE FROM email_outbox WHERE LOWER(recipient_email) = (SELECT LOWER(email) FROM users WHERE id = $1)",
        "DELETE FROM users WHERE id = $1",
    ] {
        sqlx::query(sql).bind(auth.user_id).execute(&mut *tx).await?;
    }
    tx.commit().await?;

    let cleared = jar.add(clear_refresh_cookie(state.config.cookie_secure));
    Ok((StatusCode::NO_CONTENT, cleared))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn otp_hmac_is_domain_separated_and_constant_time() {
        let id = Uuid::now_v7();
        let secret = "unit_test_secret_at_least_32_characters_long";
        let h1 = compute_otp_hmac_hex(secret, id, "verify_email", "a@b.com", "123456").ok();
        let h2 = compute_otp_hmac_hex(secret, id, "verify_email", "a@b.com", "123456").ok();
        let h3 = compute_otp_hmac_hex(secret, id, "password_reset", "a@b.com", "123456").ok();
        let h4 = compute_otp_hmac_hex(secret, id, "verify_email", "a@b.com", "123457").ok();

        assert!(h1.is_some());
        assert_eq!(h1, h2);
        assert_ne!(h1, h3);
        assert_ne!(h1, h4);
        if let (Some(a), Some(b), Some(c)) = (h1, h2, h4) {
            assert!(constant_time_hex_eq(&a, &b));
            assert!(!constant_time_hex_eq(&a, &c));
        }
    }

    #[test]
    fn ip_anonymization_and_device_label_work() {
        assert_eq!(anonymize_ip("203.0.113.42").as_deref(), Some("203.0.113.x"));
        assert_eq!(
            format_device_label(Some("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0) Safari/604.1")),
            "iPhone · Safari"
        );
        assert_eq!(
            format_device_label(Some("Mozilla/5.0 (Linux; Android 15) Chrome/131.0")),
            "Android · Chrome"
        );
    }
}

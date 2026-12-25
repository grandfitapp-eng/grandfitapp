use std::env;
use std::time::Duration;

use anyhow::{Context, Result};

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum EmailProviderKind {
    Smtp,
    Resend,
    Log,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum SmtpTlsMode {
    None,
    StartTls,
    Tls,
}

#[derive(Debug, Clone)]
pub struct EmailConfig {
    pub provider: EmailProviderKind,
    pub from: String,
    pub reply_to: Option<String>,
    pub app_public_url: String,
    pub smtp_host: String,
    pub smtp_port: u16,
    pub smtp_username: Option<String>,
    pub smtp_password: Option<String>,
    pub smtp_tls_mode: SmtpTlsMode,
    pub resend_api_key: Option<String>,
    pub resend_api_url: String,
}

/// Chaves VAPID do Web Push. Ausentes, os lembretes ficam sem envio e a API informa isso ao app.
#[derive(Clone)]
pub struct PushConfig {
    /// Chave privada P-256 (32 bytes) em base64url sem preenchimento.
    pub vapid_private_key: String,
    /// Contato exigido pelo RFC 8292 (`mailto:` ou `https:`).
    pub vapid_subject: String,
}

impl std::fmt::Debug for PushConfig {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("PushConfig")
            .field("vapid_private_key", &"[oculta]")
            .field("vapid_subject", &self.vapid_subject)
            .finish()
    }
}

#[derive(Debug, Clone)]
pub struct Config {
    pub api_host: String,
    pub api_port: u16,
    pub database_url: String,
    pub meili_url: String,
    pub meili_master_key: String,
    pub jwt_secret: String,
    pub jwt_access_ttl_seconds: i64,
    pub refresh_token_ttl_days: i64,
    pub cookie_secure: bool,
    pub cors_allowed_origins: Vec<String>,
    pub off_base_url: String,
    pub off_user_agent: String,
    pub off_timeout: Duration,
    pub off_max_concurrency: usize,
    pub email: EmailConfig,
    pub push: Option<PushConfig>,
}

impl Config {
    pub fn from_env() -> Result<Self> {
        let _ = dotenvy::dotenv();

        let api_host = env::var("API_HOST").unwrap_or_else(|_| "0.0.0.0".to_string());
        let api_port = env::var("API_PORT")
            .unwrap_or_else(|_| "8080".to_string())
            .parse::<u16>()
            .context("API_PORT inválido")?;

        let database_url = env::var("DATABASE_URL")
            .context("DATABASE_URL não definida no ambiente")?;
        let meili_url = env::var("MEILI_URL")
            .unwrap_or_else(|_| "http://127.0.0.1:7700".to_string());
        let meili_master_key = env::var("MEILI_MASTER_KEY")
            .unwrap_or_else(|_| "grandfit_meili_dev_master_key_32chars".to_string());

        let jwt_secret = env::var("JWT_SECRET")
            .context("JWT_SECRET não definida no ambiente")?;
        if jwt_secret.len() < 32 {
            anyhow::bail!("JWT_SECRET deve ter pelo menos 32 caracteres");
        }

        let jwt_access_ttl_seconds = env::var("JWT_ACCESS_TTL_SECONDS")
            .unwrap_or_else(|_| "900".to_string())
            .parse::<i64>()
            .context("JWT_ACCESS_TTL_SECONDS inválido")?;
        let refresh_token_ttl_days = env::var("REFRESH_TOKEN_TTL_DAYS")
            .unwrap_or_else(|_| "30".to_string())
            .parse::<i64>()
            .context("REFRESH_TOKEN_TTL_DAYS inválido")?;

        let cookie_secure = env::var("COOKIE_SECURE")
            .map(|v| v.eq_ignore_ascii_case("true") || v == "1")
            .unwrap_or(false);

        let cors_allowed_origins = env::var("CORS_ALLOWED_ORIGINS")
            .unwrap_or_else(|_| "http://localhost:5173,http://127.0.0.1:5173".to_string())
            .split(',')
            .map(str::trim)
            .filter(|s| !s.is_empty())
            .map(ToOwned::to_owned)
            .collect();

        let off_base_url = env::var("OFF_BASE_URL")
            .unwrap_or_else(|_| "https://world.openfoodfacts.org".to_string());
        let off_user_agent = env::var("OFF_USER_AGENT")
            .unwrap_or_else(|_| "GrandFit/0.1 (https://grandfit.app)".to_string());
        let off_timeout_ms = env::var("OFF_TIMEOUT_MS")
            .unwrap_or_else(|_| "3000".to_string())
            .parse::<u64>()
            .unwrap_or(3000);
        let off_max_concurrency = env::var("OFF_MAX_CONCURRENCY")
            .unwrap_or_else(|_| "10".to_string())
            .parse::<usize>()
            .unwrap_or(10)
            .clamp(1, 32);

        let email_provider = match env::var("EMAIL_PROVIDER")
            .unwrap_or_else(|_| "smtp".to_string())
            .trim()
            .to_lowercase()
            .as_str()
        {
            "resend" => EmailProviderKind::Resend,
            "log" => EmailProviderKind::Log,
            _ => EmailProviderKind::Smtp,
        };

        let email_from = env::var("EMAIL_FROM")
            .ok()
            .map(|v| v.trim().to_string())
            .filter(|v| !v.is_empty())
            .unwrap_or_else(|| "GrandFit <ola@grandfit.app>".to_string());

        let email_reply_to = env::var("EMAIL_REPLY_TO")
            .ok()
            .map(|v| v.trim().to_string())
            .filter(|v| !v.is_empty())
            .or_else(|| Some("suporte@grandfit.app".to_string()));

        let app_public_url = env::var("APP_PUBLIC_URL")
            .ok()
            .map(|v| v.trim().trim_end_matches('/').to_string())
            .filter(|v| !v.is_empty())
            .unwrap_or_else(|| "http://localhost:5173".to_string());

        let smtp_host = env::var("SMTP_HOST")
            .ok()
            .map(|v| v.trim().to_string())
            .filter(|v| !v.is_empty())
            .unwrap_or_else(|| "127.0.0.1".to_string());

        let smtp_port = env::var("SMTP_PORT")
            .unwrap_or_else(|_| "1026".to_string())
            .parse::<u16>()
            .context("SMTP_PORT inválido")?;

        let smtp_username = env::var("SMTP_USERNAME")
            .ok()
            .map(|v| v.trim().to_string())
            .filter(|v| !v.is_empty());

        let smtp_password = env::var("SMTP_PASSWORD")
            .ok()
            .filter(|v| !v.is_empty());

        let smtp_tls_mode = match env::var("SMTP_TLS_MODE")
            .unwrap_or_else(|_| "none".to_string())
            .trim()
            .to_lowercase()
            .as_str()
        {
            "starttls" => SmtpTlsMode::StartTls,
            "tls" | "smtps" => SmtpTlsMode::Tls,
            _ => SmtpTlsMode::None,
        };

        let resend_api_key = env::var("RESEND_API_KEY")
            .ok()
            .map(|v| v.trim().to_string())
            .filter(|v| !v.is_empty());

        let resend_api_url = env::var("RESEND_API_URL")
            .ok()
            .map(|v| v.trim().trim_end_matches('/').to_string())
            .filter(|v| !v.is_empty())
            .unwrap_or_else(|| "https://api.resend.com".to_string());

        let email = EmailConfig {
            provider: email_provider,
            from: email_from,
            reply_to: email_reply_to,
            app_public_url,
            smtp_host,
            smtp_port,
            smtp_username,
            smtp_password,
            smtp_tls_mode,
            resend_api_key,
            resend_api_url,
        };

        let push = env::var("VAPID_PRIVATE_KEY")
            .ok()
            .map(|v| v.trim().to_string())
            .filter(|v| !v.is_empty())
            .map(|vapid_private_key| PushConfig {
                vapid_private_key,
                vapid_subject: env::var("VAPID_SUBJECT")
                    .ok()
                    .map(|v| v.trim().to_string())
                    .filter(|v| !v.is_empty())
                    .unwrap_or_else(|| email.app_public_url.clone()),
            });

        Ok(Self {
            api_host,
            api_port,
            database_url,
            meili_url,
            meili_master_key,
            jwt_secret,
            jwt_access_ttl_seconds,
            refresh_token_ttl_days,
            cookie_secure,
            cors_allowed_origins,
            off_base_url,
            off_user_agent,
            off_timeout: Duration::from_millis(off_timeout_ms),
            off_max_concurrency,
            email,
            push,
        })
    }
}

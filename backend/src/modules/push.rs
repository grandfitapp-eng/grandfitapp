//! Lembretes por notificação (Web Push): assinatura do aparelho, criptografia e agendador.
//!
//! Segue RFC 8291 (criptografia do conteúdo), RFC 8188 (`aes128gcm`) e RFC 8292 (VAPID).

use std::sync::Arc;
use std::time::Duration;

use aes_gcm::aead::{Aead, KeyInit};
use aes_gcm::{Aes128Gcm, Nonce};
use anyhow::{Context, anyhow};
use axum::Json;
use axum::extract::State;
use axum::http::StatusCode;
use base64::Engine;
use base64::engine::general_purpose::URL_SAFE_NO_PAD;
use chrono::{NaiveDate, Utc};
use hkdf::Hkdf;
use p256::ecdsa::signature::Signer;
use p256::ecdsa::{Signature, SigningKey};
use p256::elliptic_curve::sec1::ToEncodedPoint;
use p256::{PublicKey, SecretKey};
use rand::RngCore;
use rand::rngs::OsRng;
use serde::{Deserialize, Serialize};
use sha2::Sha256;
use sqlx::{FromRow, PgPool};
use tokio::task::JoinSet;
use uuid::Uuid;

use crate::config::PushConfig;
use crate::error::{AppError, AppResult};
use crate::modules::auth::AuthUser;
use crate::state::AppState;

const RECORD_SIZE: u32 = 4096;
const PUSH_TTL_SECONDS: u32 = 1800;
const CONFIRMATION_RETRIES: u32 = 3;
const CONFIRMATION_RETRY_DELAY: Duration = Duration::from_secs(2);
const VAPID_TOKEN_HOURS: i64 = 12;
const MAX_DEVICES_PER_USER: i64 = 10;
const MAX_PARALLEL_SENDS: usize = 16;

/// Serviços de push dos navegadores. O endereço vem do cliente, então só estes destinos são
/// aceitos: sem a lista, qualquer conta poderia fazer o servidor chamar um endereço interno.
const PUSH_HOSTS: &[&str] = &["fcm.googleapis.com", "jmt17.google.com"];
const PUSH_HOST_SUFFIXES: &[&str] = &[
    ".push.services.mozilla.com",
    ".push.apple.com",
    ".notify.windows.com",
];

#[derive(Debug, thiserror::Error)]
pub enum PushError {
    /// O navegador cancelou a assinatura: ela deve ser apagada.
    #[error("assinatura de push expirada")]
    Gone,
    #[error("falha temporária no serviço de push: {0}")]
    Transient(String),
    #[error("falha permanente no envio de push: {0}")]
    Permanent(String),
}

#[derive(Debug, Clone, FromRow)]
pub struct PushTarget {
    pub endpoint: String,
    pub p256dh: String,
    pub auth: String,
}

#[derive(Debug, Serialize)]
pub struct PushMessage<'a> {
    pub title: &'a str,
    pub body: &'a str,
    pub tag: &'a str,
    pub url: &'a str,
}

struct Vapid {
    signing_key: SigningKey,
    public_key: String,
    subject: String,
}

#[derive(Clone)]
pub struct PushSender {
    http: reqwest::Client,
    vapid: Arc<Vapid>,
}

impl PushSender {
    pub fn new(config: &PushConfig) -> anyhow::Result<Self> {
        let raw = URL_SAFE_NO_PAD
            .decode(config.vapid_private_key.trim_end_matches('='))
            .context("VAPID_PRIVATE_KEY não é base64url válido")?;
        let secret = SecretKey::from_slice(&raw)
            .map_err(|_| anyhow!("VAPID_PRIVATE_KEY não é uma chave P-256 de 32 bytes"))?;
        let public_key = URL_SAFE_NO_PAD.encode(uncompressed(&secret.public_key()));
        let http = reqwest::Client::builder()
            .timeout(Duration::from_secs(10))
            .redirect(reqwest::redirect::Policy::none())
            .build()
            .context("falha ao criar cliente HTTP de push")?;
        Ok(Self {
            http,
            vapid: Arc::new(Vapid {
                signing_key: SigningKey::from(secret),
                public_key,
                subject: config.vapid_subject.clone(),
            }),
        })
    }

    pub fn public_key(&self) -> &str {
        &self.vapid.public_key
    }

    pub async fn send(
        &self,
        target: &PushTarget,
        message: &PushMessage<'_>,
    ) -> Result<(), PushError> {
        let plaintext =
            serde_json::to_vec(message).map_err(|e| PushError::Permanent(e.to_string()))?;
        let mut salt = [0u8; 16];
        OsRng.fill_bytes(&mut salt);
        let body = encrypt(target, &plaintext, &SecretKey::random(&mut OsRng), &salt)
            .map_err(|e| PushError::Permanent(e.to_string()))?;
        let authorization = self
            .authorization(&target.endpoint)
            .map_err(|e| PushError::Permanent(e.to_string()))?;

        let response = self
            .http
            .post(&target.endpoint)
            .header("Authorization", authorization)
            .header("Content-Encoding", "aes128gcm")
            .header("Content-Type", "application/octet-stream")
            .header("TTL", PUSH_TTL_SECONDS)
            .header("Urgency", "high")
            .body(body)
            .send()
            .await
            // `without_url`: o endereço da assinatura é um segredo do aparelho e não vai para o log.
            .map_err(|e| PushError::Transient(e.without_url().to_string()))?;

        match response.status().as_u16() {
            200..=299 => Ok(()),
            404 | 410 => Err(PushError::Gone),
            code @ (408 | 429 | 500..=599) => Err(PushError::Transient(format!("HTTP {code}"))),
            code => Err(PushError::Permanent(format!("HTTP {code}"))),
        }
    }

    fn authorization(&self, endpoint: &str) -> anyhow::Result<String> {
        let audience = reqwest::Url::parse(endpoint)?.origin().ascii_serialization();
        let claims = serde_json::json!({
            "aud": audience,
            "exp": (Utc::now() + chrono::Duration::hours(VAPID_TOKEN_HOURS)).timestamp(),
            "sub": self.vapid.subject,
        });
        let unsigned = format!(
            "{}.{}",
            URL_SAFE_NO_PAD.encode(br#"{"typ":"JWT","alg":"ES256"}"#),
            URL_SAFE_NO_PAD.encode(claims.to_string())
        );
        let signature: Signature = self.vapid.signing_key.sign(unsigned.as_bytes());
        Ok(format!(
            "vapid t={unsigned}.{}, k={}",
            URL_SAFE_NO_PAD.encode(signature.to_bytes()),
            self.vapid.public_key
        ))
    }

    pub fn spawn_background_worker(self, pool: PgPool) {
        tokio::spawn(async move {
            let mut interval = tokio::time::interval(Duration::from_secs(30));
            interval.set_missed_tick_behavior(tokio::time::MissedTickBehavior::Skip);
            loop {
                interval.tick().await;
                if let Err(err) = self.deliver_due_reminders(&pool).await {
                    tracing::warn!(error = %err, "falha ao processar lembretes");
                }
            }
        });
    }

    /// Envia os lembretes cujo horário local chegou nos últimos 10 minutos. Devolve quantos saíram.
    pub async fn deliver_due_reminders(&self, pool: &PgPool) -> AppResult<usize> {
        sqlx::query("DELETE FROM reminder_deliveries WHERE created_at < now() - INTERVAL '7 days'")
            .execute(pool)
            .await?;

        // A inserção reserva o envio antes da chamada de rede. Um lembrete ou aparelho criado
        // depois do horário de hoje só vale a partir da próxima ocorrência.
        let due: Vec<DueReminder> = sqlx::query_as(
            r#"
            WITH due AS (
                SELECT s.id AS subscription_id, r.id AS reminder_id, l.ts::date AS local_date
                FROM push_subscriptions s
                JOIN user_reminders r ON r.user_id = s.user_id AND r.enabled
                CROSS JOIN LATERAL (SELECT now() AT TIME ZONE s.timezone AS ts) l
                CROSS JOIN LATERAL (SELECT l.ts::date + r.time_hhmm::time AS at) o
                WHERE l.ts >= o.at
                  AND l.ts < o.at + INTERVAL '10 minutes'
                  AND (r.days_mask = 'all'
                       OR (r.days_mask = 'weekdays' AND EXTRACT(ISODOW FROM l.ts) < 6)
                       OR (r.days_mask = 'weekends' AND EXTRACT(ISODOW FROM l.ts) >= 6))
                  AND GREATEST(r.created_at, s.created_at) <= o.at AT TIME ZONE s.timezone
            ), claimed AS (
                INSERT INTO reminder_deliveries (subscription_id, reminder_id, local_date)
                SELECT subscription_id, reminder_id, local_date FROM due
                ON CONFLICT DO NOTHING
                RETURNING subscription_id, reminder_id, local_date
            )
            SELECT c.subscription_id, c.reminder_id, c.local_date, r.meal_name,
                   s.endpoint, s.p256dh, s.auth
            FROM claimed c
            JOIN push_subscriptions s ON s.id = c.subscription_id
            JOIN user_reminders r ON r.id = c.reminder_id
            "#,
        )
        .fetch_all(pool)
        .await?;

        let mut sent = 0usize;
        let mut tasks: JoinSet<AppResult<bool>> = JoinSet::new();
        for reminder in due {
            if tasks.len() >= MAX_PARALLEL_SENDS
                && let Some(done) = tasks.join_next().await
            {
                sent += usize::from(flatten_send(done));
            }
            let (sender, pool) = (self.clone(), pool.clone());
            tasks.spawn(async move { sender.deliver_one(&pool, &reminder).await });
        }
        while let Some(done) = tasks.join_next().await {
            sent += usize::from(flatten_send(done));
        }
        Ok(sent)
    }

    async fn deliver_one(&self, pool: &PgPool, reminder: &DueReminder) -> AppResult<bool> {
        let message = PushMessage {
            title: &reminder.meal_name,
            body: "Toque para registrar no GrandFit.",
            tag: &format!("lembrete-{}", reminder.reminder_id),
            url: "/?source=lembrete",
        };
        match self.send(&reminder.target, &message).await {
            Ok(()) => Ok(true),
            Err(PushError::Gone) => {
                delete_subscription(pool, reminder.subscription_id).await?;
                Ok(false)
            }
            Err(PushError::Transient(error)) => {
                tracing::warn!(%error, reminder_id = %reminder.reminder_id, "lembrete será reenviado");
                // Libera a reserva: o próximo ciclo tenta de novo enquanto durar a janela.
                sqlx::query(
                    "DELETE FROM reminder_deliveries WHERE subscription_id = $1 AND reminder_id = $2 AND local_date = $3",
                )
                .bind(reminder.subscription_id)
                .bind(reminder.reminder_id)
                .bind(reminder.local_date)
                .execute(pool)
                .await?;
                Ok(false)
            }
            Err(PushError::Permanent(error)) => {
                tracing::error!(%error, reminder_id = %reminder.reminder_id, "lembrete não enviado");
                Ok(false)
            }
        }
    }
}

#[derive(Debug, FromRow)]
struct DueReminder {
    subscription_id: Uuid,
    reminder_id: Uuid,
    local_date: NaiveDate,
    meal_name: String,
    #[sqlx(flatten)]
    target: PushTarget,
}

fn flatten_send(done: Result<AppResult<bool>, tokio::task::JoinError>) -> bool {
    match done {
        Ok(Ok(sent)) => sent,
        Ok(Err(err)) => {
            tracing::warn!(error = %err, "falha ao registrar envio de lembrete");
            false
        }
        Err(err) => {
            tracing::error!(error = %err, "tarefa de lembrete interrompida");
            false
        }
    }
}

async fn delete_subscription(pool: &PgPool, id: Uuid) -> AppResult<()> {
    sqlx::query("DELETE FROM push_subscriptions WHERE id = $1")
        .bind(id)
        .execute(pool)
        .await?;
    Ok(())
}

fn uncompressed(key: &PublicKey) -> Vec<u8> {
    key.to_encoded_point(false).as_bytes().to_vec()
}

fn decode_keys(p256dh: &str, auth: &str) -> anyhow::Result<(PublicKey, Vec<u8>)> {
    let public = URL_SAFE_NO_PAD
        .decode(p256dh.trim_end_matches('='))
        .context("p256dh inválido")?;
    let auth = URL_SAFE_NO_PAD
        .decode(auth.trim_end_matches('='))
        .context("auth inválido")?;
    if auth.len() != 16 {
        return Err(anyhow!("auth deve ter 16 bytes"));
    }
    let public = PublicKey::from_sec1_bytes(&public).map_err(|_| anyhow!("p256dh inválido"))?;
    Ok((public, auth))
}

fn encrypt(
    target: &PushTarget,
    plaintext: &[u8],
    server_key: &SecretKey,
    salt: &[u8; 16],
) -> anyhow::Result<Vec<u8>> {
    let (device_key, auth) = decode_keys(&target.p256dh, &target.auth)?;
    let server_public = uncompressed(&server_key.public_key());
    let shared = p256::ecdh::diffie_hellman(server_key.to_nonzero_scalar(), device_key.as_affine());
    let expand_err = |_| anyhow!("falha ao derivar chave de push");

    let key_info = [
        b"WebPush: info\0".as_slice(),
        &uncompressed(&device_key),
        &server_public,
    ]
    .concat();
    let mut ikm = [0u8; 32];
    Hkdf::<Sha256>::new(Some(&auth), shared.raw_secret_bytes())
        .expand(&key_info, &mut ikm)
        .map_err(expand_err)?;

    let content = Hkdf::<Sha256>::new(Some(salt), &ikm);
    let mut key = [0u8; 16];
    content
        .expand(b"Content-Encoding: aes128gcm\0", &mut key)
        .map_err(expand_err)?;
    let mut nonce = [0u8; 12];
    content
        .expand(b"Content-Encoding: nonce\0", &mut nonce)
        .map_err(expand_err)?;

    // 0x02 marca o último (e único) registro, sem preenchimento.
    let record = [plaintext, &[2u8]].concat();
    let ciphertext = Aes128Gcm::new(&key.into())
        .encrypt(Nonce::from_slice(&nonce), record.as_slice())
        .map_err(|_| anyhow!("falha ao cifrar push"))?;

    let mut body = Vec::with_capacity(21 + server_public.len() + ciphertext.len());
    body.extend_from_slice(salt);
    body.extend_from_slice(&RECORD_SIZE.to_be_bytes());
    body.push(u8::try_from(server_public.len())?);
    body.extend_from_slice(&server_public);
    body.extend_from_slice(&ciphertext);
    Ok(body)
}

fn is_allowed_endpoint(endpoint: &str) -> bool {
    let Ok(url) = reqwest::Url::parse(endpoint) else {
        return false;
    };
    let Some(host) = url.host_str() else {
        return false;
    };
    url.scheme() == "https"
        && url.port().is_none()
        && url.username().is_empty()
        && url.password().is_none()
        && (PUSH_HOSTS.contains(&host) || PUSH_HOST_SUFFIXES.iter().any(|s| host.ends_with(s)))
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct PushConfigDto {
    /// Ausente quando o servidor não envia notificações.
    pub public_key: Option<String>,
}

pub async fn get_push_config(State(state): State<AppState>, _auth: AuthUser) -> Json<PushConfigDto> {
    Json(PushConfigDto {
        public_key: state.push.as_ref().map(|p| p.public_key().to_owned()),
    })
}

#[derive(Debug, Deserialize)]
pub struct PushKeysInput {
    pub p256dh: String,
    pub auth: String,
}

#[derive(Debug, Deserialize)]
pub struct SubscribeInput {
    pub endpoint: String,
    pub keys: PushKeysInput,
    pub timezone: String,
}

/// Registra este aparelho. Na primeira vez, envia uma notificação de confirmação: se ela não
/// puder ser entregue, a pessoa fica sabendo na hora, e não quando o primeiro lembrete falhar.
pub async fn subscribe(
    State(state): State<AppState>,
    auth: AuthUser,
    Json(input): Json<SubscribeInput>,
) -> AppResult<StatusCode> {
    let Some(push) = state.push.as_ref() else {
        return Err(AppError::conflict(
            "PUSH_DISABLED",
            "As notificações não estão disponíveis agora.",
        ));
    };
    if input.endpoint.len() > 1000 || !is_allowed_endpoint(&input.endpoint) {
        return Err(AppError::validation(
            "Este navegador usa um serviço de notificações não suportado.",
            Some("endpoint"),
        ));
    }
    if decode_keys(&input.keys.p256dh, &input.keys.auth).is_err() {
        return Err(AppError::validation(
            "Não foi possível ativar as notificações neste navegador.",
            Some("keys"),
        ));
    }
    let known_timezone: bool =
        sqlx::query_scalar("SELECT EXISTS (SELECT 1 FROM pg_timezone_names WHERE name = $1)")
            .bind(&input.timezone)
            .fetch_one(&state.pool)
            .await?;
    let timezone = if known_timezone {
        input.timezone.as_str()
    } else {
        "America/Sao_Paulo"
    };

    // Um aparelho pertence à última conta que entrou nele.
    let (id, is_new): (Uuid, bool) = sqlx::query_as(
        r#"
        INSERT INTO push_subscriptions AS s (id, user_id, endpoint, p256dh, auth, timezone)
        VALUES ($1, $2, $3, $4, $5, $6)
        ON CONFLICT (endpoint) DO UPDATE
        SET user_id = EXCLUDED.user_id,
            p256dh = EXCLUDED.p256dh,
            auth = EXCLUDED.auth,
            timezone = EXCLUDED.timezone,
            created_at = CASE WHEN s.user_id = EXCLUDED.user_id THEN s.created_at ELSE now() END,
            updated_at = now()
        RETURNING id, (xmax = 0)
        "#,
    )
    .bind(Uuid::now_v7())
    .bind(auth.user_id)
    .bind(&input.endpoint)
    .bind(&input.keys.p256dh)
    .bind(&input.keys.auth)
    .bind(timezone)
    .fetch_one(&state.pool)
    .await?;

    sqlx::query(
        r#"
        DELETE FROM push_subscriptions
        WHERE id IN (
            SELECT id FROM push_subscriptions
            WHERE user_id = $1
            ORDER BY updated_at DESC, id DESC
            OFFSET $2
        )
        "#,
    )
    .bind(auth.user_id)
    .bind(MAX_DEVICES_PER_USER)
    .execute(&state.pool)
    .await?;

    if !is_new {
        return Ok(StatusCode::NO_CONTENT);
    }

    let target = PushTarget {
        endpoint: input.endpoint,
        p256dh: input.keys.p256dh,
        auth: input.keys.auth,
    };
    let message = PushMessage {
        title: "Notificações ativadas",
        body: "Os lembretes vão chegar neste aparelho.",
        tag: "lembretes-ativados",
        url: "/?source=lembrete",
    };
    // Uma assinatura recém-criada pode levar alguns segundos para existir no serviço de push,
    // que até lá responde como se ela tivesse sido cancelada.
    let mut result = push.send(&target, &message).await;
    for _ in 0..CONFIRMATION_RETRIES {
        if !matches!(result, Err(PushError::Gone)) {
            break;
        }
        tokio::time::sleep(CONFIRMATION_RETRY_DELAY).await;
        result = push.send(&target, &message).await;
    }
    match result {
        Ok(()) => Ok(StatusCode::CREATED),
        Err(PushError::Transient(error)) => {
            tracing::warn!(%error, "confirmação de push não enviada");
            Ok(StatusCode::CREATED)
        }
        Err(error) => {
            tracing::error!(%error, "assinatura de push recusada");
            delete_subscription(&state.pool, id).await?;
            Err(AppError::conflict(
                "PUSH_REJECTED",
                "Não foi possível ativar as notificações. Tente novamente.",
            ))
        }
    }
}

#[derive(Debug, Deserialize)]
pub struct UnsubscribeInput {
    pub endpoint: String,
}

pub async fn unsubscribe(
    State(state): State<AppState>,
    auth: AuthUser,
    Json(input): Json<UnsubscribeInput>,
) -> AppResult<StatusCode> {
    sqlx::query("DELETE FROM push_subscriptions WHERE endpoint = $1 AND user_id = $2")
        .bind(&input.endpoint)
        .bind(auth.user_id)
        .execute(&state.pool)
        .await?;
    Ok(StatusCode::NO_CONTENT)
}

#[cfg(test)]
#[allow(clippy::unwrap_used, clippy::expect_used, clippy::panic)]
mod tests {
    use super::*;

    fn secret(b64: &str) -> SecretKey {
        SecretKey::from_slice(&URL_SAFE_NO_PAD.decode(b64).unwrap()).unwrap()
    }

    #[test]
    fn encrypt_should_match_rfc_8291_example() {
        let target = PushTarget {
            endpoint: String::new(),
            p256dh: "BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4".into(),
            auth: "BTBZMqHH6r4Tts7J_aSIgg".into(),
        };
        let salt: [u8; 16] = URL_SAFE_NO_PAD
            .decode("DGv6ra1nlYgDCS1FRnbzlw")
            .unwrap()
            .try_into()
            .unwrap();
        let body = encrypt(
            &target,
            b"When I grow up, I want to be a watermelon",
            &secret("yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw"),
            &salt,
        )
        .unwrap();
        assert_eq!(
            URL_SAFE_NO_PAD.encode(body),
            "DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A_yl95bQpu6cVPTpK4Mqgkf1CXztLVBSt2Ks3oZwbuwXPXLWyouBWLVWGNWQexSgSxsj_Qulcy4a-fN"
        );
    }

    #[test]
    fn endpoint_should_be_limited_to_browser_push_services() {
        for ok in [
            "https://fcm.googleapis.com/fcm/send/abc",
            "https://updates.push.services.mozilla.com/wpush/v2/abc",
            "https://web.push.apple.com/QABC",
            "https://wns2-par02p.notify.windows.com/w/?token=abc",
        ] {
            assert!(is_allowed_endpoint(ok), "{ok}");
        }
        for bad in [
            "http://fcm.googleapis.com/fcm/send/abc",
            "https://127.0.0.1/x",
            "https://db:5432/x",
            "https://fcm.googleapis.com.evil.com/x",
            "https://evilpush.apple.com.br/x",
            "https://fcm.googleapis.com:8443/x",
            "https://user@fcm.googleapis.com/x",
            "not a url",
        ] {
            assert!(!is_allowed_endpoint(bad), "{bad}");
        }
    }

    #[test]
    fn sender_should_reject_invalid_vapid_key() {
        let config = PushConfig {
            vapid_private_key: "curta".into(),
            vapid_subject: "https://example.com".into(),
        };
        assert!(PushSender::new(&config).is_err());
    }
}

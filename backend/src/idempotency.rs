use axum::http::{HeaderMap, StatusCode};
use serde::Serialize;
use serde_json::Value;
use sha2::{Digest, Sha256};
use sqlx::PgPool;
use uuid::Uuid;

use crate::error::{AppError, AppResult};

pub fn extract_idempotency_key(headers: &HeaderMap) -> AppResult<Option<String>> {
    let Some(raw) = headers.get("idempotency-key") else {
        return Ok(None);
    };
    let key = raw
        .to_str()
        .map_err(|_| AppError::bad_request("INVALID_IDEMPOTENCY_KEY", "Cabeçalho Idempotency-Key inválido."))?
        .trim();
    if key.is_empty() || key.len() > 128 {
        return Err(AppError::bad_request(
            "INVALID_IDEMPOTENCY_KEY",
            "Idempotency-Key deve ter entre 1 e 128 caracteres.",
        ));
    }
    Ok(Some(key.to_string()))
}

pub fn hash_payload<T: Serialize>(payload: &T) -> AppResult<String> {
    let bytes = serde_json::to_vec(payload)
        .map_err(|e| AppError::Internal(anyhow::anyhow!("falha ao serializar payload: {e}")))?;
    let mut hasher = Sha256::new();
    hasher.update(bytes);
    Ok(hex::encode(hasher.finalize()))
}

pub enum ClaimOutcome {
    Claimed,
    Replay { status: StatusCode, body: Value },
}

pub async fn claim_key(
    pool: &PgPool,
    user_id: Uuid,
    key: &str,
    request_hash: &str,
) -> AppResult<ClaimOutcome> {
    let inserted = sqlx::query(
        r#"
        INSERT INTO idempotency_keys (user_id, key, request_hash, state)
        VALUES ($1, $2, $3, 'in_progress')
        ON CONFLICT (user_id, key) DO UPDATE SET created_at = now()
        -- O servidor parou no meio desta operação: depois de 2 minutos, ela pode ser refeita.
        WHERE idempotency_keys.state = 'in_progress'
          AND idempotency_keys.request_hash = EXCLUDED.request_hash
          AND idempotency_keys.created_at < now() - INTERVAL '2 minutes'
        "#,
    )
    .bind(user_id)
    .bind(key)
    .bind(request_hash)
    .execute(pool)
    .await?;

    if inserted.rows_affected() == 1 {
        return Ok(ClaimOutcome::Claimed);
    }

    let existing: Option<(String, String, Option<i16>, Option<Value>)> = sqlx::query_as(
        r#"
        SELECT request_hash, state, status_code, response_body
        FROM idempotency_keys
        WHERE user_id = $1 AND key = $2
        "#,
    )
    .bind(user_id)
    .bind(key)
    .fetch_optional(pool)
    .await?;

    let Some((stored_hash, state, status_code, response_body)) = existing else {
        return Err(AppError::conflict(
            "IDEMPOTENCY_IN_PROGRESS",
            "Requisição concorrente em andamento.",
        ));
    };

    if stored_hash != request_hash {
        return Err(AppError::Validation {
            code: "IDEMPOTENCY_KEY_REUSED",
            message: "Idempotency-Key reutilizada com dados diferentes.".to_string(),
            details: None,
        });
    }

    if state == "in_progress" {
        return Err(AppError::conflict(
            "IDEMPOTENCY_IN_PROGRESS",
            "Esta operação já está sendo processada. Tente novamente em instantes.",
        ));
    }

    let code = status_code
        .and_then(|c| u16::try_from(c).ok())
        .and_then(|c| StatusCode::from_u16(c).ok())
        .unwrap_or(StatusCode::OK);
    let body = response_body.unwrap_or_else(|| serde_json::json!({}));

    Ok(ClaimOutcome::Replay { status: code, body })
}

pub async fn complete_key(
    pool: &PgPool,
    user_id: Uuid,
    key: &str,
    status: StatusCode,
    body: &Value,
) -> AppResult<()> {
    sqlx::query(
        r#"
        UPDATE idempotency_keys
        SET state = 'succeeded', status_code = $3, response_body = $4
        WHERE user_id = $1 AND key = $2
        "#,
    )
    .bind(user_id)
    .bind(key)
    .bind(i16::try_from(status.as_u16()).unwrap_or(200))
    .bind(body)
    .execute(pool)
    .await?;
    Ok(())
}

pub async fn release_key_on_error(pool: &PgPool, user_id: Uuid, key: &str) {
    let _ = sqlx::query(
        "DELETE FROM idempotency_keys WHERE user_id = $1 AND key = $2 AND state = 'in_progress'",
    )
    .bind(user_id)
    .bind(key)
    .execute(pool)
    .await;
}

/// Apaga de hora em hora as chaves vencidas (14 dias).
pub fn spawn_cleanup_worker(pool: PgPool) {
    tokio::spawn(async move {
        let mut interval = tokio::time::interval(std::time::Duration::from_secs(3600));
        loop {
            interval.tick().await;
            if let Err(err) = sqlx::query("DELETE FROM idempotency_keys WHERE expires_at < now()")
                .execute(&pool)
                .await
            {
                tracing::warn!(error = %err, "falha ao limpar chaves de idempotência");
            }
        }
    });
}

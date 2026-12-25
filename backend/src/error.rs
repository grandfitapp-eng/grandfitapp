use axum::Json;
use axum::http::StatusCode;
use axum::response::{IntoResponse, Response};
use serde::Serialize;
use serde_json::Value;

#[derive(Debug, Serialize)]
pub struct ErrorEnvelope {
    pub error: ErrorBody,
}

#[derive(Debug, Serialize)]
pub struct ErrorBody {
    pub code: String,
    pub message: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub details: Option<Value>,
}

#[derive(Debug, thiserror::Error)]
pub enum AppError {
    #[error("{message}")]
    BadRequest {
        code: &'static str,
        message: String,
        details: Option<Value>,
    },
    #[error("{message}")]
    Validation {
        code: &'static str,
        message: String,
        details: Option<Value>,
    },
    #[error("{message}")]
    Unauthorized { code: &'static str, message: String },
    #[error("{message}")]
    Forbidden { code: &'static str, message: String },
    #[error("{message}")]
    NotFound { code: &'static str, message: String },
    #[error("{message}")]
    Conflict { code: &'static str, message: String },
    #[error("Muitas requisições. Tente novamente em instantes.")]
    TooManyRequests { retry_after_secs: u64 },
    #[error("Erro interno do servidor.")]
    Internal(#[from] anyhow::Error),
    #[error("Erro no banco de dados.")]
    Database(#[from] sqlx::Error),
}

impl AppError {
    pub fn validation(message: impl Into<String>, field: Option<&str>) -> Self {
        Self::Validation {
            code: "VALIDATION_ERROR",
            message: message.into(),
            details: field.map(|f| serde_json::json!({ "field": f })),
        }
    }

    pub fn bad_request(code: &'static str, message: impl Into<String>) -> Self {
        Self::BadRequest {
            code,
            message: message.into(),
            details: None,
        }
    }

    pub fn unauthorized(message: impl Into<String>) -> Self {
        Self::Unauthorized {
            code: "UNAUTHORIZED",
            message: message.into(),
        }
    }

    pub fn forbidden(message: impl Into<String>) -> Self {
        Self::Forbidden {
            code: "FORBIDDEN",
            message: message.into(),
        }
    }

    pub fn not_found(code: &'static str, message: impl Into<String>) -> Self {
        Self::NotFound {
            code,
            message: message.into(),
        }
    }

    pub fn conflict(code: &'static str, message: impl Into<String>) -> Self {
        Self::Conflict {
            code,
            message: message.into(),
        }
    }

    /// `true` quando repetir a mesma operação mais tarde pode dar certo.
    pub fn is_retryable(&self) -> bool {
        match self {
            Self::Internal(_) | Self::TooManyRequests { .. } => true,
            Self::Conflict { code, .. } => *code == "IDEMPOTENCY_IN_PROGRESS",
            // O dado em si viola uma regra do banco: repetir não muda o resultado.
            Self::Database(sqlx::Error::Database(err)) => !matches!(
                err.kind(),
                sqlx::error::ErrorKind::UniqueViolation
                    | sqlx::error::ErrorKind::ForeignKeyViolation
                    | sqlx::error::ErrorKind::NotNullViolation
                    | sqlx::error::ErrorKind::CheckViolation
            ),
            Self::Database(_) => true,
            _ => false,
        }
    }

    pub fn status_code(&self) -> StatusCode {
        match self {
            Self::BadRequest { .. } => StatusCode::BAD_REQUEST,
            Self::Validation { .. } => StatusCode::UNPROCESSABLE_ENTITY,
            Self::Unauthorized { .. } => StatusCode::UNAUTHORIZED,
            Self::Forbidden { .. } => StatusCode::FORBIDDEN,
            Self::NotFound { .. } => StatusCode::NOT_FOUND,
            Self::Conflict { .. } => StatusCode::CONFLICT,
            Self::TooManyRequests { .. } => StatusCode::TOO_MANY_REQUESTS,
            Self::Internal(_) | Self::Database(_) => StatusCode::INTERNAL_SERVER_ERROR,
        }
    }
}

impl IntoResponse for AppError {
    fn into_response(self) -> Response {
        let status = self.status_code();
        match self {
            Self::BadRequest { code, message, details }
            | Self::Validation { code, message, details } => (
                status,
                Json(ErrorEnvelope {
                    error: ErrorBody {
                        code: code.to_string(),
                        message,
                        details,
                    },
                }),
            )
                .into_response(),
            Self::Unauthorized { code, message }
            | Self::Forbidden { code, message }
            | Self::NotFound { code, message }
            | Self::Conflict { code, message } => (
                status,
                Json(ErrorEnvelope {
                    error: ErrorBody {
                        code: code.to_string(),
                        message,
                        details: None,
                    },
                }),
            )
                .into_response(),
            Self::TooManyRequests { retry_after_secs } => {
                let mut res = (
                    status,
                    Json(ErrorEnvelope {
                        error: ErrorBody {
                            code: "RATE_LIMIT_EXCEEDED".to_string(),
                            message: "Muitas tentativas. Aguarde alguns segundos e tente novamente."
                                .to_string(),
                            details: Some(serde_json::json!({ "retryAfter": retry_after_secs })),
                        },
                    }),
                )
                    .into_response();
                if let Ok(val) = axum::http::HeaderValue::from_str(&retry_after_secs.to_string()) {
                    res.headers_mut().insert(axum::http::header::RETRY_AFTER, val);
                }
                res
            }
            Self::Database(err) => {
                tracing::error!(error = %err, "database error");
                (
                    status,
                    Json(ErrorEnvelope {
                        error: ErrorBody {
                            code: "INTERNAL_ERROR".to_string(),
                            message: "Não foi possível concluir a operação. Tente novamente."
                                .to_string(),
                            details: None,
                        },
                    }),
                )
                    .into_response()
            }
            Self::Internal(err) => {
                tracing::error!(error = %err, "internal error");
                (
                    status,
                    Json(ErrorEnvelope {
                        error: ErrorBody {
                            code: "INTERNAL_ERROR".to_string(),
                            message: "Erro inesperado no servidor. Tente novamente.".to_string(),
                            details: None,
                        },
                    }),
                )
                    .into_response()
            }
        }
    }
}

pub type AppResult<T> = Result<T, AppError>;

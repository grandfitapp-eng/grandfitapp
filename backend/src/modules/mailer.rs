use std::sync::Arc;
use std::time::Duration;

use chrono::{DateTime, Utc};
use lettre::message::{Mailbox, MultiPart, SinglePart, header::ContentType};
use lettre::transport::smtp::authentication::Credentials;
use lettre::{AsyncSmtpTransport, AsyncTransport, Message, Tokio1Executor};
use reqwest::Client;
use serde::Deserialize;
use sqlx::{Executor, PgPool, Postgres};
use tokio::sync::Notify;
use uuid::Uuid;

use crate::config::{EmailConfig, EmailProviderKind, SmtpTlsMode};
use crate::error::{AppError, AppResult};

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum EmailType {
    VerifyEmail,
    LoginOtp,
    PasswordReset,
    PasswordChanged,
    EmailChange,
}

impl EmailType {
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::VerifyEmail => "verify_email",
            Self::LoginOtp => "login_otp",
            Self::PasswordReset => "password_reset",
            Self::PasswordChanged => "password_changed",
            Self::EmailChange => "email_change",
        }
    }
}

#[derive(Debug, Clone)]
pub struct OutboundEmail {
    pub idempotency_key: String,
    pub email_type: EmailType,
    pub recipient_email: String,
    pub subject: String,
    pub html_body: String,
    pub text_body: String,
}

#[derive(Debug, sqlx::FromRow)]
struct OutboxRow {
    id: Uuid,
    idempotency_key: String,
    email_type: String,
    recipient_email: String,
    subject: String,
    html_body: String,
    text_body: String,
    attempts: i16,
    max_attempts: i16,
}

#[derive(Debug)]
enum SendFailure {
    Transient(String),
    Permanent(String),
}

#[derive(Debug, Deserialize)]
struct ResendSuccess {
    id: String,
}

#[derive(Clone)]
pub struct Mailer {
    config: Arc<EmailConfig>,
    http: Client,
    notify: Arc<Notify>,
}

impl Mailer {
    pub fn new(config: EmailConfig) -> Self {
        let http = Client::builder()
            .timeout(Duration::from_secs(15))
            .build()
            .unwrap_or_else(|_| Client::new());

        Self {
            config: Arc::new(config),
            http,
            notify: Arc::new(Notify::new()),
        }
    }

    pub fn provider_name(&self) -> &'static str {
        match self.config.provider {
            EmailProviderKind::Smtp => "smtp",
            EmailProviderKind::Resend => "resend",
            EmailProviderKind::Log => "log",
        }
    }

    pub fn notify_worker(&self) {
        self.notify.notify_one();
    }

    pub async fn enqueue<'e, E>(&self, executor: E, email: &OutboundEmail) -> AppResult<Uuid>
    where
        E: Executor<'e, Database = Postgres>,
    {
        let id = Uuid::now_v7();
        sqlx::query(
            r#"
            INSERT INTO email_outbox (
                id, idempotency_key, email_type, recipient_email, subject, html_body, text_body
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7)
            ON CONFLICT (idempotency_key) DO NOTHING
            "#,
        )
        .bind(id)
        .bind(&email.idempotency_key)
        .bind(email.email_type.as_str())
        .bind(&email.recipient_email)
        .bind(&email.subject)
        .bind(&email.html_body)
        .bind(&email.text_body)
        .execute(executor)
        .await?;

        Ok(id)
    }

    pub async fn enqueue_and_notify(&self, pool: &PgPool, email: &OutboundEmail) -> AppResult<Uuid> {
        let id = self.enqueue(pool, email).await?;
        self.notify_worker();
        Ok(id)
    }

    pub fn spawn_background_worker(self, pool: PgPool) {
        tokio::spawn(async move {
            let mut interval = tokio::time::interval(Duration::from_secs(2));
            interval.set_missed_tick_behavior(tokio::time::MissedTickBehavior::Skip);

            loop {
                tokio::select! {
                    _ = interval.tick() => {},
                    _ = self.notify.notified() => {},
                }

                if let Err(err) = self.drain_outbox_once(&pool).await {
                    tracing::warn!(error = %err, "falha ao processar fila email_outbox");
                }
            }
        });
    }

    pub async fn drain_outbox_once(&self, pool: &PgPool) -> AppResult<usize> {
        // Recover stuck 'processing' rows after worker crash (> 2 min)
        sqlx::query(
            r#"
            UPDATE email_outbox
            SET status = 'pending',
                next_attempt_at = now(),
                updated_at = now()
            WHERE status = 'processing'
              AND updated_at < now() - INTERVAL '2 minutes'
              AND attempts < max_attempts
            "#,
        )
        .execute(pool)
        .await?;

        // Atomically claim a small batch without holding any DB lock across network I/O
        let rows: Vec<OutboxRow> = sqlx::query_as(
            r#"
            WITH due AS (
                SELECT id
                FROM email_outbox
                WHERE status = 'pending'
                  AND next_attempt_at <= now()
                ORDER BY next_attempt_at ASC
                LIMIT 10
                FOR UPDATE SKIP LOCKED
            )
            UPDATE email_outbox e
            SET status = 'processing',
                attempts = e.attempts + 1,
                updated_at = now()
            FROM due
            WHERE e.id = due.id
            RETURNING e.id, e.idempotency_key, e.email_type, e.recipient_email,
                      e.subject, e.html_body, e.text_body, e.attempts, e.max_attempts
            "#,
        )
        .fetch_all(pool)
        .await?;

        let mut sent_count = 0usize;
        for row in rows {
            match self.deliver(&row).await {
                Ok(provider_id) => {
                    sqlx::query(
                        r#"
                        UPDATE email_outbox
                        SET status = 'sent',
                            provider_message_id = $2,
                            last_error = NULL,
                            sent_at = now(),
                            updated_at = now()
                        WHERE id = $1
                        "#,
                    )
                    .bind(row.id)
                    .bind(truncate_str(&provider_id, 128))
                    .execute(pool)
                    .await?;
                    sent_count += 1;
                }
                Err(SendFailure::Permanent(msg)) => {
                    tracing::error!(
                        outbox_id = %row.id,
                        email_type = %row.email_type,
                        error = %msg,
                        "erro permanente ao enviar e-mail transacional"
                    );
                    sqlx::query(
                        r#"
                        UPDATE email_outbox
                        SET status = 'failed',
                            last_error = $2,
                            updated_at = now()
                        WHERE id = $1
                        "#,
                    )
                    .bind(row.id)
                    .bind(truncate_str(&msg, 980))
                    .execute(pool)
                    .await?;
                }
                Err(SendFailure::Transient(msg)) => {
                    let reached_limit = row.attempts >= row.max_attempts;
                    let next_status = if reached_limit { "failed" } else { "pending" };
                    let backoff_secs = compute_backoff_secs(row.attempts, row.id);
                    let next_attempt_at: DateTime<Utc> =
                        Utc::now() + chrono::Duration::seconds(backoff_secs);

                    tracing::warn!(
                        outbox_id = %row.id,
                        email_type = %row.email_type,
                        attempt = row.attempts,
                        next_status,
                        backoff_secs,
                        error = %msg,
                        "falha temporária ao enviar e-mail transacional"
                    );

                    sqlx::query(
                        r#"
                        UPDATE email_outbox
                        SET status = $2,
                            next_attempt_at = $3,
                            last_error = $4,
                            updated_at = now()
                        WHERE id = $1
                        "#,
                    )
                    .bind(row.id)
                    .bind(next_status)
                    .bind(next_attempt_at)
                    .bind(truncate_str(&msg, 980))
                    .execute(pool)
                    .await?;
                }
            }
        }

        Ok(sent_count)
    }

    async fn deliver(&self, row: &OutboxRow) -> Result<String, SendFailure> {
        match self.config.provider {
            EmailProviderKind::Resend => self.send_via_resend(row).await,
            EmailProviderKind::Smtp => self.send_via_smtp(row).await,
            EmailProviderKind::Log => {
                tracing::info!(
                    outbox_id = %row.id,
                    idempotency_key = %row.idempotency_key,
                    email_type = %row.email_type,
                    recipient = %row.recipient_email,
                    subject = %row.subject,
                    "EMAIL_PROVIDER=log: e-mail registrado em modo simulação"
                );
                Ok(format!("log-{}", row.id))
            }
        }
    }

    async fn send_via_resend(&self, row: &OutboxRow) -> Result<String, SendFailure> {
        let Some(api_key) = self.config.resend_api_key.as_deref() else {
            return Err(SendFailure::Permanent(
                "RESEND_API_KEY não configurada para EMAIL_PROVIDER=resend".to_string(),
            ));
        };

        let mut payload = serde_json::json!({
            "from": self.config.from,
            "to": [row.recipient_email],
            "subject": row.subject,
            "html": row.html_body,
            "text": row.text_body,
            "tags": [
                { "name": "email_type", "value": row.email_type }
            ]
        });

        if let Some(reply_to) = self.config.reply_to.as_deref()
            && let Some(obj) = payload.as_object_mut()
        {
            obj.insert("reply_to".to_string(), serde_json::json!([reply_to]));
        }

        let endpoint = format!("{}/emails", self.config.resend_api_url);
        let resp = self
            .http
            .post(&endpoint)
            .bearer_auth(api_key)
            .header("Idempotency-Key", &row.idempotency_key)
            .json(&payload)
            .send()
            .await
            .map_err(|e| SendFailure::Transient(format!("erro de rede Resend: {e}")))?;

        let status = resp.status();
        let body = resp.text().await.unwrap_or_default();

        if status.is_success() {
            let parsed = serde_json::from_str::<ResendSuccess>(&body)
                .map(|r| r.id)
                .unwrap_or_else(|_| format!("resend-{}", row.id));
            return Ok(parsed);
        }

        let code = status.as_u16();
        let err_msg = format!("Resend HTTP {code}: {}", truncate_str(&body, 300));
        if code == 429 || code >= 500 {
            Err(SendFailure::Transient(err_msg))
        } else {
            Err(SendFailure::Permanent(err_msg))
        }
    }

    async fn send_via_smtp(&self, row: &OutboxRow) -> Result<String, SendFailure> {
        let from_mailbox: Mailbox = self
            .config
            .from
            .parse()
            .map_err(|e| SendFailure::Permanent(format!("EMAIL_FROM inválido: {e}")))?;
        let to_mailbox: Mailbox = row
            .recipient_email
            .parse()
            .map_err(|e| SendFailure::Permanent(format!("destinatário inválido: {e}")))?;

        let mut builder = Message::builder()
            .from(from_mailbox)
            .to(to_mailbox)
            .subject(&row.subject);

        if let Some(reply_to) = self.config.reply_to.as_deref()
            && let Ok(reply_mb) = reply_to.parse::<Mailbox>()
        {
            builder = builder.reply_to(reply_mb);
        }

        let email = builder
            .multipart(
                MultiPart::alternative()
                    .singlepart(
                        SinglePart::builder()
                            .header(ContentType::TEXT_PLAIN)
                            .body(row.text_body.clone()),
                    )
                    .singlepart(
                        SinglePart::builder()
                            .header(ContentType::TEXT_HTML)
                            .body(row.html_body.clone()),
                    ),
            )
            .map_err(|e| SendFailure::Permanent(format!("falha ao montar MIME: {e}")))?;

        let mut transport_builder = match self.config.smtp_tls_mode {
            SmtpTlsMode::None => {
                AsyncSmtpTransport::<Tokio1Executor>::builder_dangerous(&self.config.smtp_host)
                    .port(self.config.smtp_port)
            }
            SmtpTlsMode::StartTls => {
                AsyncSmtpTransport::<Tokio1Executor>::starttls_relay(&self.config.smtp_host)
                    .map_err(|e| SendFailure::Permanent(format!("SMTP STARTTLS inválido: {e}")))?
                    .port(self.config.smtp_port)
            }
            SmtpTlsMode::Tls => {
                AsyncSmtpTransport::<Tokio1Executor>::relay(&self.config.smtp_host)
                    .map_err(|e| SendFailure::Permanent(format!("SMTP TLS inválido: {e}")))?
                    .port(self.config.smtp_port)
            }
        };

        transport_builder = transport_builder.timeout(Some(Duration::from_secs(15)));

        if let (Some(user), Some(pass)) = (
            self.config.smtp_username.as_deref(),
            self.config.smtp_password.as_deref(),
        ) {
            transport_builder =
                transport_builder.credentials(Credentials::new(user.to_string(), pass.to_string()));
        }

        let transport = transport_builder.build();
        let response = transport
            .send(email)
            .await
            .map_err(|e| classify_smtp_error(&e))?;

        Ok(format!(
            "smtp-{}-{}",
            response.code(),
            row.id
        ))
    }

    pub fn build_otp_email(
        &self,
        challenge_id: Uuid,
        email_type: EmailType,
        recipient_email: &str,
        display_name: &str,
        code: &str,
        ttl_minutes: i64,
    ) -> OutboundEmail {
        let support = self
            .config
            .reply_to
            .as_deref()
            .unwrap_or("suporte@grandfit.app");

        let (subject, preheader, heading, lead, security_note) = match email_type {
            EmailType::VerifyEmail => (
                "Confirme seu e-mail no GrandFit",
                format!("Seu código expira em {ttl_minutes} minutos. Digite-o no app para confirmar sua conta."),
                "Confirme seu e-mail",
                "Use o código abaixo no GrandFit para confirmar seu endereço de e-mail e proteger sua sincronização em nuvem.",
                "Se você não criou uma conta no GrandFit, pode ignorar esta mensagem com segurança.",
            ),
            EmailType::LoginOtp => (
                "Seu código de acesso ao GrandFit",
                format!("Código único válido por {ttl_minutes} minutos para entrar na sua conta."),
                "Entrar no GrandFit",
                "Digite o código abaixo no aplicativo para acessar sua conta sem precisar de senha.",
                "Não solicitou este acesso? Ignore este e-mail — ninguém entra sem este código.",
            ),
            EmailType::PasswordReset => (
                "Redefinir sua senha no GrandFit",
                format!("Use o código de 6 dígitos (válido por {ttl_minutes} minutos) para escolher uma nova senha."),
                "Redefinir sua senha",
                "Recebemos um pedido para alterar a senha da sua conta. Informe o código abaixo no GrandFit para criar uma nova senha.",
                "Não pediu a troca de senha? Ignore esta mensagem; sua senha atual continua intacta.",
            ),
            EmailType::EmailChange => (
                "Confirmar novo e-mail no GrandFit",
                format!("Código válido por {ttl_minutes} minutos para concluir a troca do seu e-mail."),
                "Confirmar novo e-mail",
                "Digite o código abaixo no GrandFit para concluir a alteração do endereço de e-mail da sua conta.",
                "Não solicitou essa alteração? Ignore este e-mail e o endereço anterior será mantido.",
            ),
            EmailType::PasswordChanged => (
                "Sua senha do GrandFit foi alterada",
                "Aviso de segurança sobre sua conta GrandFit.".to_string(),
                "Sua senha foi alterada",
                "A senha da sua conta GrandFit acabou de ser atualizada e todas as outras sessões foram encerradas.",
                "Se você não reconhece essa alteração, redefina sua senha imediatamente ou responda este e-mail.",
            ),
        };

        let first_name = display_name
            .split_whitespace()
            .next()
            .filter(|s| !s.is_empty())
            .unwrap_or("por lá");

        let safe_name = escape_html(first_name);
        let safe_subject = escape_html(subject);
        let safe_preheader = escape_html(&preheader);
        let safe_heading = escape_html(heading);
        let safe_lead = escape_html(lead);
        let safe_code = escape_html(code);
        let safe_security = escape_html(security_note);
        let safe_support = escape_html(support);
        let safe_app_url = escape_html(&self.config.app_public_url);

        let html_body = format!(
            r#"<!doctype html>
<html lang="pt-BR" dir="ltr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{safe_subject}</title>
</head>
<body style="margin:0;padding:0;background-color:#F4F8F6;color:#0F172A;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;">
  <div lang="pt-BR" dir="ltr" style="background-color:#F4F8F6;padding:28px 16px;">
    <div style="display:none;max-height:0;overflow:hidden;opacity:0;mso-hide:all;">{safe_preheader}</div>
    <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="max-width:520px;margin:0 auto;background-color:#FFFFFF;border:1px solid #E2E8F0;border-radius:18px;">
      <tr>
        <td style="padding:28px 28px 12px 28px;">
          <p style="margin:0 0 12px 0;font-size:13px;font-weight:700;letter-spacing:0.04em;color:#007030;">GrandFit</p>
          <h1 style="margin:0 0 12px 0;font-size:22px;line-height:1.3;font-weight:700;color:#0F172A;">{safe_heading}</h1>
          <p style="margin:0 0 8px 0;font-size:16px;line-height:1.55;color:#334155;">Olá, {safe_name}.</p>
          <p style="margin:0 0 22px 0;font-size:16px;line-height:1.55;color:#334155;">{safe_lead}</p>
        </td>
      </tr>
      <tr>
        <td style="padding:0 28px 22px 28px;">
          <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="background-color:#E7F9E8;border:1px solid #B1E3B7;border-radius:14px;">
            <tr>
              <td align="center" style="padding:20px 16px;">
                <p style="margin:0 0 6px 0;font-size:12px;font-weight:600;color:#00642A;">Seu código de verificação</p>
                <p style="margin:0;font-family:'SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace;font-size:32px;line-height:1.2;font-weight:700;letter-spacing:8px;font-variant-numeric:tabular-nums;color:#005120;">{safe_code}</p>
                <p style="margin:10px 0 0 0;font-size:13px;color:#334155;">Válido por <strong>{ttl_minutes} minutos</strong> · uso único</p>
              </td>
            </tr>
          </table>
        </td>
      </tr>
      <tr>
        <td style="padding:0 28px 26px 28px;">
          <p style="margin:0 0 14px 0;font-size:14px;line-height:1.55;color:#475569;"><strong>Não foi você?</strong> {safe_security}</p>
          <p style="margin:0;font-size:13px;line-height:1.5;color:#64748B;">Dúvidas? Responda para <a href="mailto:{safe_support}" style="color:#007030;text-decoration:underline;">{safe_support}</a> · <a href="{safe_app_url}" style="color:#007030;text-decoration:underline;">Abrir o GrandFit</a></p>
        </td>
      </tr>
    </table>
  </div>
</body>
</html>"#
        );

        let text_body = format!(
            "GrandFit — {heading}\n\n\
             Olá, {first_name}.\n\n\
             {lead}\n\n\
             Seu código: {code}\n\
             Validade: {ttl_minutes} minutos (uso único).\n\n\
             Não foi você? {security_note}\n\
             Suporte: {support}\n\
             App: {app_url}\n",
            app_url = self.config.app_public_url
        );

        OutboundEmail {
            idempotency_key: format!("{}/{}", email_type.as_str(), challenge_id),
            email_type,
            recipient_email: recipient_email.to_string(),
            subject: subject.to_string(),
            html_body,
            text_body,
        }
    }

    pub fn build_password_changed_email(
        &self,
        event_id: Uuid,
        recipient_email: &str,
        display_name: &str,
    ) -> OutboundEmail {
        let support = self
            .config
            .reply_to
            .as_deref()
            .unwrap_or("suporte@grandfit.app");
        let subject = "Sua senha do GrandFit foi alterada";
        let preheader = "Sua senha foi atualizada e as outras sessões foram encerradas.";
        let first_name = display_name
            .split_whitespace()
            .next()
            .filter(|s| !s.is_empty())
            .unwrap_or("por lá");

        let safe_name = escape_html(first_name);
        let safe_subject = escape_html(subject);
        let safe_preheader = escape_html(preheader);
        let safe_support = escape_html(support);
        let safe_app_url = escape_html(&self.config.app_public_url);

        let html_body = format!(
            r#"<!doctype html>
<html lang="pt-BR" dir="ltr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{safe_subject}</title>
</head>
<body style="margin:0;padding:0;background-color:#F4F8F6;color:#0F172A;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;">
  <div lang="pt-BR" dir="ltr" style="background-color:#F4F8F6;padding:28px 16px;">
    <div style="display:none;max-height:0;overflow:hidden;opacity:0;mso-hide:all;">{safe_preheader}</div>
    <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="max-width:520px;margin:0 auto;background-color:#FFFFFF;border:1px solid #E2E8F0;border-radius:18px;">
      <tr>
        <td style="padding:28px;">
          <p style="margin:0 0 12px 0;font-size:13px;font-weight:700;letter-spacing:0.04em;color:#007030;">GrandFit</p>
          <h1 style="margin:0 0 12px 0;font-size:22px;line-height:1.3;font-weight:700;color:#0F172A;">Sua senha foi alterada</h1>
          <p style="margin:0 0 10px 0;font-size:16px;line-height:1.55;color:#334155;">Olá, {safe_name}.</p>
          <p style="margin:0 0 18px 0;font-size:16px;line-height:1.55;color:#334155;">Confirmamos que a senha da sua conta GrandFit foi atualizada agora há pouco. Por segurança, encerramos as outras sessões ativas.</p>
          <p style="margin:0 0 16px 0;font-size:14px;line-height:1.55;color:#475569;"><strong>Não foi você?</strong> Acesse o aplicativo, clique em <em>Esqueci minha senha</em> imediatamente e fale conosco respondendo este e-mail.</p>
          <p style="margin:0;font-size:13px;line-height:1.5;color:#64748B;">Suporte: <a href="mailto:{safe_support}" style="color:#007030;text-decoration:underline;">{safe_support}</a> · <a href="{safe_app_url}" style="color:#007030;text-decoration:underline;">Abrir o GrandFit</a></p>
        </td>
      </tr>
    </table>
  </div>
</body>
</html>"#
        );

        let text_body = format!(
            "GrandFit — Sua senha foi alterada\n\n\
             Olá, {first_name}.\n\n\
             Confirmamos que a senha da sua conta GrandFit foi atualizada agora há pouco. Por segurança, encerramos as outras sessões ativas.\n\n\
             Não foi você? Use 'Esqueci minha senha' no aplicativo imediatamente e responda para {support}.\n\
             App: {app_url}\n",
            app_url = self.config.app_public_url
        );

        OutboundEmail {
            idempotency_key: format!("password_changed/{event_id}"),
            email_type: EmailType::PasswordChanged,
            recipient_email: recipient_email.to_string(),
            subject: subject.to_string(),
            html_body,
            text_body,
        }
    }
}

fn classify_smtp_error(err: &lettre::transport::smtp::Error) -> SendFailure {
    let msg = format!("erro SMTP: {err}");
    if err.is_permanent() {
        SendFailure::Permanent(msg)
    } else {
        SendFailure::Transient(msg)
    }
}

fn compute_backoff_secs(attempt: i16, id: Uuid) -> i64 {
    let shift = u32::try_from(attempt.clamp(1, 8)).unwrap_or(1);
    let base = 1i64.checked_shl(shift).unwrap_or(256).min(300);
    let jitter = i64::from(id.as_bytes()[15] % 5);
    base + jitter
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

pub fn escape_html(input: &str) -> String {
    let mut out = String::with_capacity(input.len());
    for ch in input.chars() {
        match ch {
            '&' => out.push_str("&amp;"),
            '<' => out.push_str("&lt;"),
            '>' => out.push_str("&gt;"),
            '"' => out.push_str("&quot;"),
            '\'' => out.push_str("&#x27;"),
            _ => out.push(ch),
        }
    }
    out
}

pub fn require_valid_email_format(raw: &str) -> AppResult<String> {
    let email = raw.trim().to_lowercase();
    if email.len() < 5 || email.len() > 254 {
        return Err(AppError::validation(
            "Informe um e-mail válido.",
            Some("email"),
        ));
    }
    let mut parts = email.split('@');
    let local = parts.next().unwrap_or("");
    let domain = parts.next().unwrap_or("");
    if parts.next().is_some()
        || local.is_empty()
        || local.len() > 64
        || domain.len() < 3
        || !domain.contains('.')
        || domain.starts_with('.')
        || domain.ends_with('.')
        || email.chars().any(char::is_whitespace)
    {
        return Err(AppError::validation(
            "Informe um e-mail válido.",
            Some("email"),
        ));
    }
    Ok(email)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn test_mailer() -> Mailer {
        Mailer::new(EmailConfig {
            provider: EmailProviderKind::Log,
            from: "GrandFit <ola@grandfit.app>".to_string(),
            reply_to: Some("suporte@grandfit.app".to_string()),
            app_public_url: "https://grandfit.app".to_string(),
            smtp_host: "127.0.0.1".to_string(),
            smtp_port: 1026,
            smtp_username: None,
            smtp_password: None,
            smtp_tls_mode: SmtpTlsMode::None,
            resend_api_key: None,
            resend_api_url: "https://api.resend.com".to_string(),
        })
    }

    #[test]
    fn otp_email_satisfies_accessibility_and_security_rules() {
        let mailer = test_mailer();
        let email = mailer.build_otp_email(
            Uuid::now_v7(),
            EmailType::VerifyEmail,
            "marina@example.com",
            "Marina <script>alert(1)</script>",
            "482913",
            15,
        );

        // OTP must never appear in the subject line
        assert!(!email.subject.contains("482913"));
        // Accessibility checklist (email-best-practices/references/accessibility.md)
        assert!(email.html_body.contains(r#"<html lang="pt-BR" dir="ltr">"#));
        assert!(email.html_body.contains(r#"<div lang="pt-BR" dir="ltr""#));
        assert!(email.html_body.contains("<title>"));
        assert!(email.html_body.contains(r#"role="presentation""#));
        assert_eq!(email.html_body.matches("<h1").count(), 1);
        // XSS/HTML escaping on user name
        assert!(!email.html_body.contains("<script>"));
        // Both HTML and plain text include the OTP and expiration
        assert!(email.html_body.contains("482913"));
        assert!(email.text_body.contains("482913"));
        assert!(email.text_body.contains("15 minutos"));
    }

    #[test]
    fn email_validation_rejects_malformed_addresses() {
        assert!(require_valid_email_format("user@grandfit.app").is_ok());
        assert!(require_valid_email_format("USER@GrandFit.APP ").is_ok());
        assert!(require_valid_email_format("sem-arroba.com").is_err());
        assert!(require_valid_email_format("user@localhost").is_err());
        assert!(require_valid_email_format("user@bad..").is_err());
        assert!(require_valid_email_format("a b@grandfit.app").is_err());
    }
}

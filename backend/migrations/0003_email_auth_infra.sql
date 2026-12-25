-- GrandFit Phase 11: Complete Email Authentication Infrastructure
-- Additive, forward-only migration: email verification, OTP passwordless login,
-- password reset, email change confirmation, progressive lockout, device sessions,
-- security audit logs, and transactional email outbox.

-- 1. Extend users with email verification, pending email change & password change timestamp
ALTER TABLE users
    ADD COLUMN IF NOT EXISTS email_verified_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS pending_email TEXT CHECK (pending_email IS NULL OR length(pending_email) <= 254),
    ADD COLUMN IF NOT EXISTS password_changed_at TIMESTAMPTZ;

CREATE INDEX IF NOT EXISTS users_pending_email_idx
    ON users (LOWER(pending_email))
    WHERE pending_email IS NOT NULL AND deleted_at IS NULL;

-- 2. Extend refresh_tokens with LGPD-safe session metadata (device label / UA + anonymized IP prefix)
ALTER TABLE refresh_tokens
    ADD COLUMN IF NOT EXISTS user_agent TEXT CHECK (user_agent IS NULL OR length(user_agent) <= 200),
    ADD COLUMN IF NOT EXISTS ip_prefix TEXT CHECK (ip_prefix IS NULL OR length(ip_prefix) <= 64),
    ADD COLUMN IF NOT EXISTS last_used_at TIMESTAMPTZ NOT NULL DEFAULT now();

CREATE INDEX IF NOT EXISTS refresh_tokens_active_user_idx
    ON refresh_tokens (user_id, last_used_at DESC)
    WHERE revoked_at IS NULL;

-- 3. Single-use cryptographic email OTP challenges (never stored in plain text)
CREATE TABLE IF NOT EXISTS auth_email_challenges (
    id           UUID PRIMARY KEY,
    user_id      UUID REFERENCES users(id) ON DELETE CASCADE,
    email        TEXT NOT NULL CHECK (length(email) <= 254),
    purpose      TEXT NOT NULL CHECK (purpose IN ('verify_email', 'login_otp', 'password_reset', 'email_change')),
    code_hash    TEXT NOT NULL CHECK (length(code_hash) = 64),
    attempts     SMALLINT NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    max_attempts SMALLINT NOT NULL DEFAULT 5 CHECK (max_attempts BETWEEN 1 AND 10),
    expires_at   TIMESTAMPTZ NOT NULL,
    consumed_at  TIMESTAMPTZ,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS auth_email_challenges_lookup_idx
    ON auth_email_challenges (LOWER(email), purpose, created_at DESC)
    WHERE consumed_at IS NULL;

CREATE INDEX IF NOT EXISTS auth_email_challenges_user_idx
    ON auth_email_challenges (user_id)
    WHERE user_id IS NOT NULL;

CREATE INDEX IF NOT EXISTS auth_email_challenges_expires_idx
    ON auth_email_challenges (expires_at);

-- 4. Progressive login lockout / brute-force tracking per account and IP prefix
CREATE TABLE IF NOT EXISTS auth_login_attempts (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email_lower TEXT NOT NULL CHECK (length(email_lower) <= 254),
    ip_key      TEXT NOT NULL CHECK (length(ip_key) <= 64),
    succeeded   BOOLEAN NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS auth_login_attempts_email_idx
    ON auth_login_attempts (email_lower, created_at DESC)
    WHERE NOT succeeded;

CREATE INDEX IF NOT EXISTS auth_login_attempts_ip_idx
    ON auth_login_attempts (ip_key, created_at DESC)
    WHERE NOT succeeded;

-- 5. Security audit log for authentication events
CREATE TABLE IF NOT EXISTS auth_audit_logs (
    id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id    UUID REFERENCES users(id) ON DELETE SET NULL,
    event_type TEXT NOT NULL CHECK (length(event_type) <= 64),
    ip_prefix  TEXT CHECK (ip_prefix IS NULL OR length(ip_prefix) <= 64),
    user_agent TEXT CHECK (user_agent IS NULL OR length(user_agent) <= 200),
    metadata   JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS auth_audit_logs_user_idx
    ON auth_audit_logs (user_id, created_at DESC)
    WHERE user_id IS NOT NULL;

CREATE INDEX IF NOT EXISTS auth_audit_logs_created_idx
    ON auth_audit_logs (created_at DESC);

-- 6. Transactional email outbox (durable queue with idempotency key and retry backoff)
CREATE TABLE IF NOT EXISTS email_outbox (
    id                  UUID PRIMARY KEY,
    idempotency_key     TEXT NOT NULL UNIQUE CHECK (length(idempotency_key) <= 256),
    email_type          TEXT NOT NULL CHECK (email_type IN ('verify_email', 'login_otp', 'password_reset', 'password_changed', 'email_change')),
    recipient_email     TEXT NOT NULL CHECK (length(recipient_email) <= 254),
    subject             TEXT NOT NULL CHECK (length(subject) <= 200),
    html_body           TEXT NOT NULL,
    text_body           TEXT NOT NULL,
    status              TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'processing', 'sent', 'failed')),
    attempts            SMALLINT NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    max_attempts        SMALLINT NOT NULL DEFAULT 5 CHECK (max_attempts BETWEEN 1 AND 10),
    next_attempt_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    provider_message_id TEXT CHECK (provider_message_id IS NULL OR length(provider_message_id) <= 128),
    last_error          TEXT CHECK (last_error IS NULL OR length(last_error) <= 1000),
    sent_at             TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS email_outbox_due_idx
    ON email_outbox (next_attempt_at ASC)
    WHERE status = 'pending';

CREATE INDEX IF NOT EXISTS email_outbox_recipient_idx
    ON email_outbox (LOWER(recipient_email), created_at DESC);

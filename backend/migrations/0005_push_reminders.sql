-- GrandFit Migration 0005: Web Push delivery for meal reminders (ISS-014)
-- Forward-only, additive. New tables only: no lock on user_reminders beyond the FK reference.

CREATE TABLE push_subscriptions (
    id            UUID PRIMARY KEY,
    user_id       UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    endpoint      TEXT NOT NULL UNIQUE CHECK (length(endpoint) BETWEEN 12 AND 1000),
    p256dh        TEXT NOT NULL CHECK (length(p256dh) BETWEEN 80 AND 100),
    auth          TEXT NOT NULL CHECK (length(auth) BETWEEN 20 AND 32),
    timezone      TEXT NOT NULL CHECK (length(timezone) BETWEEN 1 AND 64),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX push_subscriptions_user_idx ON push_subscriptions (user_id);

-- One row per device, reminder and local day. The primary key is what prevents a double alert.
CREATE TABLE reminder_deliveries (
    subscription_id  UUID NOT NULL REFERENCES push_subscriptions(id) ON DELETE CASCADE,
    reminder_id      UUID NOT NULL REFERENCES user_reminders(id) ON DELETE CASCADE,
    local_date       DATE NOT NULL,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (subscription_id, reminder_id, local_date)
);
CREATE INDEX reminder_deliveries_reminder_idx ON reminder_deliveries (reminder_id);
CREATE INDEX reminder_deliveries_created_idx ON reminder_deliveries (created_at);

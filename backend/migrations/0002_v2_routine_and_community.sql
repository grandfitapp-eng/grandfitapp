-- GrandFit v2 Migration: Weekday Targets, Reminders, Social Privacy, Community & Meal Photo Album
-- Forward-only, additive, zero breaking changes to 0001_initial_schema.sql.

ALTER TABLE user_profiles
    ADD COLUMN IF NOT EXISTS weekend_kcal_target INTEGER
        CHECK (weekend_kcal_target IS NULL OR weekend_kcal_target BETWEEN 1000 AND 8000),
    ADD COLUMN IF NOT EXISTS social_privacy TEXT NOT NULL DEFAULT 'private'
        CHECK (social_privacy IN ('private', 'followers', 'public')),
    ADD COLUMN IF NOT EXISTS bio TEXT
        CHECK (bio IS NULL OR length(bio) <= 240);

CREATE TABLE IF NOT EXISTS user_reminders (
    id          UUID PRIMARY KEY,
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    meal_name   TEXT NOT NULL CHECK (length(meal_name) BETWEEN 1 AND 40),
    time_hhmm   TEXT NOT NULL CHECK (time_hhmm ~ '^[0-2][0-9]:[0-5][0-9]$'),
    days_mask   TEXT NOT NULL DEFAULT 'all' CHECK (days_mask IN ('all', 'weekdays', 'weekends')),
    enabled     BOOLEAN NOT NULL DEFAULT true,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS user_reminders_user_idx ON user_reminders (user_id, time_hhmm);

CREATE TABLE IF NOT EXISTS community_posts (
    id          UUID PRIMARY KEY,
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind        TEXT NOT NULL DEFAULT 'meal' CHECK (kind IN ('meal', 'weight', 'note')),
    caption     TEXT NOT NULL CHECK (length(caption) BETWEEN 1 AND 500),
    meal_label  TEXT CHECK (meal_label IS NULL OR length(meal_label) <= 40),
    kcal        INTEGER CHECK (kcal IS NULL OR kcal BETWEEN 0 AND 10000),
    protein_g   NUMERIC(6,1) CHECK (protein_g IS NULL OR protein_g BETWEEN 0 AND 500),
    photo_data  TEXT CHECK (photo_data IS NULL OR length(photo_data) <= 350000),
    visibility  TEXT NOT NULL DEFAULT 'followers' CHECK (visibility IN ('private', 'followers', 'public')),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    deleted_at  TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS community_posts_feed_idx
    ON community_posts (created_at DESC) WHERE deleted_at IS NULL;
CREATE INDEX IF NOT EXISTS community_posts_user_idx
    ON community_posts (user_id, created_at DESC) WHERE deleted_at IS NULL;

CREATE TABLE IF NOT EXISTS community_likes (
    post_id     UUID NOT NULL REFERENCES community_posts(id) ON DELETE CASCADE,
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (post_id, user_id)
);
CREATE INDEX IF NOT EXISTS community_likes_user_idx ON community_likes (user_id);

CREATE TABLE IF NOT EXISTS community_comments (
    id          UUID PRIMARY KEY,
    post_id     UUID NOT NULL REFERENCES community_posts(id) ON DELETE CASCADE,
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    body        TEXT NOT NULL CHECK (length(body) BETWEEN 1 AND 300),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS community_comments_post_idx ON community_comments (post_id, created_at ASC);
CREATE INDEX IF NOT EXISTS community_comments_user_idx ON community_comments (user_id);

CREATE TABLE IF NOT EXISTS community_follows (
    follower_id  UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    following_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (follower_id, following_id),
    CHECK (follower_id <> following_id)
);
CREATE INDEX IF NOT EXISTS community_follows_following_idx ON community_follows (following_id);

CREATE TABLE IF NOT EXISTS community_blocks (
    blocker_id  UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    blocked_id  UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (blocker_id, blocked_id),
    CHECK (blocker_id <> blocked_id)
);
CREATE INDEX IF NOT EXISTS community_blocks_blocked_idx ON community_blocks (blocked_id);

CREATE TABLE IF NOT EXISTS community_reports (
    id          UUID PRIMARY KEY,
    post_id     UUID NOT NULL REFERENCES community_posts(id) ON DELETE CASCADE,
    reporter_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    reason      TEXT NOT NULL CHECK (length(reason) BETWEEN 1 AND 300),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS community_reports_post_idx ON community_reports (post_id);
CREATE INDEX IF NOT EXISTS community_reports_reporter_idx ON community_reports (reporter_id);

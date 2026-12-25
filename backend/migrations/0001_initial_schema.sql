-- GrandFit Initial Schema (PostgreSQL 17)
-- Strict types: TEXT + CHECK, TIMESTAMPTZ, NUMERIC, DATE, opaque UUID PKs, explicit FK indexes.

CREATE EXTENSION IF NOT EXISTS unaccent;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- 1. Users & Refresh Token Families (F24, F32, F35)
CREATE TABLE users (
    id                UUID PRIMARY KEY,
    email             TEXT NOT NULL CHECK (length(email) <= 254),
    password_hash     TEXT NOT NULL,
    display_name      TEXT NOT NULL CHECK (length(display_name) <= 80),
    timezone          TEXT NOT NULL DEFAULT 'America/Sao_Paulo' CHECK (length(timezone) <= 64),
    theme_preference  TEXT NOT NULL DEFAULT 'system' CHECK (theme_preference IN ('system', 'light', 'dark')),
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    deleted_at        TIMESTAMPTZ
);
CREATE UNIQUE INDEX users_email_lower_uidx ON users (LOWER(email)) WHERE deleted_at IS NULL;

CREATE TABLE refresh_tokens (
    id                UUID PRIMARY KEY,
    user_id           UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    family_id         UUID NOT NULL,
    token_hash        TEXT NOT NULL UNIQUE,
    expires_at        TIMESTAMPTZ NOT NULL,
    revoked_at        TIMESTAMPTZ,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX refresh_tokens_user_idx ON refresh_tokens (user_id);
CREATE INDEX refresh_tokens_family_idx ON refresh_tokens (family_id);

-- 2. Biometric Profile & Daily Targets (F23, F24, F25, F26)
CREATE TABLE user_profiles (
    user_id               UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    sex                   TEXT NOT NULL DEFAULT 'male' CHECK (sex IN ('male', 'female')),
    birth_date            DATE NOT NULL DEFAULT DATE '1997-01-01',
    height_cm             NUMERIC(5,1) NOT NULL DEFAULT 175.0 CHECK (height_cm BETWEEN 100 AND 250),
    current_weight_kg     NUMERIC(5,2) NOT NULL DEFAULT 75.00 CHECK (current_weight_kg BETWEEN 25 AND 350),
    activity_level        TEXT NOT NULL DEFAULT 'moderate' CHECK (activity_level IN ('sedentary', 'light', 'moderate', 'active', 'very_active')),
    goal_type             TEXT NOT NULL DEFAULT 'lose' CHECK (goal_type IN ('lose', 'maintain', 'gain')),
    target_weight_kg      NUMERIC(5,2) CHECK (target_weight_kg BETWEEN 30 AND 300),
    daily_kcal_target     INTEGER NOT NULL DEFAULT 2000 CHECK (daily_kcal_target BETWEEN 1000 AND 8000),
    protein_g_target      NUMERIC(6,1) NOT NULL DEFAULT 140.0 CHECK (protein_g_target >= 0),
    carbs_g_target        NUMERIC(6,1) NOT NULL DEFAULT 210.0 CHECK (carbs_g_target >= 0),
    fat_g_target          NUMERIC(6,1) NOT NULL DEFAULT 62.0 CHECK (fat_g_target >= 0),
    water_ml_target       INTEGER NOT NULL DEFAULT 2500 CHECK (water_ml_target BETWEEN 500 AND 10000),
    add_exercise_to_goal  BOOLEAN NOT NULL DEFAULT false,
    onboarding_completed  BOOLEAN NOT NULL DEFAULT false,
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 3. Unified Food Catalog (F08, F09, F12, F16, F17)
CREATE TABLE foods (
    id                 UUID PRIMARY KEY,
    source             TEXT NOT NULL CHECK (source IN ('taco', 'tbca', 'openfoodfacts', 'community', 'private')),
    external_id        TEXT CHECK (external_id IS NULL OR length(external_id) <= 100),
    barcode            TEXT CHECK (barcode IS NULL OR barcode ~ '^[0-9]{8,14}$'),
    name               TEXT NOT NULL CHECK (length(name) <= 160),
    brand              TEXT CHECK (brand IS NULL OR length(brand) <= 100),
    category           TEXT CHECK (category IS NULL OR length(category) <= 80),
    base_unit          TEXT NOT NULL DEFAULT 'g' CHECK (base_unit IN ('g', 'ml')),
    kcal_per_100       NUMERIC(7,2) NOT NULL CHECK (kcal_per_100 >= 0 AND kcal_per_100 <= 950),
    protein_per_100    NUMERIC(6,2) NOT NULL CHECK (protein_per_100 >= 0 AND protein_per_100 <= 100),
    carbs_per_100      NUMERIC(6,2) NOT NULL CHECK (carbs_per_100 >= 0 AND carbs_per_100 <= 100),
    fat_per_100        NUMERIC(6,2) NOT NULL CHECK (fat_per_100 >= 0 AND fat_per_100 <= 100),
    fiber_per_100      NUMERIC(6,2) NOT NULL DEFAULT 0 CHECK (fiber_per_100 >= 0 AND fiber_per_100 <= 100),
    sodium_mg_per_100  NUMERIC(7,2) NOT NULL DEFAULT 0 CHECK (sodium_mg_per_100 >= 0 AND sodium_mg_per_100 <= 40000),
    is_verified        BOOLEAN NOT NULL DEFAULT false,
    created_by         UUID REFERENCES users(id) ON DELETE SET NULL,
    popularity_score   INTEGER NOT NULL DEFAULT 0,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX foods_barcode_public_uidx ON foods (barcode) WHERE barcode IS NOT NULL AND source <> 'private';
CREATE UNIQUE INDEX foods_source_external_uidx ON foods (source, external_id) WHERE external_id IS NOT NULL;
CREATE INDEX foods_created_by_idx ON foods (created_by) WHERE created_by IS NOT NULL;
CREATE INDEX foods_source_idx ON foods (source);
CREATE INDEX foods_name_trgm_idx ON foods USING GIN (name gin_trgm_ops);

-- 4. Brazilian Household Measures & Servings (F05)
CREATE TABLE food_servings (
    id              UUID PRIMARY KEY,
    food_id         UUID NOT NULL REFERENCES foods(id) ON DELETE CASCADE,
    label           TEXT NOT NULL CHECK (length(label) <= 60),
    amount_in_base  NUMERIC(7,2) NOT NULL CHECK (amount_in_base > 0),
    is_default      BOOLEAN NOT NULL DEFAULT false
);
CREATE INDEX food_servings_food_idx ON food_servings (food_id);

-- 5. User Food Preferences: Favorites & Frequency (F10, F11)
CREATE TABLE user_food_preferences (
    user_id        UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    food_id        UUID NOT NULL REFERENCES foods(id) ON DELETE CASCADE,
    is_favorite    BOOLEAN NOT NULL DEFAULT false,
    use_count      INTEGER NOT NULL DEFAULT 0,
    last_used_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, food_id)
);
CREATE INDEX user_food_prefs_recent_idx ON user_food_preferences (user_id, last_used_at DESC);
CREATE INDEX user_food_prefs_food_idx ON user_food_preferences (food_id);

-- 6. Food Reports for Community Quality (F12)
CREATE TABLE food_reports (
    id          UUID PRIMARY KEY,
    food_id     UUID NOT NULL REFERENCES foods(id) ON DELETE CASCADE,
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    reason      TEXT NOT NULL CHECK (length(reason) <= 500),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX food_reports_food_idx ON food_reports (food_id);
CREATE INDEX food_reports_user_idx ON food_reports (user_id);

-- 7. Customizable Meal Slots & Food Diary with Immutable Snapshot (F01-F06)
CREATE TABLE user_meal_slots (
    id          UUID PRIMARY KEY,
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    slug        TEXT NOT NULL CHECK (length(slug) <= 32),
    name        TEXT NOT NULL CHECK (length(name) <= 40),
    sort_order  SMALLINT NOT NULL DEFAULT 0,
    is_archived BOOLEAN NOT NULL DEFAULT false
);
CREATE INDEX user_meal_slots_user_idx ON user_meal_slots (user_id, sort_order);

CREATE TABLE diary_entries (
    id                UUID PRIMARY KEY,
    user_id           UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    log_date          DATE NOT NULL,
    meal_slot_id      UUID NOT NULL REFERENCES user_meal_slots(id) ON DELETE RESTRICT,
    food_id           UUID REFERENCES foods(id) ON DELETE SET NULL,
    food_name_snap    TEXT NOT NULL CHECK (length(food_name_snap) <= 160),
    serving_label     TEXT NOT NULL CHECK (length(serving_label) <= 60),
    quantity          NUMERIC(7,2) NOT NULL CHECK (quantity > 0),
    grams_total       NUMERIC(7,2) NOT NULL CHECK (grams_total > 0),
    kcal              NUMERIC(7,2) NOT NULL CHECK (kcal >= 0),
    protein_g         NUMERIC(6,2) NOT NULL CHECK (protein_g >= 0),
    carbs_g           NUMERIC(6,2) NOT NULL CHECK (carbs_g >= 0),
    fat_g             NUMERIC(6,2) NOT NULL CHECK (fat_g >= 0),
    fiber_g           NUMERIC(6,2) NOT NULL DEFAULT 0 CHECK (fiber_g >= 0),
    sodium_mg         NUMERIC(7,2) NOT NULL DEFAULT 0 CHECK (sodium_mg >= 0),
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    deleted_at        TIMESTAMPTZ
);
CREATE INDEX diary_entries_user_date_idx ON diary_entries (user_id, log_date) WHERE deleted_at IS NULL;
CREATE INDEX diary_entries_meal_slot_idx ON diary_entries (meal_slot_id);
CREATE INDEX diary_entries_food_idx ON diary_entries (food_id) WHERE food_id IS NOT NULL;

-- 8. Hydration, Exercises (MET catalog + logs) & Weights/Measurements (F20-F22, F27, F28)
CREATE TABLE water_logs (
    id          UUID PRIMARY KEY,
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    log_date    DATE NOT NULL,
    amount_ml   INTEGER NOT NULL CHECK (amount_ml BETWEEN -5000 AND 5000),
    logged_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX water_logs_user_date_idx ON water_logs (user_id, log_date);

CREATE TABLE exercise_catalog (
    id          UUID PRIMARY KEY,
    slug        TEXT NOT NULL UNIQUE CHECK (length(slug) <= 60),
    name        TEXT NOT NULL CHECK (length(name) <= 80),
    category    TEXT NOT NULL CHECK (length(category) <= 40),
    met_value   NUMERIC(4,2) NOT NULL CHECK (met_value > 0 AND met_value <= 25)
);

CREATE TABLE exercise_logs (
    id            UUID PRIMARY KEY,
    user_id       UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    log_date      DATE NOT NULL,
    activity_name TEXT NOT NULL CHECK (length(activity_name) <= 80),
    met_value     NUMERIC(4,2),
    duration_min  SMALLINT CHECK (duration_min IS NULL OR duration_min BETWEEN 1 AND 1440),
    kcal_burned   INTEGER NOT NULL CHECK (kcal_burned BETWEEN 1 AND 6000),
    source        TEXT NOT NULL DEFAULT 'met' CHECK (source IN ('met', 'manual')),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    deleted_at    TIMESTAMPTZ
);
CREATE INDEX exercise_logs_user_date_idx ON exercise_logs (user_id, log_date) WHERE deleted_at IS NULL;

CREATE TABLE weight_logs (
    id            UUID PRIMARY KEY,
    user_id       UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    log_date      DATE NOT NULL,
    weight_kg     NUMERIC(5,2) NOT NULL CHECK (weight_kg BETWEEN 25 AND 350),
    waist_cm      NUMERIC(5,1) CHECK (waist_cm IS NULL OR waist_cm BETWEEN 30 AND 250),
    hip_cm        NUMERIC(5,1) CHECK (hip_cm IS NULL OR hip_cm BETWEEN 40 AND 250),
    arm_cm        NUMERIC(4,1) CHECK (arm_cm IS NULL OR arm_cm BETWEEN 15 AND 80),
    body_fat_pct  NUMERIC(4,1) CHECK (body_fat_pct IS NULL OR body_fat_pct BETWEEN 2 AND 75),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (user_id, log_date)
);
CREATE INDEX weight_logs_user_date_desc_idx ON weight_logs (user_id, log_date DESC);

-- 9. Recipes & Saved Combos — Phase 2 (F18, F19)
CREATE TABLE user_recipes (
    id             UUID PRIMARY KEY,
    user_id        UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind           TEXT NOT NULL CHECK (kind IN ('recipe', 'combo')),
    name           TEXT NOT NULL CHECK (length(name) <= 120),
    servings_yield NUMERIC(5,2) NOT NULL DEFAULT 1 CHECK (servings_yield > 0),
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX user_recipes_user_idx ON user_recipes (user_id);

CREATE TABLE user_recipe_items (
    id          UUID PRIMARY KEY,
    recipe_id   UUID NOT NULL REFERENCES user_recipes(id) ON DELETE CASCADE,
    food_id     UUID NOT NULL REFERENCES foods(id) ON DELETE RESTRICT,
    grams_total NUMERIC(7,2) NOT NULL CHECK (grams_total > 0)
);
CREATE INDEX user_recipe_items_recipe_idx ON user_recipe_items (recipe_id);
CREATE INDEX user_recipe_items_food_idx ON user_recipe_items (food_id);

-- 10. Atomic Idempotency Keys & Search Index Outbox (F07, F09, F33)
CREATE TABLE idempotency_keys (
    user_id       UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    key           TEXT NOT NULL CHECK (length(key) <= 128),
    request_hash  TEXT NOT NULL,
    state         TEXT NOT NULL CHECK (state IN ('in_progress', 'succeeded')),
    status_code   SMALLINT,
    response_body JSONB,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at    TIMESTAMPTZ NOT NULL DEFAULT (now() + INTERVAL '14 days'),
    PRIMARY KEY (user_id, key)
);
CREATE INDEX idempotency_keys_expires_idx ON idempotency_keys (expires_at);

CREATE TABLE search_index_outbox (
    id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    food_id      UUID NOT NULL,
    operation    TEXT NOT NULL CHECK (operation IN ('upsert', 'delete')),
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    processed_at TIMESTAMPTZ
);
CREATE INDEX search_outbox_pending_idx ON search_index_outbox (id) WHERE processed_at IS NULL;

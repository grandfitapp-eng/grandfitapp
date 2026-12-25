-- GrandFit Migration 0004: Fitness / Workout Module (W01-W32)
-- Forward-only, strict PostgreSQL 17 types (TEXT+CHECK, TIMESTAMPTZ, NUMERIC, UUID, pg_trgm, all FKs indexed).

-- 1. Exercise Catalog (official PT-BR + custom user exercises)
CREATE TABLE workout_exercises (
    id                 UUID PRIMARY KEY,
    owner_user_id      UUID REFERENCES users(id) ON DELETE CASCADE,
    slug               TEXT UNIQUE CHECK (slug IS NULL OR length(slug) <= 110),
    name_pt            TEXT NOT NULL CHECK (length(name_pt) BETWEEN 1 AND 120),
    search_text        TEXT NOT NULL,
    muscle_group       TEXT NOT NULL CHECK (muscle_group IN (
                         'chest','back','quads','hamstrings','glutes','shoulders',
                         'biceps','triceps','forearms','core','calves','cardio','mobility'
                       )),
    primary_muscles    TEXT[] NOT NULL DEFAULT '{}',
    secondary_muscles  TEXT[] NOT NULL DEFAULT '{}',
    equipment          TEXT NOT NULL CHECK (equipment IN (
                         'bodyweight','dumbbell','barbell','machine','cable',
                         'kettlebell','band','bench','other'
                       )),
    tracking_mode      TEXT NOT NULL DEFAULT 'weight_reps' CHECK (tracking_mode IN (
                         'weight_reps','bodyweight_reps','assisted_reps','duration','distance_duration'
                       )),
    level              TEXT NOT NULL DEFAULT 'intermediate' CHECK (level IN ('beginner','intermediate','advanced')),
    met_value          NUMERIC(4,2) NOT NULL DEFAULT 5.00 CHECK (met_value BETWEEN 1.5 AND 18.0),
    instructions_pt    TEXT[] NOT NULL DEFAULT '{}',
    common_mistakes_pt TEXT[] NOT NULL DEFAULT '{}',
    media_kind         TEXT NOT NULL DEFAULT 'svg' CHECK (media_kind IN ('webp','gif','video','svg')),
    media_url          TEXT CHECK (media_url IS NULL OR length(media_url) <= 240),
    poster_url         TEXT CHECK (poster_url IS NULL OR length(poster_url) <= 240),
    popularity_score   INTEGER NOT NULL DEFAULT 0,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX workout_exercises_owner_idx ON workout_exercises (owner_user_id);
CREATE INDEX workout_exercises_filter_idx ON workout_exercises (muscle_group, equipment, popularity_score DESC);
CREATE INDEX workout_exercises_search_trgm_idx ON workout_exercises USING GIN (search_text gin_trgm_ops);

-- 2. User Workout Preferences (W31: available equipment, default rest, sound, RPE toggle)
CREATE TABLE user_workout_prefs (
    user_id              UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    default_rest_sec     SMALLINT NOT NULL DEFAULT 90 CHECK (default_rest_sec BETWEEN 15 AND 600),
    sound_enabled        BOOLEAN NOT NULL DEFAULT TRUE,
    show_rpe             BOOLEAN NOT NULL DEFAULT FALSE,
    sync_to_diary        BOOLEAN NOT NULL DEFAULT TRUE,
    available_equipment  TEXT[] NOT NULL DEFAULT '{}',
    updated_at           TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 3. Saved Workout Routines / Fichas (W08, W09, W10)
CREATE TABLE workout_routines (
    id               UUID PRIMARY KEY,
    user_id          UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name             TEXT NOT NULL CHECK (length(name) BETWEEN 1 AND 100),
    description      TEXT CHECK (description IS NULL OR length(description) <= 280),
    weekdays         SMALLINT[] NOT NULL DEFAULT '{}',
    position         SMALLINT NOT NULL DEFAULT 0,
    is_archived      BOOLEAN NOT NULL DEFAULT FALSE,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    deleted_at       TIMESTAMPTZ
);
CREATE INDEX workout_routines_user_idx ON workout_routines (user_id, position) WHERE deleted_at IS NULL;

-- 4. Exercises inside a Routine (supports supersets & pinned setup notes)
CREATE TABLE workout_routine_exercises (
    id                UUID PRIMARY KEY,
    routine_id        UUID NOT NULL REFERENCES workout_routines(id) ON DELETE CASCADE,
    exercise_id       UUID NOT NULL REFERENCES workout_exercises(id) ON DELETE RESTRICT,
    position          SMALLINT NOT NULL CHECK (position >= 0),
    target_sets       SMALLINT NOT NULL DEFAULT 3 CHECK (target_sets BETWEEN 1 AND 20),
    target_reps_min   SMALLINT CHECK (target_reps_min IS NULL OR target_reps_min BETWEEN 1 AND 200),
    target_reps_max   SMALLINT CHECK (target_reps_max IS NULL OR target_reps_max BETWEEN 1 AND 200),
    rest_seconds      SMALLINT NOT NULL DEFAULT 90 CHECK (rest_seconds BETWEEN 0 AND 600),
    superset_group    SMALLINT,
    pinned_note       TEXT CHECK (pinned_note IS NULL OR length(pinned_note) <= 240)
);
CREATE INDEX workout_routine_ex_routine_idx ON workout_routine_exercises (routine_id, position);
CREATE INDEX workout_routine_ex_exercise_idx ON workout_routine_exercises (exercise_id);

-- 5. Completed / Active Workout Sessions (bridged to Diary via exercise_log_id)
CREATE TABLE workout_sessions (
    id                UUID PRIMARY KEY,
    user_id           UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    routine_id        UUID REFERENCES workout_routines(id) ON DELETE SET NULL,
    exercise_log_id   UUID REFERENCES exercise_logs(id) ON DELETE SET NULL,
    title             TEXT NOT NULL CHECK (length(title) BETWEEN 1 AND 120),
    log_date          DATE NOT NULL,
    started_at        TIMESTAMPTZ NOT NULL,
    finished_at       TIMESTAMPTZ,
    duration_sec      INTEGER CHECK (duration_sec IS NULL OR duration_sec BETWEEN 1 AND 43200),
    total_volume_kg   NUMERIC(10,2) NOT NULL DEFAULT 0,
    total_sets        SMALLINT NOT NULL DEFAULT 0,
    kcal_burned       INTEGER NOT NULL DEFAULT 0 CHECK (kcal_burned BETWEEN 0 AND 6000),
    notes             TEXT CHECK (notes IS NULL OR length(notes) <= 500),
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    deleted_at        TIMESTAMPTZ
);
CREATE INDEX workout_sessions_user_date_idx ON workout_sessions (user_id, log_date DESC, started_at DESC) WHERE deleted_at IS NULL;
CREATE INDEX workout_sessions_routine_idx ON workout_sessions (routine_id);
CREATE INDEX workout_sessions_exlog_idx ON workout_sessions (exercise_log_id);

-- 6. Exercises executed in a Session + Individual Sets
CREATE TABLE workout_session_exercises (
    id             UUID PRIMARY KEY,
    session_id     UUID NOT NULL REFERENCES workout_sessions(id) ON DELETE CASCADE,
    exercise_id    UUID NOT NULL REFERENCES workout_exercises(id) ON DELETE RESTRICT,
    position       SMALLINT NOT NULL CHECK (position >= 0),
    superset_group SMALLINT,
    rest_seconds   SMALLINT NOT NULL DEFAULT 90 CHECK (rest_seconds BETWEEN 0 AND 600),
    notes          TEXT CHECK (notes IS NULL OR length(notes) <= 240)
);
CREATE INDEX workout_session_ex_session_idx ON workout_session_exercises (session_id, position);
CREATE INDEX workout_session_ex_exercise_idx ON workout_session_exercises (exercise_id);

CREATE TABLE workout_sets (
    id                  UUID PRIMARY KEY,
    session_exercise_id UUID NOT NULL REFERENCES workout_session_exercises(id) ON DELETE CASCADE,
    set_number          SMALLINT NOT NULL CHECK (set_number BETWEEN 1 AND 50),
    set_type            TEXT NOT NULL DEFAULT 'working' CHECK (set_type IN ('working','warmup','drop','failure')),
    weight_kg           NUMERIC(6,2) CHECK (weight_kg IS NULL OR weight_kg BETWEEN 0 AND 1000),
    reps                SMALLINT CHECK (reps IS NULL OR reps BETWEEN 0 AND 500),
    duration_sec        INTEGER CHECK (duration_sec IS NULL OR duration_sec BETWEEN 0 AND 43200),
    distance_m          NUMERIC(8,2) CHECK (distance_m IS NULL OR distance_m BETWEEN 0 AND 200000),
    rpe                 NUMERIC(3,1) CHECK (rpe IS NULL OR rpe BETWEEN 5.0 AND 10.0),
    est_1rm_kg          NUMERIC(6,2),
    is_pr               BOOLEAN NOT NULL DEFAULT FALSE,
    completed_at        TIMESTAMPTZ
);
CREATE INDEX workout_sets_session_ex_idx ON workout_sets (session_exercise_id, set_number);

-- 7. Materialized Per-User Exercise Stats (O(1) "Anterior" column, PRs, favorites & pinned notes)
CREATE TABLE user_exercise_stats (
    user_id            UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    exercise_id        UUID NOT NULL REFERENCES workout_exercises(id) ON DELETE CASCADE,
    is_favorite        BOOLEAN NOT NULL DEFAULT FALSE,
    best_weight_kg     NUMERIC(6,2),
    best_1rm_kg        NUMERIC(6,2),
    best_set_volume_kg NUMERIC(8,2),
    last_session_sets  JSONB NOT NULL DEFAULT '[]',
    pinned_note        TEXT CHECK (pinned_note IS NULL OR length(pinned_note) <= 240),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, exercise_id)
);
CREATE INDEX user_exercise_stats_exercise_idx ON user_exercise_stats (exercise_id);

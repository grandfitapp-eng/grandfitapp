-- GrandFit Migration 0007: workout generator metadata and preferences (T-2101)
-- Forward-only, additive. Nullable columns or constant defaults: no table rewrite, and the previous
-- API version keeps working against this schema. Values are filled by the seed, not here.

SET LOCAL lock_timeout = '5s';

ALTER TABLE workout_exercises
    ADD COLUMN mechanic TEXT
        CHECK (mechanic IN ('compound', 'isolation')),
    ADD COLUMN movement_pattern TEXT
        CHECK (length(movement_pattern) BETWEEN 1 AND 40),
    ADD COLUMN variation_family TEXT
        CHECK (length(variation_family) BETWEEN 1 AND 60),
    ADD COLUMN requirements TEXT[] NOT NULL DEFAULT '{}'
        CHECK (requirements <@ ARRAY['bench','incline_bench','pullup_bar','dip_bars','anchor','gym']),
    ADD COLUMN is_unilateral BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN generator_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (generator_status IN ('pending', 'eligible', 'experienced_only', 'excluded')),
    ADD CONSTRAINT workout_exercises_generator_ready CHECK (
        generator_status IN ('pending', 'excluded')
        OR (mechanic IS NOT NULL AND movement_pattern IS NOT NULL AND variation_family IS NOT NULL)
    );

ALTER TABLE user_workout_prefs
    ADD COLUMN training_level TEXT
        CHECK (training_level IN ('beginner', 'intermediate', 'advanced')),
    ADD COLUMN training_goal TEXT
        CHECK (training_goal IN ('health', 'muscle', 'strength')),
    ADD COLUMN training_minutes SMALLINT
        CHECK (training_minutes IN (20, 30, 45, 60)),
    ADD COLUMN available_accessories TEXT[] NOT NULL DEFAULT '{}'
        CHECK (available_accessories <@ ARRAY['bench','incline_bench','pullup_bar','dip_bars','anchor','gym']);

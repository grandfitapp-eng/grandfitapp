-- GrandFit Migration 0008: weekly training frequency and daily routine (T-2703)
-- Forward-only, additive. Nullable columns: no table rewrite, and the previous API version keeps
-- working against this schema. NULL means the person has not answered yet.

SET LOCAL lock_timeout = '5s';

ALTER TABLE user_profiles
    ADD COLUMN training_days_per_week SMALLINT
        CHECK (training_days_per_week BETWEEN 0 AND 7),
    ADD COLUMN daily_routine TEXT
        CHECK (daily_routine IN ('seated', 'standing', 'moving', 'heavy'));

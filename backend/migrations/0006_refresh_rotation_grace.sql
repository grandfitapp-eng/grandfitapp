-- GrandFit Migration 0006: retry window for a lost refresh response (ISS-024)
-- Forward-only, additive. Nullable column without default: no table rewrite.
-- Set only when a client exchanges the token, never on logout or password change.

ALTER TABLE refresh_tokens ADD COLUMN rotated_at TIMESTAMPTZ;

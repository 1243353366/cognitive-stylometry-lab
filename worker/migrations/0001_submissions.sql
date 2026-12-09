-- Submissions stored for owner retrieval only.
-- The retrieval token itself is never stored, only its SHA-256 hash.
-- Storage is minimized: only the original record is kept. Analysis
-- and export are deterministic functions of the record and are
-- recomputed on retrieval; engine_version records which engine the
-- submission was analyzed with.
CREATE TABLE IF NOT EXISTS submissions (
    id TEXT PRIMARY KEY,
    token_hash TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    word_count INTEGER NOT NULL,
    tier INTEGER NOT NULL,
    engine_version TEXT NOT NULL,
    record_json TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_submissions_expires_at
ON submissions (expires_at);

-- Fixed-window rate limiting by HMAC of the client address.
-- The raw address is never stored.
CREATE TABLE IF NOT EXISTS rate_limits (
    client_hash TEXT NOT NULL,
    window_start TEXT NOT NULL,
    request_count INTEGER NOT NULL,
    PRIMARY KEY (client_hash, window_start)
);

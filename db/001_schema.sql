CREATE TABLE IF NOT EXISTS objects (
    key         TEXT PRIMARY KEY,
    sha256      CHAR(64) NOT NULL,
    size_bytes  BIGINT NOT NULL CHECK (size_bytes >= 0),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
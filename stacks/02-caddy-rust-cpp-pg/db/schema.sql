CREATE TABLE IF NOT EXISTS hosts (
    id          TEXT PRIMARY KEY,
    region      TEXT NOT NULL DEFAULT 'local',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS metric_samples (
    id          BIGSERIAL PRIMARY KEY,
    host_id     TEXT NOT NULL REFERENCES hosts(id),
    cpu_pct     DOUBLE PRECISION NOT NULL,
    mem_pct     DOUBLE PRECISION NOT NULL,
    io_wait_pct DOUBLE PRECISION NOT NULL,
    load_1m     DOUBLE PRECISION NOT NULL,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_metrics_host_time
    ON metric_samples (host_id, recorded_at DESC);

CREATE TABLE IF NOT EXISTS anomaly_events (
    id          BIGSERIAL PRIMARY KEY,
    host_id     TEXT NOT NULL REFERENCES hosts(id),
    metric_name TEXT NOT NULL,
    latest_val  DOUBLE PRECISION NOT NULL,
    z_score     DOUBLE PRECISION NOT NULL,
    ewma        DOUBLE PRECISION NOT NULL,
    is_anomaly  BOOLEAN NOT NULL,
    scored_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Least-privilege roles (replace passwords via env/vault in Day 2)
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'ingest_rw') THEN
        CREATE ROLE ingest_rw LOGIN PASSWORD 'ingest_local_pass';
    END IF;
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'scoring_rw') THEN
        CREATE ROLE scoring_rw LOGIN PASSWORD 'scoring_local_pass';
    END IF;
END
$$;

GRANT CONNECT ON DATABASE telemetry TO ingest_rw, scoring_rw;
GRANT USAGE ON SCHEMA public TO ingest_rw, scoring_rw;
GRANT SELECT, INSERT ON hosts TO ingest_rw;
GRANT INSERT ON metric_samples TO ingest_rw;
GRANT USAGE, SELECT ON SEQUENCE metric_samples_id_seq TO ingest_rw;
GRANT SELECT ON hosts, metric_samples TO scoring_rw;
GRANT SELECT, INSERT ON anomaly_events TO scoring_rw;
GRANT USAGE, SELECT ON SEQUENCE anomaly_events_id_seq TO scoring_rw;

-- Rust ingest-api: upsert hosts, insert metrics only
GRANT SELECT, INSERT ON hosts TO ingest_rw;
GRANT INSERT ON metric_samples TO ingest_rw;
GRANT USAGE, SELECT ON SEQUENCE metric_samples_id_seq TO ingest_rw;

-- C++ scoring-api: read metrics, write anomaly events
GRANT SELECT ON hosts, metric_samples TO scoring_rw;
GRANT SELECT, INSERT ON anomaly_events TO scoring_rw;
GRANT USAGE, SELECT ON SEQUENCE anomaly_events_id_seq TO scoring_rw;

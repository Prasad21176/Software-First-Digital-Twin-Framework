-- Reference schema (the backend creates the same tables automatically via SQLAlchemy).
-- TimescaleDB: sensor_readings becomes a hypertable partitioned by ts.
CREATE EXTENSION IF NOT EXISTS timescaledb;

CREATE TABLE IF NOT EXISTS patients (
  id           VARCHAR(36) PRIMARY KEY,
  display_name VARCHAR(64)  NOT NULL,
  age          INTEGER      NOT NULL,
  weight_kg    DOUBLE PRECISION NOT NULL,
  components   JSON         NOT NULL,     -- polypill: list of drug names
  dose_times   JSON         NOT NULL,     -- ["08:00","20:00"]
  chip_uid     VARCHAR(16)  NOT NULL
);

CREATE TABLE IF NOT EXISTS sensor_readings (
  ts             TIMESTAMPTZ NOT NULL,
  id             VARCHAR(36) NOT NULL,
  patient_id     VARCHAR(36) NOT NULL REFERENCES patients(id),
  chip_uid       VARCHAR(16) NOT NULL,
  accel_g DOUBLE PRECISION, gyro_dps DOUBLE PRECISION, temp_delta_c DOUBLE PRECISION,
  pressure_pa DOUBLE PRECISION, humidity_delta DOUBLE PRECISION,
  PRIMARY KEY (ts, id)
);
SELECT create_hypertable('sensor_readings', 'ts', if_not_exists => TRUE);
CREATE INDEX IF NOT EXISTS ix_readings_patient ON sensor_readings (patient_id, ts DESC);

CREATE TABLE IF NOT EXISTS ingestion_events (
  id VARCHAR(36) PRIMARY KEY, ts TIMESTAMPTZ NOT NULL, patient_id VARCHAR(36) NOT NULL REFERENCES patients(id),
  verdict VARCHAR(16) NOT NULL, confidence DOUBLE PRECISION NOT NULL, simulated_kind VARCHAR(24), explanation JSON
);

CREATE TABLE IF NOT EXISTS audit_log (   -- append-only hash chain; REVOKE UPDATE/DELETE from the app role in production
  "index" INTEGER PRIMARY KEY, ts VARCHAR(40) NOT NULL, payload TEXT NOT NULL,
  prev_hash VARCHAR(64) NOT NULL, hash VARCHAR(64) NOT NULL
);
-- REVOKE UPDATE, DELETE ON audit_log FROM bisc_app;

-- Example query: average swallow-pressure per patient per hour
-- SELECT time_bucket('1 hour', ts) AS hour, patient_id, avg(pressure_pa) FROM sensor_readings GROUP BY 1, 2 ORDER BY 1;

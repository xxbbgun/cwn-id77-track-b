-- StormEye schema · PostgreSQL 16 · items table doubles as the Outbox
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE users (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  username text UNIQUE NOT NULL,
  password_hash text NOT NULL,
  role text NOT NULL CHECK (role IN ('staff','reviewer','admin')),
  unit text
);

CREATE TABLE sessions (
  token text PRIMARY KEY,
  user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  expires_at timestamptz NOT NULL
);

CREATE TABLE batches (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  submitted_by uuid NOT NULL REFERENCES users(id),
  unit text NOT NULL,
  urgent boolean NOT NULL DEFAULT false,
  item_count int NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE SEQUENCE enqueue_seq;
CREATE SEQUENCE dispatch_seq START 1 MINVALUE 1;

CREATE TABLE items (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  batch_id uuid NOT NULL REFERENCES batches(id) ON DELETE CASCADE,
  unit text NOT NULL,
  urgent boolean NOT NULL DEFAULT false,
  enqueue_order bigint NOT NULL DEFAULT nextval('enqueue_seq'),
  file_name text NOT NULL,
  mime_type text NOT NULL,
  size_bytes int NOT NULL,
  data bytea NOT NULL,
  width_px int NOT NULL,
  height_px int NOT NULL,
  s_px int NOT NULL,
  w_px bigint NOT NULL,
  p_px bigint NOT NULL,
  status text NOT NULL DEFAULT 'QUEUED',
  original_status text,
  seq bigint,
  attempts int NOT NULL DEFAULT 0,
  label text,
  conf_pct int,
  p_pct int,
  summary_th text,
  summary_len int,
  raw jsonb,
  answer jsonb,
  upstream text,
  request_id text,
  error text,
  created_at timestamptz NOT NULL DEFAULT now(),
  completed_at timestamptz
);
CREATE INDEX items_queue_idx ON items (status, urgent, enqueue_order);
CREATE INDEX items_batch_idx ON items (batch_id);

CREATE TABLE item_overrides (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  item_id uuid NOT NULL REFERENCES items(id) ON DELETE CASCADE,
  prev_status text NOT NULL,
  new_status text NOT NULL,
  reason text NOT NULL,
  overridden_by uuid NOT NULL REFERENCES users(id),
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE upstream_stats (
  upstream text PRIMARY KEY,
  response_count int NOT NULL DEFAULT 0,
  last_ok boolean NOT NULL DEFAULT true,
  last_response_at timestamptz,
  last_err_at timestamptz
);

CREATE TABLE system_state (
  key text PRIMARY KEY,
  value text NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now()
);
INSERT INTO system_state (key, value) VALUES ('dispatcher_paused', 'false'), ('urgent_streak', '0');

-- test accounts (mock mode password: Hw-test-pass) · scrypt$salt$hash
INSERT INTO users (username, password_hash, role, unit) VALUES
  ('staff1',    'scrypt$97c32cf990231f038776ee4784c29399$7f554e1f432266dabd4d4de1990d5183e88bbd6ac82eaa757a51c210191d829c', 'staff',    'U1'),
  ('staff2',    'scrypt$97c32cf990231f038776ee4784c29399$7f554e1f432266dabd4d4de1990d5183e88bbd6ac82eaa757a51c210191d829c', 'staff',    'U2'),
  ('reviewer1', 'scrypt$97c32cf990231f038776ee4784c29399$7f554e1f432266dabd4d4de1990d5183e88bbd6ac82eaa757a51c210191d829c', 'reviewer', NULL),
  ('admin1',    'scrypt$97c32cf990231f038776ee4784c29399$7f554e1f432266dabd4d4de1990d5183e88bbd6ac82eaa757a51c210191d829c', 'admin',    NULL);

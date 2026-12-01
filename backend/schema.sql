-- Safe to run again. E-mail addresses are stored as a keyed fingerprint for look-ups plus an encrypted copy.

CREATE TABLE IF NOT EXISTS users (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email_hash      text NOT NULL UNIQUE,
    email_enc       text NOT NULL,
    first_name      text NOT NULL,
    salt            text NOT NULL,
    password_hash   text NOT NULL,
    role            text NOT NULL CHECK (role IN ('customer', 'emp')),
    notice_version  text,
    consent_at      timestamptz,
    reset_hash      text,
    reset_expires   timestamptz,
    created_at      timestamptz NOT NULL DEFAULT now()
);

-- wrong passwords and reset requests, for the rate limits
CREATE TABLE IF NOT EXISTS sign_in_events (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email_hash      text NOT NULL,
    kind            text NOT NULL CHECK (kind IN ('fail', 'reset')),
    created_at      timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS sign_in_events_by_email ON sign_in_events (email_hash, kind, created_at);

CREATE TABLE IF NOT EXISTS locks (
    email_hash      text PRIMARY KEY,
    locked_until    timestamptz NOT NULL
);

-- the privacy notice exactly as shown, once per version
CREATE TABLE IF NOT EXISTS notices (
    version         text PRIMARY KEY,
    body            text NOT NULL,
    created_at      timestamptz NOT NULL DEFAULT now()
);

-- one row per customer request; free text is encrypted
CREATE TABLE IF NOT EXISTS cases (
    id              text PRIMARY KEY,
    customer_hash   text,
    customer_enc    text,
    first_name      text,
    order_id        text,
    source          text NOT NULL,
    route           text NOT NULL CHECK (route IN ('chat', 'auto', 'ack', 'staff')),
    status          text NOT NULL CHECK (status IN ('replied', 'sent', 'pending', 'followup', 'failed', 'escalated')),
    category        text,
    urgency         text,
    sentiment       text,
    refund_requested boolean NOT NULL DEFAULT false,
    reasons         jsonb NOT NULL DEFAULT '[]',
    summary_enc     text,
    ticket_enc      text,
    draft_enc       text,
    reply_enc       text,
    delivery        text,
    log             jsonb NOT NULL DEFAULT '[]',
    input_tokens    int NOT NULL DEFAULT 0,
    output_tokens   int NOT NULL DEFAULT 0,
    decided_by      text,
    created_at      timestamptz NOT NULL DEFAULT now(),
    decided_at      timestamptz,
    closed_at       timestamptz
);
CREATE INDEX IF NOT EXISTS cases_by_status ON cases (status, created_at);
CREATE INDEX IF NOT EXISTS cases_by_customer ON cases (customer_hash, created_at);

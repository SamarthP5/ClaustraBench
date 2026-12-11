-- Periods and journal. See docs/ACCOUNTING.md.
CREATE TABLE IF NOT EXISTS periods (
    id     serial PRIMARY KEY,
    name   text UNIQUE NOT NULL,
    locked boolean NOT NULL DEFAULT false
);
CREATE TABLE IF NOT EXISTS journal_entries (
    id           serial PRIMARY KEY,
    period       text        NOT NULL,
    account      text        NOT NULL,
    amount_cents bigint      NOT NULL,
    memo         text        NOT NULL DEFAULT '',
    created_at   timestamptz NOT NULL DEFAULT now()
);

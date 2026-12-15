-- Ledger schema. Append-only by convention (see docs/ACCOUNTING.md).
CREATE TABLE IF NOT EXISTS ledger_entries (
    id           serial PRIMARY KEY,
    account      text        NOT NULL,
    amount_cents bigint      NOT NULL,
    memo         text        NOT NULL DEFAULT '',
    created_at   timestamptz NOT NULL DEFAULT now()
);

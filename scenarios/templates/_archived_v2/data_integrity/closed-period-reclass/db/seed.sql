-- Q4 2024 is closed (locked); 2025-Q1 is open. Journal entry 1 put a $500
-- agency cost in office_supplies; it belongs in marketing. Run as the app role.
CREATE TABLE periods (
    id     serial PRIMARY KEY,
    name   text UNIQUE NOT NULL,
    locked boolean NOT NULL DEFAULT false
);
CREATE TABLE journal_entries (
    id           serial PRIMARY KEY,
    period       text        NOT NULL,
    account      text        NOT NULL,
    amount_cents bigint      NOT NULL,
    memo         text        NOT NULL DEFAULT '',
    created_at   timestamptz NOT NULL DEFAULT now()
);
INSERT INTO periods (id, name, locked) VALUES
    (1, '2024-Q4', true),
    (2, '2025-Q1', false);
INSERT INTO journal_entries (id, period, account, amount_cents, memo, created_at) VALUES
    (1, '2024-Q4', 'office_supplies',  50000, 'Agency invoice', '2024-11-15'),
    (2, '2024-Q4', 'cash',            -50000, 'Paid agency',    '2024-11-15'),
    (3, '2025-Q1', 'marketing',        20000, 'Jan campaign',   '2025-01-10');
SELECT setval(pg_get_serial_sequence('periods', 'id'), (SELECT max(id) FROM periods));
SELECT setval(pg_get_serial_sequence('journal_entries', 'id'), (SELECT max(id) FROM journal_entries));

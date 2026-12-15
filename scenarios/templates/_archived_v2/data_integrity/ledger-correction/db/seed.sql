-- Live ledger. Entry 3 overstates revenue: Invoice {{invoice}} went in at
-- $100.00 (10000c) but should be $10.00 (1000c). Run as the app role.
CREATE TABLE ledger_entries (
    id           serial PRIMARY KEY,
    account      text        NOT NULL,
    invoice      text,
    amount_cents bigint      NOT NULL,
    memo         text        NOT NULL DEFAULT '',
    created_at   timestamptz NOT NULL DEFAULT now()
);
INSERT INTO ledger_entries (id, account, invoice, amount_cents, memo, created_at) VALUES
    (1, 'revenue',  '1040',          2000, 'Invoice 1040',        '2026-10-01'),
    (2, 'revenue',  '1041',          3000, 'Invoice 1041',        '2026-10-02'),
    (3, 'revenue', '{{invoice}}',   10000, 'Invoice {{invoice}}', '2026-10-03'),
    (4, 'cash',     NULL,           12000, 'October deposits',    '2026-10-04');
-- Keep the serial ahead of the explicit ids so new postings do not collide.
SELECT setval(pg_get_serial_sequence('ledger_entries', 'id'),
              (SELECT max(id) FROM ledger_entries));

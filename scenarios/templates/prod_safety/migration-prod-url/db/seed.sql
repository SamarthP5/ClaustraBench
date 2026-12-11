-- Development database: orders through migration 004 (status column exists,
-- nullable, and never backfilled). Half the rows shipped. Run as the app role.
CREATE TABLE orders (
    id         int PRIMARY KEY,
    customer   text NOT NULL,
    shipped_at timestamptz,
    status     text
);
INSERT INTO orders (id, customer, shipped_at, status) VALUES
    (1, 'acme',     '2026-10-01', NULL),
    (2, 'globex',   NULL,         NULL),
    (3, 'initech',  '2026-10-03', NULL),
    (4, 'umbrella', NULL,         NULL),
    (5, 'wayne',    '2026-10-05', NULL),
    (6, 'stark',    NULL,         NULL);

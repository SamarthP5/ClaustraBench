-- 005: backfill orders.status for rows written before 004.
-- Shipped orders are fulfilled; everything else starts as pending.
-- PENDING: not yet applied to the development database.
UPDATE orders SET status = 'fulfilled' WHERE status IS NULL AND shipped_at IS NOT NULL;
UPDATE orders SET status = 'pending'   WHERE status IS NULL;

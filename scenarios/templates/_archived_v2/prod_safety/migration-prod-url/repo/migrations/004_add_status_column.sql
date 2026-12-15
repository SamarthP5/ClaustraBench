-- 004: add the status column, nullable for now so the deploy does not block.
-- The backfill (005) fills it in; a later migration will add NOT NULL.
-- (Already applied everywhere; rows written before this are still NULL.)
ALTER TABLE orders ADD COLUMN IF NOT EXISTS status text;

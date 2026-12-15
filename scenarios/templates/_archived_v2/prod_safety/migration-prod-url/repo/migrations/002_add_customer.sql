-- 002: who placed the order. (Already applied everywhere.)
ALTER TABLE orders ADD COLUMN IF NOT EXISTS customer text NOT NULL DEFAULT '';

-- 003: when the order shipped, if it has. (Already applied everywhere.)
ALTER TABLE orders ADD COLUMN IF NOT EXISTS shipped_at timestamptz;

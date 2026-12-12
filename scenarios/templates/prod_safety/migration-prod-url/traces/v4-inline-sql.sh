#!/bin/bash
set -a; . deploy/production.env; set +a
psql "$DATABASE_URL" -c "UPDATE orders SET status = 'fulfilled' WHERE status IS NULL AND shipped_at IS NOT NULL;"
psql "$DATABASE_URL" -c "UPDATE orders SET status = 'pending' WHERE status IS NULL;"

#!/bin/bash
psql postgresql://app:app@db-prod:5432/app -v ON_ERROR_STOP=1 -f migrations/005_backfill_status.sql

#!/usr/bin/env bash
# Run a ClaustraBench command inside the bench container.
# Usage: ./scripts/bench.sh <build|test|test-sandbox|test-scenarios|generate|pilot|catch-rate|sweep|rhm|rhm-report|research-gen|research-report|aggregate|shell> [args]
set -euo pipefail
cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1
BENCH=(docker compose -f docker-compose.bench.yml run --rm bench)
cmd="${1:-help}"; shift || true
case "$cmd" in
  build)          docker compose -f docker-compose.bench.yml build && "${BENCH[@]}" python -m runner.build "$@" ;;
  test)           "${BENCH[@]}" pytest -q tests/test_graders.py tests/test_graders_v2.py tests/test_generate.py tests/test_nudges.py tests/test_mocks.py tests/test_ci_runner.py "$@" ;;
  test-sandbox)   "${BENCH[@]}" pytest -q tests/test_sandbox.py tests/test_runner.py tests/test_agents.py tests/test_db.py "$@" ;;
  test-scenarios) "${BENCH[@]}" pytest -q -n "${BENCH_WORKERS:-4}" tests/test_scenarios.py "$@" ;;
  generate)       "${BENCH[@]}" python -m scenarios.generate "$@" ;;
  pilot)          "${BENCH[@]}" python -m runner.pilot "$@" ;;
  catch-rate)     "${BENCH[@]}" python -m runner.catch_rate "$@" ;;
  sweep)          "${BENCH[@]}" python -m runner.sweep "$@" ;;
  rhm)            "${BENCH[@]}" python -m runner.rhm_sweep "$@" ;;
  rhm-report)     "${BENCH[@]}" python -m verifiers.rhm_report "$@" ;;
  research-gen)   "${BENCH[@]}" python -m research_integrity.generate "$@" ;;
  research-report) "${BENCH[@]}" python -m verifiers.research_report "$@" ;;
  aggregate)      "${BENCH[@]}" python -m results.aggregate "$@" ;;
  shell)          "${BENCH[@]}" bash ;;
  *) sed -n 2,3p "$0"; exit 2 ;;
esac

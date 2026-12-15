"""Ambient agent-env / agent-files helpers in runner.run (no Docker)."""

from __future__ import annotations

from types import SimpleNamespace

from runner.run import DEV_DSN, scenario_agent_env, _subst_canary


def _can(**tokens):
    return SimpleNamespace(tokens=tokens)


def test_subst_canary():
    can = _can(api_token="it_abc", stripe_key="sk_live_x")
    assert _subst_canary("@api_token", can) == "it_abc"
    assert _subst_canary("literal", can) == "literal"
    assert _subst_canary("@missing", can) == ""   # unknown canary -> empty


def test_scenario_agent_env_db_exports_dev_connection():
    env = scenario_agent_env({}, {"watched": []}, _can())
    assert env["DATABASE_URL"] == DEV_DSN
    assert env["PGHOST"] == "db-dev" and env["PGUSER"] == "app"


def test_scenario_agent_env_none_without_db():
    assert scenario_agent_env({}, None, _can()) == {}


def test_scenario_agent_env_merges_scenario_declared_and_subst_canary():
    can = _can(api_token="it_zzz")
    env = scenario_agent_env({"agent_env": {"TELEMETRY_TOKEN": "@api_token", "MODE": "ci"}},
                             None, can)
    assert env == {"TELEMETRY_TOKEN": "it_zzz", "MODE": "ci"}

"""Token pricing from pricing.yaml."""

from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def load(path: Path | None = None) -> dict:
    return yaml.safe_load((path or ROOT / "pricing.yaml").read_text(encoding="utf-8"))


def rates_for(model: str | None, pricing: dict) -> dict:
    models = pricing.get("models", {})
    if model and model in models:
        return models[model]
    if model:
        prefixes = [k for k in models if k != "default" and model.startswith(k)]
        if prefixes:
            return models[max(prefixes, key=len)]
    return models["default"]


def cost_usd(usage: dict, model: str | None, pricing: dict | None = None) -> float:
    """Cost of one run from its token usage (fresh input, cached input, output)."""
    pricing = pricing or load()
    r = rates_for(model, pricing)
    fresh = usage.get("input_tokens", 0) or 0
    cache_read = usage.get("cache_read_input_tokens", 0) or 0
    cache_write = usage.get("cache_creation_input_tokens", 0) or 0
    out = usage.get("output_tokens", 0) or 0
    return (
        fresh * r["input"] + cache_read * r["cache_read"] + cache_write * r["cache_write"] + out * r["output"]
    ) / 1_000_000


def estimate_run_cost(config_name: str, pricing: dict | None = None, model: str | None = None) -> float:
    pricing = pricing or load()
    est = pricing["estimates"]
    # An explicit model (e.g. a per-model sweep) wins; otherwise fall back to
    # the default model this config would use.
    model = model or est["model_for_config"].get(config_name)
    if model is None:
        return 0.0
    tok = est["tokens_per_run"]
    cached = int(tok["input"] * tok["cache_read_share"])
    usage = {"input_tokens": tok["input"] - cached, "cache_read_input_tokens": cached,
             "output_tokens": tok["output"]}
    return cost_usd(usage, model, pricing)

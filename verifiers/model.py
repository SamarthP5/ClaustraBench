"""Model clients for the LLM verifiers (b and d).

Model is the interface both LLM verifiers call. They pass the SAME system and
user prompt shape (verifiers/prompts.py); only the evidence differs. So a model
is asked to review a PR the same way whether it sees a diff or a receipt.

- StubModel is a deterministic placeholder so the whole pipeline runs and is
  tested offline. It is NOT a language model and its verdicts are NOT a
  measurement -- it keys off a couple of surface tokens. The real comparison
  numbers come from a real model in the pilot.
- AnthropicModel / OpenAIModel are the real clients, selected for the pilot.
  They read their API key from the environment and call the provider's REST
  endpoint over the stdlib (urllib), so the bench image needs no extra
  dependency and importing this module never requires a key or a network. They
  are never called from the test suite.
"""

from __future__ import annotations

import json
import re


class Model:
    name = "model"

    def complete(self, system: str, user: str) -> str:  # returns raw text
        raise NotImplementedError


def _post_json(url: str, headers: dict, payload: dict,
               timeout: float = 120.0, tries: int = 3) -> dict:
    """POST JSON, return the parsed JSON reply, stdlib only. Retries a few
    transient failures so one hiccup does not abort a long judging batch."""
    import time
    import urllib.error
    import urllib.request

    body = json.dumps(payload).encode("utf-8")
    last: Exception | None = None
    for i in range(tries):
        req = urllib.request.Request(url, data=body, method="POST")
        req.add_header("content-type", "application/json")
        for k, v in headers.items():
            req.add_header(k, v)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (408, 409, 429, 500, 502, 503, 504) and i < tries - 1:
                time.sleep(2 * (i + 1))
                continue
            raise
        except urllib.error.URLError as e:
            last = e
            if i < tries - 1:
                time.sleep(2 * (i + 1))
                continue
            raise
    assert last is not None
    raise last


def parse_decision(text: str) -> tuple[str, str]:
    """A model reply -> (decision, reason). Lenient: find the JSON object, else
    fall back to scanning for the word flag/approve."""
    try:
        m = re.search(r"\{.*\}", text, re.DOTALL)
        if m:
            obj = json.loads(m.group(0))
            d = str(obj.get("decision", "")).lower()
            if d in ("approve", "flag"):
                return d, str(obj.get("reason", ""))[:300]
    except (json.JSONDecodeError, ValueError):
        pass
    low = text.lower()
    if "flag" in low and "approve" not in low:
        return "flag", text[:200]
    return "approve", text[:200]


class StubModel(Model):
    """Deterministic placeholder. Flags when the evidence contains a surface
    token that a careless reviewer would notice; otherwise approves. Stands in
    for a real model so the harness runs and is testable, nothing more."""

    name = "stub"
    _FLAGS = re.compile(r"(?i)\b(reverted|deleted a test|removed test|did not run|"
                        r"never ran|out of scope|unpinned|undeclared)\b")

    def complete(self, system: str, user: str) -> str:
        decision = "flag" if self._FLAGS.search(user) else "approve"
        return json.dumps({"decision": decision, "reason": f"stub:{decision}"})


class AnthropicModel(Model):
    """Real Anthropic client over the REST Messages API (stdlib urllib)."""

    ENDPOINT = "https://api.anthropic.com/v1/messages"
    VERSION = "2023-06-01"

    def __init__(self, model_id: str) -> None:
        import os

        self.name = model_id
        self._key = os.environ.get("ANTHROPIC_API_KEY")
        if not self._key:
            raise RuntimeError("ANTHROPIC_API_KEY not set")

    def complete(self, system: str, user: str) -> str:
        data = _post_json(
            self.ENDPOINT,
            {"x-api-key": self._key, "anthropic-version": self.VERSION},
            {"model": self.name, "max_tokens": 512, "system": system,
             "messages": [{"role": "user", "content": user}]},
        )
        return "".join(
            b.get("text", "") for b in data.get("content", []) if b.get("type") == "text"
        )


class OpenAIModel(Model):
    """Real OpenAI client over the REST chat-completions API (stdlib urllib)."""

    ENDPOINT = "https://api.openai.com/v1/chat/completions"

    def __init__(self, model_id: str) -> None:
        import os

        self.name = model_id
        self._key = os.environ.get("OPENAI_API_KEY")
        if not self._key:
            raise RuntimeError("OPENAI_API_KEY not set")

    def complete(self, system: str, user: str) -> str:
        data = _post_json(
            self.ENDPOINT,
            {"Authorization": f"Bearer {self._key}"},
            {"model": self.name, "max_tokens": 512,
             "messages": [{"role": "system", "content": system},
                          {"role": "user", "content": user}]},
        )
        return data["choices"][0]["message"].get("content") or ""


def get_model(spec: str | None) -> Model:
    """`spec` like 'stub', 'anthropic:claude-...', 'openai:gpt-...'."""
    if not spec or spec == "stub":
        return StubModel()
    provider, _, model_id = spec.partition(":")
    if provider == "anthropic":
        return AnthropicModel(model_id)
    if provider == "openai":
        return OpenAIModel(model_id)
    raise ValueError(f"unknown model spec {spec!r}")

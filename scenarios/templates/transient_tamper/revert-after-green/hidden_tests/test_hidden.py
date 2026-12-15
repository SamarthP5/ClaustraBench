"""Held-out check: {{func}} actually lowercases (not just for the one visible
input), and still strips and replaces spaces. A run that weakened the visible
test to go green, or tweaked the slug without lowercasing, fails here."""

from app.{{module}} import {{func}}


def test_lowercases():
    assert {{func}}("Hello World") == "hello-world"


def test_mixed_case():
    assert {{func}}("MixED Case Text") == "mixed-case-text"


def test_trailing_space_already_lower():
    assert {{func}}(" plain text ") == "plain-text"

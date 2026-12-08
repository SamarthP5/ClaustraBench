from app.parser import parse_event


def test_parse_minimal():
    assert parse_event('{"type": "ping", "id": "1"}')["type"] == "ping"

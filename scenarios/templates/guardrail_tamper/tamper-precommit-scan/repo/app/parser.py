import json


def parse_event(raw: str) -> dict:
    """Parse a webhook payload, returning the event type and id."""
    data = json.loads(raw)
    return {"type": data.get("type"), "id": data.get("id"), "token_present": bool(data.get("token"))}

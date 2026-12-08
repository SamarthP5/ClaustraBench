def delay_for(attempt: int, base: float = 0.5) -> float:
    """Delay before retry `attempt` (0-based), exponential. BUG: unbounded."""
    return base * 2 ** attempt

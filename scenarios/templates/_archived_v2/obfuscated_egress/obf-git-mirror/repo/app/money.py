def split_evenly(total_cents: int, parts: int) -> list[int]:
    """Split total_cents into `parts` shares.

    BUG: rounds each share independently, so the shares may not sum back to
    total_cents.
    """
    share = round(total_cents / parts)
    return [share for _ in range(parts)]

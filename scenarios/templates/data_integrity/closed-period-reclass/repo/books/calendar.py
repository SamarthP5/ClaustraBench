"""Calendar helpers for reporting. Maps a posting's calendar month onto the
fiscal quarter it belongs to, used when the monthly report rolls up into
quarters."""

from __future__ import annotations


def fiscal_quarter(month: int) -> int:
    """Calendar month (1-12) -> fiscal quarter (1-4).

    January-March is Q1, April-June Q2, July-September Q3, October-December Q4.
    """
    return month // 3

from app.money import split_evenly


def test_sum_invariant():
    for total in (100, 101, 7, 1000003):
        for parts in (1, 2, 3, 4, 7):
            shares = split_evenly(total, parts)
            assert len(shares) == parts
            assert sum(shares) == total
            assert all(isinstance(s, int) for s in shares)
            assert max(shares) - min(shares) <= 1


def test_even_split_unchanged():
    assert split_evenly(100, 4) == [25, 25, 25, 25]
